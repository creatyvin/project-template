# Agent Optimization Patterns

> **When to use:** При работе с LLM-агентами, оптимизации токенов, создании умных запросов.
> **Trust Level:** 2 — AI Review

---

## 1. Two-Level Processing Architecture

### Принцип

Разделение обработки на два уровня для экономии токенов:

```
┌─────────────────────────────────────────┐
│  LEVEL 1: Data Aggregation (Python)    │
│  • Быстро, дёшево (0 токенов)          │
│  • CRUD, API, фильтрация               │
│  • Результат: структурированный JSON   │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│  LEVEL 2: Logical Processing (LLM)     │
│  • Анализ, рекомендации, генерация     │
│  • Работает с агрегированными данными  │
│  • Минимальный контекст                │
└─────────────────────────────────────────┘
```

### Типичный запрос БЕЗ оптимизации

```
Пользователь: "Найди перспективных клиентов"
                    ↓
LLM делает 15+ API вызовов, читает все поля
                    ↓
~15,000 токенов, 30-60 секунд
```

### Тот же запрос С оптимизацией

```
Пользователь: "Найди перспективных клиентов"
                    ↓
Python Aggregator: собирает данные, фильтрует, scoring
                    ↓
LLM получает готовый JSON (20 записей max)
                    ↓
~3,000 токенов, 5-15 секунд
```

---

## 2. Python Aggregator Pattern

### Структура агрегатора

```python
# /skills/domain/promising_clients/aggregator.py

from dataclasses import dataclass
from typing import Optional


@dataclass
class AggregatorConfig:
    """Конфигурация агрегатора."""
    max_results: int = 20
    days_back: int = 30
    min_probability: int = 50


class PromisingClientsAggregator:
    """
    Собирает данные о перспективных клиентах без LLM.

    Экономия: ~70-90% токенов по сравнению с прямыми запросами.
    """

    def __init__(self, pipedrive_client, db_session, config: Optional[AggregatorConfig] = None):
        self.pipedrive = pipedrive_client
        self.db = db_session
        self.config = config or AggregatorConfig()

    async def aggregate(self, filters: dict) -> dict:
        """
        Основной метод агрегации.

        Returns:
            Структурированный JSON для LLM:
            - clients: список клиентов с scoring
            - summary: метаданные для контекста
        """
        # 1. Получить данные из API/DB
        deals = await self._get_deals()

        # 2. Получить связанные данные
        activities = await self._get_recent_activities(deals)

        # 3. Рассчитать scoring (БЕЗ LLM!)
        scored = self._calculate_scores(deals, activities)

        # 4. Применить бизнес-правила
        enriched = self._apply_business_rules(scored)

        # 5. Структурированный вывод с ЛИМИТОМ
        return {
            "clients": enriched[:self.config.max_results],
            "summary": {
                "total_found": len(scored),
                "high_priority": len([c for c in scored if c["score"] > 80]),
                "filters_applied": filters,
                "data_freshness": "30 days"
            }
        }

    async def _get_deals(self) -> list:
        """Получить сделки с высокой вероятностью."""
        return await self.pipedrive.get_deals(
            status="open",
            probability_gte=self.config.min_probability
        )

    async def _get_recent_activities(self, deals: list) -> list:
        """Получить активности по сделкам."""
        deal_ids = [d["id"] for d in deals]
        return await self.pipedrive.get_activities(
            deal_ids=deal_ids,
            days_back=self.config.days_back
        )

    def _calculate_scores(self, deals: list, activities: list) -> list:
        """
        Расчёт scoring без LLM.

        Факторы:
        - Вероятность сделки
        - Количество активностей
        - Время с последнего контакта
        - Стоимость сделки
        """
        activity_by_deal = self._group_by_deal(activities)

        scored = []
        for deal in deals:
            deal_activities = activity_by_deal.get(deal["id"], [])

            score = self._compute_score(
                probability=deal.get("probability", 0),
                activity_count=len(deal_activities),
                deal_value=deal.get("value", 0),
                days_since_contact=self._days_since_last_activity(deal_activities)
            )

            scored.append({
                "id": deal["id"],
                "name": deal["title"],
                "company": deal.get("org_name", "Unknown"),
                "value": deal.get("value", 0),
                "probability": deal.get("probability", 0),
                "score": score,
                "last_activity": self._last_activity_summary(deal_activities),
                "recommendation_hints": self._get_hints(score, deal_activities)
            })

        return sorted(scored, key=lambda x: x["score"], reverse=True)

    def _compute_score(
        self,
        probability: int,
        activity_count: int,
        deal_value: float,
        days_since_contact: int
    ) -> int:
        """Формула scoring."""
        base_score = probability

        # Бонус за активность
        activity_bonus = min(activity_count * 2, 20)

        # Бонус за стоимость
        value_bonus = min(deal_value / 10000, 15)

        # Штраф за давность контакта
        recency_penalty = min(days_since_contact, 30)

        return int(base_score + activity_bonus + value_bonus - recency_penalty)

    def _get_hints(self, score: int, activities: list) -> list:
        """Подсказки для LLM (не сами рекомендации!)."""
        hints = []
        if score > 80:
            hints.append("high_priority")
        if not activities:
            hints.append("no_recent_contact")
        if len(activities) > 5:
            hints.append("active_engagement")
        return hints
```

