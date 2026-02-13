# Error Handling

> **When to use:** When creating custom exceptions, handling errors in API layer, or designing error response formats.
> **Trust Level:** 2 — AI explains error handling logic; can be auto-approved if follows patterns.

Стратегия обработки ошибок для Python приложений.

---

## Exception Hierarchy

### Base Exceptions

```python
# src/shared/exceptions.py

class AppError(Exception):
    """Base application error."""

    def __init__(
        self,
        message: str,
        code: str,
        status_code: int = 500,
        details: dict = None,
    ):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }


# Validation errors (400)
class ValidationError(AppError):
    """Invalid input data."""

    def __init__(self, message: str, details: dict = None):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=400,
            details=details,
        )


# Not found errors (404)
class NotFoundError(AppError):
    """Resource not found."""

    def __init__(self, resource: str, identifier: int | str):
        super().__init__(
            message=f"{resource} with id '{identifier}' not found",
            code="NOT_FOUND",
            status_code=404,
            details={"resource": resource, "identifier": str(identifier)},
        )


# Authentication errors (401)
class AuthenticationError(AppError):
    """Authentication failed."""

    def __init__(self, message: str = "Authentication required"):
        super().__init__(
            message=message,
            code="AUTHENTICATION_ERROR",
            status_code=401,
        )


# Authorization errors (403)
class AuthorizationError(AppError):
    """Permission denied."""

    def __init__(self, message: str = "Permission denied"):
        super().__init__(
            message=message,
            code="AUTHORIZATION_ERROR",
            status_code=403,
        )


# Conflict errors (409)
class ConflictError(AppError):
    """Resource conflict."""

    def __init__(self, message: str, details: dict = None):
        super().__init__(
            message=message,
            code="CONFLICT_ERROR",
            status_code=409,
            details=details,
        )


# External service errors (502)
class ExternalServiceError(AppError):
    """External service failed."""

    def __init__(self, service: str, message: str):
        super().__init__(
            message=f"{service}: {message}",
            code="EXTERNAL_SERVICE_ERROR",
            status_code=502,
            details={"service": service},
        )


# Rate limit errors (429)
class RateLimitError(AppError):
    """Rate limit exceeded."""

    def __init__(self, retry_after: int = 60):
        super().__init__(
            message="Rate limit exceeded",
            code="RATE_LIMIT_ERROR",
            status_code=429,
            details={"retry_after": retry_after},
        )
```

### Module-Specific Exceptions

```python
# src/modules/clients/exceptions.py

from src.shared.exceptions import AppError, NotFoundError, ValidationError


class ClientNotFoundError(NotFoundError):
    """Client not found."""

    def __init__(self, client_id: int):
        super().__init__("Client", client_id)


class DuplicateClientError(ConflictError):
    """Client with this email already exists."""

    def __init__(self, email: str):
        super().__init__(
            message=f"Client with email '{email}' already exists",
            details={"email": email},
        )


class InvalidClientStatusTransition(ValidationError):
    """Invalid status transition."""

    def __init__(self, current: str, target: str):
        super().__init__(
            message=f"Cannot transition from '{current}' to '{target}'",
            details={"current_status": current, "target_status": target},
        )
```

---

## Error Codes Registry

### Format: `{DOMAIN}_{TYPE}_{NUMBER}`

| Code | Description | HTTP Status |
|------|-------------|-------------|
| `AUTH_001` | Invalid credentials | 401 |
| `AUTH_002` | Token expired | 401 |
| `AUTH_003` | Insufficient permissions | 403 |
| `VAL_001` | Required field missing | 400 |
| `VAL_002` | Invalid format | 400 |
| `VAL_003` | Value out of range | 400 |
| `RES_001` | Resource not found | 404 |
| `RES_002` | Resource already exists | 409 |
| `EXT_001` | Database connection failed | 502 |
| `EXT_002` | External API timeout | 504 |
| `SYS_001` | Internal server error | 500 |

### Enum Implementation

```python
from enum import Enum


class ErrorCode(str, Enum):
    # Authentication
    AUTH_INVALID_CREDENTIALS = "AUTH_001"
    AUTH_TOKEN_EXPIRED = "AUTH_002"
    AUTH_INSUFFICIENT_PERMISSIONS = "AUTH_003"

    # Validation
    VAL_REQUIRED_FIELD = "VAL_001"
    VAL_INVALID_FORMAT = "VAL_002"
    VAL_OUT_OF_RANGE = "VAL_003"

    # Resource
    RES_NOT_FOUND = "RES_001"
    RES_ALREADY_EXISTS = "RES_002"

    # External
    EXT_DB_CONNECTION = "EXT_001"
    EXT_API_TIMEOUT = "EXT_002"

    # System
    SYS_INTERNAL = "SYS_001"
```

