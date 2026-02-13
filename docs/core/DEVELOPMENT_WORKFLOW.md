# Development Workflow

> **When to use:** When setting up development environment, creating branches, making commits, or creating pull requests.
> **Trust Level:** 1 — Workflow changes are low-risk and can be auto-approved.

## Как работать с проектом

### 1. Начало работы

```bash
# 1. Клонировать репозиторий
git clone git@github.com:your-org/your-project.git
cd your-project

# 2. Создать виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/macOS
# или: venv\Scripts\activate  # Windows

# 3. Установить зависимости
pip install -r requirements.txt

# 4. Скопировать env файл
cp .env.example .env
# Отредактировать .env

# 5. Применить миграции
alembic upgrade head

# 6. Запустить приложение
python main.py
```

### 2. Структура веток

```
main                    # Production
├── develop             # Development (опционально)
├── feature/client-api  # Feature branches
├── feature/mcp-server
├── bugfix/auth-issue
└── hotfix/critical-fix
```

### 3. Git Workflow

```bash
# 1. Создать feature branch
git checkout -b feature/new-module

# 2. Работать коммитами по conventional commits
git commit -m "feat(clients): add client search endpoint"
git commit -m "fix(auth): resolve token expiration issue"
git commit -m "docs(api): update API documentation"

# 3. Push и создать PR
git push -u origin feature/new-module

# 4. После ревью squash merge в main
```

### 4. Conventional Commits

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:**
- `feat` — новая функциональность
- `fix` — исправление бага
- `docs` — документация
- `style` — форматирование
- `refactor` — рефакторинг
- `test` — тесты
- `chore` — сборка, зависимости

**Scopes:**
- `clients`, `contacts`, `tasks`, `deals`
- `api`, `web`, `mcp`, `bot`
- `auth`, `db`, `events`

**Примеры:**
```
feat(clients): add bulk import from CSV

Add endpoint POST /api/clients/import
Support CSV format
Validate email uniqueness

Closes #123
```

```
fix(auth): resolve JWT token expiration

Token was not refreshing correctly when user was inactive
for more than 15 minutes.

Fixes #456
```

---

## 5. Создание нового модуля

```bash
# 1. Создать директорию
mkdir -p src/modules/products

# 2. Создать файлы по шаблону
touch src/modules/products/__init__.py
touch src/modules/products/models.py
touch src/modules/products/schemas.py
touch src/modules/products/service.py
touch src/modules/products/repository.py
touch src/modules/products/router.py
touch src/modules/products/events.py
touch src/modules/products/README.md
```

---

## 6. Шаблоны модулей

### models.py

```python
# src/modules/products/models.py
from enum import Enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float
from sqlalchemy import Enum as SQLEnum
from src.database.models import Base


class ProductCategory(str, Enum):
    """Product category enumeration."""
    ELECTRONICS = "electronics"
    MACHINERY = "machinery"
    MEDICAL = "medical"
    OTHER = "other"


class Product(Base):
    """Product model."""
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    description = Column(String(2000), nullable=True)
    category = Column(SQLEnum(ProductCategory), default=ProductCategory.OTHER)
    price = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

### schemas.py

```python
# src/modules/products/schemas.py
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    """Product creation schema."""
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    category: str
    price: float = Field(..., gt=0)


class ProductUpdate(BaseModel):
    """Product update schema."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)


class ProductResponse(BaseModel):
    """Product response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str]
    category: str
    price: float
    created_at: datetime
    updated_at: datetime
```

### service.py

```python
# src/modules/products/service.py
import logging
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.events import get_event_bus
from src.shared.exceptions import NotFoundError, ValidationError
from .models import Product
from .schemas import ProductCreate, ProductUpdate

logger = logging.getLogger(__name__)


class ProductService:
    """Product service with business logic."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.event_bus = get_event_bus()

    async def create(self, data: ProductCreate) -> Product:
        """Create new product."""
        logger.debug("Creating product", extra={"name": data.name})

        product = Product(
            name=data.name,
            description=data.description,
            category=data.category,
            price=data.price,
        )
        self.session.add(product)
        await self.session.commit()
        await self.session.refresh(product)

        logger.info("Product created", extra={"product_id": product.id})

        return product

    async def get_by_id(self, product_id: int) -> Product:
        """Get product by ID."""
        result = await self.session.execute(
            select(Product).where(Product.id == product_id)
        )
        product = result.scalar_one_or_none()

        if not product:
            raise NotFoundError("Product", product_id)

        return product

    async def list(
        self,
        category: Optional[str] = None,
        page: int = 1,
        limit: int = 20
    ) -> tuple[list[Product], int]:
        """List products with pagination."""
        query = select(Product)

        if category:
            query = query.where(Product.category == category)

        # Get total count
        count_result = await self.session.execute(
            select(func.count()).select_from(query.subquery())
        )
        total = count_result.scalar() or 0

        # Get items
        query = query.offset((page - 1) * limit).limit(limit)
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        return items, total

    async def update(self, product_id: int, data: ProductUpdate) -> Product:
        """Update product."""
        product = await self.get_by_id(product_id)

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(product, field, value)

        await self.session.commit()
        await self.session.refresh(product)

        logger.info("Product updated", extra={"product_id": product_id})

        return product

    async def delete(self, product_id: int) -> None:
        """Delete product."""
        product = await self.get_by_id(product_id)
        await self.session.delete(product)
        await self.session.commit()

        logger.info("Product deleted", extra={"product_id": product_id})
```

### router.py

```python
# src/modules/products/router.py
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_session
from .service import ProductService
from .schemas import ProductCreate, ProductUpdate, ProductResponse

router = APIRouter(prefix="/api/products", tags=["products"])


@router.get("")
async def list_products(
    category: str = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session)
):
    """List products with pagination."""
    service = ProductService(session)
    items, total = await service.list(category=category, page=page, limit=limit)

    return {
        "success": True,
        "data": [ProductResponse.model_validate(item) for item in items],
        "meta": {"page": page, "limit": limit, "total": total}
    }


@router.get("/{product_id}")
async def get_product(
    product_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Get product by ID."""
    service = ProductService(session)
    product = await service.get_by_id(product_id)

    return {"success": True, "data": ProductResponse.model_validate(product)}


