# Project Template

A modern project template following 2025-2026 industry standards for AI-augmented development.

## What's Included

### AI Agent Configuration

| File | Standard | Supported By |
|------|----------|-------------|
| `AGENTS.md` | AAIF / Linux Foundation | Claude, Copilot, Cursor, Codex, Devin, Gemini CLI |
| `CLAUDE.md` | Anthropic | Claude Code |
| `.cursor/rules/` | Cursor | Cursor AI |
| `.github/copilot-instructions.md` | GitHub | GitHub Copilot |
| `.well-known/agent-card.json` | A2A Protocol | Agent-to-Agent communication |

### Project Management

| Folder | Purpose |
|--------|---------|
| `tasks/` | Task tracking (active, backlog, done) |
| `docs/decisions/` | Architecture Decision Records (ADR) |
| `docs/specs/` | Feature specifications (Spec-Driven Development) |
| `context/` | Business context, market research, domain knowledge |
| `data-sources/` | Raw/source data (gitignored) |

### DevOps

| File | Purpose |
|------|---------|
| `.github/workflows/ci.yml` | CI pipeline template |
| `.github/ISSUE_TEMPLATE/` | Bug, feature, and idea templates |
| `.github/PULL_REQUEST_TEMPLATE.md` | PR template |
| `CONTRIBUTING.md` | Contribution guidelines |
| `SECURITY.md` | Security policy |
| `CHANGELOG.md` | Version history |

## Quick Start

1. Click **"Use this template"** on GitHub
2. Fill in `AGENTS.md` and `CLAUDE.md` with your project details
3. Set up `docs/architecture/overview.md`
4. Start adding tasks to `tasks/backlog.md`

## Directory Structure

```
.
├── AGENTS.md              # Universal AI agent instructions (AAIF standard)
├── CLAUDE.md              # Claude Code instructions
├── README.md              # This file
├── CONTRIBUTING.md        # How to contribute
├── CHANGELOG.md           # Version history
├── SECURITY.md            # Security policy
├── .editorconfig          # Editor settings
├── .gitignore             # Git ignore rules
├── .env.example           # Environment template
│
├── .claude/skills/        # Claude Code project skills
├── .cursor/rules/         # Cursor AI rules
├── .github/               # GitHub config (CI, templates, Copilot)
├── .well-known/           # A2A agent discovery
│
├── docs/
│   ├── architecture/      # System design
│   ├── decisions/         # ADRs (Architecture Decision Records)
│   ├── specs/             # Feature specifications
│   └── guides/            # Setup, deployment guides
│
├── tasks/
│   ├── backlog.md         # Ideas and future tasks
│   ├── active/            # Tasks in progress
│   └── done/              # Completed tasks archive
│
├── context/               # Business context
│   ├── company/           # Company info
│   ├── market/            # Market research
│   └── products/          # Product details
│
├── data/                  # Application data (partially gitignored)
├── data-sources/          # Raw/source data (fully gitignored)
├── src/                   # Source code
└── tests/                 # Tests (unit, integration)
```

## Standards Reference

- [AGENTS.md (AAIF)](https://agents.md/) -- Universal agent instructions
- [MCP (Model Context Protocol)](https://modelcontextprotocol.io/) -- Agent-to-tool communication
- [A2A Protocol](https://a2a-protocol.org/) -- Agent-to-agent communication
- [MADR](https://adr.github.io/madr/) -- Architecture Decision Records
- [Conventional Commits](https://www.conventionalcommits.org/) -- Commit message standard
- [Keep a Changelog](https://keepachangelog.com/) -- Changelog format

## License

[Choose a license](https://choosealicense.com/)
