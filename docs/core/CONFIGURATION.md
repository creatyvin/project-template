# Configuration Management

> **When to use:** When adding environment variables, implementing feature flags, or managing settings across environments.
> **Trust Level:** 2 — AI explains config changes; human reviews production settings.

Стратегия управления конфигурацией для Python приложений.

---

## Environment Hierarchy

### Development → Staging → Production

```
.env.example    → Шаблон (committed to git)
.env            → Локальная разработка (gitignored)
.env.staging    → Staging окружение
.env.production → Production (или через Vault)
```

### Priority (от низшего к высшему)

1. Default values in code
2. .env file
3. Environment variables
4. Command line arguments

---

## Pydantic Settings

### Basic Configuration

```python
# config.py
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""

    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/app.db",
        description="Database connection URL",
    )

    # Security
    secret_key: str = Field(
        ...,  # Required
        min_length=32,
        description="Secret key for JWT/sessions",
    )

    # API Keys
    anthropic_api_key: Optional[str] = Field(
        default=None,
        description="Anthropic API key for Claude",
    )

    # Feature flags
    debug: bool = Field(
        default=False,
        description="Enable debug mode",
    )

    # Numeric settings
    parse_interval_minutes: int = Field(
        default=30,
        ge=1,
        le=1440,
        description="Message parsing interval",
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Singleton
settings = Settings()
```

### Nested Configuration

```python
from pydantic import BaseModel


class DatabaseConfig(BaseModel):
    url: str
    pool_size: int = 5
    max_overflow: int = 10
    echo: bool = False


class RedisConfig(BaseModel):
    url: str = "redis://localhost:6379"
    max_connections: int = 10


class Settings(BaseSettings):
    database: DatabaseConfig
    redis: RedisConfig

    class Config:
        env_nested_delimiter = "__"


# .env
# DATABASE__URL=postgresql://...
# DATABASE__POOL_SIZE=10
# REDIS__URL=redis://...
```

### Validation

```python
from pydantic import field_validator, model_validator


class Settings(BaseSettings):
    database_url: str
    redis_url: str
    log_level: str = "INFO"

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if v.upper() not in allowed:
            raise ValueError(f"log_level must be one of {allowed}")
        return v.upper()

    @model_validator(mode="after")
    def validate_production(self):
        if not self.debug and "sqlite" in self.database_url:
            raise ValueError("SQLite not allowed in production")
        return self
```

---

## Environment Files

### .env.example (Template)

```bash
# .env.example - Copy to .env and fill in values

# =============================================================================
# Database
# =============================================================================
DATABASE_URL=sqlite+aiosqlite:///./data/app.db
# For PostgreSQL: postgresql+asyncpg://user:pass@localhost:5432/dbname

# =============================================================================
# Security (REQUIRED - generate with: openssl rand -hex 32)
# =============================================================================
SECRET_KEY=

# =============================================================================
# External APIs (Optional)
# =============================================================================
ANTHROPIC_API_KEY=
TELEGRAM_BOT_TOKEN=

# =============================================================================
# Feature Flags
# =============================================================================
DEBUG=false
LOG_LEVEL=INFO

# =============================================================================
# Performance
# =============================================================================
PARSE_INTERVAL_MINUTES=30
WORKER_COUNT=4
```

### .env (Development)

```bash
# Development settings
DATABASE_URL=sqlite+aiosqlite:///./data/app.db
SECRET_KEY=dev-secret-key-not-for-production-use-only
DEBUG=true
LOG_LEVEL=DEBUG
```

### Environment-Specific Loading

```python
import os


def get_env_file() -> str:
    """Get environment file based on APP_ENV."""
    env = os.getenv("APP_ENV", "development")
    env_files = {
        "development": ".env",
        "staging": ".env.staging",
        "production": ".env.production",
        "test": ".env.test",
    }
    return env_files.get(env, ".env")


class Settings(BaseSettings):
    class Config:
        env_file = get_env_file()
```

