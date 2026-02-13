---
description: Create git commit with conventional commit message format.
allowed-tools: Read, Write, Edit, Bash(git *), Bash(cat *)
---

# Smart Commit

Create a meaningful commit with conventional commit message format.

## Process

1. **Check staged changes:**
   ```bash
   git diff --staged --name-only
   git diff --staged --stat
   ```

2. **Generate commit message:**
   - Analyze the changes
   - Follow Conventional Commits format:
     - `feat:` — new functionality
     - `fix:` — bug fix
     - `docs:` — documentation
     - `refactor:` — refactoring without behavior change
     - `test:` — tests
     - `chore:` — routine tasks (deps, config)
   - Add Co-Authored-By: Claude

3. **Create commit:**
   ```bash
   git commit -m "$(cat <<'COMMIT'
   <type>: <short description>

   <optional body explaining what and why>

   Co-Authored-By: Claude <noreply@anthropic.com>
   COMMIT
   )"
   ```

## Arguments

$ARGUMENTS - Optional: commit message override (skip auto-generation)

## Example Usage

```
/commit
/commit "fix: resolve API 500 error on /users endpoint"
```

## Commit Message Guidelines

**Good:**
- `feat: add user authentication flow`
- `fix: correct timezone handling in scheduler`
- `docs: update API reference with new endpoints`
- `refactor: consolidate database helpers`

**Bad:**
- `update code` (too vague)
- `Fixed bug` (no context)
- `WIP` (never commit WIP)

## Pre-commit Checks

Before committing, verify:
- [ ] No `.env` or secrets in staged files
- [ ] No `print()` debug statements
- [ ] No `TODO` comments for critical issues
- [ ] Tests pass (if applicable)

## After Commit

1. Verify: `git log -1`
2. If related to an issue: `gh issue comment <number> -b "Fixed in <commit>"`
