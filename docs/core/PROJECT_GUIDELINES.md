# Project Guidelines & Constraints

<!-- Adapt paths and examples for your project. Code samples below use generic module names. -->

> **When to use:** When writing new code, reviewing code style, setting up linting, or checking formatting standards.
> **Trust Level:** 1 — Style changes can be auto-approved if tests pass.

## Стек технологий

| Компонент | Технология | Версия |
|-----------|------------|--------|
| Runtime | Python | 3.11+ |
| Framework | FastAPI | 0.115+ |
| ORM | SQLAlchemy 2.0 | async |
| Migrations | Alembic | 1.14+ |
| Validation | Pydantic | v2 |
| Templates | Jinja2 | 3.1+ |
| Logging | logging (stdlib) | JSON формат |
| Linting | ruff | - |
| Testing | pytest + pytest-asyncio | - |

---

## 1. Структура модуля

Каждый модуль должен следовать этой структуре:

```
src/modules/{module-name}/
├── __init__.py           # Публичный API модуля
├── models.py             # SQLAlchemy models (если есть)
├── schemas.py            # Pydantic schemas
├── service.py            # Бизнес-логика
├── repository.py         # Доступ к данным (опционально)
├── router.py             # API routes (если есть)
├── events.py             # Event handlers
└── README.md             # Документация модуля
```

---

## 2. Pydantic Schemas

Пример (adapt path for your project, e.g. `src/api/schemas.py`):

```python
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class ClientResponse(BaseModel):
    """Client response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    telegram_id: int
    username: Optional[str]
    first_name: Optional[str]
    last_name: Optional[str]
    status: ClientStatus
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


class ClientUpdate(BaseModel):
    """Client update schema."""
    status: Optional[ClientStatus] = None
    notes: Optional[str] = None
```

---

## 3. SQLAlchemy Models

Пример (adapt path for your project, e.g. `src/database/models.py`):

```python
from enum import Enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, BigInteger
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import DeclarativeBase, relationship

class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class ContactType(str, Enum):
    """Contact type enumeration."""
    EMPLOYEE = "employee"
    CLIENT = "client"
    LEAD = "lead"
    PARTNER = "partner"
    UNKNOWN = "unknown"


class Contact(Base):
    """Contact model."""
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    contact_type = Column(SQLEnum(ContactType), default=ContactType.UNKNOWN)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    company = relationship("Company", back_populates="contacts")
```

---

## 4. Event Bus

Модули общаются через Event Bus. Пример (adapt path for your project, e.g. `src/shared/events.py`):

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

@dataclass
class DomainEvent:
    """Base class for all domain events."""
    event_type: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    payload: dict = field(default_factory=dict)


@dataclass
class TaskCreated(DomainEvent):
    """Published when new task is created."""
    event_type: str = "service.task.created"
    task_id: int = 0
    chat_id: Optional[int] = None
    client_id: Optional[int] = None
    task_type: str = ""
    priority: int = 3


# Использование:
from src.shared.events import get_event_bus, TaskCreated

bus = get_event_bus()

# Подписка на событие
async def handle_task_created(event: DomainEvent):
    print(f"Task {event.task_id} created")

bus.subscribe("service.task.created", handle_task_created)

# Публикация события
await bus.publish(TaskCreated(task_id=123, task_type="urgent"))
```

---

## 5. Dependency Injection

Пример (adapt path for your project, e.g. `src/shared/container.py`):

```python
from src.shared.container import get_container, injectable

container = get_container()

# Регистрация сервиса
container.register(IContactService, lambda: ContactService(repo))

# Резолв сервиса
contact_service = container.resolve(IContactService)

# Декоратор для автоматической регистрации
@injectable(IContactService)
class ContactService:
    pass
```

---

## 6. Event Naming Conventions

```python
# Формат: {domain}.{entity}.{action}

# Source events (внешние данные)
"telegram.message.received"
"pipedrive.data.synced"

# Core events (унифицированные данные)
"core.contact.matched"
"core.contact.created"
"core.client.updated"
"core.client.stage.changed"

# Service events (бизнес-логика)
"service.task.created"
"service.task.completed"
"service.task.assigned"
"service.notification.sent"
"service.analysis.completed"
```

---

## 7. Error Handling

```python
# src/shared/exceptions.py

class AppError(Exception):
    """Base application error."""
    def __init__(self, message: str, code: str, status_code: int = 500):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(message)


class ValidationError(AppError):
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, "VALIDATION_ERROR", 400)
        self.details = details


class NotFoundError(AppError):
    def __init__(self, entity: str, id: int | str):
        super().__init__(f"{entity} with id {id} not found", "NOT_FOUND", 404)


# Использование:
async def get_client(client_id: int) -> Client:
    client = await get_client_by_id(client_id)
    if not client:
        raise NotFoundError("Client", client_id)
    return client
```

---

## 8. Logging Standards

```python
import logging

logger = logging.getLogger(__name__)

# Использование:
logger.info("Task created", extra={"task_id": 123, "type": "urgent"})
logger.error("Failed to create task", exc_info=True)
logger.debug("Processing message", extra={"chat_id": 456})
```

---

## 9. Database Access Rules

```python
# 1. Используй async сессии
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