---

## Feature Flags

### Simple Implementation

```python
from pydantic_settings import BaseSettings


class FeatureFlags(BaseSettings):
    """Feature flags configuration."""

    # Feature toggles
    feature_new_dashboard: bool = False
    feature_ai_analysis: bool = True
    feature_email_integration: bool = False

    # Gradual rollout (percentage)
    feature_new_checkout_percent: int = 0  # 0-100

    class Config:
        env_prefix = "FEATURE_"


features = FeatureFlags()


# Использование
if features.feature_new_dashboard:
    return render_new_dashboard()
else:
    return render_old_dashboard()


# Gradual rollout
import random

def is_feature_enabled_for_user(user_id: int, feature_percent: int) -> bool:
    """Determine if feature is enabled for specific user."""
    # Consistent hashing — same user always gets same result
    return (hash(user_id) % 100) < feature_percent


if is_feature_enabled_for_user(user.id, features.feature_new_checkout_percent):
    return new_checkout_flow()
```

### Feature Flag Service

```python
from dataclasses import dataclass
from typing import Optional
import json


@dataclass
class FeatureFlag:
    name: str
    enabled: bool
    rollout_percentage: int = 100
    allowed_users: list[int] = None
    allowed_groups: list[str] = None


class FeatureFlagService:
    """Centralized feature flag management."""

    def __init__(self, redis_client):
        self.redis = redis_client
        self._cache: dict[str, FeatureFlag] = {}

    async def is_enabled(
        self,
        flag_name: str,
        user_id: Optional[int] = None,
        user_groups: Optional[list[str]] = None,
    ) -> bool:
        flag = await self._get_flag(flag_name)
        if not flag:
            return False

        if not flag.enabled:
            return False

        # Check allowed users
        if flag.allowed_users and user_id:
            if user_id in flag.allowed_users:
                return True

        # Check allowed groups
        if flag.allowed_groups and user_groups:
            if any(g in flag.allowed_groups for g in user_groups):
                return True

        # Rollout percentage
        if user_id and flag.rollout_percentage < 100:
            return (hash(user_id) % 100) < flag.rollout_percentage

        return flag.rollout_percentage == 100

    async def _get_flag(self, name: str) -> Optional[FeatureFlag]:
        if name in self._cache:
            return self._cache[name]

        data = await self.redis.get(f"feature_flag:{name}")
        if data:
            flag = FeatureFlag(**json.loads(data))
            self._cache[name] = flag
            return flag

        return None
```

---

## Secrets Management

### Local Development

```python
# Просто .env файл
SECRET_KEY=dev-secret-key
API_KEY=dev-api-key
```

### Production Options

#### 1. Environment Variables (Basic)

```yaml
# docker-compose.yml
services:
  app:
    environment:
      - SECRET_KEY=${SECRET_KEY}
      - DATABASE_URL=${DATABASE_URL}
```

#### 2. Docker Secrets

```yaml
# docker-compose.yml
services:
  app:
    secrets:
      - db_password
      - api_key

secrets:
  db_password:
    file: ./secrets/db_password.txt
  api_key:
    file: ./secrets/api_key.txt
```

```python
def read_docker_secret(secret_name: str) -> str:
    """Read secret from Docker secrets."""
    secret_path = f"/run/secrets/{secret_name}"
    with open(secret_path) as f:
        return f.read().strip()
```

#### 3. HashiCorp Vault

```python
import hvac


class VaultClient:
    def __init__(self, url: str, token: str):
        self.client = hvac.Client(url=url, token=token)

    def get_secret(self, path: str, key: str) -> str:
        """Get secret from Vault."""
        response = self.client.secrets.kv.v2.read_secret_version(path=path)
        return response["data"]["data"][key]


# Использование
vault = VaultClient(
    url=os.getenv("VAULT_ADDR"),
    token=os.getenv("VAULT_TOKEN"),
)

DATABASE_URL = vault.get_secret("database", "url")
```

