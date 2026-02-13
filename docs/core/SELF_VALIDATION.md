# Self-Validation Checklist

> What the AI agent MUST verify before marking a task as "complete".

## The Principle

From Peter Steinberger: "If the architecture is correct and tests pass, I don't need to read every line."

This checklist ensures the "closed loop" — the agent can autonomously verify its own work.

## Quick Validation Script

Run this before completing any task:

```bash
./scripts/validate.sh
```

Or manually:

```bash
# Lint
ruff check src/ --fix

# Types
mypy src/ --ignore-missing-imports

# Tests
pytest tests/ -v --tb=short
```

## Full Checklist

### 1. Code Quality

- [ ] `ruff check src/` passes with no errors
- [ ] `mypy src/ --ignore-missing-imports` passes
- [ ] No hardcoded secrets or credentials
- [ ] No `TODO` or `FIXME` comments left unresolved (or documented why)
- [ ] No commented-out code blocks
- [ ] Imports are organized (stdlib → third-party → local)

### 2. Testing

- [ ] `pytest tests/ -v` — all tests pass
- [ ] New code has tests (if adding logic)
- [ ] Edge cases are tested:
  - Empty inputs
  - Null/None values
  - Invalid types
  - Boundary conditions
- [ ] Existing tests still pass (no regressions)

### 3. Functionality

- [ ] Feature works as described in requirements
- [ ] Existing features are not broken
- [ ] API endpoints return correct status codes
- [ ] Error messages are helpful (not exposing internals)
- [ ] UI changes render correctly

### 4. Documentation

- [ ] `CLAUDE.md` updated if architecture changed
- [ ] API docstrings added for new functions
- [ ] `DEVELOPMENT_LOG.md` updated with change notes
- [ ] Complex logic has inline comments

### 5. Security (for Level 2+ changes)

- [ ] No SQL injection vulnerabilities
- [ ] No XSS vulnerabilities in templates
- [ ] Input validation in place
- [ ] Sensitive data not logged
- [ ] Authentication checks where needed

### 6. Performance (if applicable)

- [ ] No N+1 query problems
- [ ] Large datasets handled with pagination
- [ ] Expensive operations are cached or async

## What to Report

After validation passes, the agent should report:

### For Level 1 (Auto-Approve):

```markdown
## Task Complete

- Changed: `src/web/templates/items.html`
- Tests: All passing (no new tests needed)
- Validation: `./scripts/validate.sh` passed
```

### For Level 2 (AI-Review):

```markdown
## Task Complete — AI Review

### What was done:
- Added item search by SKU endpoint
- SKU normalization (removes formatting)
- Partial match support

### Files changed:
- `src/api/routes/items.py` (new endpoint)
- `src/database/crud/items.py` (new query)
- `tests/test_api_items.py` (new tests)

### Edge cases handled:
- Empty SKU → 400 Bad Request
- Invalid format → 400 with message
- No results → empty array (not 404)

### Tests added:
- `test_search_item_by_sku_exact`
- `test_search_item_by_sku_partial`
- `test_search_item_empty_sku`

### Validation:
- `ruff check` ✅
- `mypy` ✅
- `pytest` ✅ (42 passed)
```

### For Level 3 (Human-Review):

```markdown
## Task Complete — Requires Human Review

### What was done:
- Added Google OAuth login flow

### Security considerations:
- State token prevents CSRF
- Token exchange over HTTPS only
- User info validated before account creation

### Files changed (please review):
- `src/auth/oauth/google.py` — OAuth flow
- `src/api/routes/auth.py` — callback handler
- `config.py` — new settings

### Rollback plan:
- Set `GOOGLE_OAUTH_ENABLED=false` in .env
- No database migration required

### Request:
Please review before merge. This is a Level 3 change (authentication).
```

## Common Validation Failures

### 1. Lint errors

```bash
# Auto-fix most issues
ruff check src/ --fix

# Check remaining
ruff check src/
```

### 2. Type errors

```bash
# See detailed errors
mypy src/ --show-error-codes

# Common fixes:
# - Add type hints to function signatures
# - Use Optional[] for nullable values
# - Import types from typing module
```

### 3. Test failures

```bash
# Run single failing test
pytest tests/test_file.py::test_name -v

# Run with full output
pytest tests/ -v --tb=long
```

### 4. Import errors

```bash
# Check if module exists
python -c "from src.module import function"

# Check circular imports
python -c "import src.database"
```

## Pre-Commit Hooks

For local development, install pre-commit hooks:

```bash
# Install
pip install pre-commit
pre-commit install

# Run manually
pre-commit run --all-files
```

Configuration in `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.6
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.7.1
    hooks:
      - id: mypy
        additional_dependencies: [types-all]
```

## CI Integration

Validation runs automatically in GitHub Actions:

```yaml
# .github/workflows/test.yml
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: ruff check src/
      - run: mypy src/ --ignore-missing-imports
      - run: pytest tests/ -v
```

## Exceptions

Sometimes validation can be skipped, but document why:

```python
# ruff: noqa: E501  # Line too long - URL cannot be split
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth?client_id=..."

# type: ignore[arg-type]  # Third-party library typing issue
result = external_lib.process(data)  # type: ignore[arg-type]
```

## References

- [TESTING_STRATEGY.md](./TESTING_STRATEGY.md) — When and how to test
- [TRUST_LEVELS.md](./TRUST_LEVELS.md) — What review level is needed
- [PROJECT_GUIDELINES.md](./PROJECT_GUIDELINES.md) — Code standards
