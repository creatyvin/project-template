# Performance Guidelines

> **When to use:** When optimizing queries, implementing caching, using async patterns, or fixing N+1 problems.
> **Trust Level:** 2 — AI explains optimization approach; human reviews critical path changes.

Стратегия оптимизации производительности для Python приложений.

---

## Caching

### In-Memory Cache (functools)

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def get_config_value(key: str) -> str:
    """Cache config values in memory."""
    return load_from_database(key)


# Async version with cachetools
from cachetools import TTLCache
from asyncio import Lock

cache = TTLCache(maxsize=100, ttl=300)  # 5 minutes
cache_lock = Lock()

async def get_user_cached(user_id: int) -> User:
    async with cache_lock:
        if user_id in cache:
            return cache[user_id]

    user = await fetch_user_from_db(user_id)

    async with cache_lock:
        cache[user_id] = user

    return user
```

### Redis Cache

```python
import redis.asyncio as redis
import json
from typing import Optional

redis_client = redis.from_url("redis://localhost:6379")


async def cache_get(key: str) -> Optional[dict]:
    """Get value from Redis cache."""
    value = await redis_client.get(key)
    if value:
        return json.loads(value)
    return None


async def cache_set(key: str, value: dict, ttl: int = 300) -> None:
    """Set value in Redis cache with TTL."""
    await redis_client.setex(key, ttl, json.dumps(value))


async def cache_delete(key: str) -> None:
    """Delete value from cache."""
    await redis_client.delete(key)


# Decorator
def cached(ttl: int = 300, key_prefix: str = ""):
    def decorator(func):
        async def wrapper(*args, **kwargs):
            cache_key = f"{key_prefix}:{func.__name__}:{args}:{kwargs}"
            cached_value = await cache_get(cache_key)
            if cached_value:
                return cached_value

            result = await func(*args, **kwargs)
            await cache_set(cache_key, result, ttl)
            return result
        return wrapper
    return decorator


# Использование
@cached(ttl=600, key_prefix="clients")
async def get_client_with_deals(client_id: int) -> dict:
    ...
```

### Cache Invalidation

```python
class CacheInvalidator:
    """Invalidate cache on data changes."""

    @staticmethod
    async def on_client_update(client_id: int):
        # Удалить все кэши связанные с клиентом
        await cache_delete(f"clients:get_client:{client_id}")
        await cache_delete(f"clients:get_client_with_deals:{client_id}")

    @staticmethod
    async def on_task_create(client_id: int):
        # Инвалидировать списки
        await redis_client.delete_pattern(f"tasks:list:client:{client_id}:*")


# В service layer
async def update_client(client_id: int, data: dict):
    client = await repo.update(client_id, data)
    await CacheInvalidator.on_client_update(client_id)
    return client
```

---

## Async Patterns

### Don't Block the Event Loop

```python
# ПЛОХО — блокирует event loop
import time

async def slow_endpoint():
    time.sleep(5)  # Блокирует!
    return {"result": "done"}


# ХОРОШО — async sleep
import asyncio

async def slow_endpoint():
    await asyncio.sleep(5)  # Не блокирует
    return {"result": "done"}
```

### CPU-Bound Tasks

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor

executor = ProcessPoolExecutor(max_workers=4)


def cpu_intensive_task(data: list) -> list:
    """Heavy computation — runs in separate process."""
    return [process_item(item) for item in data]


async def handle_cpu_task(data: list):
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(executor, cpu_intensive_task, data)
    return result
```

### Parallel Requests

```python
import asyncio
import httpx


async def fetch_multiple_apis():
    """Fetch from multiple APIs in parallel."""
    async with httpx.AsyncClient() as client:
        tasks = [
            client.get("https://api1.example.com/data"),
            client.get("https://api2.example.com/data"),
            client.get("https://api3.example.com/data"),
        ]
        responses = await asyncio.gather(*tasks, return_exceptions=True)

    results = []
    for response in responses:
        if isinstance(response, Exception):
            results.append({"error": str(response)})
        else:
            results.append(response.json())

    return results
```

### Async Context Managers

```python
from contextlib import asynccontextmanager


@asynccontextmanager
async def timed_operation(name: str):
    """Time an async operation."""
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        logger.info(f"{name} took {elapsed:.3f}s")


# Использование
async def process_order(order_id: int):
    async with timed_operation("process_order"):
        await validate_order(order_id)
        await charge_payment(order_id)
```

---

## Database Optimization

### Batch Operations

```python
from sqlalchemy import insert

# ПЛОХО — N запросов
for item in items:
    session.add(Item(**item))
    await session.commit()


# ХОРОШО — один запрос
stmt = insert(Item).values(items)
await session.execute(stmt)
await session.commit()


# Bulk update
from sqlalchemy import update

stmt = (
    update(Task)
    .where(Task.status == "pending")
    .where(Task.created_at < cutoff_date)
    .values(status="expired")
)
await session.execute(stmt)
```

### Query Optimization

```python
# Select only needed columns
query = select(Client.id, Client.name).where(Client.is_active == True)

# Use indexes
# В models.py
__table_args__ = (
    Index("ix_tasks_user_status", "user_id", "status"),
)

# Avoid N+1
query = select(Client).options(selectinload(Client.tasks))
```

### Connection Pooling

```python
engine = create_async_engine(
    DATABASE_URL,
    pool_size=10,          # Базовый размер пула
    max_overflow=20,       # Максимум дополнительных соединений
    pool_timeout=30,       # Таймаут ожидания
    pool_recycle=1800,     # Пересоздавать соединения каждые 30 мин
    pool_pre_ping=True,    # Проверять соединение
)
```

---

## Background Tasks

### FastAPI Background Tasks