@router.post("", status_code=201)
async def create_product(
    data: ProductCreate,
    session: AsyncSession = Depends(get_session)
):
    """Create new product."""
    service = ProductService(session)
    product = await service.create(data)

    return {"success": True, "data": ProductResponse.model_validate(product)}


@router.patch("/{product_id}")
async def update_product(
    product_id: int,
    data: ProductUpdate,
    session: AsyncSession = Depends(get_session)
):
    """Update product."""
    service = ProductService(session)
    product = await service.update(product_id, data)

    return {"success": True, "data": ProductResponse.model_validate(product)}


@router.delete("/{product_id}", status_code=204)
async def delete_product(
    product_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Delete product."""
    service = ProductService(session)
    await service.delete(product_id)
```

### events.py

```python
# src/modules/products/events.py
import logging
from src.shared.events import get_event_bus, DomainEvent

logger = logging.getLogger(__name__)


def register_product_event_handlers():
    """Register event handlers for products module."""
    bus = get_event_bus()

    async def handle_product_created(event: DomainEvent):
        logger.info("Product created event", extra={"payload": event.payload})
        # Здесь можно добавить дополнительную логику

    async def handle_product_deleted(event: DomainEvent):
        logger.info("Product deleted event", extra={"payload": event.payload})
        # Например: очистить кэш, уведомить другие сервисы

    bus.subscribe("product.created", handle_product_created)
    bus.subscribe("product.deleted", handle_product_deleted)
```

---

## 7. Регистрация модуля

```python
# src/modules/__init__.py
from fastapi import FastAPI
from .products.router import router as products_router
from .products.events import register_product_event_handlers


def register_modules(app: FastAPI):
    """Register all module routers and event handlers."""

    # Register routers
    app.include_router(products_router)

    # Register event handlers
    register_product_event_handlers()
```

---

## 8. Миграции базы данных

```bash
# Создать новую миграцию после изменения models.py
alembic revision --autogenerate -m "Add products table"

# Применить все миграции
alembic upgrade head

# Откатить последнюю миграцию
alembic downgrade -1

# Показать текущую версию
alembic current

# Показать историю миграций
alembic history
```

---

## 9. Тестирование

```bash
# Запустить все тесты
pytest tests/ -v

# Запустить с coverage
pytest tests/ --cov=src --cov-report=html

# Запустить конкретный файл
pytest tests/test_products.py -v

# Запустить конкретный тест
pytest tests/test_products.py::test_create_product -v

# Запустить в watch mode (требует pytest-watch)
ptw tests/
```

### Пример теста

```python
# tests/test_products.py
import pytest
from unittest.mock import AsyncMock, MagicMock

from src.modules.products.service import ProductService
from src.modules.products.schemas import ProductCreate
from src.shared.exceptions import NotFoundError


@pytest.mark.asyncio
async def test_create_product():
    """Test product creation."""
    # Arrange
    session = AsyncMock()
    service = ProductService(session)

    data = ProductCreate(
        name="Test Product",
        category="electronics",
        price=100.0
    )

    # Act
    product = await service.create(data)

    # Assert
    session.add.assert_called_once()
    session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_get_product_not_found():
    """Test getting non-existent product."""
    # Arrange
    session = AsyncMock()
    session.execute.return_value.scalar_one_or_none.return_value = None
    service = ProductService(session)

    # Act & Assert
    with pytest.raises(NotFoundError):
        await service.get_by_id(999)
```

---

## 10. Линтинг и форматирование

```bash
# Проверить линтинг (ruff)
ruff check src/

# Исправить ошибки автоматически
ruff check src/ --fix

# Форматирование (ruff format)
ruff format src/

# Type check (mypy) - опционально
mypy src/
```

---

## Troubleshooting

### Проблема: Database connection error

```bash
# Проверить что база данных существует
ls data/app.db

# Пересоздать базу
rm data/app.db
alembic upgrade head
```

### Проблема: Import errors после изменения структуры

```bash
# Убедиться что __init__.py существует во всех папках
find src -type d -exec touch {}/__init__.py \;

# Переустановить пакет в dev mode
pip install -e .
```

### Проблема: Async tests не работают

```bash
# Убедиться что pytest-asyncio установлен
pip install pytest-asyncio

# Добавить в pytest.ini или pyproject.toml:
# [tool.pytest.ini_options]
# asyncio_mode = "auto"
```

---

## См. также

- [PROJECT_GUIDELINES.md](PROJECT_GUIDELINES.md) — стандарты кода
- [CLAUDE.md](../../CLAUDE.md) — главный файл инструкций
- `src/shared/events.py` — Event Bus (adapt path for your project)
