# External References & Best Practices

> **When to use:** When looking for industry best practices, evaluating external libraries, or adapting patterns from reference projects.
> **Trust Level:** 1 — Reference documentation is informational only.

## Подход к использованию внешних репозиториев

### Стратегия: "Reference, Not Fork"

Вместо форка используй **ссылки на стандарты** + **адаптированные шаблоны** для твоего проекта.

Почему не форк:
- Boilerplate содержит чужую доменную логику (user management, billing, etc.)
- Тебе нужна своя архитектура с AI-First подходом
- Сложно синхронизировать обновления
- Переизбыток кода, который ты не используешь

---

## Рекомендуемые репозитории для reference

### 1. [tiangolo/full-stack-fastapi-template](https://github.com/tiangolo/full-stack-fastapi-template)

**Что брать:** Структура FastAPI проекта, паттерны

**Ключевые практики:**

| Практика | Применение в проекте |
|----------|-------------------|
| Project structure | `src/` модульная структура |
| Pydantic settings | `config.py` с валидацией |
| SQLAlchemy 2.0 | Async ORM |
| Alembic migrations | Версионирование БД |

### 2. [zhanymkanov/fastapi-best-practices](https://github.com/zhanymkanov/fastapi-best-practices)

**Что брать:** Best practices для FastAPI

**Ключевые практики:**

| Практика | Описание |
|----------|----------|
| Project Structure | Модули по домену, не по типу файла |
| Pydantic v2 | `model_config = ConfigDict(from_attributes=True)` |
| Dependency Injection | `Depends()` для сервисов |
| Error Handling | Кастомные exception handlers |
| Background Tasks | Для асинхронных операций |

### 3. [testdrivenio/fastapi-sqlalchemy-asyncio](https://github.com/testdrivenio/fastapi-sqlalchemy-asyncio)

**Что брать:** Async SQLAlchemy паттерны

### 4. [python-poetry/poetry](https://python-poetry.org/)

**Что брать:** Управление зависимостями (альтернатива pip)

---

## Как организовать references в проекте

### Структура документации

```text
docs/
├── standards/
│   ├── EXTERNAL_REFERENCES.md     # Этот файл
│   ├── PROJECT_GUIDELINES.md      # Правила проекта
│   ├── MCP_INTEGRATION.md         # MCP документация
│   └── ...
│
├── user/                          # Документация для пользователей
│   ├── README.md
│   ├── bot-commands.md
│   └── ...
│
└── diagrams/                      # Архитектурные диаграммы
    └── *.mermaid
```

---

## Адаптация паттернов для Python

### Пример: Repository Pattern

**Из best practices:**

```python
# Базовый паттерн
class BaseRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, id: int) -> Model | None:
        result = await self.session.execute(
            select(self.model).where(self.model.id == id)
        )
        return result.scalar_one_or_none()
```

**Адаптация для проекта:**

```python
# src/database/crud/base.py
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def get_by_id(session: AsyncSession, model, id: int):
    """Generic get by ID."""
    result = await session.execute(
        select(model).where(model.id == id)
    )
    return result.scalar_one_or_none()


async def get_all(session: AsyncSession, model, limit: int = 100):
    """Generic get all with limit."""
    result = await session.execute(
        select(model).limit(limit)
    )
    return list(result.scalars().all())
```

### Пример: Service Layer

**Из best practices:**

```python
# Сервис с dependency injection
class UserService:
    def __init__(self, repository: UserRepository):
        self.repository = repository

    async def create_user(self, data: UserCreate) -> User:
        # validation
        # business logic
        # repository call
        pass
```

**Адаптация для проекта:**

```python
# src/modules/clients/service.py
from src.shared.events import get_event_bus
from src.shared.exceptions import NotFoundError


class ClientService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.event_bus = get_event_bus()

    async def create(self, data: ClientCreate) -> Client:
        client = Client(**data.model_dump())
        self.session.add(client)
        await self.session.commit()

        # Публикация события
        await self.event_bus.publish(
            ClientCreated(client_id=client.id)
        )

        return client
```

---

## Чеклист: Как использовать внешние репо

### Для нового разработчика в команде

- [ ] Прочитать [fastapi-best-practices](https://github.com/zhanymkanov/fastapi-best-practices)
- [ ] Изучить [PROJECT_GUIDELINES.md](PROJECT_GUIDELINES.md) проекта
- [ ] Посмотреть примеры в [DEVELOPMENT_WORKFLOW.md](DEVELOPMENT_WORKFLOW.md)
- [ ] Создать тестовый модуль по шаблону

### Для принятия решения об архитектуре

- [ ] Найти 2-3 похожих проекта на GitHub
- [ ] Сравнить их подходы
- [ ] Адаптировать лучшие практики под проект
- [ ] Задокументировать решение

### Для ревью кода

- [ ] Проверить соответствие [PROJECT_GUIDELINES.md](PROJECT_GUIDELINES.md)
- [ ] Свериться с best practices
- [ ] Убедиться что код следует принципам из архитектурной документации проекта

---

## Полезные библиотеки

| Библиотека | Назначение | Установлена |
|------------|------------|-------------|
| `fastapi` | Web framework | Да |
| `sqlalchemy[asyncio]` | Async ORM | Да |
| `pydantic` | Validation | Да |
| `alembic` | Migrations | Да |
| `pytest-asyncio` | Async tests | Да |
| `httpx` | Async HTTP client | Да |
| `mcp` | MCP Protocol | Да |
| `ruff` | Linting + Formatting | Рекомендуется |
| `mypy` | Type checking | Опционально |

---

## Важно помнить

> **"Steal like an artist"** — бери идеи, не код.

1. **Не копируй** код из boilerplate напрямую
2. **Адаптируй** паттерны под свою архитектуру
3. **Документируй** отклонения от стандартов
4. **Ссылки** на источники в комментариях

Пример комментария:

```python
# Pattern: Event-driven architecture
# Source: https://github.com/zhanymkanov/fastapi-best-practices
# Adapted for: Async event bus with domain events
class EventBus:
    ...
```

---

## См. также

- [PROJECT_GUIDELINES.md](PROJECT_GUIDELINES.md) — правила проекта
- [DEVELOPMENT_WORKFLOW.md](DEVELOPMENT_WORKFLOW.md) — рабочий процесс
- [CLAUDE.md](../../CLAUDE.md) — главный файл инструкций
