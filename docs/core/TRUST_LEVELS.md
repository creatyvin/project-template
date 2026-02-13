# Trust Levels Matrix

> Определяет какой код можно "шипить не читая", а какой требует ревью.

Based on [Peter Steinberger's methodology](https://www.youtube.com/watch?v=8lF7HmQ_RgY): "I ship code I don't read" — but with clear boundaries.

## Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    TRUST LEVELS                              │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Level 1: AUTO-APPROVE          │  Level 2: AI-REVIEW       │
│  ──────────────────────         │  ─────────────────        │
│  • UI/Templates                  │  • New API endpoints      │
│  • CRUD by pattern               │  • Business logic         │
│  • Data converters               │  • Integrations           │
│  • Documentation                 │  • Configuration          │
│  • Tests                         │                           │
│                                                              │
│  ─────────────────────────────────────────────────────────  │
│                                                              │
│  Level 3: HUMAN-REVIEW                                       │
│  ─────────────────────                                       │
│  • Authentication/Authorization                              │
│  • Money/Payments                                            │
│  • Database migrations                                       │
│  • Cryptography                                              │
│  • PII data handling                                         │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Level 1: Auto-Approve

**Agent ships autonomously. Human sees result, not process.**

### What qualifies:

| Category | Examples |
|----------|----------|
| **UI Components** | HTML templates, CSS styles, Jinja2 partials |
| **CRUD by pattern** | New model following existing patterns |
| **Data converters** | JSON → Pydantic, dict → model |
| **Documentation** | README, docstrings, comments |
| **Tests** | Unit tests, integration tests |
| **Refactoring** | Rename variables, extract functions |
| **Bug fixes** | Typos, off-by-one errors, null checks |

### Criteria:

- If it breaks → easy to notice (visible in UI or tests)
- If it breaks → easy to rollback (single commit revert)
- No security implications
- No data persistence changes

### Example:

```python
# Adding a new column to the clients table template
# Trust Level: 1 (Auto-Approve)

<!-- clients.html -->
<th>Phone</th>
...
<td>{{ client.phone }}</td>
```

## Level 2: AI-Review

**Agent ships AND explains. Human reviews the explanation.**

### What qualifies:

| Category | Examples |
|----------|----------|
| **New API endpoints** | POST /api/clients/search |
| **Business logic** | Task routing rules, scoring |
| **Integrations** | Pipedrive sync, Telegram handlers |
| **Configuration** | YAML rules, thresholds |
| **State changes** | Workflow transitions |

### Criteria:

- Changes application behavior
- Has multiple valid implementations
- Could have edge cases the agent might miss
- Affects user experience

### Agent MUST explain:

1. **What was implemented** — brief description
2. **Edge cases considered** — list potential issues
3. **Error handling** — how failures are managed
4. **Behavior changes** — what's different from before

### Example:

```markdown
## AI Review Summary

**Task:** Add client search by phone

**Implemented:**
- New endpoint `GET /api/clients/search?phone=...`
- Phone normalization (removes +, spaces, dashes)
- Partial match support (last 4 digits)

**Edge cases:**
- Empty phone → returns 400 Bad Request
- Multiple matches → returns all (up to 50)
- No matches → returns empty array (not 404)

**Error handling:**
- Invalid phone format → 400 with message
- Database error → 500 with generic message

**Tests added:**
- test_search_by_full_phone
- test_search_by_partial_phone
- test_search_empty_phone_returns_400
```

## Level 3: Human-Review

**Human must review code before merge. No exceptions.**

### What qualifies:

| Category | Why | Reviewer |
|----------|-----|----------|
| **Authentication** | Security critical | Security-aware dev |
| **Authorization** | Access control | Security-aware dev |
| **Payments/Money** | Financial risk | Product owner + dev |
| **Database migrations** | Data integrity | Senior dev / DBA |
| **Cryptography** | Easy to get wrong | Security expert |
| **PII handling** | Privacy regulations | Privacy-aware dev |
| **External API keys** | Credential exposure | DevOps / Security |
| **Rate limiting** | DoS protection | Senior dev |

### Criteria:

- Irreversible consequences possible
- Security implications
- Financial implications
- Legal/compliance implications

### Required review checklist:

- [ ] Code reviewed line-by-line
- [ ] Security implications assessed
- [ ] Rollback plan documented
- [ ] Test coverage verified
- [ ] No hardcoded secrets
- [ ] Error messages don't leak internals

## Decision Tree

Use this flowchart to determine trust level:

```
START
  │
  ▼
┌─────────────────────────────────────┐
│ Does code touch auth/money/crypto?  │
└─────────────────────────────────────┘
  │
  ├── YES ──► Level 3 (Human Review)
  │
  ▼
┌─────────────────────────────────────┐
│ Does code change database schema?   │
└─────────────────────────────────────┘
  │
  ├── YES ──► Level 3 (Human Review)
  │
  ▼
┌─────────────────────────────────────┐
│ Does code add new business logic?   │
└─────────────────────────────────────┘
  │
  ├── YES ──► Level 2 (AI Review)
  │
  ▼
┌─────────────────────────────────────┐
│ Does code follow existing pattern?  │
└─────────────────────────────────────┘
  │
  ├── YES ──► Level 1 (Auto-Approve)
  │
  ▼
Level 2 (AI Review) — when in doubt
```

## Quick Reference

| Change Type | Level | Review |
|-------------|-------|--------|
| Fix typo in template | 1 | Auto |
| Add column to table | 1 | Auto |
| Write tests | 1 | Auto |
| Update documentation | 1 | Auto |
| New CRUD endpoint | 2 | AI explains |
| New Pipedrive sync field | 2 | AI explains |
| Add validation rule | 2 | AI explains |
| Change task routing | 2 | AI explains |
| Add login method | 3 | Human |
| Change password hashing | 3 | Human |
| Add payment processing | 3 | Human |
| Database migration | 3 | Human |

## Escalation Path

If unsure about trust level:

1. **Default to Level 2** — explain what you did
2. **Ask for clarification** — if requirements are ambiguous
3. **Flag for Level 3** — if you see security/money implications

```python
# In code comments, mark trust level:
# Trust Level: 2 (new business logic)
# Trust Level: 3 (requires human review - touches auth)
```

## Integration with CI/CD

GitHub Actions can enforce trust levels:

```yaml
# .github/workflows/review.yml
- name: Check Trust Level
  run: |
    # If PR touches auth/ or payment/, require CODEOWNERS review
    if git diff --name-only ${{ github.event.pull_request.base.sha }} | grep -E "(auth/|payment/)"; then
      echo "::warning::Level 3 change detected - requires security review"
    fi
```

## References

- [Peter Steinberger: "I ship code I don't read"](https://www.youtube.com/watch?v=8lF7HmQ_RgY)
- Project testing strategy: [TESTING_STRATEGY.md](./TESTING_STRATEGY.md)
- Self-validation checklist: [SELF_VALIDATION.md](./SELF_VALIDATION.md)
