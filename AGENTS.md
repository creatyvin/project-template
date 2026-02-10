# AGENTS.md

Universal instructions for AI coding agents (AAIF / Linux Foundation standard).
Supported by: Claude Code, GitHub Copilot, Cursor, Windsurf, Codex, Devin, Gemini CLI.

## Build & Test

```bash
# TODO: Fill in for your project
# Example:
# pip install -r requirements.txt
# pytest tests/ -v
# ruff check src/
```

## Architecture

<!-- Describe your project architecture here -->

## Code Style

- Follow existing patterns in the codebase
- Use type hints / TypeScript types
- Async/await for I/O operations
- Meaningful variable and function names

## Testing

- Write tests for new features
- Run existing tests before committing
- Tests in `tests/` directory (unit/, integration/)

## Git Workflow

- `main` branch is production
- Create feature branches for new work: `feature/description`
- Conventional commits: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`
- Keep commits focused and atomic

## Security

- Never commit `.env`, API keys, credentials, or secrets
- Validate user input at system boundaries
- Follow OWASP Top 10 guidelines
- Report security issues via SECURITY.md

## Project Structure

- `docs/decisions/` -- Read ADRs before making architecture changes
- `tasks/active/` -- Check current work items for context
- `context/` -- Business context and domain knowledge
- `data-sources/` -- Raw data (gitignored, see README.md inside)
