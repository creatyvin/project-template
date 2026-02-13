# Skills Architecture

> **When to use:** При создании переиспользуемых агентных скиллов, настройке workflow одобрения.
> **Trust Level:** 2 — AI Review

---

## 1. Skill Hierarchy

Четырёхуровневая иерархия по универсальности:

```
/skills/
├── core/           # Уровень 0: Универсальные (все проекты)
├── domain/         # Уровень 1: Бизнес-специфичные (этот проект)
├── managers/       # Уровень 2: Персональные (sandbox)
├── _backlog/       # Метаданные и proposals
└── _archive/       # Устаревшие
```

### Принцип глубины

| Уровень | Путь | Универсальность | Пример |
|---------|------|-----------------|--------|
| 0 | `/skills/core/` | Любой проект | search, report |
| 1 | `/skills/domain/` | Этот проект | certification, contracts |
| 2 | `/skills/managers/{id}/` | Один пользователь | my_led_clients |

**Правило:** Чем выше в иерархии (core) — тем универсальнее скилл.

**Дубликаты в managers/ = кандидаты на подъём:**
- Если два менеджера создали похожий скилл → сигнал для генерализации в domain/
- Если скилл из domain/ полезен везде → кандидат в core/

---

## 2. Directory Structure

### Полная структура

```
/skills/
│
├── core/                              # Уровень 0: Универсальные
│   ├── search/
│   │   ├── SKILL.md                  # Manifest + инструкции
│   │   ├── aggregator.py             # Python агрегатор
│   │   └── prompt.md                 # Шаблон промпта для LLM
│   └── report/
│       ├── SKILL.md
│       ├── aggregator.py
│       └── templates/
│           ├── weekly.md
│           └── monthly.md
│
├── domain/                            # Уровень 1: Бизнес-специфичные
│   ├── certification/
│   │   ├── ce_marking/
│   │   ├── ukca_process/
│   │   └── fcc_workflow/
│   ├── contracts/
│   │   ├── service_agreement/
│   │   │   ├── SKILL.md
│   │   │   ├── aggregator.py
│   │   │   └── templates/
│   │   └── nda_generator/
│   └── technical_docs/
│       ├── risk_assessment/
│       └── test_protocol/
│
├── managers/                          # Уровень 2: Персональные (sandbox)
│   ├── manager_a/
│   │   ├── my_led_clients/
│   │   │   └── SKILL.md
│   │   └── weekly_report_custom/
│   └── manager_b/
│       ├── medical_devices_pipeline/
│       └── my_led_clients/           # ← Дубликат! Сигнал для domain/
│
├── _backlog/                          # Метаданные
│   ├── detected_patterns.yaml        # Автоматически найденные
│   ├── proposals/                     # Предложения с описанием
│   │   ├── 2026-02-01_contract_wizard.md
│   │   └── 2026-02-01_led_segment.md
│   └── prioritized.yaml              # Приоритезированный список
│
└── _archive/                          # Устаревшие/отклонённые
    └── 2025-12-deprecated_skill/
```

---

## 3. Skill Manifest Schema

### SKILL.md — основной файл скилла

```markdown
# /skills/domain/contracts/service_agreement/SKILL.md

---
name: contract-generator
version: 1.0.0
description: "Генерация договоров на сертификацию"
author: admin@company.com

# Триггеры для автоматического распознавания
triggers:
  - "создай договор"
  - "сгенерируй контракт"
  - "договор на сертификацию"
  - "NDA для"

# Конфигурация агрегации данных
data_aggregation:
  script: aggregator.py
  sources:
    - pipedrive_deals
    - clients
    - templates
  output_format: json
  max_results: 10

# Конфигурация LLM обработки
llm_processing:
  prompt_template: prompt.md
  required_context:
    - client_info
    - deal_terms
    - template_type
  max_tokens: 2000

# Опциональная команда-шоткат
shortcut: /contract

# Требуемые permissions
permissions:
  - clients:read
  - deals:read
  - templates:read

# Зависимости от других скиллов
dependencies: []

# Метаданные для мониторинга
metrics:
  track_usage: true
  track_tokens: true
---

# Contract Generator

Генерирует договоры на основе данных клиента и шаблонов.

## Использование

```
/contract для ООО "Рога и Копыта"
/contract NDA для немецкого клиента
```

## Процесс

1. **Aggregator** загружает данные клиента из Pipedrive
2. **Aggregator** определяет тип договора
3. **Aggregator** выбирает шаблон
4. **LLM** адаптирует формулировки под специфику клиента
5. **LLM** генерирует сопроводительное письмо

## Output

- DOCX файл договора
- Краткое summary для менеджера
```