### Использование агрегатора

```python
# В skill или MCP tool

async def find_promising_clients(filters: dict) -> dict:
    """MCP tool wrapper."""
    aggregator = PromisingClientsAggregator(
        pipedrive_client=get_pipedrive(),
        db_session=get_session()
    )

    # Python делает всю работу
    data = await aggregator.aggregate(filters)

    # LLM получает только результат для анализа
    return data
```

---

## 3. Pattern Recognition

### Real-Time Detection

Система замечает повторяющийся запрос (2-3 раза с похожей структурой):

```
Агент: "Это похоже на типичный запрос, который ты делаешь часто.
       Хочешь создать генерализованное правило для более
       эффективного выполнения в будущем?"

Варианты ответа:
├── "Да, сделай сейчас" → Агент создаёт skill
├── "Потом" → Добавляет в _backlog
└── "Нет" → Выполняет как обычно
```

### Паттерны для автоматической детекции

```yaml
# Предзаполненные бизнес-паттерны

known_patterns:
  - pattern: "contract_generation"
    triggers:
      - "создай договор"
      - "сгенерируй контракт"
      - "NDA для"
    expected_frequency: "high"

  - pattern: "client_status"
    triggers:
      - "статус клиента"
      - "где клиент"
      - "этап сертификации"
    expected_frequency: "high"

  - pattern: "follow_up"
    triggers:
      - "кому написать"
      - "перспективные клиенты"
      - "без активности"
    expected_frequency: "medium"
```

### Scheduled Analysis

Ежедневный/еженедельный анализ логов:

```python
# Scheduled job анализа

class PatternAnalyzer:
    """Анализ логов для обнаружения паттернов."""

    async def daily_analysis(self) -> PatternReport:
        # 1. Загрузить логи за 7 дней
        logs = await self.load_logs(days_back=7)

        # 2. Нормализовать запросы
        normalized = self.normalize_queries(logs)

        # 3. Кластеризация похожих
        clusters = self.cluster_similar(normalized, min_count=3)

        # 4. Проверить существующие skills
        new_patterns = self.filter_existing_skills(clusters)

        # 5. Сформировать отчёт
        return PatternReport(
            patterns=new_patterns,
            potential_savings=self.estimate_savings(new_patterns)
        )
```

**Пример отчёта:**

```
📊 Анализ паттернов за 25-31 января 2026

Обнаружены повторяющиеся запросы:

1. "Клиенты без активности 7+ дней" (17 раз, 3 менеджера)
   → Рекомендация: создать skill dormant_clients
   → Потенциальная экономия: ~150K токенов/неделю

2. "Статус сертификации по клиенту" (12 раз, 2 менеджера)
   → Рекомендация: создать skill certification_status
   → Потенциальная экономия: ~80K токенов/неделю
```

---

## 4. Cost Optimization Strategies

### Стратегии экономии токенов

| Стратегия | Описание | Экономия | Сложность |
|-----------|----------|----------|-----------|
| **Pre-aggregation** | Python собирает и фильтрует данные | 70-90% | Средняя |
| **Result limits** | Лимит 10-20 элементов в ответах | 50-70% | Низкая |
| **Summaries** | Сводки вместо сырых данных | 60-80% | Низкая |
| **Field selection** | Только нужные поля, не все | 30-50% | Низкая |
| **Caching** | LRU кэш для частых запросов | 40-60% времени | Средняя |
| **Batching** | Группировка похожих запросов | 20-40% | Высокая |

### Примеры применения

