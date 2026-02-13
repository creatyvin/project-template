# Documentation Standards

> **When to use:** When writing documentation, creating ADRs, maintaining changelogs, or adding API docstrings.
> **Trust Level:** 1 — Documentation changes can be auto-approved.

Стандарты документации для Python проектов.

---

## Architecture Decision Records (ADRs)

### Что такое ADR

ADR — документ, фиксирующий важное архитектурное решение:
- Почему выбрали этот подход
- Какие альтернативы рассматривали
- Какие последствия ожидаем

### Структура ADR

```markdown
# ADR-001: Use FastAPI as Web Framework

## Status
Accepted | Proposed | Deprecated | Superseded by ADR-XXX

## Context
We need a web framework for our Python API. Requirements:
- Async support for database operations
- Automatic OpenAPI documentation
- Type hints and validation

## Decision
We will use FastAPI.

## Alternatives Considered

### Flask
- Pros: Simple, well-known
- Cons: No native async, manual OpenAPI

### Django REST Framework
- Pros: Batteries included, admin panel
- Cons: Heavier, Django ORM required

## Consequences

### Positive
- Built-in OpenAPI/Swagger docs
- Native async/await
- Pydantic validation

### Negative
- Less mature than Flask/Django
- Smaller ecosystem
- Team needs to learn new patterns

## References
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- Performance benchmarks: [link]
```

### Naming Convention

```
docs/adr/
├── 0001-use-fastapi.md
├── 0002-use-sqlalchemy-async.md
├── 0003-event-driven-architecture.md
└── 0004-jwt-authentication.md
```

### When to Write ADR

- Выбор технологии/фреймворка
- Изменение архитектурного паттерна
- Решение о структуре данных
- Интеграция с внешним сервисом
- Отказ от чего-то существующего

---

## CHANGELOG

### Keep a Changelog Format

```markdown
# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- New client export feature (#123)
- API rate limiting

### Changed
- Improved task routing algorithm

### Deprecated
- Old `/api/clients` endpoint (use `/api/v2/clients`)

### Removed
- Legacy notification system

### Fixed
- Memory leak in message parser (#456)
- Incorrect timezone handling

### Security
- Updated dependencies to fix CVE-2024-1234

## [1.2.0] - 2024-01-15

### Added
- Email integration module
- Two-factor authentication

### Fixed
- Login timeout issue (#789)

## [1.1.0] - 2024-01-01

### Added
- Initial release
```

### Categories

| Category | Description |
|----------|-------------|
| **Added** | New features |
| **Changed** | Changes in existing functionality |
| **Deprecated** | Features to be removed |
| **Removed** | Removed features |
| **Fixed** | Bug fixes |
| **Security** | Security fixes |

---

## README Standards

### Project README Structure

```markdown
# Project Name

One-line description of what the project does.

## Features

- Feature 1
- Feature 2
- Feature 3

## Quick Start

\`\`\`bash
# Clone
git clone https://github.com/org/project.git
cd project

# Setup
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env with your values

# Run
python main.py
\`\`\`

## Documentation

- [User Guide](docs/user/README.md)
- [API Reference](docs/api/README.md)
- [Development](docs/development/README.md)

## Configuration

See [.env.example](.env.example) for all configuration options.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT License - see [LICENSE](LICENSE).
```

### Module README

```markdown
# Module Name

Brief description of what this module does.

## Responsibility

This module is responsible for:
- Thing 1
- Thing 2

## Dependencies

- `src.shared.events` - Event bus
- `src.database.models` - Database models

## Usage

\`\`\`python
from src.modules.clients import ClientService

service = ClientService(session)
client = await service.create({"name": "Acme Corp"})
\`\`\`

## API

### ClientService

| Method | Description |
|--------|-------------|
| `create(data)` | Create new client |
| `get_by_id(id)` | Get client by ID |
| `list(page, limit)` | List clients with pagination |

## Events

| Event | Description |
|-------|-------------|
| `client.created` | Emitted when client is created |
| `client.updated` | Emitted when client is updated |

## Configuration

Uses `config/clients.yaml` for business rules.
```

---

## Code Documentation

### Docstrings (Google Style)

```python
def create_client(
    name: str,
    email: str,
    phone: Optional[str] = None,
) -> Client:
    """Create a new client in the system.

    Creates a client record and triggers the client.created event.
    The client will be assigned to the default pipeline.

    Args:
        name: Company name. Must be unique.
        email: Primary contact email.
        phone: Optional phone number in E.164 format.

    Returns:
        The created Client instance with generated ID.

    Raises:
        ValidationError: If name is empty or email is invalid.
        DuplicateError: If client with this email already exists.

    Example:
        >>> client = create_client("Acme Corp", "contact@acme.com")
        >>> print(client.id)
        123
    """
```

### Class Documentation

```python
class TaskRouter:
    """Routes tasks to appropriate managers based on rules.

    The TaskRouter implements a rule-based system for assigning tasks
    to managers. It considers:
    - Task type and priority
    - Manager workload and availability
    - Funnel stage requirements

    Attributes:
        config: Configuration loaded from managers/roles.yaml
        load_balancer: Instance of LoadBalancer for distribution

    Example:
        >>> router = TaskRouter(config)
        >>> manager = await router.route(task)
        >>> print(f"Task assigned to {manager.name}")
    """

    def __init__(self, config: dict):
        """Initialize TaskRouter with configuration.

        Args:
            config: Dictionary with routing rules from YAML.
        """
        self.config = config
        self.load_balancer = LoadBalancer()
```