### Pydantic-схема манифеста

```python
# src/skills/manifest.py

from pydantic import BaseModel
from typing import Optional


class DataAggregationConfig(BaseModel):
    """Конфигурация агрегатора."""
    script: str
    sources: list[str]
    output_format: str = "json"
    max_results: int = 20


class LLMProcessingConfig(BaseModel):
    """Конфигурация LLM обработки."""
    prompt_template: str
    required_context: list[str]
    max_tokens: int = 2000


class MetricsConfig(BaseModel):
    """Конфигурация метрик."""
    track_usage: bool = True
    track_tokens: bool = True


class SkillManifest(BaseModel):
    """Манифест скилла."""
    name: str
    version: str
    description: str
    author: Optional[str] = None

    triggers: list[str]
    data_aggregation: DataAggregationConfig
    llm_processing: LLMProcessingConfig

    shortcut: Optional[str] = None
    permissions: list[str] = []
    dependencies: list[str] = []
    metrics: MetricsConfig = MetricsConfig()
```

---

## 4. Sandbox → Production Workflow

### Жизненный цикл скилла

```
┌────────────┐     ┌────────────┐     ┌────────────┐     ┌────────────┐
│  SANDBOX   │ ──► │   READY    │ ──► │  REVIEW    │ ──► │ PRODUCTION │
│ (managers/)│     │ (marked)   │     │  (admin)   │     │(domain/core)│
└────────────┘     └────────────┘     └────────────┘     └────────────┘
      │                  │                  │                  │
      │                  │                  │                  ▼
      │                  │                  │           ┌────────────┐
      │                  │                  └──────────►│  REJECTED  │
      │                  │                              │ (feedback) │
      │                  │                              └────────────┘
      ▼                  ▼
Manager создаёт    Manager отмечает
  в sandbox        "готов к ревью"
```

### Этапы workflow

#### 1. SANDBOX: Создание скилла

```bash
# Manager создаёт в своей папке
/skills/managers/{manager_id}/my_new_skill/
├── SKILL.md          # Описание
├── aggregator.py     # Агрегатор (опционально)
└── prompt.md         # Промпт
```

- Работает только для этого менеджера
- Полная свобода экспериментов
- Нет ревью, нет ограничений

#### 2. READY: Готов к ревью

Менеджер добавляет флаг в SKILL.md:

```yaml
---
name: my-skill
status: ready_for_review  # ← Этот флаг
submitted_at: 2026-02-01
---
```

Скилл попадает в очередь на ревью.

#### 3. REVIEW: Админ проверяет

Админ видит очередь в `/settings/skills/review`:

