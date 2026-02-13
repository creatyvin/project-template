# Database Strategy

> **When to use:** When creating migrations, adding indexes, changing models, optimizing queries, or working with database schema.
> **Trust Level:** 3 — Database schema changes require human review.

Стратегия работы с базами данных для Python проектов.

---

## Naming Conventions

### Таблицы

| Правило | Пример |
|---------|--------|
| snake_case | `user_profiles`, `client_deals` |
| Plural (множественное число) | `users`, `tasks`, `messages` |
| Префикс для связей M2M | `user_roles`, `client_contacts` |

### Колонки

| Тип | Конвенция | Пример |
|-----|-----------|--------|
| Primary Key | `id` | `id` |
| Foreign Key | `{table}_id` | `user_id`, `client_id` |
| Timestamps | `{action}_at` | `created_at`, `updated_at`, `deleted_at` |
| Boolean | `is_{state}` или `has_{feature}` | `is_active`, `has_subscription` |
| Enum | без префикса | `status`, `type`, `role` |

### Индексы

| Тип | Конвенция | Пример |
|-----|-----------|--------|
| Regular index | `ix_{table}_{column}` | `ix_users_email` |
| Unique index | `uq_{table}_{column}` | `uq_users_email` |
| Composite | `ix_{table}_{col1}_{col2}` | `ix_tasks_client_id_status` |

### Foreign Keys

| Конвенция | Пример |
|-----------|--------|
| `fk_{table}_{ref_table}` | `fk_tasks_users` |

---

## SQLAlchemy Models

### Base Model

```python
from datetime import datetime
from sqlalchemy import Column, Integer, DateTime, Boolean
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class TimestampMixin:
    """Mixin for created_at/updated_at timestamps."""
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )


class SoftDeleteMixin:
    """Mixin for soft delete."""
    is_active = Column(Boolean, default=True, nullable=False)
    deleted_at = Column(DateTime, nullable=True)

    def soft_delete(self):
        self.is_active = False
        self.deleted_at = datetime.utcnow()
```

### Model Example

```python
from sqlalchemy import Column, Integer, String, ForeignKey, Index
from sqlalchemy.orm import relationship
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class Task(Base, TimestampMixin, SoftDeleteMixin):
    """Task model with relationships."""
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    description = Column(String(2000), nullable=True)
    status = Column(String(50), default=TaskStatus.PENDING.value)
    priority = Column(Integer, default=3)

    # Foreign keys
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)

    # Relationships
    user = relationship("User", back_populates="tasks")
    client = relationship("Client", back_populates="tasks")

    # Indexes
    __table_args__ = (
        Index("ix_tasks_user_id_status", "user_id", "status"),
        Index("ix_tasks_client_id", "client_id"),
        Index("ix_tasks_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, title='{self.title[:20]}...')>"
```

---

## Migrations (Alembic)

### Setup

```bash
# Инициализация
alembic init alembic

# Конфигурация alembic/env.py для async
from src.database.models import Base
target_metadata = Base.metadata
```

### Commands

```bash
# Создать миграцию
alembic revision --autogenerate -m "Add tasks table"

# Применить все миграции
alembic upgrade head

# Откатить последнюю
alembic downgrade -1

# Показать текущую версию
alembic current

# Показать историю
alembic history
```

### Migration Best Practices

```python
# alembic/versions/001_add_tasks_table.py

def upgrade():
    # 1. Сначала создать таблицу
    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("status", sa.String(50), default="pending"),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id")),
    )

    # 2. Потом индексы
    op.create_index("ix_tasks_user_id", "tasks", ["user_id"])
    op.create_index("ix_tasks_status", "tasks", ["status"])


def downgrade():
    # В обратном порядке!
    op.drop_index("ix_tasks_status")
    op.drop_index("ix_tasks_user_id")
    op.drop_table("tasks")
```

### Data Migrations

```python
# Миграция данных (осторожно!)
from alembic import op
import sqlalchemy as sa

def upgrade():
    # Добавить колонку с default
    op.add_column("users", sa.Column("role", sa.String(50), default="viewer"))

    # Обновить существующие записи
    op.execute("UPDATE users SET role = 'viewer' WHERE role IS NULL")

    # Сделать NOT NULL после заполнения
    op.alter_column("users", "role", nullable=False)
```

### Migration Checklist

- [ ] Проверить autogenerate output
- [ ] Добавить индексы для FK
- [ ] Написать downgrade
- [ ] Протестировать на копии prod data
- [ ] Backup перед применением

---

## Index Strategy

### Когда создавать индексы

| Ситуация | Индекс нужен |
|----------|--------------|
| Foreign Key | Да (всегда) |
| WHERE clause часто используется | Да |
| ORDER BY часто используется | Да |
| Уникальные значения | UNIQUE index |
| Полнотекстовый поиск | GIN/GiST (PostgreSQL) |
| JSON поля | GIN (PostgreSQL) |

### Composite Indexes

```python
# Порядок колонок важен!
# Индекс (user_id, status) работает для:
# - WHERE user_id = ?
# - WHERE user_id = ? AND status = ?
# НЕ работает для:
# - WHERE status = ?

__table_args__ = (
    Index("ix_tasks_user_status", "user_id", "status"),
)
```

