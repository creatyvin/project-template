# Deployment Guide

> **When to use:** When configuring Docker, setting up CI/CD pipelines, or deploying to production environments.
> **Trust Level:** 2 — AI explains changes; human reviews production configs.

Стратегия деплоя для Python приложений.

---

## Docker

### Dockerfile (Multi-stage)

```dockerfile
# Stage 1: Builder
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: Runtime
FROM python:3.11-slim as runtime

WORKDIR /app

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser

# Copy Python packages from builder
COPY --from=builder /root/.local /home/appuser/.local
ENV PATH=/home/appuser/.local/bin:$PATH

# Copy application code
COPY --chown=appuser:appuser . .

# Switch to non-root user
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Run application
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose

```yaml
# docker-compose.yml
version: "3.8"

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/app
      - SECRET_KEY=${SECRET_KEY}
    depends_on:
      db:
        condition: service_healthy
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
      - POSTGRES_DB=app
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U user -d app"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    restart: unless-stopped

volumes:
  postgres_data:
```

### .dockerignore

```
.git
.env
.env.*
__pycache__
*.pyc
*.pyo
.pytest_cache
.mypy_cache
.ruff_cache
data/
*.db
*.log
.venv
venv
node_modules
```

---

## CI/CD Pipeline

### GitHub Actions

```yaml
# .github/workflows/ci.yml
name: CI/CD

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-asyncio pytest-cov ruff mypy

      - name: Lint
        run: |
          ruff check src/
          ruff format --check src/

      - name: Type check
        run: mypy src/ --ignore-missing-imports

      - name: Test
        run: pytest tests/ -v --cov=src --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v4
        with:
          file: ./coverage.xml

  build:
    needs: test
    runs-on: ubuntu-latest
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'

    steps:
      - uses: actions/checkout@v4

      - name: Log in to Container Registry
        uses: docker/login-action@v3
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Build and push Docker image
        uses: docker/build-push-action@v5
        with:
          context: .
          push: true
          tags: |
            ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:latest
            ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:${{ github.sha }}

  deploy:
    needs: build
    runs-on: ubuntu-latest
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    environment: production

    steps:
      - name: Deploy to server
        uses: appleboy/ssh-action@v1.0.0
        with:
          host: ${{ secrets.DEPLOY_HOST }}
          username: ${{ secrets.DEPLOY_USER }}
          key: ${{ secrets.DEPLOY_KEY }}
          script: |
            cd /app
            docker compose pull
            docker compose up -d
            docker compose exec app alembic upgrade head
```

### Branch Protection

```yaml
# Настроить в GitHub Settings > Branches

main:
  - Require pull request reviews (1+)
  - Require status checks to pass
  - Require branches to be up to date
  - Include administrators

develop:
  - Require status checks to pass
```

---

## Environments

### Development

```bash
# .env.development
DATABASE_URL=sqlite+aiosqlite:///./data/app.db
DEBUG=true
LOG_LEVEL=DEBUG
SECRET_KEY=dev-secret-not-for-production
```

### Staging

```bash
# .env.staging
DATABASE_URL=postgresql+asyncpg://user:pass@staging-db:5432/app
DEBUG=false
LOG_LEVEL=INFO
SECRET_KEY=${STAGING_SECRET_KEY}
```

### Production

```bash
# .env.production (или через Vault/AWS Secrets)
DATABASE_URL=postgresql+asyncpg://user:pass@prod-db:5432/app
DEBUG=false
LOG_LEVEL=WARNING
SECRET_KEY=${PRODUCTION_SECRET_KEY}
SENTRY_DSN=https://...@sentry.io/...
```

---

## Deployment Strategies

### Blue-Green Deployment

```yaml
# docker-compose.blue-green.yml
services:
  app-blue:
    image: myapp:${BLUE_VERSION}
    ports:
      - "8001:8000"

  app-green:
    image: myapp:${GREEN_VERSION}
    ports:
      - "8002:8000"

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
```

```nginx
# nginx.conf — переключение между blue/green
upstream app {
    server app-blue:8000;  # или app-green:8000
}

server {
    listen 80;
    location / {
        proxy_pass http://app;
    }
}
```

### Rolling Update (Docker Swarm / K8s)

```yaml
# docker-compose.yml с deploy config
services:
  app:
    image: myapp:latest
    deploy:
      replicas: 3
      update_config:
        parallelism: 1
        delay: 10s
        failure_action: rollback
      rollback_config:
        parallelism: 1
        delay: 10s
```

---

## Database Migrations on Deploy

### Pre-deploy Migration

```bash
#!/bin/bash
# scripts/deploy.sh

set -e

echo "Running database migrations..."
docker compose exec app alembic upgrade head

echo "Restarting application..."
docker compose up -d --no-deps app

echo "Running health check..."
sleep 5
curl -f http://localhost:8000/api/health || exit 1

echo "Deployment complete!"
```

### Zero-Downtime Migration Pattern

```python
# Для изменений, требующих zero-downtime:

