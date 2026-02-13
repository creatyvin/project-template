# CLAUDE_TEMPLATE.md

Template for initializing new projects with Claude Code. Copy this to your project root as `CLAUDE.md` and customize.

---

# CLAUDE.md

This file provides guidance to Claude Code when working with code in this repository.

## Quick Context

**What this is:** [Brief description of your project]

**Stack:** [Languages, frameworks, databases]

**Key patterns:** [Architecture patterns, conventions]

## Commands

```bash
# Run the application
[your run command]

# Run tests
[your test command]

# Install dependencies
[your install command]
```

## Project Structure

```
src/
├── [your structure]
└── ...
```

## Documentation Router

When working on specific areas, consult these documents:

| Task Area | Document | Trust Level |
|-----------|----------|-------------|
| **Code Standards** | [PROJECT_GUIDELINES.md](docs/core/PROJECT_GUIDELINES.md) | 1 - Auto |
| **Testing** | [TESTING_STRATEGY.md](docs/core/TESTING_STRATEGY.md) | 1 - Auto |
| **Git Workflow** | [DEVELOPMENT_WORKFLOW.md](docs/core/DEVELOPMENT_WORKFLOW.md) | 1 - Auto |
| **Module Boundaries** | [INTERFACE_CONTRACTS.md](docs/core/INTERFACE_CONTRACTS.md) | 2 - AI Review |
| **Code Review** | [TRUST_LEVELS.md](docs/core/TRUST_LEVELS.md) | 1 - Auto |
| **Before Commit** | [SELF_VALIDATION.md](docs/core/SELF_VALIDATION.md) | 1 - Auto |
| **Best Practices** | [EXTERNAL_REFERENCES.md](docs/core/EXTERNAL_REFERENCES.md) | 1 - Auto |
| **Python Tools** | [TOOLING.md](docs/core/TOOLING.md) | 1 - Auto |
| **Auth/Security** | [SECURITY.md](docs/core/SECURITY.md) | 3 - Human |
| **Database/Migrations** | [DATABASE_STRATEGY.md](docs/core/DATABASE_STRATEGY.md) | 3 - Human |
| **Docker/CI/CD** | [DEPLOYMENT.md](docs/core/DEPLOYMENT.md) | 2 - AI Review |
| **Server Setup** | [SERVER_SETUP.md](docs/core/SERVER_SETUP.md) | 2 - AI Review |
| **Exceptions** | [ERROR_HANDLING.md](docs/core/ERROR_HANDLING.md) | 2 - AI Review |
| **Logs/Monitoring** | [LOGGING_MONITORING.md](docs/core/LOGGING_MONITORING.md) | 2 - AI Review |
| **REST API** | [API_DESIGN.md](docs/core/API_DESIGN.md) | 2 - AI Review |
| **Performance** | [PERFORMANCE.md](docs/core/PERFORMANCE.md) | 2 - AI Review |
| **Config/Env** | [CONFIGURATION.md](docs/core/CONFIGURATION.md) | 2 - AI Review |
| **Documentation** | [DOCUMENTATION.md](docs/core/DOCUMENTATION.md) | 1 - Auto |
| **Dependencies** | [DEPENDENCY_MANAGEMENT.md](docs/core/DEPENDENCY_MANAGEMENT.md) | 2 - AI Review |
| **Service Layer** | [SERVICE_LAYER.md](docs/core/SERVICE_LAYER.md) | 2 - AI Review |
| **Agent Optimization** | [AGENT_OPTIMIZATION.md](docs/core/AGENT_OPTIMIZATION.md) | 2 - AI Review |
| **Skills Architecture** | [SKILLS_ARCHITECTURE.md](docs/core/SKILLS_ARCHITECTURE.md) | 2 - AI Review |
| **AI/ML Compliance** | [AI_GOVERNANCE.md](docs/core/AI_GOVERNANCE.md) | 3 - Human |
| **Claude Preset** | [UNIVERSAL_PRESET.md](docs/core/UNIVERSAL_PRESET.md) | 1 - Auto |

### Trust Levels Explained

| Level | Meaning | When to Use |
|-------|---------|-------------|
| **1 - Auto** | Auto-approve changes | UI, CRUD by pattern, docs, tests |
| **2 - AI Review** | AI explains changes | New endpoints, business logic, integrations |
| **3 - Human** | Human review required | Auth, money, migrations, crypto, security |

### How to Use Documentation Router

1. **Before starting a task** — check which documents are relevant
2. **Read the appropriate docs** — follow established patterns
3. **Check Trust Level** — determine review requirements
4. **Validate** — run `./scripts/validate.sh` before committing

## Self-Validation

Before marking any task complete, run:

```bash
./scripts/validate.sh
```

This checks: lint (ruff), types (mypy), tests (pytest).

## Claude Code Commands

Custom skills available in this project:

| Command | Description |
|---------|-------------|
| `/commit` | Smart git commit with conventional commits format |
| `/push` | Push to remote with automatic issue creation |
| `/sync-docs` | Update documentation based on markers |

## Claude Code Configuration

This project includes a Claude Code preset in `.claude/`:

| File | Purpose |
|------|---------|
| `settings.json` | Permissions (git, python, pytest) + hooks |
| `.mcp.json` | Project MCP servers |
| `skills/` | Skill definitions |
| `hooks/` | Safety hooks (protect .env, secrets) |

**Protected files** (hook blocks edits):
- `.env`, `.env.*`
- `secrets/`, `credentials`
- `package-lock.json`, `poetry.lock`

---

## Customization Checklist

When you copy this template:

- [ ] Update "Quick Context" section with your project description
- [ ] Update "Commands" section with your actual commands
- [ ] Update "Project Structure" section
- [ ] Review Documentation Router — remove docs you don't use
- [ ] Add project-specific sections as needed
- [ ] Copy `.claude/` folder and customize MCP servers
- [ ] Copy `docs/core/` folder (or symlink it)
- [ ] Create `scripts/validate.sh` for your project

---

## Template Variables

Replace these placeholders:

| Placeholder | Replace With |
|-------------|--------------|
| `[your run command]` | `python main.py`, `npm start`, etc. |
| `[your test command]` | `pytest tests/`, `npm test`, etc. |
| `[your install command]` | `pip install -r requirements.txt`, etc. |
| `[Brief description]` | What your project does |
| `[Languages, frameworks]` | Python 3.11+, FastAPI, etc. |

---

*Based on Universal Claude Code Preset v1.0*