### Partial Indexes (PostgreSQL)

```python
# Индекс только для активных записей
Index(
    "ix_tasks_active_pending",
    "user_id",
    postgresql_where=text("is_active = true AND status = 'pending'")
)
```

---

## N+1 Detection

### Проблема

```python
# N+1 запросов — ПЛОХО
tasks = await session.execute(select(Task))
for task in tasks.scalars():
    print(task.user.name)  # Каждый раз новый запрос!
```

### Решение: Eager Loading

```python
from sqlalchemy.orm import selectinload, joinedload

# selectinload — отдельный запрос для связей (лучше для 1-to-many)
query = select(Task).options(selectinload(Task.user))

# joinedload — JOIN в одном запросе (лучше для many-to-1)
query = select(Task).options(joinedload(Task.user))

# Для вложенных связей
query = select(Client).options(
    selectinload(Client.tasks).selectinload(Task.comments)
)
```

### Обнаружение N+1

```python
# В development — включить SQL logging
import logging
logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO)

# Или использовать sqltap
import sqltap
profiler = sqltap.start()
# ... выполнить код ...
statistics = profiler.collect()
sqltap.report(statistics, "report.html")
```

---

## Connection Pooling

### Async Pool Configuration

```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

engine = create_async_engine(
    DATABASE_URL,
    pool_size=5,           # Базовый размер пула
    max_overflow=10,       # Дополнительные соединения
    pool_timeout=30,       # Таймаут ожидания соединения
    pool_recycle=1800,     # Пересоздавать соединения каждые 30 мин
    pool_pre_ping=True,    # Проверять соединение перед использованием
)

async_session = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
```

### Pool Monitoring

```python
from sqlalchemy import event

@event.listens_for(engine.sync_engine, "checkout")
def receive_checkout(dbapi_connection, connection_record, connection_proxy):
    """Log when connection is checked out from pool."""
    logger.debug("Connection checked out from pool")

@event.listens_for(engine.sync_engine, "checkin")
def receive_checkin(dbapi_connection, connection_record):
    """Log when connection is returned to pool."""
    logger.debug("Connection returned to pool")
```

---

## Query Optimization

### Pagination

```python
from sqlalchemy import select, func

async def paginate(
    session: AsyncSession,
    query,
    page: int = 1,
    limit: int = 20,
) -> tuple[list, int]:
    """Efficient pagination with total count."""
    # Total count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await session.execute(count_query)).scalar() or 0

    # Items
    paginated = query.offset((page - 1) * limit).limit(limit)
    result = await session.execute(paginated)
    items = list(result.scalars().all())

    return items, total
```

### Bulk Operations

```python
from sqlalchemy.dialects.postgresql import insert

# Bulk insert (PostgreSQL)
stmt = insert(Task).values([
    {"title": "Task 1", "user_id": 1},
    {"title": "Task 2", "user_id": 1},
])
await session.execute(stmt)

# Bulk update
from sqlalchemy import update
stmt = update(Task).where(Task.status == "pending").values(status="cancelled")
await session.execute(stmt)
```

### Select Only Needed Columns

```python
# Вместо загрузки всей модели
tasks = await session.execute(select(Task))

# Загрузить только нужные колонки
tasks = await session.execute(
    select(Task.id, Task.title, Task.status)
)
```

---

## Transactions

### Basic Transaction

```python
async with async_session() as session:
    async with session.begin():
        # Всё в одной транзакции
        user = User(name="John")
        session.add(user)
        task = Task(title="New task", user=user)
        session.add(task)
    # Автоматический commit при выходе
```

### Nested Transactions (Savepoints)

```python
async with session.begin():
    user = User(name="John")
    session.add(user)

    async with session.begin_nested():
        # Savepoint
        try:
            task = Task(title="Risky task")
            session.add(task)
            # Если ошибка — откатится только до savepoint
        except Exception:
            pass  # User всё равно сохранится
```

---

## Database-Specific

### PostgreSQL

```python
from sqlalchemy.dialects.postgresql import JSONB, ARRAY, UUID
from sqlalchemy import Column

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    settings = Column(JSONB, default={})
    tags = Column(ARRAY(String), default=[])
```

### SQLite (Development)

```python
# SQLite не поддерживает некоторые features
if DATABASE_URL.startswith("sqlite"):
    # Включить foreign keys
    @event.listens_for(engine.sync_engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
```

---

## Checklist

### Before Deployment

- [ ] Все миграции протестированы на копии prod
- [ ] Индексы созданы для всех FK
- [ ] N+1 проверен (SQL logging)
- [ ] Connection pool настроен
- [ ] Backup процедура готова

### Code Review

- [ ] Нет raw SQL без параметризации
- [ ] Eager loading для связей
- [ ] Транзакции для связанных операций
- [ ] Soft delete где нужно

---

## См. также

- [PROJECT_GUIDELINES.md](PROJECT_GUIDELINES.md) — SQLAlchemy patterns
- [PERFORMANCE.md](PERFORMANCE.md) — query optimization
- [DEPLOYMENT.md](DEPLOYMENT.md) — database migrations on deploy