---

## FastAPI Error Handlers

### Global Exception Handler

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)

app = FastAPI()


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    """Handle application errors."""
    logger.warning(
        "Application error",
        extra={
            "code": exc.code,
            "message": exc.message,
            "path": request.url.path,
            "method": request.method,
        },
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.to_dict(),
        },
    )


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    """Handle unexpected errors."""
    logger.exception(
        "Unexpected error",
        extra={
            "path": request.url.path,
            "method": request.method,
            "error": str(exc),
        },
    )
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "SYS_001",
                "message": "Internal server error",
                "details": {},
            },
        },
    )
```

### Pydantic Validation Errors

```python
from fastapi.exceptions import RequestValidationError


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors."""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"],
        })

    return JSONResponse(
        status_code=400,
        content={
            "success": False,
            "error": {
                "code": "VAL_001",
                "message": "Validation error",
                "details": {"errors": errors},
            },
        },
    )
```

---

## Error Response Format

### Standard Format

```json
{
  "success": false,
  "error": {
    "code": "RES_001",
    "message": "Client with id '123' not found",
    "details": {
      "resource": "Client",
      "identifier": "123"
    }
  }
}
```

### With Request ID (для трейсинга)

```json
{
  "success": false,
  "error": {
    "code": "SYS_001",
    "message": "Internal server error",
    "details": {}
  },
  "request_id": "abc-123-def"
}
```

---

## Recovery Patterns

### Retry with Exponential Backoff

```python
import asyncio
from functools import wraps
from typing import Type


def retry(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exceptions: tuple[Type[Exception], ...] = (Exception,),
):
    """Retry decorator with exponential backoff."""

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            delay = base_delay

            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        await asyncio.sleep(delay)
                        delay = min(delay * 2, max_delay)

            raise last_exception

        return wrapper
    return decorator


# Использование
@retry(max_attempts=3, exceptions=(ExternalServiceError,))
async def call_external_api():
    ...
```

### Circuit Breaker

```python
import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum


class CircuitState(Enum):
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered


@dataclass
class CircuitBreaker:
    failure_threshold: int = 5
    recovery_timeout: timedelta = timedelta(seconds=30)
    half_open_max_calls: int = 3

    state: CircuitState = CircuitState.CLOSED
    failures: int = 0
    last_failure_time: datetime = None
    half_open_calls: int = 0

    async def call(self, func, *args, **kwargs):
        if self.state == CircuitState.OPEN:
            if self._should_try_recovery():
                self.state = CircuitState.HALF_OPEN
                self.half_open_calls = 0
            else:
                raise ExternalServiceError("circuit_breaker", "Circuit is open")

        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise

    def _should_try_recovery(self) -> bool:
        if self.last_failure_time is None:
            return True
        return datetime.utcnow() - self.last_failure_time > self.recovery_timeout

    def _on_success(self):
        if self.state == CircuitState.HALF_OPEN:
            self.half_open_calls += 1
            if self.half_open_calls >= self.half_open_max_calls:
                self.state = CircuitState.CLOSED
                self.failures = 0

    def _on_failure(self):
        self.failures += 1
        self.last_failure_time = datetime.utcnow()
        if self.failures >= self.failure_threshold:
            self.state = CircuitState.OPEN


# Использование
circuit_breaker = CircuitBreaker()

async def call_payment_service():
    return await circuit_breaker.call(payment_api.process)
```

### Graceful Degradation

```python
async def get_user_with_recommendations(user_id: int) -> dict:
    """Get user with recommendations, fallback if service unavailable."""
    user = await get_user(user_id)

    try:
        recommendations = await get_recommendations(user_id)
    except ExternalServiceError:
        # Fallback to cached or default recommendations
        recommendations = await get_cached_recommendations(user_id)
        if not recommendations:
            recommendations = get_default_recommendations()

    return {
        "user": user,
        "recommendations": recommendations,
        "recommendations_fresh": recommendations is not None,
    }
```

---

## Infinite Loop Protection

Защита от бесконечных циклов — критически важный аспект defensive programming. Незащищённые циклы могут привести к зависанию приложения и потере данных.

### Max Iterations Pattern

Всегда ограничивай количество итераций:

```python
MAX_ITERATIONS = 10000

def process_items(items):
    """Process items with iteration limit."""
    for i, item in enumerate(items):
        if i >= MAX_ITERATIONS:
            logger.error(f"Max iterations ({MAX_ITERATIONS}) exceeded")
            raise RuntimeError("Infinite loop detected: max iterations exceeded")
        process(item)


# Для генераторов и итераторов
def safe_iterate(iterator, max_items: int = 10000):
    """Safely iterate with a limit."""
    for i, item in enumerate(iterator):
        if i >= max_items:
            logger.warning(f"Iterator truncated at {max_items} items")
            break
        yield item
```

### Async Timeout Pattern

Для асинхронных операций используй `asyncio.wait_for`:

```python
import asyncio

async def safe_operation():
    """Execute operation with timeout protection."""
    try:
        result = await asyncio.wait_for(
            potentially_slow_operation(),
            timeout=30.0  # 30 секунд максимум
        )
        return result
    except asyncio.TimeoutError:
        logger.error("Operation timed out after 30 seconds")
        raise TimeoutError("Operation exceeded time limit")


# Для нескольких операций
async def safe_batch_operation(items: list, timeout_per_item: float = 5.0):
    """Process batch with per-item timeout."""
    results = []
    for item in items:
        try:
            result = await asyncio.wait_for(
                process_item(item),
                timeout=timeout_per_item
            )
            results.append(result)
        except asyncio.TimeoutError:
            logger.warning(f"Item {item} timed out, skipping")
            results.append(None)
    return results
```

### While Loop Safety

Избегай `while True` без гарантированного выхода:

```python
import time

# ❌ ПЛОХО - нет гарантированного выхода
while True:
    if some_condition:
        break
    do_work()

# ✅ ХОРОШО - max iterations + timeout
MAX_RETRIES = 100
TIMEOUT_SECONDS = 60

def safe_polling_loop():
    """Polling loop with safety limits."""
    start_time = time.time()

    for attempt in range(MAX_RETRIES):
        # Timeout check
        elapsed = time.time() - start_time
        if elapsed > TIMEOUT_SECONDS:
            raise TimeoutError(f"Loop timeout after {elapsed:.1f}s")

        # Exit condition
        if check_condition():
            return get_result()

        # Work
        do_work()
        time.sleep(1)

    # Max retries exceeded
    raise RuntimeError(f"Max retries ({MAX_RETRIES}) exceeded without success")
```

### Recursive Calls Protection

Защита от глубокой рекурсии:

```python
def recursive_process(data: dict, depth: int = 0, max_depth: int = 100):
    """Process nested data with depth limit."""
    if depth >= max_depth:
        raise RecursionError(f"Max recursion depth ({max_depth}) exceeded")

    result = process_current_level(data)

    for child in data.get('children', []):
        child_result = recursive_process(child, depth + 1, max_depth)
        result.merge(child_result)

    return result


# Для деревьев и графов
def traverse_tree(node, visited: set = None, max_nodes: int = 10000):
    """Traverse tree with cycle and size protection."""
    if visited is None:
        visited = set()

    # Cycle detection
    node_id = id(node)
    if node_id in visited:
        logger.warning(f"Cycle detected at node {node_id}")
        return

    # Size limit
    if len(visited) >= max_nodes:
        raise RuntimeError(f"Max nodes ({max_nodes}) exceeded")

    visited.add(node_id)
    process_node(node)

    for child in node.children:
        traverse_tree(child, visited, max_nodes)
```

### Watchdog for Background Tasks

Для длительных фоновых задач используй watchdog:

```python
from datetime import datetime, timedelta
import asyncio

class Watchdog:
    """Watchdog timer for long-running tasks."""

    def __init__(self, timeout_seconds: int = 300):
        self.timeout = timeout_seconds
        self.last_heartbeat = datetime.utcnow()

    def heartbeat(self):
        """Call periodically to indicate task is alive."""
        self.last_heartbeat = datetime.utcnow()

    def check(self) -> bool:
        """Check if task has timed out."""
        elapsed = (datetime.utcnow() - self.last_heartbeat).total_seconds()
        if elapsed > self.timeout:
            raise TimeoutError(
                f"Watchdog timeout: {elapsed:.1f}s since last heartbeat"
            )
        return True


# Использование
async def long_running_task():
    """Background task with watchdog."""
    watchdog = Watchdog(timeout_seconds=60)

    while should_continue():
        watchdog.heartbeat()  # Сообщить что задача жива

        await process_batch()
        await asyncio.sleep(1)

        watchdog.check()  # Проверить timeout


# С автоматической проверкой
class WatchdogContext:
    """Context manager with automatic watchdog checks."""

    def __init__(self, timeout: int = 300, check_interval: int = 10):
        self.watchdog = Watchdog(timeout)
        self.check_interval = check_interval
        self._task = None

    async def __aenter__(self):
        self._task = asyncio.create_task(self._monitor())
        return self.watchdog

    async def __aexit__(self, *args):
        if self._task:
            self._task.cancel()

    async def _monitor(self):
        while True:
            await asyncio.sleep(self.check_interval)
            self.watchdog.check()


# Использование
async with WatchdogContext(timeout=120) as watchdog:
    for item in items:
        watchdog.heartbeat()
        await process(item)
```

### Checklist для защиты от бесконечных циклов

- [ ] Все `while` циклы имеют `max_iterations` или `timeout`
- [ ] Все рекурсивные функции имеют `max_depth`
- [ ] Все async операции обёрнуты в `asyncio.wait_for`
- [ ] Фоновые задачи используют watchdog
- [ ] Обход графов/деревьев проверяет циклы через `visited` set
- [ ] Логируются все случаи достижения лимитов

---

## Logging Errors

### Error Logging Pattern

```python
import logging
from contextlib import contextmanager

logger = logging.getLogger(__name__)


@contextmanager
def log_errors(operation: str, **context):
    """Context manager for consistent error logging."""
    try:
        yield
    except AppError as e:
        logger.warning(
            f"{operation} failed: {e.message}",
            extra={"code": e.code, "details": e.details, **context},
        )
        raise
    except Exception as e:
        logger.exception(
            f"{operation} failed with unexpected error",
            extra={"error": str(e), **context},
        )
        raise


# Использование
async def process_payment(order_id: int):
    with log_errors("Payment processing", order_id=order_id):
        await payment_service.charge(order_id)
```

### Structured Error Logging

```python
logger.error(
    "External API call failed",
    extra={
        "service": "payment_gateway",
        "endpoint": "/charge",
        "status_code": 500,
        "response_time_ms": 1234,
        "error_code": "EXT_002",
        "correlation_id": request.state.correlation_id,
    },
)
```

---

## User-Facing vs Internal Errors

### User-Facing Messages

```python
# Для пользователей — понятные сообщения
USER_MESSAGES = {
    "AUTH_001": "Invalid email or password",
    "AUTH_002": "Your session has expired, please log in again",
    "VAL_001": "Please fill in all required fields",
    "RES_001": "The requested item was not found",
    "SYS_001": "Something went wrong. Please try again later.",
}


def get_user_message(code: str) -> str:
    return USER_MESSAGES.get(code, USER_MESSAGES["SYS_001"])
```

### Internal Logs

```python
# В логах — технические детали
logger.error(
    "Database query failed",
    extra={
        "query": "SELECT * FROM users WHERE...",
        "error": "connection timeout after 30s",
        "database": "primary",
        "attempt": 3,
    },
)
```

---

## Testing Errors

```python
import pytest
from src.shared.exceptions import NotFoundError, ValidationError


@pytest.mark.asyncio
async def test_get_client_not_found():
    """Test that NotFoundError is raised for missing client."""
    service = ClientService(mock_session)

    with pytest.raises(NotFoundError) as exc_info:
        await service.get_by_id(999)

    assert exc_info.value.code == "NOT_FOUND"
    assert "999" in exc_info.value.message


@pytest.mark.asyncio
async def test_create_client_validation_error():
    """Test validation error for invalid input."""
    service = ClientService(mock_session)

    with pytest.raises(ValidationError) as exc_info:
        await service.create({"name": ""})

    assert exc_info.value.status_code == 400
```

---

## Checklist

### Exception Design

- [ ] Базовый класс AppError
- [ ] Иерархия для разных типов ошибок
- [ ] Error codes registry
- [ ] User-friendly messages

### Implementation

- [ ] Global exception handlers
- [ ] Consistent error response format
- [ ] Proper logging with context
- [ ] Retry/circuit breaker для external calls

### Testing

- [ ] Тесты на каждый тип ошибки
- [ ] Тесты на error handlers
- [ ] Тесты на retry logic

---

## См. также

- [LOGGING_MONITORING.md](LOGGING_MONITORING.md) — логирование ошибок
- [API_DESIGN.md](API_DESIGN.md) — формат ответов
- [SECURITY.md](SECURITY.md) — ошибки авторизации
