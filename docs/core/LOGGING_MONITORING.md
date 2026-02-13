# Logging & Monitoring

> **When to use:** When adding logging statements, configuring log formats, setting up metrics, or implementing tracing.
> **Trust Level:** 2 — AI explains logging changes; can be auto-approved if follows patterns.

Стратегия логирования и мониторинга для Python приложений.

---

## Structured Logging

### JSON Format

```python
import logging
import json
from datetime import datetime


class JSONFormatter(logging.Formatter):
    """JSON log formatter."""

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Add extra fields
        if hasattr(record, "extra"):
            log_data.update(record.extra)

        # Add exception info
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data)


# Настройка
handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())

logger = logging.getLogger()
logger.addHandler(handler)
logger.setLevel(logging.INFO)
```

### Standard Fields

```python
# Обязательные поля в каждом log entry
{
    "timestamp": "2024-01-15T10:30:00.123Z",
    "level": "INFO",
    "logger": "src.api.routes.clients",
    "message": "Client created",
    "correlation_id": "abc-123-def",  # Request tracing
    "user_id": 42,                     # Who performed action
    "service": "crm-api",              # Service name
    "environment": "production"        # Environment
}
```

### Using structlog (рекомендуется)

```python
import structlog

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Использование
logger.info("User logged in", user_id=42, ip="192.168.1.1")
```

---

## Log Levels

| Level | Use Case | Example |
|-------|----------|---------|
| **DEBUG** | Development details | Query parameters, internal state |
| **INFO** | Business events | User created, payment processed |
| **WARNING** | Recoverable issues | Retry succeeded, deprecated API used |
| **ERROR** | Failures | Database error, external API failed |
| **CRITICAL** | System failures | Cannot start, data corruption |

### When to Use Each Level

```python
# DEBUG — только в development
logger.debug("Processing request", payload=request.dict())

# INFO — важные бизнес-события
logger.info("Order placed", order_id=123, total=99.99)

# WARNING — что-то не так, но работает
logger.warning("Rate limit approaching", current=95, limit=100)

# ERROR — операция не удалась
logger.error("Payment failed", order_id=123, error="Card declined")

# CRITICAL — система в опасности
logger.critical("Database connection pool exhausted")
```

---

## Correlation IDs

### Middleware

```python
import uuid
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Add correlation ID to each request."""

    async def dispatch(self, request: Request, call_next):
        # Get or generate correlation ID
        correlation_id = request.headers.get("X-Correlation-ID")
        if not correlation_id:
            correlation_id = str(uuid.uuid4())

        # Store in request state
        request.state.correlation_id = correlation_id

        # Add to response headers
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id

        return response


# В main.py
app.add_middleware(CorrelationIdMiddleware)
```

### Logging with Correlation ID

```python
from contextvars import ContextVar

correlation_id_var: ContextVar[str] = ContextVar("correlation_id", default="")


class CorrelationIdFilter(logging.Filter):
    """Add correlation ID to log records."""

    def filter(self, record):
        record.correlation_id = correlation_id_var.get()
        return True


# В middleware
correlation_id_var.set(request.state.correlation_id)

# Теперь все логи автоматически содержат correlation_id
```

### Propagating to External Services

```python
import httpx


async def call_external_api(data: dict, correlation_id: str):
    """Call external API with correlation ID."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.example.com/endpoint",
            json=data,
            headers={"X-Correlation-ID": correlation_id},
        )
    return response
```

---

## Metrics (Prometheus)

### Setup with prometheus-fastapi-instrumentator

```python
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI()

# Автоматические метрики (latency, requests count)
Instrumentator().instrument(app).expose(app)
```

### Custom Metrics

```python
from prometheus_client import Counter, Histogram, Gauge

# Counter — количество событий
orders_created = Counter(
    "orders_created_total",
    "Total number of orders created",
    ["status", "payment_method"],
)

# Histogram — распределение значений
request_latency = Histogram(
    "request_latency_seconds",
    "Request latency in seconds",
    ["endpoint", "method"],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

# Gauge — текущее значение
active_connections = Gauge(
    "active_connections",
    "Number of active connections",
)


# Использование
orders_created.labels(status="completed", payment_method="card").inc()

with request_latency.labels(endpoint="/api/orders", method="POST").time():
    await process_order()

active_connections.set(len(connections))
```

### Business Metrics

```python
# Метрики бизнес-процессов
task_completion_time = Histogram(
    "task_completion_seconds",
    "Time to complete a task",
    ["task_type", "priority"],
)

client_stage_changes = Counter(
    "client_stage_changes_total",
    "Number of client stage transitions",
    ["from_stage", "to_stage"],
)

active_tasks_by_manager = Gauge(
    "active_tasks_by_manager",
    "Number of active tasks per manager",
    ["manager_id"],
)
```

---

## OpenTelemetry

### Setup

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor


def setup_telemetry(service_name: str):
    """Initialize OpenTelemetry."""
    # Setup tracer provider
    provider = TracerProvider()

    # Export to collector
    exporter = OTLPSpanExporter(endpoint="http://collector:4317")
    provider.add_span_processor(BatchSpanProcessor(exporter))

    trace.set_tracer_provider(provider)

    return trace.get_tracer(service_name)


# Инструментация
tracer = setup_telemetry("crm-api")
FastAPIInstrumentor.instrument_app(app)
SQLAlchemyInstrumentor().instrument(engine=engine)
```

### Custom Spans

```python
from opentelemetry import trace