```
┌─────────────────────────────────────────────────────────────┐
│  Skills Review Queue                                         │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  📋 Pending Review (3)                                       │
│                                                              │
│  1. my_led_clients (manager_a)                              │
│     ├── Submitted: 2026-02-01                               │
│     ├── Usage: 15 times                                     │
│     └── [Approve] [Reject] [Request Changes]                │
│                                                              │
│  2. contract_wizard (manager_b)                             │
│     ├── Submitted: 2026-01-28                               │
│     ├── Usage: 8 times                                      │
│     └── [Approve] [Reject] [Request Changes]                │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

**Checklist ревью:**
- [ ] Код aggregator.py безопасен
- [ ] Prompt не содержит hardcoded данных
- [ ] Permissions минимальны
- [ ] Нет дублирования с существующими skills

#### 4. PRODUCTION: Деплой

```bash
# Админ перемещает в domain/ или core/
mv /skills/managers/manager_a/my_led_clients/ /skills/domain/segments/led_clients/
```

После деплоя:
1. Все менеджеры получают уведомление о новом скилле
2. Старая версия в managers/ помечается как deprecated
3. Shortcut `/led-clients` становится доступен всем

#### 5. DEPRECATED: Устаревший

```yaml
---
name: my_led_clients
status: deprecated
deprecated_at: 2026-02-01
replacement: /skills/domain/segments/led_clients
message: "Используй /led-clients вместо этого"
---
```

---

## 5. Development Backlog

### Структура _backlog/

```
/skills/_backlog/
├── detected_patterns.yaml    # Автоматически найденные паттерны
├── proposals/                # Предложения с архитектурой
│   ├── 2026-02-01_contract_wizard.md
│   └── 2026-02-01_led_segment.md
├── prioritized.yaml          # Приоритезированный список
└── rejected/                 # Отклонённые предложения
```

### detected_patterns.yaml

```yaml
# Автоматически обновляется scheduled job

patterns:
  - id: pat_001
    detected_at: "2026-02-01"
    type: duplicate_skill
    description: "Скилл my_led_clients есть у 2 менеджеров"
    occurrences:
      - /skills/managers/manager_a/my_led_clients
      - /skills/managers/manager_b/my_led_clients
    recommendation: "Объединить в /skills/domain/segments/led_clients"
    estimated_effort: "2h"
    potential_savings: "~50K токенов/неделю"
    status: new  # new | in_review | approved | rejected

  - id: pat_002
    detected_at: "2026-02-01"
    type: frequent_query
    description: "Запросы по созданию договоров (38 раз за неделю)"
    query_examples:
      - "создай договор на сертификацию для клиента X"
      - "сгенерируй NDA для компании Y"
    recommendation: "Создать /skills/domain/contracts/contract_wizard"
    estimated_effort: "8h"
    potential_savings: "~200K токенов/неделю"
    status: new
```

### Proposal Template

```markdown
# /skills/_backlog/proposals/2026-02-01_contract_wizard.md

# Proposal: Contract Generation Skill

## Обнаруженный паттерн

За последнюю неделю 38 запросов связаны с генерацией договоров.

### Примеры запросов

- "создай договор на сертификацию CE для ООО Рога и Копыта"
- "нужен NDA для немецкого клиента"
- "сгенерируй договор на разработку технической документации"

## Предлагаемая архитектура

### Aggregator (Python)

- Загрузить данные клиента из Pipedrive
- Загрузить шаблоны договоров из /templates/
- Определить тип договора по контексту
- Подставить реквизиты

### LLM Processing

- Адаптировать формулировки под специфику
- Проверить полноту данных
- Сгенерировать сопроводительное письмо

### Выходной формат

- DOCX файл договора
- Краткое summary для менеджера

## Оценка

| Метрика | Значение |
|---------|----------|
| Время разработки | ~8 часов |
| Экономия токенов | ~200K/неделю |
| Ускорение | с 2-3 мин до 20-30 сек |

## Статус

⏳ Ожидает ревью админа

## Действия

- [ ] Админ одобряет / отклоняет / корректирует
- [ ] Назначается разработчик
- [ ] Разработка в отдельной ветке
- [ ] Code review
- [ ] Деплой в /skills/domain/contracts/
```

### prioritized.yaml

```yaml
# Приоритезированный список задач

backlog:
  - id: pat_002
    priority: P0
    title: "Contract Generation Skill"
    assigned_to: admin
    due_date: 2026-02-15
    status: in_progress

  - id: pat_001
    priority: P1
    title: "LED Clients Consolidation"
    assigned_to: null  # Не назначен
    due_date: null
    status: approved