```python
from fastapi import BackgroundTasks


async def send_email_notification(email: str, message: str):
    """Send email in background."""
    await email_service.send(email, message)


@router.post("/orders")
async def create_order(
    order: OrderCreate,
    background_tasks: BackgroundTasks,
):
    order = await order_service.create(order)

    # Отправить email в background
    background_tasks.add_task(
        send_email_notification,
        order.user_email,
        f"Order {order.id} confirmed",
    )

    return order
```

### APScheduler для периодических задач

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

scheduler = AsyncIOScheduler()


async def cleanup_old_sessions():
    """Clean up expired sessions."""
    await session_service.delete_expired()


async def generate_daily_report():
    """Generate daily report."""
    await report_service.generate_daily()


# Регистрация задач
scheduler.add_job(
    cleanup_old_sessions,
    trigger=CronTrigger(hour=3, minute=0),  # 3:00 AM
    id="cleanup_sessions",
)

scheduler.add_job(
    generate_daily_report,
    trigger=CronTrigger(hour=6, minute=0),  # 6:00 AM
    id="daily_report",
)

# Запуск
scheduler.start()
```

### Celery для тяжёлых задач

```python
from celery import Celery

celery_app = Celery(
    "tasks",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1",
)


@celery_app.task
def process_large_file(file_path: str):
    """Process large file in worker process."""
    # Тяжёлая обработка
    return {"status": "completed"}


# Вызов из API
@router.post("/upload")
async def upload_file(file: UploadFile):
    path = await save_file(file)
    task = process_large_file.delay(path)
    return {"task_id": task.id}


# Проверка статуса
@router.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    task = celery_app.AsyncResult(task_id)
    return {"status": task.status, "result": task.result}
```

---

## Profiling

### cProfile

```python
import cProfile
import pstats


def profile_function(func):
    """Decorator to profile a function."""
    def wrapper(*args, **kwargs):
        profiler = cProfile.Profile()
        profiler.enable()
        result = func(*args, **kwargs)
        profiler.disable()

        stats = pstats.Stats(profiler)
        stats.sort_stats("cumulative")
        stats.print_stats(10)  # Top 10

        return result
    return wrapper
```

### py-spy (Production Profiling)

```bash
# Профилировать работающий процесс
py-spy top --pid 12345

# Записать flamegraph
py-spy record -o profile.svg --pid 12345

# Профилировать скрипт
py-spy record -o profile.svg -- python main.py
```

### Memory Profiling

```python
from memory_profiler import profile


@profile
def memory_intensive_function():
    """Profile memory usage."""
    large_list = [i for i in range(1000000)]
    return sum(large_list)


# Или через tracemalloc
import tracemalloc

tracemalloc.start()

# ... code to profile ...

snapshot = tracemalloc.take_snapshot()
top_stats = snapshot.statistics("lineno")

for stat in top_stats[:10]:
    print(stat)
```

---

## Load Testing

### Locust

```python
# locustfile.py
from locust import HttpUser, task, between


class APIUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def list_clients(self):
        self.client.get("/api/v1/clients")

    @task(1)
    def get_client(self):
        self.client.get("/api/v1/clients/1")

    @task(1)
    def create_task(self):
        self.client.post(
            "/api/v1/tasks",
            json={"title": "Test task", "client_id": 1},
        )
```

```bash
# Запуск
locust -f locustfile.py --host=http://localhost:8000

# Headless mode
locust -f locustfile.py --host=http://localhost:8000 \
    --users 100 --spawn-rate 10 --run-time 5m --headless
```

### k6

```javascript
// load_test.js
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 20 },   // Ramp up
    { duration: '1m', target: 20 },    // Stay
    { duration: '30s', target: 0 },    // Ramp down
  ],
};

export default function () {
  const res = http.get('http://localhost:8000/api/v1/clients');
  check(res, {
    'status is 200': (r) => r.status === 200,
    'response time < 500ms': (r) => r.timings.duration < 500,
  });
  sleep(1);
}
```

```bash
k6 run load_test.js
```

---

## Response Compression

```python
from fastapi import FastAPI
from starlette.middleware.gzip import GZipMiddleware

app = FastAPI()

# Сжимать ответы > 500 bytes
app.add_middleware(GZipMiddleware, minimum_size=500)
```

---

## CDN for Static Files

```python
from fastapi.staticfiles import StaticFiles

# Development
app.mount("/static", StaticFiles(directory="static"), name="static")

# Production — использовать CDN URL
STATIC_URL = os.getenv("STATIC_URL", "/static")

# В templates
<link href="{{ static_url }}/css/style.css" rel="stylesheet">
```

---

## Performance Checklist

### Database

- [ ] Индексы на часто используемые колонки
- [ ] Eager loading для связей
- [ ] Batch operations для bulk inserts
- [ ] Connection pooling настроен

### Caching

- [ ] Redis для session/cache
- [ ] In-memory для config
- [ ] Cache invalidation strategy
- [ ] TTL для всех кэшей

### Async

- [ ] Не блокируем event loop
- [ ] CPU tasks в ProcessPoolExecutor
- [ ] Parallel requests где возможно

### Background

- [ ] Heavy tasks в background
- [ ] Periodic tasks через scheduler
- [ ] Queue для очередей (Celery)

### Monitoring

- [ ] Response time metrics
- [ ] Slow query logging
- [ ] Memory usage tracking
- [ ] Load testing перед релизом

---

## См. также

- [DATABASE_STRATEGY.md](DATABASE_STRATEGY.md) — оптимизация запросов
- [LOGGING_MONITORING.md](LOGGING_MONITORING.md) — метрики производительности
- [DEPLOYMENT.md](DEPLOYMENT.md) — масштабирование
