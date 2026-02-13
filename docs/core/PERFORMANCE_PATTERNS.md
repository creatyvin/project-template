# Performance Patterns

Production-tested patterns extracted from real Python/FastAPI projects processing large datasets.

## 1. SQLite + FastAPI: 500-2000x Speedup

The most common performance killer in FastAPI + SQLite projects.

### Root Cause: async def + synchronous calls

```python
# WRONG: Blocks the event loop (75 sec for 2770 rows)
@router.get("/companies")
async def list_companies():
    companies = db.get_companies()  # Synchronous call in async context!
    return companies

# CORRECT: FastAPI runs in thread pool (0.10 sec for same data)
@router.get("/companies")
def list_companies():
    companies = db.get_companies()  # Runs in separate thread
    return companies
```

**Rule:** If your database calls are synchronous (not using `async` driver like `aiosqlite`), use `def` instead of `async def` for route handlers. FastAPI automatically runs `def` handlers in a thread pool.

### Real-World Results

| Endpoint | Before | After | Speedup |
|----------|--------|-------|---------|
| `/api/queue` | 75 sec | 0.10 sec | **750x** |
| `/companies` | 115 sec | 0.31 sec | **370x** |
| `/files` | 58 sec | 0.11 sec | **527x** |

### N+1 Query Elimination

```python
# WRONG: Opens 2770 separate connections
for company in companies:
    company.files = db.get_files(company.id)  # N+1 queries!

# CORRECT: Single query with JOIN
companies = db.get_companies_with_files()  # 1 query
```

### Query Deduplication

```python
# WRONG: 11 SQL queries per endpoint
stats = db.get_total()        # Query 1
files = db.get_files()        # Query 2
pending = db.get_pending()    # Query 3
# ... 8 more queries

# CORRECT: 4 queries with aggregation
stats = db.get_dashboard_stats()  # 1 query with COUNT/SUM
files = db.get_files_with_stats() # 1 query with window functions
```

### busy_timeout Tuning

```python
# Default 30s is too long — causes cascading delays
conn.execute("PRAGMA busy_timeout = 5000")  # 5 seconds is enough
```

**Golden rule:** "SQLite is fast. Slow code around it is the problem."

## 2. AI Token Management

Control LLM costs with three layers of protection.

### Cost Limits

```python
LIMITS = {
    "hourly_cost_limit": 5.0,      # Max $5/hour
    "daily_cost_limit": 50.0,      # Max $50/day
    "hourly_token_limit": 500_000,  # Max 500K tokens/hour
    "daily_token_limit": 5_000_000, # Max 5M tokens/day
    "hourly_call_limit": 100,       # Max 100 calls/hour
}
```

### Circuit Breaker

```python
class UsageLimiter:
    def check_limits(self) -> bool:
        """Return False if any limit exceeded."""
        if self.hourly_cost > LIMITS["hourly_cost_limit"]:
            logger.warning("Hourly cost limit reached")
            return False
        return True
```

### Usage Tracking

Track cost per request for optimization:

```python
usage_tracker.record(
    provider="anthropic",
    model="claude-sonnet-4-5-20250929",
    input_tokens=1500,
    output_tokens=800,
    cost=0.012,
    operation="structure_document",
)
```

## 3. Two-Level Processing

Minimize LLM costs by pre-processing data with Python.

```
Level 1: Python (fast, cheap)     Level 2: LLM (smart, expensive)
┌─────────────────────────┐      ┌────────────────────────┐
│ Aggregate raw data      │      │ Analyze patterns       │
│ Filter irrelevant items │ ───► │ Generate insights      │
│ Calculate statistics    │      │ Make recommendations   │
│ Normalize formats       │      │ Classify complex cases │
└─────────────────────────┘      └────────────────────────┘
     Cost: ~0                         Cost: $0.01-0.10
```