#### 4. AWS Secrets Manager

```python
import boto3
import json


def get_aws_secret(secret_name: str) -> dict:
    """Get secret from AWS Secrets Manager."""
    client = boto3.client("secretsmanager")
    response = client.get_secret_value(SecretId=secret_name)
    return json.loads(response["SecretString"])


# Использование
secrets = get_aws_secret("prod/myapp/secrets")
DATABASE_URL = secrets["database_url"]
```

---

## Configuration Hot-Reload

```python
import asyncio
from pathlib import Path
from watchfiles import awatch


class ConfigWatcher:
    """Watch config files and reload on change."""

    def __init__(self, config_path: str, callback):
        self.config_path = Path(config_path)
        self.callback = callback
        self._task = None

    async def start(self):
        self._task = asyncio.create_task(self._watch())

    async def stop(self):
        if self._task:
            self._task.cancel()

    async def _watch(self):
        async for changes in awatch(self.config_path):
            for change_type, path in changes:
                if path.endswith(".yaml") or path.endswith(".yml"):
                    await self.callback(path)


# Использование
async def on_config_change(path: str):
    logger.info(f"Config changed: {path}")
    config_loader.reload()


watcher = ConfigWatcher("config/", on_config_change)
await watcher.start()
```

---

## YAML Configuration

### Loading YAML

```python
import yaml
from pathlib import Path
from typing import Any


class ConfigLoader:
    """Load YAML configuration files."""

    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self._cache: dict[str, Any] = {}
        self._mtimes: dict[str, float] = {}

    def load(self, filename: str, force: bool = False) -> dict:
        """Load config file with caching."""
        path = self.config_dir / filename

        # Check if file changed
        mtime = path.stat().st_mtime
        if not force and filename in self._cache:
            if self._mtimes.get(filename) == mtime:
                return self._cache[filename]

        # Load and cache
        with open(path) as f:
            data = yaml.safe_load(f)

        self._cache[filename] = data
        self._mtimes[filename] = mtime

        return data

    def reload(self):
        """Force reload all configs."""
        self._cache.clear()
        self._mtimes.clear()


config_loader = ConfigLoader()

# Использование
rules = config_loader.load("rules/triggers.yaml")
```

---

## Validation on Startup

```python
from pydantic import ValidationError
import sys


def validate_configuration():
    """Validate all configuration on startup."""
    errors = []

    # Check required env vars
    try:
        settings = Settings()
    except ValidationError as e:
        for error in e.errors():
            errors.append(f"Config error: {error['loc']}: {error['msg']}")

    # Check external services
    if settings.anthropic_api_key:
        try:
            # Quick API check
            anthropic.Client(api_key=settings.anthropic_api_key)
        except Exception as e:
            errors.append(f"Anthropic API key invalid: {e}")

    # Check database connection
    try:
        engine = create_engine(settings.database_url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as e:
        errors.append(f"Database connection failed: {e}")

    if errors:
        print("Configuration validation failed:")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)


# В main.py
if __name__ == "__main__":
    validate_configuration()
    uvicorn.run(app)
```

---

## Configuration Checklist

### Files

- [ ] `.env.example` committed to git
- [ ] `.env` in `.gitignore`
- [ ] Different configs per environment
- [ ] Validation on startup

### Secrets

- [ ] Never commit secrets
- [ ] Use Vault/Secrets Manager in production
- [ ] Rotate secrets regularly
- [ ] Audit secret access

### Feature Flags

- [ ] Default to OFF for new features
- [ ] Gradual rollout capability
- [ ] Easy to toggle without deploy

### Validation

- [ ] Pydantic Settings with types
- [ ] Required vs optional clearly marked
- [ ] Startup validation fails fast

---

## См. также

- [SECURITY.md](SECURITY.md) — secrets management
- [DEPLOYMENT.md](DEPLOYMENT.md) — environment configuration
- [TOOLING.md](TOOLING.md) — environment setup
