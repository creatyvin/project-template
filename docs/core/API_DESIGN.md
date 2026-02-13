# API Design Standards

> **When to use:** When creating new API endpoints, designing request/response schemas, handling pagination, or implementing error responses.
> **Trust Level:** 2 — AI explains API design choices; human reviews public API changes.

Стандарты проектирования REST API.

---

## REST Conventions

### HTTP Methods

| Method | Action | Idempotent | Safe |
|--------|--------|------------|------|
| GET | Read resource(s) | Yes | Yes |
| POST | Create resource | No | No |
| PUT | Replace resource | Yes | No |
| PATCH | Partial update | Yes | No |
| DELETE | Remove resource | Yes | No |

### URL Structure

```
GET    /api/v1/clients           # List clients
GET    /api/v1/clients/123       # Get client 123
POST   /api/v1/clients           # Create client
PATCH  /api/v1/clients/123       # Update client 123
DELETE /api/v1/clients/123       # Delete client 123

# Nested resources
GET    /api/v1/clients/123/tasks # List client's tasks
POST   /api/v1/clients/123/tasks # Create task for client

# Actions (non-CRUD operations)
POST   /api/v1/clients/123/archive    # Archive client
POST   /api/v1/tasks/123/complete     # Complete task
```

### Naming Conventions

| Convention | Example |
|------------|---------|
| Plural nouns | `/clients`, `/tasks`, `/users` |
| Lowercase | `/api/clients` (not `/api/Clients`) |
| Hyphens for multi-word | `/task-types` (not `/taskTypes`) |
| No trailing slash | `/clients` (not `/clients/`) |
| No file extensions | `/clients` (not `/clients.json`) |

---

## Versioning

### URL Path Versioning (рекомендуется)

```python
from fastapi import APIRouter

router_v1 = APIRouter(prefix="/api/v1")
router_v2 = APIRouter(prefix="/api/v2")

@router_v1.get("/clients")
async def list_clients_v1():
    return {"version": "v1", "data": [...]}

@router_v2.get("/clients")
async def list_clients_v2():
    # New response format
    return {"version": "v2", "items": [...], "meta": {...}}
```

### Deprecation Headers

```python
from fastapi import Response

@router_v1.get("/old-endpoint")
async def deprecated_endpoint(response: Response):
    response.headers["Deprecation"] = "true"
    response.headers["Sunset"] = "Sat, 01 Jun 2024 00:00:00 GMT"
    response.headers["Link"] = '</api/v2/new-endpoint>; rel="successor-version"'
    return {"data": [...]}
```

---

## Response Format

### Success Response

```json
{
  "success": true,
  "data": {
    "id": 123,
    "name": "John Doe",
    "email": "john@example.com"
  }
}
```

### List Response (with pagination)

```json
{
  "success": true,
  "data": [
    {"id": 1, "name": "Client A"},
    {"id": 2, "name": "Client B"}
  ],
  "meta": {
    "page": 1,
    "limit": 20,
    "total": 150,
    "total_pages": 8
  }
}
```

### Error Response

```json
{
  "success": false,
  "error": {
    "code": "VAL_001",
    "message": "Validation error",
    "details": {
      "errors": [
        {"field": "email", "message": "Invalid email format"}
      ]
    }
  }
}
```

### Pydantic Schemas

```python
from pydantic import BaseModel
from typing import Generic, TypeVar, Optional

T = TypeVar("T")


class Meta(BaseModel):
    page: int
    limit: int
    total: int
    total_pages: int


class ApiResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T


class ApiListResponse(BaseModel, Generic[T]):
    success: bool = True
    data: list[T]
    meta: Meta


class ApiError(BaseModel):
    code: str
    message: str
    details: dict = {}


class ApiErrorResponse(BaseModel):
    success: bool = False
    error: ApiError
```

---

## Pagination

### Query Parameters

```
GET /api/v1/clients?page=1&limit=20
GET /api/v1/clients?offset=0&limit=20
```

### Implementation