**Example:** Instead of sending 1000 raw messages to LLM for analysis, aggregate by category in Python first, then send 10 summaries to LLM. Reduces token usage by 70-90%.

## 4. Factory Pattern for AI Providers

Support multiple AI providers with runtime switching.

```python
class AIProvider(Protocol):
    async def complete(self, prompt: str, **kwargs) -> str: ...

def get_provider(name: str = None) -> AIProvider:
    """Factory: returns configured AI provider."""
    name = name or settings.AI_PROVIDER
    match name:
        case "anthropic": return AnthropicProvider(api_key=settings.ANTHROPIC_API_KEY)
        case "openai":    return OpenAIProvider(api_key=settings.OPENAI_API_KEY)
        case "gemini":    return GeminiProvider(api_key=settings.GEMINI_API_KEY)
        case _:           raise ValueError(f"Unknown provider: {name}")
```

**Benefits:**
- Switch providers via environment variable
- A/B test different models
- Fallback to cheaper provider when limits hit

## 5. Event Bus for Module Decoupling

Modules communicate via events instead of direct imports.

```python
# Define events
@dataclass
class DataProcessed:
    item_id: int
    result: dict

# Publisher (doesn't know about subscribers)
await event_bus.publish(DataProcessed(item_id=42, result=data))

# Subscriber (registered at startup)
@event_bus.subscribe(DataProcessed)
async def on_data_processed(event: DataProcessed):
    await update_dashboard(event.item_id)
    await notify_user(event.result)
```

**Benefits:** Automatic logging/metrics injection, easy testing, decoupled modules.

## 6. Context Tracing via ContextVars

Propagate request context across async boundaries without parameter passing.

```python
from contextvars import ContextVar

correlation_id_var: ContextVar[str] = ContextVar("correlation_id", default="")

# Middleware sets context
@app.middleware("http")
async def correlation_middleware(request, call_next):
    correlation_id_var.set(str(uuid4()))
    response = await call_next(request)
    return response

# Available everywhere in the call chain
def get_correlation_id() -> str:
    return correlation_id_var.get()
```

**Use for:** Request IDs, user context, tracing spans.

## 7. Module Contracts with Pydantic

Validate data at module boundaries, not inside.

```python
# Contract: validated input/output at boundary
class ProcessInput(BaseModel):
    file_path: Path
    options: ProcessOptions

class ProcessResult(BaseModel):
    status: Literal["success", "error"]
    data: dict
    duration_ms: int

# Module boundary: validates automatically
async def process_file(input: ProcessInput) -> ProcessResult:
    # Inside module: trust the data, no extra validation
    raw_data = read_file(input.file_path)
    result = transform(raw_data, input.options)
    return ProcessResult(status="success", data=result, duration_ms=elapsed)
```

## 8. Priority Hierarchy for Multi-Source Data

When data comes from multiple sources, define clear precedence.

```python
# Source priority: higher number = higher trust
PRIORITY = {
    "filename": 1,    # Least reliable
    "ocr": 2,         # Better
    "ai": 3,          # Good
    "manual": 4,      # Best (human-verified)
    "api": 5,         # Authoritative source
}

def merge_field(field: str, sources: list[SourceData]) -> Any:
    """Take the value from the highest-priority source."""
    best = max(sources, key=lambda s: PRIORITY.get(s.source_type, 0))
    return best.value
```

## Implementation Priority

| Priority | Pattern | When to Add |
|----------|---------|-------------|
| Day 1 | SQLite performance fixes | Before first deployment |
| Day 1 | Context tracing | Before first deployment |
| Week 1 | Module contracts | When adding second module |
| Week 1 | Two-level processing | When integrating LLM |
| Sprint 1 | AI token management | When going to production |
| Sprint 1 | Factory pattern | When supporting multiple AI providers |
| Sprint 2 | Event bus | When 3+ modules need communication |
| Sprint 2 | Priority hierarchy | When integrating multiple data sources |
