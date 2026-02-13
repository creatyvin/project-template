# Universal Claude Code Preset

Готовый preset для разработки с Claude Code. Можно копировать в любой проект.

## New Project Initialization

### Полная инициализация нового проекта

```bash
# 1. Создай папку проекта
mkdir my-new-project && cd my-new-project
git init

# 2. Скопируй ядро документации
cp -r /path/to/source-project/docs/core/ docs/core/

# 3. Скопируй Claude preset
cp -r /path/to/source-project/.claude/ .claude/

# 4. Создай CLAUDE.md из шаблона
cp docs/core/CLAUDE_TEMPLATE.md CLAUDE.md

# 5. Создай validation script
mkdir -p scripts
cat > scripts/validate.sh << 'EOF'
#!/bin/bash
set -e
echo "Running lint..."
ruff check .
echo "Running type check..."
mypy src/ --ignore-missing-imports
echo "Running tests..."
pytest tests/ -v
echo "All checks passed!"
EOF
chmod +x scripts/validate.sh

# 6. Запусти Claude Code
claude
```

### Минимальная инициализация (только CLAUDE.md)

Если не нужны все документы, скопируй только шаблон:

```bash
# Скопируй шаблон
cp /path/to/source-project/docs/core/CLAUDE_TEMPLATE.md CLAUDE.md

# Отредактируй — удали ссылки на docs/core/ которых нет
```

### Что копировать

| Компонент | Обязательно | Описание |
|-----------|-------------|----------|
| `CLAUDE.md` | Да | Шаблон из `CLAUDE_TEMPLATE.md` |
| `.claude/` | Рекомендуется | Skills, hooks, MCP servers |
| `docs/core/` | Рекомендуется | Стандарты и guidelines |
| `scripts/validate.sh` | Рекомендуется | Валидация перед коммитом |

### После копирования

1. **Отредактируй CLAUDE.md:**
   - Обнови Quick Context
   - Обнови Commands
   - Удали ненужные строки из Documentation Router

2. **Настрой `.claude/.mcp.json`:**
   - Укажи путь к своей БД
   - Добавь/удали MCP серверы

3. **Проверь `.claude/settings.json`:**
   - Добавь нужные permissions
   - Настрой hooks под свой проект

---

## Что это

Набор файлов для продуктивной работы с Claude Code:

| Компонент | Описание |
|-----------|----------|
| **Skills** | Команды `/commit`, `/push`, `/sync-docs`, `/sync-github` |
| **Hooks** | Защита `.env`, secrets, lock-файлов |
| **MCP** | Project-specific серверы (sqlite, filesystem) |
| **Permissions** | Настроенные права для git, python, pytest |

## Быстрый старт

### 1. Скопируй `.claude/` в свой проект

```bash
cp -r path/to/source-project/.claude/ your-project/.claude/
```

### 2. Адаптируй `.claude/.mcp.json`

```json
{
  "mcpServers": {
    "sqlite-db": {
      "command": "npx",
      "args": ["-y", "@anthropic-ai/mcp-server-sqlite", "--db-path", "./your-db.db"]
    }
  }
}
```

### 3. Создай `CLAUDE.md` в корне проекта

```markdown
# CLAUDE.md

## Quick Context
Краткое описание проекта для Claude.

## Commands
\`\`\`bash
# How to run
python main.py

# How to test
pytest tests/
\`\`\`
```

### 4. Запусти Claude Code

```bash
cd your-project
claude
```

## Структура `.claude/`

```
.claude/
├── settings.json          # Permissions + Hooks
├── .mcp.json              # Project MCP servers
├── .gitignore             # Exclude local files from git
├── skills/                # Slash commands
│   ├── commit/SKILL.md    # /commit - smart git commit
│   ├── push/SKILL.md      # /push - push with issue creation
│   ├── sync-docs/SKILL.md # /sync-docs - update docs
│   └── sync-github/SKILL.md
└── hooks/                 # Safety scripts
    └── protect-files.py   # Block edits to .env, secrets
```

## Skills Hierarchy (Self-Optimizing Agents)

Для проектов с агентной оптимизацией используй расширенную иерархию скиллов:

