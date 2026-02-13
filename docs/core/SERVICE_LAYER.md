# Service Layer Architecture

## Overview

The service layer sits between routes (HTTP handlers) and CRUD (data access):

```
Route (HTTP) → Service (Business Logic) → CRUD (Data Access)
                      ↓
                Event Bus (publish events)
```

## Why Service Layer?

1. **Separation of Concerns** - Routes handle HTTP, services handle business logic
2. **Reusability** - Services can be used by API routes, web routes, CLI, tests
3. **Testability** - Mock services instead of HTTP calls
4. **Event Publishing** - Centralized place to emit domain events
5. **Validation** - Business rules in one place

## Usage

### Before (Direct CRUD)

```python
from fastapi import APIRouter, HTTPException
from src.database.crud import get_client, update_client

router = APIRouter()

@router.get("/clients/{client_id}")
async def get_client_detail(client_id: int):
    client = await get_client(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return ClientResponse.model_validate(client)

@router.patch("/clients/{client_id}")
async def update_client_endpoint(client_id: int, data: ClientUpdate):
    client = await get_client(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    await update_client(client_id, **data.model_dump(exclude_unset=True))
    return ClientResponse.model_validate(await get_client(client_id))
```

### After (Service Layer)

```python
from fastapi import APIRouter
from src.api.dependencies import ClientServiceDep
from src.services.clients import ClientUpdateDTO

router = APIRouter()

@router.get("/clients/{client_id}")
async def get_client_detail(client_id: int, service: ClientServiceDep):
    # Service handles NotFoundError → HTTP 404 via error handler
    client = await service.get_by_id(client_id)
    return ClientResponse.model_validate(client)

@router.patch("/clients/{client_id}")
async def update_client_endpoint(
    client_id: int,
    data: ClientUpdate,
    service: ClientServiceDep,
):
    # Service validates, updates, publishes events
    dto = ClientUpdateDTO(**data.model_dump(exclude_unset=True))
    client = await service.update(client_id, dto)
    return ClientResponse.model_validate(client)
```

## Key Benefits

### 1. Error Handling

Services raise domain exceptions (`NotFoundError`, `ValidationError`), which are automatically converted to HTTP responses by the global error handler.

```python
# In service
def get_by_id(self, client_id: int) -> Client:
    client = await crud.get_client(client_id)
    if not client:
        raise self._not_found("client", client_id)  # NotFoundError
    return client

# Global error handler converts to:
# HTTP 404 {"error": {"code": "NOT_FOUND", "message": "client not found: 123"}}
```

### 2. Event Publishing

Services automatically publish domain events:

```python
async def update(self, client_id: int, data: ClientUpdateDTO) -> Client:
    # ... update logic ...

    # Publish event
    await self.publish_event(ClientUpdated(
        client_id=client_id,
        changes=changes,
    ))
```

### 3. Validation

Business rules are centralized in services:

```python
async def create(self, data: ClientCreateDTO) -> Client:
    if not data.name or not data.name.strip():
        raise ValidationError("Client name is required", field="name")

    if data.company_code and not self._validate_company_code(data.company_code):
        raise ValidationError("Invalid company code format", field="company_code")
```

## Dependencies

Use FastAPI dependency injection:

```python
from src.api.dependencies import ClientServiceDep, TaskServiceDep

@router.get("/clients")
async def list_clients(service: ClientServiceDep):
    return await service.list_clients()

@router.get("/tasks")
async def list_tasks(service: TaskServiceDep):
    return await service.get_pending_tasks()
```

## Creating New Services

1. Create `src/services/myservice.py`:

```python
from dataclasses import dataclass
from src.services.base import BaseService
from src.database.crud import myentity as crud

@dataclass
class MyEntityCreateDTO:
    name: str
    # ... fields

class MyService(BaseService):
    service_name = "myentity"

    async def get_by_id(self, id: int):
        entity = await crud.get_entity(id)
        if not entity:
            raise self._not_found("myentity", id)
        return entity

    async def create(self, data: MyEntityCreateDTO):
        # Validate
        if not data.name:
            raise ValidationError("Name required", field="name")

        # Create
        entity = await crud.create_entity(**vars(data))

        # Publish event
        await self.publish_event(MyEntityCreated(entity_id=entity.id))

        return entity
```

2. Export in `src/services/__init__.py`:

```python
from .myservice import MyService
```

3. Add dependency in `src/api/dependencies.py`:

```python
def get_myservice() -> MyService:
    return MyService()

MyServiceDep = Annotated[MyService, Depends(get_myservice)]
```

## Migration Strategy

1. **Don't rewrite everything** - Migrate routes incrementally
2. **Start with new features** - Use services for new endpoints
3. **High-value first** - Migrate complex routes with validation/events
4. **Test coverage** - Add tests when migrating

## Files

| File | Description |
|------|-------------|
| `src/services/__init__.py` | Service exports |
| `src/services/base.py` | BaseService with logging, events |
| `src/services/clients.py` | ClientService |
| `src/services/tasks.py` | TaskService |
| `src/api/dependencies.py` | FastAPI DI dependencies |
| `src/web/middleware/database.py` | Per-request session middleware |
