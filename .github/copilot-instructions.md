# GitHub Copilot Instructions

See AGENTS.md in the project root for universal coding agent instructions.

## Additional Copilot-specific notes

- Check `tasks/active/` for current work context
- Read `docs/decisions/` before proposing architecture changes
- Read `docs/core/` for development standards (26 docs: testing, security, performance, deployment, etc.)
- Follow patterns established in existing code
- Trust Levels: 1 = auto-approve (UI, CRUD), 2 = AI review (API, logic), 3 = human review (auth, payments)
- Run `./scripts/validate.sh` before suggesting commits