```
/skills/
├── core/           # Универсальные (все проекты)
│   ├── search/
│   │   ├── SKILL.md
│   │   ├── aggregator.py
│   │   └── prompt.md
│   └── report/
│
├── domain/         # Бизнес-специфичные (этот проект)
│   ├── certification/
│   └── contracts/
│
├── managers/       # Персональные (sandbox)
│   └── {manager_id}/
│       └── my_custom_skill/
│
├── _backlog/       # Детектированные паттерны
│   ├── detected_patterns.yaml
│   └── proposals/
│
└── _archive/       # Устаревшие
```

**Принципы:**
- **core/** — скиллы для любого проекта
- **domain/** — специфичные для этого проекта
- **managers/** — sandbox для экспериментов
- Дубликаты в managers/ → сигнал для генерализации в domain/

**Документация:**
- [AGENT_OPTIMIZATION.md](AGENT_OPTIMIZATION.md) — оптимизация токенов
- [SKILLS_ARCHITECTURE.md](SKILLS_ARCHITECTURE.md) — полная архитектура

---

## Доступные Skills

### `/commit`

Умный git commit с conventional commits форматом.

```
/commit
> Анализирует изменения, генерирует message, добавляет Co-Authored-By

/commit "fix: resolve 500 error"
> Использует указанное сообщение
```

### `/push`

Push на remote с автоматическим созданием issues для untested фич.

```
/push
> Push текущей ветки, предложит создать issues

/push feature/auth
> Push указанной ветки
```

### `/sync-docs`

Обновление документации на основе маркера `docs/.needs-update`.

### `/sync-github`

Создание GitHub issues для непротестированных фаз из DEVELOPMENT_LOG.md.

## Hooks

### protect-files.py

Блокирует изменение:
- `.env`, `.env.*`
- `secrets/`, `credentials`
- `package-lock.json`, `poetry.lock`, `yarn.lock`
- `.git/`

**Добавить свои файлы:**

```python
# .claude/hooks/protect-files.py
PROTECTED_PATTERNS = [
    '.env',
    'your-secret-file.json',  # Добавь сюда
]
```

## MCP серверы

### Глобальные (в `~/.claude/settings.json`)

Рекомендуемые серверы для разработки:

| Сервер | Назначение | Установка |
|--------|------------|-----------|
| `playwright` | Браузерная автоматизация | `npx @playwright/mcp` |
| `github` | GitHub API | `npx @modelcontextprotocol/server-github` |
| `memory` | Память между сессиями | `npx @modelcontextprotocol/server-memory` |
| `fetch` | HTTP запросы | `npx @modelcontextprotocol/server-fetch` |

Пример `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp"]
    },
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_xxx"
      }
    }
  }
}
```

### Проектные (в `.claude/.mcp.json`)

Серверы, специфичные для проекта:

```json
{
  "mcpServers": {
    "sqlite-db": {
      "command": "npx",
      "args": ["-y", "@anthropic-ai/mcp-server-sqlite", "--db-path", "./data/app.db"]
    },
    "project-files": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "./src", "./docs"]
    }
  }
}
```

## Permissions

`.claude/settings.json` настроен для разработки:

```json
{
  "permissions": {
    "allow": [
      "Bash(git:*)",
      "Bash(python:*)",
      "Bash(pytest:*)",
      "Bash(alembic:*)",
      "Bash(gh:*)"
    ],
    "deny": [
      "Bash(rm -rf *)",
      "Write(**/.env*)",
      "Edit(**/.env*)"
    ]
  }
}
```

## Когда что использовать

| Задача | Инструмент |
|--------|------------|
| Разработка с Claude | **Этот preset** |
| Multi-agent workflows | CrewAI или LangGraph |
| Построение своих агентов | Claude Agent SDK |
| LLM оркестрация | LangChain |

## FAQ

### Как отключить hook?

Удали секцию в `.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": []  // Пустой массив
  }
}
```

### Как добавить новый skill?

Создай файл `.claude/skills/<name>/SKILL.md`:

```markdown
---
description: Описание команды
allowed-tools: Read, Write, Bash(git *)
---

# My Skill

Инструкции для Claude...
```

### Skill не работает

Проверь:
1. Файл называется `SKILL.md` (не `skill.md`)
2. YAML frontmatter с `---` в начале и конце
3. Поле `description` обязательно

### Hook блокирует нужный файл

Отредактируй `.claude/hooks/protect-files.py` — убери паттерн.

## Обновления

Preset развивается. Следи за обновлениями:

- GitHub: https://github.com/anthropics/claude-code
- Docs: https://docs.anthropic.com/en/docs/claude-code

---

*Last updated: January 2026*
