# AGENTS.md

Universal instructions for AI coding agents (AAIF / Linux Foundation standard).
Supported by: Claude Code, GitHub Copilot, Cursor, Windsurf, Codex, Devin, Gemini CLI.

## Build & Test

```bash
# Install dependencies
pip install -r requirements.txt

# Lint
ruff check src/

# Type check
mypy src/

# Run tests
pytest tests/ -v

# Run all validations
./scripts/validate.sh
```

## Architecture

<!-- TODO: Describe your system architecture here -->

Key resources:
- `docs/decisions/` — Architecture Decision Records (read before making changes)
- `docs/core/` — 26 development standards (Python-first)
- `docs/specs/` — Feature specifications

## Code Style

- Python 3.11+, type hints everywhere
- async/await for I/O operations
- Pydantic for data validation at boundaries
- Meaningful variable and function names
- Follow existing patterns in the codebase
- No magic numbers — use constants or config

## Testing

- Test pyramid: 70% unit, 20% integration, 10% e2e
- Write tests for new features
- Run existing tests before committing: `pytest tests/ -v`
- Tests in `tests/` directory (unit/, integration/)
- Use `@pytest.mark.asyncio` for async tests
- Mock external services, test business logic directly

## Git Workflow

- `main` branch is production
- `feature/*` for new features, `bugfix/*` for fixes, `hotfix/*` for critical patches
- Conventional commits: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`
- Keep commits focused and atomic
- Never commit WIP

## Security

- Never commit `.env`, API keys, credentials, or secrets
- Validate user input at system boundaries
- Follow OWASP Top 10 guidelines
- Report security issues via SECURITY.md
- Use parameterized queries (no raw SQL with string interpolation)
- Hash passwords with bcrypt, use JWT for sessions

## Project Structure

```
src/            -- Source code
tests/          -- Tests (unit/, integration/)
docs/           -- Documentation
  core/         -- Development standards (26 docs)
  decisions/    -- Architecture Decision Records
  specs/        -- Feature specifications
  guides/       -- Setup and deployment guides
tasks/          -- Task tracking
  active/       -- Current work items (check for context)
  backlog.md    -- Ideas and future tasks
  done/         -- Completed tasks archive
context/        -- Business context and domain knowledge
config/         -- Configuration (YAML-driven business rules)
data/           -- Application data (partially gitignored)
data-sources/   -- Raw/source data (fully gitignored)
scripts/        -- Utility scripts
```

## Performance Patterns

Key patterns from production experience (see `docs/core/PERFORMANCE_PATTERNS.md`):

- **async def vs def**: Use `def` (not `async def`) for synchronous database calls in FastAPI — lets the framework handle threading correctly
- **N+1 queries**: Use eager loading or bulk operations, never loop with individual queries
- **Two-level processing**: Cheap Python aggregation first, then expensive LLM analysis
- **Factory Pattern**: Single interface for multiple AI providers (Claude/OpenAI/Gemini)

## Configuration

- Environment variables via `.env` file (never committed)
- Business rules in `config/` directory (YAML files)
- Settings hierarchy: defaults < .env < env vars < CLI args
- Use Pydantic Settings for type-safe configuration