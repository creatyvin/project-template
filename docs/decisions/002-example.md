# ADR-002: Multi-System Ecosystem Architecture (Example)

> This is a real Architecture Decision Record from a production project, included as an example of a well-written ADR. Use 001-template.md to create your own.

## Status

Accepted

## Date

2025-06-15

## Context

Our product requires two distinct capabilities:

1. **Data Engine** — Scraping, parsing, OCR, AI-powered data structuring
2. **CRM / Communication Hub** — Client management, messaging, task generation, notifications

We need to decide whether to build these as a single monolith, separate services, or something in between.

## Decision

We will maintain **two separate systems** that communicate via REST API:

```
┌─────────────────────────────────────────────────┐
│         AI Agent Layer (Management)              │
│    (Controls both systems via REST API)          │
└────────┬──────────────────┬─────────────────────┘
         │                  │
    ┌────▼────┐        ┌────▼──────┐
    │ Data    │        │ CRM       │
    │ Engine  │◄──────►│ Platform  │
    │(Service)│  API   │ (Service) │
    └─────────┘        └───────────┘
```

### Key Principles

1. **API-First** — Every system exposes complete CRUD via REST API
2. **Shared Identifier** — Common `company_code` (EDRPOU) links records across systems
3. **No Database Sharing** — Each system owns its database exclusively
4. **AI Agent as Orchestrator** — A future AI agent manages both via their APIs

### Integration Points

| From | To | Method | Data |
|------|----|--------|------|
| Data Engine | CRM | REST API | Enriched company data |
| CRM | Data Engine | REST API | Company list for enrichment |
| AI Agent | Both | REST API | Commands and queries |

## Consequences

### Positive

- Each system can be deployed, scaled, and updated independently
- Teams can work on systems in parallel without merge conflicts
- Clear ownership boundaries reduce cognitive load
- AI agent can orchestrate complex workflows across systems

### Negative

- Data synchronization adds complexity (eventual consistency)
- Shared identifier (company_code) must be strictly maintained
- API versioning required for backward compatibility
- Network latency between services (acceptable for our use case)

## Alternatives Considered

1. **Single Monolith** — Rejected: too many unrelated concerns, harder to maintain
2. **Microservices with Event Bus** — Rejected: over-engineering for 2 systems, added infrastructure cost
3. **Shared Database** — Rejected: tight coupling, migration hell, unclear ownership