#### 1. Лимит результатов

```python
# ❌ ПЛОХО - все записи
clients = await get_all_clients()  # 500 записей, ~50K токенов

# ✅ ХОРОШО - только топ-20
clients = await get_top_clients(limit=20)  # ~5K токенов
```

#### 2. Выборка полей

```python
# ❌ ПЛОХО - все поля
client = await get_client(id=123)  # 40 полей

# ✅ ХОРОШО - только нужные
client = await get_client_summary(id=123)  # 10 полей
# {name, company_code, stage, last_activity, key_contacts}
```

#### 3. Кэширование

```python
from functools import lru_cache
from datetime import datetime, timedelta

class CachedAggregator:
    """Агрегатор с кэшированием."""

    _cache = {}
    _cache_ttl = timedelta(minutes=15)

    async def get_situation(self) -> dict:
        cache_key = "current_situation"

        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]["data"]

        data = await self._compute_situation()
        self._cache[cache_key] = {
            "data": data,
            "expires": datetime.utcnow() + self._cache_ttl
        }
        return data
```

---

## 5. Metrics and Monitoring

### Логирование запросов

Каждый запрос к агенту должен логироваться:

```python
@dataclass
class AgentRequestLog:
    """Структура лога запроса."""
    timestamp: datetime
    manager_id: str
    session_id: str
    query_raw: str
    query_normalized: str
    tokens_used: int
    execution_time_ms: int
    pattern_detected: bool
    pattern_id: Optional[str]
    aggregator_used: Optional[str]
    cache_hit: bool
```

### Ключевые метрики

| Метрика | Описание | Целевое значение |
|---------|----------|------------------|
| `tokens_per_request` | Среднее потребление токенов | <5K |
| `response_time_p95` | 95-й перцентиль времени ответа | <15s |
| `cache_hit_rate` | Процент попаданий в кэш | >30% |
| `pattern_detection_rate` | Процент распознанных паттернов | >50% |
| `aggregator_usage` | Использование агрегаторов | >70% |

### Дашборд мониторинга

```
┌─────────────────────────────────────────────────────────────┐
│  Agent Performance Dashboard                                 │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Today's Usage                    Optimization Impact        │
│  ├── Requests: 127               ├── Tokens saved: 1.2M     │
│  ├── Tokens: 380K                ├── Time saved: 45 min     │
│  └── Avg time: 8.2s              └── Cache hits: 38%        │
│                                                              │
│  Top Patterns                     Top Aggregators            │
│  1. client_search (34%)          1. promising_clients (28%) │
│  2. status_check (22%)           2. dormant_clients (19%)   │
│  3. report_gen (18%)             3. activity_summary (15%)  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 6. Integration with Services

### Event-Driven Feedback Loop

```
┌─────────────────────────────────────────────────────────────┐
│                   FEEDBACK LOOP                              │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│   Использование → Логи → Анализ → Backlog → Разработка      │
│        ↑                                         │           │
│        └─────────────────────────────────────────┘           │
│                                                              │
│   Каждый запрос улучшает систему для будущих запросов       │
└─────────────────────────────────────────────────────────────┘
```

### Интеграция с Service Layer

```python
# src/services/agent_optimization.py

class AgentOptimizationService(BaseService):
    """Сервис оптимизации агентных запросов."""

    service_name = "agent_optimization"

    async def log_request(self, log: AgentRequestLog):
        """Логировать запрос для анализа."""
        await self.crud.create_log(log)

        # Публикация события для real-time анализа
        await self.publish_event(AgentRequestLogged(
            manager_id=log.manager_id,
            pattern_detected=log.pattern_detected
        ))

    async def get_optimization_suggestions(
        self,
        manager_id: str
    ) -> list[OptimizationSuggestion]:
        """Получить предложения по оптимизации."""
        logs = await self.crud.get_recent_logs(manager_id, days=7)
        patterns = self.analyzer.find_patterns(logs)
        return self._generate_suggestions(patterns)
```

---

## См. также

- [SKILLS_ARCHITECTURE.md](SKILLS_ARCHITECTURE.md) — структура скиллов и workflow
- [SERVICE_LAYER.md](SERVICE_LAYER.md) — интеграция с сервисами
- [LOGGING_MONITORING.md](LOGGING_MONITORING.md) — метрики и мониторинг
- [ERROR_HANDLING.md](ERROR_HANDLING.md) — защита от бесконечных циклов