# Step 1: Add new column as nullable
op.add_column("users", sa.Column("new_field", sa.String(255), nullable=True))

# Step 2: Deploy code that writes to both old and new
# (backfill existing data)

# Step 3: Make new column NOT NULL
op.alter_column("users", "new_field", nullable=False)

# Step 4: Deploy code that only uses new column

# Step 5: Drop old column
op.drop_column("users", "old_field")
```

---

## Health Checks

### Endpoint

```python
from fastapi import APIRouter, Response
from sqlalchemy import text

router = APIRouter()


@router.get("/api/health")
async def health_check(session: AsyncSession = Depends(get_session)):
    """Health check endpoint."""
    checks = {
        "status": "healthy",
        "checks": {}
    }

    # Database check
    try:
        await session.execute(text("SELECT 1"))
        checks["checks"]["database"] = "ok"
    except Exception as e:
        checks["checks"]["database"] = f"error: {str(e)}"
        checks["status"] = "unhealthy"

    # Redis check (if used)
    try:
        await redis.ping()
        checks["checks"]["redis"] = "ok"
    except Exception as e:
        checks["checks"]["redis"] = f"error: {str(e)}"
        checks["status"] = "unhealthy"

    status_code = 200 if checks["status"] == "healthy" else 503
    return Response(
        content=json.dumps(checks),
        media_type="application/json",
        status_code=status_code,
    )
```

### Liveness vs Readiness (Kubernetes)

```yaml
# kubernetes/deployment.yaml
spec:
  containers:
    - name: app
      livenessProbe:
        httpGet:
          path: /api/health
          port: 8000
        initialDelaySeconds: 10
        periodSeconds: 30

      readinessProbe:
        httpGet:
          path: /api/health
          port: 8000
        initialDelaySeconds: 5
        periodSeconds: 10
```

---

## Rollback

### Quick Rollback Script

```bash
#!/bin/bash
# scripts/rollback.sh

PREVIOUS_VERSION=$1

if [ -z "$PREVIOUS_VERSION" ]; then
    echo "Usage: ./rollback.sh <version>"
    exit 1
fi

echo "Rolling back to version: $PREVIOUS_VERSION"

# Rollback database (if needed)
docker compose exec app alembic downgrade -1

# Rollback application
docker compose pull myapp:$PREVIOUS_VERSION
docker compose up -d --no-deps app

echo "Rollback complete!"
```

### Database Rollback

```bash
# Откатить последнюю миграцию
alembic downgrade -1

# Откатить до конкретной версии
alembic downgrade abc123

# Показать текущую версию
alembic current
```

---

## Monitoring During Deployment

### Deployment Checklist

```markdown
## Pre-Deployment
- [ ] Backup database
- [ ] Notify team
- [ ] Check monitoring dashboards
- [ ] Prepare rollback plan

## During Deployment
- [ ] Monitor error rates
- [ ] Monitor response times
- [ ] Watch application logs
- [ ] Check health endpoints

## Post-Deployment
- [ ] Smoke tests passed
- [ ] No spike in errors
- [ ] Performance normal
- [ ] Update deployment log
```

### Smoke Tests

```python
# tests/smoke/test_smoke.py
import httpx
import pytest

BASE_URL = "http://localhost:8000"


@pytest.mark.smoke
async def test_health_endpoint():
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


@pytest.mark.smoke
async def test_main_page():
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/")
        assert response.status_code == 200


@pytest.mark.smoke
async def test_api_clients():
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/api/clients")
        assert response.status_code in [200, 401]  # 401 if auth required
```

```bash
# Запуск smoke tests
pytest tests/smoke/ -v -m smoke
```

---

## Secrets in CI/CD

### GitHub Secrets

```yaml
# Использование в workflow
env:
  DATABASE_URL: ${{ secrets.DATABASE_URL }}
  SECRET_KEY: ${{ secrets.SECRET_KEY }}
```

### Vault Integration

```yaml
- name: Import Secrets
  uses: hashicorp/vault-action@v2
  with:
    url: https://vault.example.com
    method: token
    token: ${{ secrets.VAULT_TOKEN }}
    secrets: |
      secret/data/app DATABASE_URL | DATABASE_URL ;
      secret/data/app SECRET_KEY | SECRET_KEY
```

---

## Checklist

### Before Deploy

- [ ] All tests pass
- [ ] Code reviewed and approved
- [ ] Database backup created
- [ ] Rollback plan ready
- [ ] Team notified

### After Deploy

- [ ] Health check passes
- [ ] Smoke tests pass
- [ ] No error spikes
- [ ] Monitoring normal
- [ ] Update changelog

---

## См. также

- [DATABASE_STRATEGY.md](DATABASE_STRATEGY.md) — миграции
- [LOGGING_MONITORING.md](LOGGING_MONITORING.md) — мониторинг
- [SECURITY.md](SECURITY.md) — secrets management