tracer = trace.get_tracer(__name__)


async def process_order(order_id: int):
    with tracer.start_as_current_span("process_order") as span:
        span.set_attribute("order_id", order_id)

        with tracer.start_as_current_span("validate_order"):
            await validate_order(order_id)

        with tracer.start_as_current_span("charge_payment"):
            await charge_payment(order_id)

        with tracer.start_as_current_span("send_confirmation"):
            await send_confirmation(order_id)

        span.set_attribute("status", "completed")
```

---

## Alerts

### Alert Rules (Prometheus)

```yaml
# prometheus/alerts.yml
groups:
  - name: application
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }} errors/sec"

      - alert: SlowRequests
        expr: histogram_quantile(0.95, rate(request_latency_seconds_bucket[5m])) > 2
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Slow requests detected"
          description: "95th percentile latency is {{ $value }}s"

      - alert: DatabaseConnectionPoolExhausted
        expr: database_pool_available_connections < 5
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Database connection pool nearly exhausted"
```

### Alertmanager Configuration

```yaml
# alertmanager.yml
global:
  slack_api_url: 'https://hooks.slack.com/services/...'

route:
  receiver: 'slack-notifications'
  routes:
    - match:
        severity: critical
      receiver: 'pagerduty'

receivers:
  - name: 'slack-notifications'
    slack_configs:
      - channel: '#alerts'
        text: '{{ .CommonAnnotations.description }}'

  - name: 'pagerduty'
    pagerduty_configs:
      - service_key: '...'
```

---

## Health Checks

```python
from fastapi import APIRouter
from enum import Enum


class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@router.get("/health")
async def health():
    """Basic health check."""
    return {"status": "ok"}


@router.get("/health/live")
async def liveness():
    """Kubernetes liveness probe."""
    return {"status": "alive"}


@router.get("/health/ready")
async def readiness(session: AsyncSession = Depends(get_session)):
    """Kubernetes readiness probe with dependency checks."""
    checks = {}

    # Database
    try:
        await session.execute(text("SELECT 1"))
        checks["database"] = HealthStatus.HEALTHY
    except Exception:
        checks["database"] = HealthStatus.UNHEALTHY

    # Redis
    try:
        await redis.ping()
        checks["redis"] = HealthStatus.HEALTHY
    except Exception:
        checks["redis"] = HealthStatus.UNHEALTHY

    # Overall status
    if all(v == HealthStatus.HEALTHY for v in checks.values()):
        status = HealthStatus.HEALTHY
    elif HealthStatus.UNHEALTHY in checks.values():
        status = HealthStatus.UNHEALTHY
    else:
        status = HealthStatus.DEGRADED

    return {
        "status": status,
        "checks": checks,
    }
```

---

## Log Aggregation

### ELK Stack (Elasticsearch, Logstash, Kibana)

```yaml
# docker-compose.logging.yml
services:
  elasticsearch:
    image: elasticsearch:8.11.0
    environment:
      - discovery.type=single-node
    ports:
      - "9200:9200"

  logstash:
    image: logstash:8.11.0
    volumes:
      - ./logstash.conf:/usr/share/logstash/pipeline/logstash.conf

  kibana:
    image: kibana:8.11.0
    ports:
      - "5601:5601"
```

### Sending Logs to Logstash

```python
import logging
from logstash_async.handler import AsynchronousLogstashHandler

handler = AsynchronousLogstashHandler(
    host="logstash",
    port=5000,
    database_path="logstash.db",
)

logger = logging.getLogger()
logger.addHandler(handler)
```

---

## Dashboard Examples

### Grafana Dashboard JSON

```json
{
  "title": "Application Metrics",
  "panels": [
    {
      "title": "Request Rate",
      "type": "graph",
      "targets": [
        {
          "expr": "rate(http_requests_total[5m])",
          "legendFormat": "{{method}} {{path}}"
        }
      ]
    },
    {
      "title": "Error Rate",
      "type": "graph",
      "targets": [
        {
          "expr": "rate(http_requests_total{status=~\"5..\"}[5m])",
          "legendFormat": "5xx errors"
        }
      ]
    },
    {
      "title": "Latency P95",
      "type": "graph",
      "targets": [
        {
          "expr": "histogram_quantile(0.95, rate(request_latency_seconds_bucket[5m]))",
          "legendFormat": "p95"
        }
      ]
    }
  ]
}
```

---

## Checklist

### Logging

- [ ] JSON format для production
- [ ] Correlation IDs в каждом запросе
- [ ] Log levels используются правильно
- [ ] Sensitive data не логируется

### Metrics

- [ ] Request latency histogram
- [ ] Error rate counter
- [ ] Business metrics
- [ ] Custom application metrics

### Alerting

- [ ] High error rate alert
- [ ] Slow requests alert
- [ ] Resource exhaustion alerts
- [ ] Business metric alerts

### Observability

- [ ] Distributed tracing (OpenTelemetry)
- [ ] Log aggregation (ELK/Loki)
- [ ] Metrics dashboard (Grafana)
- [ ] Health check endpoints

---

## См. также

- [ERROR_HANDLING.md](ERROR_HANDLING.md) — логирование ошибок
- [DEPLOYMENT.md](DEPLOYMENT.md) — мониторинг при деплое
- [PERFORMANCE.md](PERFORMANCE.md) — метрики производительности
