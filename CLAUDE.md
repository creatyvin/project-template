# CLAUDE.md

Instructions for Claude Code. See also AGENTS.md for universal agent instructions.

## Quick Context

<!-- TODO: Brief project description, domain, tech stack -->
<!-- Example: Python CRM for monitoring Telegram chats with AI-powered task generation. -->
<!-- Example: Data enrichment pipeline with OCR and multi-AI structuring. -->

## Setup

```bash
# TODO: Fill in setup commands for your project
# Example:
# python -m venv venv && source venv/bin/activate
# pip install -r requirements.txt
# cp .env.example .env
# alembic upgrade head
```

## Commands

```bash
# TODO: Fill in common commands
# Example:
# python main.py                # Run application
# pytest tests/ -v              # Run tests
# ruff check src/               # Lint
# mypy src/                     # Type check
# alembic revision --autogenerate -m "description"  # New migration
# alembic upgrade head          # Apply migrations
```

## Architecture

<!-- TODO: Describe your system architecture, data flow, key patterns -->
<!-- Example:
### Data Flow
Input → Collector → Database → Analyzer → Tasks → Notifications → Dashboard

### Core Modules
- src/database/ — SQLAlchemy models and CRUD
- src/api/ — REST API routes
- src/web/ — Web UI with Jinja2 templates
-->

## Project Structure

```
src/            -- Source code
tests/          -- Tests (unit/, integration/)
docs/           -- Documentation
  core/         -- Reusable development standards (26 docs)
  decisions/    -- Architecture Decision Records (ADRs)
  specs/        -- Feature specifications
  guides/       -- Setup and deployment guides
tasks/          -- Task tracking (active/, backlog.md, done/)
context/        -- Business context and domain knowledge
config/         -- Configuration (YAML)
data/           -- Application data (partially gitignored)
data-sources/   -- Raw/source data (fully gitignored)
scripts/        -- Utility scripts (validate.sh, deploy.sh)
```

## Documentation Router

When working on specific areas, consult these documents:

| Task Area | Document | Trust |
|-----------|----------|-------|
| Code Standards | [PROJECT_GUIDELINES.md](docs/core/PROJECT_GUIDELINES.md) | 1 |
| Testing | [TESTING_STRATEGY.md](docs/core/TESTING_STRATEGY.md) | 1 |
| Git Workflow | [DEVELOPMENT_WORKFLOW.md](docs/core/DEVELOPMENT_WORKFLOW.md) | 1 |
| Trust Levels | [TRUST_LEVELS.md](docs/core/TRUST_LEVELS.md) | 1 |
| Pre-Commit | [SELF_VALIDATION.md](docs/core/SELF_VALIDATION.md) | 1 |
| Documentation | [DOCUMENTATION.md](docs/core/DOCUMENTATION.md) | 1 |
| Best Practices | [EXTERNAL_REFERENCES.md](docs/core/EXTERNAL_REFERENCES.md) | 1 |
| Python Tools | [TOOLING.md](docs/core/TOOLING.md) | 1 |
| Preset Guide | [UNIVERSAL_PRESET.md](docs/core/UNIVERSAL_PRESET.md) | 1 |
| Module Contracts | [INTERFACE_CONTRACTS.md](docs/core/INTERFACE_CONTRACTS.md) | 2 |
| Service Layer | [SERVICE_LAYER.md](docs/core/SERVICE_LAYER.md) | 2 |
| Error Handling | [ERROR_HANDLING.md](docs/core/ERROR_HANDLING.md) | 2 |
| REST API | [API_DESIGN.md](docs/core/API_DESIGN.md) | 2 |
| Performance | [PERFORMANCE.md](docs/core/PERFORMANCE.md) | 2 |
| Perf Patterns | [PERFORMANCE_PATTERNS.md](docs/core/PERFORMANCE_PATTERNS.md) | 2 |
| Config | [CONFIGURATION.md](docs/core/CONFIGURATION.md) | 2 |
| Logging | [LOGGING_MONITORING.md](docs/core/LOGGING_MONITORING.md) | 2 |
| Dependencies | [DEPENDENCY_MANAGEMENT.md](docs/core/DEPENDENCY_MANAGEMENT.md) | 2 |
| Deployment | [DEPLOYMENT.md](docs/core/DEPLOYMENT.md) | 2 |
| Agent Optimization | [AGENT_OPTIMIZATION.md](docs/core/AGENT_OPTIMIZATION.md) | 2 |
| Skills Architecture | [SKILLS_ARCHITECTURE.md](docs/core/SKILLS_ARCHITECTURE.md) | 2 |
| Server Setup | [SERVER_SETUP.md](docs/core/SERVER_SETUP.md) | 2 |
| Auth/Security | [SECURITY.md](docs/core/SECURITY.md) | 3 |
| Database | [DATABASE_STRATEGY.md](docs/core/DATABASE_STRATEGY.md) | 3 |
| AI Governance | [AI_GOVERNANCE.md](docs/core/AI_GOVERNANCE.md) | 3 |

**Trust Levels:** 1 = Auto-approve, 2 = AI explains approach, 3 = Human review required

## Claude Code Skills

Custom commands available in this project:

| Command | Description |
|---------|-------------|
| `/commit` | Smart git commit with conventional commits format and Co-Authored-By |
| `/push` | Push to remote with automatic GitHub issue creation for untested features |

<!-- TODO: Add project-specific skills as needed -->

## Coding Standards

- Python 3.11+, type hints everywhere
- async/await for I/O operations
- Pydantic for data validation and schemas
- Follow existing patterns in the codebase (see PROJECT_GUIDELINES.md)
- Tests required for new features (see TESTING_STRATEGY.md)
- Conventional Commits for git messages

## Trust Levels

| Level | Review | Examples |
|-------|--------|----------|
| 1 | Auto-approve | UI changes, CRUD by pattern, docs, tests |
| 2 | AI Review | New API endpoints, business logic, integrations |
| 3 | Human Review | Auth, payments, migrations, crypto |

## AI-First Development

Before marking any task complete, run validation:

```bash
./scripts/validate.sh
```

This checks: lint (ruff), types (mypy), tests (pytest).

## Open Tasks

- [ ] **Design System / UI approach** — unified design system for web projects is not yet standardized. Needs separate planning.

<!-- TODO: Add project-specific open tasks -->