```python
from fastapi import Query

@router.get("/clients")
async def list_clients(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    session: AsyncSession = Depends(get_session),
):
    offset = (page - 1) * limit

    # Get total count
    total = await session.scalar(select(func.count()).select_from(Client))

    # Get items
    result = await session.execute(
        select(Client).offset(offset).limit(limit)
    )
    items = result.scalars().all()

    return {
        "success": True,
        "data": [ClientResponse.model_validate(item) for item in items],
        "meta": {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": (total + limit - 1) // limit,
        },
    }
```

### Cursor-Based Pagination (для больших datasets)

```python
from datetime import datetime
from typing import Optional

@router.get("/messages")
async def list_messages(
    cursor: Optional[str] = Query(None, description="Pagination cursor"),
    limit: int = Query(20, ge=1, le=100),
):
    query = select(Message).order_by(Message.created_at.desc())

    if cursor:
        # Decode cursor (base64 encoded timestamp)
        cursor_time = decode_cursor(cursor)
        query = query.where(Message.created_at < cursor_time)

    query = query.limit(limit + 1)  # +1 to check if there's more
    result = await session.execute(query)
    items = list(result.scalars().all())

    has_more = len(items) > limit
    if has_more:
        items = items[:limit]

    next_cursor = encode_cursor(items[-1].created_at) if has_more else None

    return {
        "data": items,
        "meta": {
            "next_cursor": next_cursor,
            "has_more": has_more,
        },
    }
```

---

## Filtering

### Query Parameters

```
GET /api/v1/tasks?status=pending
GET /api/v1/tasks?status=pending,in_progress
GET /api/v1/tasks?created_after=2024-01-01
GET /api/v1/tasks?priority_gte=3
```

### Implementation

```python
from datetime import date
from typing import Optional

@router.get("/tasks")
async def list_tasks(
    status: Optional[str] = Query(None, description="Filter by status (comma-separated)"),
    priority_gte: Optional[int] = Query(None, ge=1, le=5, description="Minimum priority"),
    created_after: Optional[date] = Query(None, description="Created after date"),
    session: AsyncSession = Depends(get_session),
):
    query = select(Task)

    if status:
        statuses = status.split(",")
        query = query.where(Task.status.in_(statuses))

    if priority_gte:
        query = query.where(Task.priority >= priority_gte)

    if created_after:
        query = query.where(Task.created_at >= created_after)

    result = await session.execute(query)
    return {"data": result.scalars().all()}
```

---

## Sorting

### Query Parameters

```
GET /api/v1/clients?sort=name           # ASC
GET /api/v1/clients?sort=-created_at    # DESC (prefix with -)
GET /api/v1/clients?sort=status,-name   # Multiple fields
```

### Implementation

```python
from sqlalchemy import asc, desc

ALLOWED_SORT_FIELDS = {"name", "created_at", "status", "priority"}

@router.get("/clients")
async def list_clients(
    sort: Optional[str] = Query(None, description="Sort fields (prefix - for DESC)"),
):
    query = select(Client)

    if sort:
        for field in sort.split(","):
            direction = desc if field.startswith("-") else asc
            field_name = field.lstrip("-")

            if field_name not in ALLOWED_SORT_FIELDS:
                raise HTTPException(400, f"Invalid sort field: {field_name}")

            column = getattr(Client, field_name)
            query = query.order_by(direction(column))

    result = await session.execute(query)
    return {"data": result.scalars().all()}
```

---

## Rate Limiting

### Using slowapi

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@router.post("/login")
@limiter.limit("5/minute")
async def login(request: Request, credentials: LoginRequest):
    ...

@router.get("/clients")
@limiter.limit("100/minute")
async def list_clients(request: Request):
    ...
```

### Rate Limit Headers

```python
@app.middleware("http")
async def add_rate_limit_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = "100"
    response.headers["X-RateLimit-Remaining"] = "95"
    response.headers["X-RateLimit-Reset"] = "1640000000"
    return response
```

---

## OpenAPI Documentation

### FastAPI Configuration

```python
from fastapi import FastAPI

app = FastAPI(
    title="CRM API",
    description="API for Customer Relationship Management",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)
```

### Documenting Endpoints

```python
from fastapi import APIRouter, Path, Query

