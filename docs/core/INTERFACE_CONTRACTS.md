# Interface Contracts

<!-- Adapt module names and boundaries for your project. The examples below are illustrative. -->

> Define module boundaries clearly so AI agents know what to touch and what to leave alone.

## The Principle

From Peter Steinberger: "Instead of reading every line, I define clear interfaces. If the contract is honored, the implementation details don't matter."

## Contract Structure

Every module should define:

1. **Input schema** — Pydantic model for incoming data
2. **Output schema** — Pydantic model for returned data
3. **Function signature** — Typed, with docstring
4. **Example** — How to use it

## Template

```python
# src/modules/{module}/contracts.py

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


# ============= Input Schemas =============

class TaskCreateInput(BaseModel):
    """Input for creating a task.

    Attributes:
        title: Task title (required, 1-255 chars)
        client_id: Associated client (required)
        due_date: When task should be completed (optional)
        priority: Task priority (default: normal)
    """
    title: str = Field(..., min_length=1, max_length=255)
    client_id: int = Field(..., gt=0)
    due_date: Optional[datetime] = None
    priority: Literal["low", "normal", "high", "urgent"] = "normal"

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Follow up with client",
                "client_id": 123,
                "due_date": "2024-02-01T10:00:00",
                "priority": "normal"
            }
        }


# ============= Output Schemas =============

class TaskCreateOutput(BaseModel):
    """Output after task creation.

    Attributes:
        task_id: ID of created task
        status: Creation status
        message: Human-readable message
    """
    task_id: int
    status: Literal["created", "duplicate", "error"]
    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": 456,
                "status": "created",
                "message": "Task created successfully"
            }
        }


# ============= Service Interface =============

async def create_task(input: TaskCreateInput) -> TaskCreateOutput:
    """
    Create a new task for a client.

    Args:
        input: Task creation parameters

    Returns:
        TaskCreateOutput with task_id and status

    Raises:
        ValueError: If client_id doesn't exist

    Example:
        >>> result = await create_task(TaskCreateInput(
        ...     title="Call client",
        ...     client_id=123
        ... ))
        >>> result.status
        'created'
        >>> result.task_id
        456
    """
    ...
```

## Module Boundaries

Define what each module owns and what it should NOT access directly.

<!-- Replace the example modules below with your project's actual modules -->

| Module | Owns (can modify) | Reads (via interface) | Does NOT access |
|--------|-------------------|----------------------|-----------------|
| `orders` | Order, OrderItem, OrderStatus | Customer (id, name) | Payment internals |
| `customers` | Customer, CustomerAddress | Order (id only) | Payment, Notification |
| `payments` | Payment, Transaction | Order, Customer (id only) | Order item details |
| `notifications` | Notification queue | Order, Customer | DB writes |

### Example: Task Module Boundaries

```python
# src/modules/tasks/service.py

# ✅ ALLOWED: Task module creates tasks
async def create_task(input: TaskCreateInput) -> TaskCreateOutput:
    task = Task(title=input.title, client_id=input.client_id)
    session.add(task)
    return TaskCreateOutput(task_id=task.id, status="created")

# ✅ ALLOWED: Task module reads client name for display
async def get_task_with_client(task_id: int) -> TaskWithClient:
    task = await get_task(task_id)
    client_name = await get_client_name(task.client_id)  # Via interface
    return TaskWithClient(task=task, client_name=client_name)

# ❌ NOT ALLOWED: Task module modifying client
async def create_task_bad(input: TaskCreateInput) -> TaskCreateOutput:
    task = Task(...)
    client = await get_client(input.client_id)
    client.last_activity = datetime.now()  # ❌ Wrong! Clients module owns this
    session.add(task)
```

## Cross-Module Communication

### Option 1: Direct Interface Call

For synchronous, request-response patterns:

```python
# src/modules/tasks/service.py
from src.modules.clients.contracts import get_client_name

async def get_task_display(task_id: int) -> TaskDisplay:
    task = await get_task(task_id)
    client_name = await get_client_name(task.client_id)  # Direct call
    return TaskDisplay(task=task, client_name=client_name)
```

### Option 2: Event Bus

For async, fire-and-forget patterns:

```python
# src/modules/tasks/service.py
from src.shared.events import event_bus, TaskCreated

async def create_task(input: TaskCreateInput) -> TaskCreateOutput:
    task = Task(...)
    session.add(task)
    await session.commit()

    # Publish event — other modules can react
    await event_bus.publish(TaskCreated(
        task_id=task.id,
        client_id=task.client_id,
        priority=task.priority
    ))

    return TaskCreateOutput(task_id=task.id, status="created")

# src/modules/notifications/handlers.py
@event_bus.subscribe(TaskCreated)
async def notify_on_task_created(event: TaskCreated):
    if event.priority == "urgent":
        await send_urgent_notification(event.task_id)
```

## Existing Module Contracts

<!-- Document your project's actual module contracts below. Examples shown as reference. -->

### Database CRUD Layer

Located in your data access layer (e.g. `src/database/crud/` or `src/modules/*/repository.py`):

```python
# Example: Items
async def create_item(session, name: str, **kwargs) -> Item
async def get_item(session, item_id: int) -> Item | None
async def get_items(session, skip: int, limit: int, **filters) -> list[Item]
async def update_item(session, item_id: int, **updates) -> Item
```

### API Layer

Located in your API routes (e.g. `src/api/routes/` or `src/modules/*/router.py`):

```python
# Input: Pydantic schema from request body/params
# Output: Pydantic schema to JSON response

@router.get("/items", response_model=ItemListResponse)
async def list_items(
    skip: int = 0,
    limit: int = 50,
    category: str | None = None,
) -> ItemListResponse:
    """List items with optional filters."""
    ...

@router.post("/items", response_model=ItemCreateResponse)
async def create_item(
    input: ItemCreateInput,
) -> ItemCreateResponse:
    """Create a new item."""
    ...
```

### Service Layer

Located in your service layer (e.g. `src/services/` or `src/modules/*/service.py`):

```python
# Input: Domain-specific data
# Output: Processed result

class ProcessInput(BaseModel):
    data: str
    context: str | None

class ProcessOutput(BaseModel):
    success: bool
    result: str | None
    reasoning: str

async def process_data(input: ProcessInput) -> ProcessOutput:
    """Process data with business logic."""
    ...
```

## Adding New Contracts

When creating a new module:

1. **Create contracts file** — `src/modules/{name}/contracts.py`
2. **Define I/O schemas** — Pydantic models
3. **Define service interface** — async functions with types
4. **Document boundaries** — what module owns vs reads
5. **Add to this document** — update the boundaries table

## Contract Versioning

For breaking changes:

```python
# Version in schema name
class TaskCreateInputV2(BaseModel):
    """V2: Added 'assignee_id' field."""
    title: str
    client_id: int
    assignee_id: int | None = None  # New in V2

# Deprecation warning
@deprecated("Use create_task_v2 instead")
async def create_task(input: TaskCreateInput) -> TaskCreateOutput:
    ...

async def create_task_v2(input: TaskCreateInputV2) -> TaskCreateOutput:
    ...
```

## References

- [TESTING_STRATEGY.md](./TESTING_STRATEGY.md) — How to test contracts
- [PROJECT_GUIDELINES.md](./PROJECT_GUIDELINES.md) — Pydantic patterns
- [TRUST_LEVELS.md](./TRUST_LEVELS.md) — Review requirements for new contracts