async def get_client(session: AsyncSession, client_id: int):
    result = await session.execute(
        select(Client).where(Client.id == client_id)
    )
    return result.scalar_one_or_none()


# 2. Используй транзакции для нескольких операций
async with session.begin():
    client = Client(name="Test")
    session.add(client)
    # Коммит автоматически при выходе из контекста


# 3. Никогда не используй raw SQL без параметризации
# Плохо:
await session.execute(f"SELECT * FROM clients WHERE id = {id}")

# Хорошо:
from sqlalchemy import text
await session.execute(
    text("SELECT * FROM clients WHERE id = :id"),
    {"id": id}
)
```

---

## 10. API Design Rules

```python
from fastapi import APIRouter, Query
from typing import Optional, Any
from pydantic import BaseModel

router = APIRouter()

# REST API Standards (FastAPI):

# 1. URL структура
@router.get("/clients")           # List
@router.get("/clients/{id}")      # Get one
@router.post("/clients")          # Create
@router.patch("/clients/{id}")    # Update
@router.delete("/clients/{id}")   # Delete


# 2. Response format
class ApiResponse(BaseModel):
    success: bool
    data: Optional[Any] = None
    error: Optional[dict] = None
    meta: Optional[dict] = None


# 3. Pagination
@router.get("/clients")
async def list_clients(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100)
):
    items = await get_clients(offset=(page-1)*limit, limit=limit)
    total = await count_clients()
    return {
        "success": True,
        "data": items,
        "meta": {"page": page, "limit": limit, "total": total}
    }
```

---

## 11. Testing Requirements

```python
# tests/test_services.py
import pytest
from unittest.mock import AsyncMock, MagicMock

@pytest.mark.asyncio
async def test_create_client():
    """Test client creation."""
    # Arrange
    repo = AsyncMock()
    repo.create.return_value = Client(id=1, name="Test")
    service = ClientService(repo)

    # Act
    client = await service.create({"name": "Test"})

    # Assert
    assert client.id == 1
    assert client.name == "Test"
    repo.create.assert_called_once()


@pytest.mark.asyncio
async def test_create_client_validation_error():
    """Test validation error on empty name."""
    service = ClientService(AsyncMock())

    with pytest.raises(ValidationError):
        await service.create({"name": ""})
```

---

## 12. Чеклист для нового модуля

Перед тем как считать модуль готовым:

- [ ] Структура соответствует шаблону
- [ ] Pydantic schemas для всех входных/выходных данных
- [ ] SQLAlchemy models с правильными типами
- [ ] Async/await везде где работаем с I/O
- [ ] Event handlers зарегистрированы в Event Bus
- [ ] Unit tests написаны (pytest)
- [ ] README.md документация модуля
- [ ] Логирование добавлено
- [ ] Error handling реализован
- [ ] Alembic миграции созданы (если менялась схема)

---

## 13. Запрещённые практики

### Никогда не делай:

1. **Не используй `Any` без необходимости**
   ```python
   # Плохо
   def process(data: Any) -> Any: ...

   # Хорошо
   def process(data: ClientInput) -> Client: ...
   ```

2. **Не лови ошибки молча**
   ```python
   # Плохо
   try:
       await do_something()
   except Exception:
       pass

   # Хорошо
   try:
       await do_something()
   except Exception as e:
       logger.error("Failed", exc_info=True)
       raise AppError("Operation failed", "OPERATION_FAILED")
   ```

3. **Не делай прямые вызовы между модулями**
   ```python
   # Плохо
   from src.modules.clients.service import ClientService

   # Хорошо
   await event_bus.publish(ClientRequested(client_id=123))
   ```

4. **Не используй print для логирования**
   ```python
   # Плохо
   print(f"Debug: {data}")

   # Хорошо
   logger.debug("Debug info", extra={"data": data})
   ```

5. **Не коммить .env файлы**
   ```bash
   # .gitignore
   .env
   .env.local
   .env.*.local
   ```

---

## 14. CI/CD Pipeline

```yaml
# .github/workflows/ci.yml
name: CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-asyncio ruff

      - name: Lint
        run: ruff check src/

      - name: Test
        run: pytest tests/ -v
```

---

## 15. Code Review Checklist

Ревьюер должен проверить:

- [ ] Код соответствует style guide
- [ ] Pydantic schemas используются правильно
- [ ] Тесты написаны и проходят
- [ ] Документация обновлена
- [ ] Нет security issues
- [ ] Нет performance issues
- [ ] Event handlers зарегистрированы
- [ ] Error handling реализован
- [ ] Logging добавлен

---

## См. также

- [CLAUDE.md](../../CLAUDE.md) — главный файл инструкций
- [DEVELOPMENT_WORKFLOW.md](DEVELOPMENT_WORKFLOW.md) — рабочий процесс
- `src/shared/events.py` — Event Bus реализация (adapt path for your project)
- `src/shared/container.py` — DI Container (adapt path for your project)