router = APIRouter(prefix="/api/v1/clients", tags=["clients"])


@router.get(
    "",
    summary="List clients",
    description="Get a paginated list of clients with optional filters.",
    response_description="List of clients with pagination metadata",
)
async def list_clients(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    status: Optional[str] = Query(None, description="Filter by status"),
) -> ApiListResponse[ClientResponse]:
    ...


@router.get(
    "/{client_id}",
    summary="Get client",
    description="Get a single client by ID.",
    responses={
        404: {"description": "Client not found"},
    },
)
async def get_client(
    client_id: int = Path(..., description="Client ID", ge=1),
) -> ApiResponse[ClientResponse]:
    ...
```

### Schemas Documentation

```python
from pydantic import BaseModel, Field


class ClientCreate(BaseModel):
    """Schema for creating a new client."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Client company name",
        examples=["Acme Corp"],
    )
    email: str = Field(
        ...,
        description="Primary contact email",
        examples=["contact@acme.com"],
    )
    phone: Optional[str] = Field(
        None,
        description="Phone number",
        examples=["+1-555-123-4567"],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "name": "Acme Corporation",
                    "email": "contact@acme.com",
                    "phone": "+1-555-123-4567",
                }
            ]
        }
    }
```

---

## HTTP Status Codes

### Success Codes

| Code | Usage |
|------|-------|
| 200 OK | GET, PATCH, DELETE success |
| 201 Created | POST success (resource created) |
| 204 No Content | DELETE success (no body) |

### Client Error Codes

| Code | Usage |
|------|-------|
| 400 Bad Request | Validation error, malformed request |
| 401 Unauthorized | Missing or invalid authentication |
| 403 Forbidden | Authenticated but not authorized |
| 404 Not Found | Resource doesn't exist |
| 409 Conflict | Resource conflict (duplicate) |
| 422 Unprocessable Entity | Semantic validation error |
| 429 Too Many Requests | Rate limit exceeded |

### Server Error Codes

| Code | Usage |
|------|-------|
| 500 Internal Server Error | Unexpected server error |
| 502 Bad Gateway | Upstream service error |
| 503 Service Unavailable | Service temporarily down |
| 504 Gateway Timeout | Upstream service timeout |

---

## HATEOAS (Hypermedia)

### Links in Response

```json
{
  "success": true,
  "data": {
    "id": 123,
    "name": "John Doe",
    "_links": {
      "self": {"href": "/api/v1/clients/123"},
      "tasks": {"href": "/api/v1/clients/123/tasks"},
      "deals": {"href": "/api/v1/clients/123/deals"}
    }
  }
}
```

### Implementation

```python
from pydantic import BaseModel

class Link(BaseModel):
    href: str
    method: str = "GET"

class ClientResponse(BaseModel):
    id: int
    name: str
    _links: dict[str, Link] = {}

    @classmethod
    def from_model(cls, client: Client) -> "ClientResponse":
        return cls(
            id=client.id,
            name=client.name,
            _links={
                "self": Link(href=f"/api/v1/clients/{client.id}"),
                "tasks": Link(href=f"/api/v1/clients/{client.id}/tasks"),
                "update": Link(href=f"/api/v1/clients/{client.id}", method="PATCH"),
            },
        )
```

---

## Checklist

### Design

- [ ] RESTful URL structure
- [ ] Consistent naming conventions
- [ ] API versioning
- [ ] Proper HTTP methods

### Response

- [ ] Standard response format
- [ ] Proper status codes
- [ ] Pagination for lists
- [ ] Error details

### Documentation

- [ ] OpenAPI/Swagger
- [ ] Examples for all endpoints
- [ ] Error responses documented

### Production

- [ ] Rate limiting
- [ ] Input validation
- [ ] CORS configuration
- [ ] Deprecation headers

---

## См. также

- [ERROR_HANDLING.md](ERROR_HANDLING.md) — формат ошибок
- [SECURITY.md](SECURITY.md) — аутентификация API
- [PROJECT_GUIDELINES.md](PROJECT_GUIDELINES.md) — Pydantic schemas
