# Testing Strategy

<!-- Adapt module paths and coverage targets for your project. Examples below are illustrative. -->

> Based on "Closed Loop" methodology: code is ready when the agent can verify it autonomously.

## The Closed Loop Principle

Code is considered **ready to ship** when all of the following pass:

1. **Syntax valid** — `python -m py_compile file.py`
2. **Types valid** — `mypy src/ --ignore-missing-imports`
3. **Lint passes** — `ruff check src/`
4. **Tests pass** — `pytest tests/ -v`
5. **Feature works** — manual or automated verification

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│ Write Code  │ ──► │ Run Checks  │ ──► │ Fix Errors  │
└─────────────┘     └─────────────┘     └──────┬──────┘
       ▲                                        │
       └────────────────────────────────────────┘
                    Loop until green
```

## Test Pyramid

| Layer | Percentage | Speed | Purpose |
|-------|------------|-------|---------|
| **Unit** | 70% | Fast (ms) | Single functions, isolated logic |
| **Integration** | 20% | Medium (s) | Module interactions, database |
| **E2E** | 10% | Slow (min) | Full user flows |

### Unit Tests

- Test pure functions in isolation
- Mock external dependencies (database, APIs)
- Fast enough to run on every save

```python
# tests/test_rules.py
def test_keyword_detection():
    """Unit test for rule matching."""
    analyzer = RulesAnalyzer()
    result = analyzer.check_keyword("Urgent: need help!")
    assert result.triggered is True
    assert result.trigger_type == "URGENT"
```

### Integration Tests

- Test module boundaries
- Use real database (SQLite in-memory)
- Test CRUD operations

```python
# tests/test_crud_clients.py
@pytest.mark.asyncio
async def test_create_and_get_client():
    """Integration test for client CRUD."""
    async with get_test_session() as session:
        client = await create_client(session, name="Test Corp")
        fetched = await get_client(session, client.id)
        assert fetched.name == "Test Corp"
```

### E2E Tests

- Test complete user flows
- Use test HTTP client
- Verify API responses

```python
# tests/test_api_clients.py
@pytest.mark.asyncio
async def test_client_list_endpoint():
    """E2E test for clients API."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/clients")
        assert response.status_code == 200
        assert "items" in response.json()
```

## Coverage Requirements

<!-- Adapt these paths and targets for your project modules -->

| Module | Min Coverage | Critical Paths |
|--------|-------------|----------------|
| `src/database/` (or data layer) | 80% | All CRUD operations |
| `src/api/` (or API layer) | 60% | All endpoints return valid responses |
| `src/services/` (or business logic) | 70% | Core business rules |
| `src/auth/` (if applicable) | 90% | Login, session, permissions |
| `src/web/` (if applicable) | 40% | Page rendering (templates) |

## Self-Validation Commands

Before marking any task as complete, the AI agent MUST run:

```bash
# Quick validation (run frequently)
ruff check src/ --fix
mypy src/ --ignore-missing-imports

# Full validation (before commit)
pytest tests/ -v --tb=short
```

Or use the validation script:

```bash
./scripts/validate.sh
```

## When Human Review is Required

Even if all tests pass, these changes require human review:

| Change Type | Reason | Reviewer |
|-------------|--------|----------|
| Authentication/Authorization | Security critical | Security-aware dev |
| Database migrations | Data integrity | DBA or senior dev |
| External API integrations | Rate limits, costs | Tech lead |
| Money/payment logic | Financial risk | Product owner |
| Cryptography changes | Security critical | Security expert |
| Configuration changes | Environment-specific | DevOps |

## Test Naming Conventions

```python
# Pattern: test_<what>_<condition>_<expected>

def test_client_create_with_valid_data_succeeds():
    pass

def test_client_create_with_duplicate_name_raises_error():
    pass

def test_task_complete_when_already_completed_is_noop():
    pass
```

## Fixtures

Common fixtures are defined in `tests/conftest.py`:

```python
@pytest.fixture
async def test_session():
    """Provides async database session for tests."""
    async with get_test_session() as session:
        yield session

@pytest.fixture
async def test_client(test_session):
    """Provides a test client instance."""
    return await create_client(test_session, name="Test Client")

@pytest.fixture
def mock_external_api():
    """Mocks external API responses."""
    with patch("src.services.external_api.call") as mock:
        mock.return_value = {"status": "ok"}
        yield mock
```

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific module
pytest tests/test_rules.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run only fast tests (skip slow/integration)
pytest tests/ -m "not slow"

# Run in parallel (faster)
pytest tests/ -n auto
```

## CI/CD Integration

Tests run automatically on:

1. **Pre-commit hook** — lint + unit tests
2. **Pull Request** — full test suite
3. **Main branch** — full test suite + coverage report

See `.github/workflows/deploy.yml` for CI configuration.

## Adding New Tests

When adding new functionality:

1. **Write test first** (TDD preferred)
2. **Run test** — should fail
3. **Implement feature**
4. **Run test** — should pass
5. **Check coverage** — add edge cases if needed

```bash
# Check coverage for specific file
pytest tests/test_my_feature.py --cov=src/my_module --cov-report=term-missing
```

## Test Data

- Use factories or fixtures for test data
- Never use production data in tests
- Clean up after tests (use transactions with rollback)

```python
# tests/factories.py
def make_client(**overrides) -> dict:
    """Factory for client test data."""
    defaults = {
        "name": "Test Client",
        "company_code": "1234",
        "funnel_stage": "lead",
    }
    return {**defaults, **overrides}
```