### Module Documentation

```python
"""Client management module.

This module provides functionality for managing clients (companies)
in the CRM system. It handles:

- Client CRUD operations
- Contact associations
- Funnel stage tracking
- Integration with Pipedrive

Usage:
    from src.modules.clients import ClientService

    service = ClientService(session)
    clients = await service.list(page=1, limit=20)

Configuration:
    See config/clients.yaml for business rules.

Events:
    - client.created: New client added
    - client.updated: Client data changed
    - client.stage_changed: Funnel stage transition
"""
```

---

## Runbooks

### Runbook Template

```markdown
# Runbook: Database Migration Failure

## Symptoms
- Deployment fails at migration step
- Error: "relation already exists" or "column not found"

## Impact
- Application may be in inconsistent state
- Users may see errors

## Diagnosis

1. Check current migration state:
   \`\`\`bash
   docker compose exec app alembic current
   \`\`\`

2. Check migration history:
   \`\`\`bash
   docker compose exec app alembic history
   \`\`\`

3. Check database schema:
   \`\`\`sql
   SELECT * FROM alembic_version;
   \`\`\`

## Resolution

### If migration partially applied:

1. Identify the last successful migration
2. Manually fix the database state
3. Mark migration as complete:
   \`\`\`bash
   alembic stamp <revision>
   \`\`\`

### If need to rollback:

1. Rollback to previous version:
   \`\`\`bash
   alembic downgrade -1
   \`\`\`

2. Fix the migration file
3. Re-apply:
   \`\`\`bash
   alembic upgrade head
   \`\`\`

## Prevention
- Always test migrations on staging first
- Keep migrations small and reversible
- Backup database before major migrations

## Escalation
If unable to resolve, contact:
- Database admin: @db-admin
- On-call engineer: [PagerDuty link]
```

### Common Runbooks

```
docs/runbooks/
├── deployment-failure.md
├── database-migration.md
├── high-memory-usage.md
├── external-api-timeout.md
├── authentication-issues.md
└── data-recovery.md
```

---

## API Documentation

### OpenAPI/Swagger

```python
from fastapi import FastAPI

app = FastAPI(
    title="CRM API",
    description="""
## Overview

API for Customer Relationship Management system.

## Authentication

All endpoints require Bearer token authentication:

\`\`\`
Authorization: Bearer <token>
\`\`\`

## Rate Limiting

- 100 requests per minute for authenticated users
- 10 requests per minute for unauthenticated

## Errors

All errors follow the standard format:

\`\`\`json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable message"
  }
}
\`\`\`
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)
```

### Endpoint Documentation

```python
@router.post(
    "/clients",
    summary="Create client",
    description="""
Create a new client (company) in the system.

The client will be automatically assigned to the default pipeline
and will trigger webhooks for `client.created` event.

## Validation Rules

- `name`: Required, 1-255 characters, must be unique
- `email`: Required, valid email format
- `phone`: Optional, E.164 format (+1234567890)
    """,
    response_description="Created client object",
    responses={
        201: {"description": "Client created successfully"},
        400: {"description": "Validation error"},
        409: {"description": "Client with this email already exists"},
    },
)
async def create_client(data: ClientCreate) -> ClientResponse:
    ...
```

---

## Inline Comments

### When to Comment

```python
# GOOD: Explain WHY, not WHAT

# Rate limit to prevent API abuse during peak hours
REQUESTS_PER_MINUTE = 100

# Telegram API requires delay between batch operations
# to avoid flood wait errors
await asyncio.sleep(0.5)

# Legacy format for backwards compatibility with v1 clients
# TODO: Remove in v3.0
response["data"] = response.pop("items")


# BAD: Obvious comments

# Increment counter
counter += 1

# Return the result
return result

# Loop through items
for item in items:
```

### TODO/FIXME/HACK

```python
# TODO: Implement caching for better performance
# FIXME: This breaks when user has no email
# HACK: Workaround for library bug, remove after update
# NOTE: This assumes UTC timezone
# WARNING: This operation is slow for large datasets
```

---

## Documentation Checklist

### Project Level

- [ ] README with quick start
- [ ] CHANGELOG maintained
- [ ] CONTRIBUTING guide
- [ ] LICENSE file
- [ ] ADRs for major decisions

### Code Level

- [ ] Module docstrings
- [ ] Class docstrings
- [ ] Function docstrings (public API)
- [ ] Type hints everywhere

### Operations

- [ ] Runbooks for common issues
- [ ] Deployment documentation
- [ ] Configuration reference

### API

- [ ] OpenAPI/Swagger
- [ ] Examples for each endpoint
- [ ] Error codes documented

---

## См. также

- [DEVELOPMENT_WORKFLOW.md](DEVELOPMENT_WORKFLOW.md) — Git commit messages
- [API_DESIGN.md](API_DESIGN.md) — API documentation
- [PROJECT_GUIDELINES.md](PROJECT_GUIDELINES.md) — Code style