```

---

## 6. Multi-Manager Mode (Enterprise)

### Session Attribution

Обязательный выбор профиля на старте сессии:

```python
class SessionManager:
    """Управление сессиями с профилями."""

    async def start_session(self) -> Session:
        managers = await self.get_available_managers()

        # Нельзя продолжить без выбора
        selected = await self.prompt_manager_selection(managers)

        return Session(
            manager_id=selected.id,
            manager_name=selected.name,
            sandbox_path=f"/skills/managers/{selected.id}/",
            permissions=selected.permissions
        )
```

### Logging Schema

```yaml
# Каждый запрос логируется с атрибуцией

log_entry:
  timestamp: "2026-02-01T14:32:00Z"
  manager_id: "manager_a"
  manager_name: "Иван Петров"
  session_id: "sess_abc123"
  query_raw: "найди перспективных клиентов в сегменте LED"
  query_normalized: "find_promising_clients"
  skill_used: "/skills/domain/segments/led_clients"
  tokens_used: 3200
  execution_time_ms: 8500
  result_summary:
    clients_found: 12
    recommendations_generated: 8
  pattern_detected: true
  pattern_id: "pat_003"
```

### Permissions по ролям

```yaml
# config/skills/permissions.yaml

roles:
  admin:
    can_create_in:
      - /skills/core/
      - /skills/domain/
      - /skills/managers/
    can_review: true
    can_approve: true
    can_delete: true

  manager:
    can_create_in:
      - /skills/managers/{self.id}/
    can_review: false
    can_approve: false
    can_delete:
      - /skills/managers/{self.id}/*

  viewer:
    can_create_in: []
    can_use:
      - /skills/core/*
      - /skills/domain/*
```

---

## 7. Philosophy: Duplication = Signal

### Почему разрешаем дублирование

```
Традиционный подход:           Наш подход:
─────────────────────          ────────────────────
"Дубликаты — плохо"            "Дубликаты — данные"
      ↓                               ↓
Запрещаем                       Разрешаем
      ↓                               ↓
Менеджеры ограничены            Менеджеры свободны
      ↓                               ↓
Меньше экспериментов            Много экспериментов
      ↓                               ↓
Система не учится               Система эволюционирует
```

### Жизненный цикл типичного паттерна

```
День 1:  Manager_A создаёт my_led_clients/ (под свои нужды)
День 5:  Manager_B создаёт led_segment/ (похожее, но своё)
День 7:  Система детектирует дубликат → _backlog
День 10: Админ видит proposal, одобряет
День 12: Разработчик создаёт /skills/domain/segments/led_clients/
День 13: Оба менеджера получают уведомление о новом скилле
День 14: Их локальные версии помечены deprecated
```

### Feedback Loop

```
┌─────────────────────────────────────────────────────────────┐
│                     FEEDBACK LOOP                            │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│   Managers создают ──→ Система детектит ──→ Backlog         │
│        ↑                                         │           │
│        │                                         ▼           │
│        │                                   Admin ревьюит     │
│        │                                         │           │
│        │                                         ▼           │
│        └──────── Уведомление ←───── Production deploy        │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 8. Git Workflow

### Branches для skills

```bash
# Разработка нового skill
git checkout -b skills/domain/contract-wizard

# Миграция из sandbox
git checkout -b skills/migrate/manager-a/led-clients

# Bugfix
git checkout -b skills/fix/search-aggregator
```

### PR процесс

```markdown
## PR: Add contract-wizard skill

### Summary
Adds new skill for automatic contract generation.

### Checklist
- [ ] SKILL.md contains valid manifest
- [ ] aggregator.py passes security review
- [ ] prompt.md doesn't contain hardcoded data
- [ ] Tests pass
- [ ] Documentation updated

### Metrics (expected)
- Token savings: ~200K/week
- Time savings: 2min → 30sec
```

---

## См. также

- [AGENT_OPTIMIZATION.md](AGENT_OPTIMIZATION.md) — оптимизация токенов
- [UNIVERSAL_PRESET.md](UNIVERSAL_PRESET.md) — инициализация проектов
- [TRUST_LEVELS.md](TRUST_LEVELS.md) — уровни ревью
- [DEVELOPMENT_WORKFLOW.md](DEVELOPMENT_WORKFLOW.md) — Git workflow
