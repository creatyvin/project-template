# Security Guidelines

> **When to use:** When implementing authentication, authorization, handling sensitive data, working with passwords, or adding external API integrations.
> **Trust Level:** 3 — All security-related changes require human review.

Стандарты безопасности для Python веб-приложений.

---

## Authentication Patterns

### JWT Tokens (рекомендуется для API)

```python
from datetime import datetime, timedelta
from jose import jwt, JWTError
from pydantic import BaseModel

SECRET_KEY = "your-secret-key"  # Из переменных окружения!
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7


class TokenData(BaseModel):
    user_id: int
    exp: datetime
    token_type: str  # "access" или "refresh"


def create_access_token(user_id: int) -> str:
    """Create short-lived access token."""
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"user_id": user_id, "exp": expire, "token_type": "access"}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(user_id: int) -> str:
    """Create long-lived refresh token."""
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {"user_id": user_id, "exp": expire, "token_type": "refresh"}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str, expected_type: str = "access") -> TokenData:
    """Verify and decode token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("token_type") != expected_type:
            raise ValueError("Invalid token type")
        return TokenData(**payload)
    except JWTError:
        raise ValueError("Invalid token")
```

### Session-Based (для Web UI)

```python
from fastapi import Request, Response
from itsdangerous import URLSafeTimedSerializer

SESSION_SECRET = "your-session-secret"
SESSION_MAX_AGE = 86400  # 24 hours

serializer = URLSafeTimedSerializer(SESSION_SECRET)


def create_session(response: Response, user_id: int) -> None:
    """Set session cookie."""
    session_data = serializer.dumps({"user_id": user_id})
    response.set_cookie(
        key="session",
        value=session_data,
        httponly=True,
        secure=True,  # HTTPS only
        samesite="lax",
        max_age=SESSION_MAX_AGE,
    )


def get_session(request: Request) -> dict | None:
    """Get session from cookie."""
    session_cookie = request.cookies.get("session")
    if not session_cookie:
        return None
    try:
        return serializer.loads(session_cookie, max_age=SESSION_MAX_AGE)
    except Exception:
        return None
```

### OAuth 2.0 / OIDC

```python
from authlib.integrations.starlette_client import OAuth

oauth = OAuth()
oauth.register(
    name="google",
    client_id="...",
    client_secret="...",
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)

# В роуте:
@router.get("/login/google")
async def login_google(request: Request):
    redirect_uri = request.url_for("auth_google_callback")
    return await oauth.google.authorize_redirect(request, redirect_uri)
```

---

## Authorization (RBAC)

### Role-Based Access Control

```python
from enum import Enum
from functools import wraps
from fastapi import HTTPException, Depends

class Role(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    VIEWER = "viewer"


class User(BaseModel):
    id: int
    email: str
    role: Role


def require_role(*allowed_roles: Role):
    """Decorator to require specific roles."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: User = Depends(get_current_user), **kwargs):
            if current_user.role not in allowed_roles:
                raise HTTPException(
                    status_code=403,
                    detail=f"Role {current_user.role} not allowed"
                )
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator


# Использование:
@router.delete("/users/{user_id}")
@require_role(Role.ADMIN)
async def delete_user(user_id: int, current_user: User = Depends(get_current_user)):
    ...
```

### Permission-Based (более гранулярно)

```python
class Permission(str, Enum):
    READ_USERS = "read:users"
    WRITE_USERS = "write:users"
    DELETE_USERS = "delete:users"
    READ_TASKS = "read:tasks"
    WRITE_TASKS = "write:tasks"


ROLE_PERMISSIONS = {
    Role.ADMIN: [Permission.READ_USERS, Permission.WRITE_USERS, Permission.DELETE_USERS, ...],
    Role.MANAGER: [Permission.READ_USERS, Permission.READ_TASKS, Permission.WRITE_TASKS],
    Role.VIEWER: [Permission.READ_USERS, Permission.READ_TASKS],
}


def require_permission(permission: Permission):
    """Check specific permission."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: User = Depends(get_current_user), **kwargs):
            user_permissions = ROLE_PERMISSIONS.get(current_user.role, [])
            if permission not in user_permissions:
                raise HTTPException(status_code=403, detail="Permission denied")
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator
```

---

## OWASP Top 10 Mitigation

### 1. SQL Injection

**Уязвимо:**
```python
# НИКОГДА так не делай!
query = f"SELECT * FROM users WHERE id = {user_id}"
await session.execute(query)
```

**Безопасно:**
```python
# SQLAlchemy ORM — параметризация автоматически
from sqlalchemy import select
result = await session.execute(select(User).where(User.id == user_id))

# Если нужен raw SQL:
from sqlalchemy import text
result = await session.execute(
    text("SELECT * FROM users WHERE id = :user_id"),
    {"user_id": user_id}
)
```

### 2. XSS (Cross-Site Scripting)

**Jinja2 autoescape включен по умолчанию:**
```html
<!-- Безопасно — автоэкранирование -->
<p>{{ user_input }}</p>

<!-- Опасно — только если точно нужен HTML -->
<p>{{ trusted_html | safe }}</p>
```

**Sanitize user input:**
```python
import bleach

def sanitize_html(html: str) -> str:
    """Allow only safe HTML tags."""
    return bleach.clean(
        html,
        tags=["p", "br", "strong", "em", "a"],
        attributes={"a": ["href"]},
    )
```

### 3. CSRF (Cross-Site Request Forgery)

```python
from fastapi_csrf_protect import CsrfProtect
from pydantic import BaseModel

class CsrfSettings(BaseModel):
    secret_key: str = "csrf-secret-key"

@CsrfProtect.load_config
def get_csrf_config():
    return CsrfSettings()

# В форме:
@router.get("/form")
async def form(request: Request, csrf_protect: CsrfProtect = Depends()):
    csrf_token = csrf_protect.generate_csrf()
    return templates.TemplateResponse("form.html", {
        "request": request,
        "csrf_token": csrf_token,
    })

# При отправке:
@router.post("/submit")
async def submit(request: Request, csrf_protect: CsrfProtect = Depends()):
    await csrf_protect.validate_csrf(request)
    ...
```

### 4. Broken Authentication

```python
# Rate limiting для login
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/login")
@limiter.limit("5/minute")  # Максимум 5 попыток в минуту
async def login(request: Request, credentials: LoginRequest):
    ...
```

### 5. Security Misconfiguration

```python
# Безопасные headers
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

app = FastAPI()

# CORS — только разрешённые origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://myapp.com"],  # НЕ "*" в production!
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Security headers middleware
@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
```

---

## Secrets Management

### Development (.env)

```bash
# .env (gitignored!)
DATABASE_URL=sqlite:///./data/app.db
SECRET_KEY=dev-secret-key-not-for-production
ANTHROPIC_API_KEY=sk-ant-...
```

```python
# config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    secret_key: str
    anthropic_api_key: str

    class Config:
        env_file = ".env"

settings = Settings()
```

### Production (Environment Variables)

```yaml
# docker-compose.yml
services:
  app:
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - SECRET_KEY=${SECRET_KEY}
    # Или из файла:
    env_file:
      - .env.production
```

### Vault / AWS Secrets Manager

```python
import boto3

def get_secret(secret_name: str) -> str:
    """Get secret from AWS Secrets Manager."""
    client = boto3.client("secretsmanager")
    response = client.get_secret_value(SecretId=secret_name)
    return response["SecretString"]

# Использование:
DATABASE_URL = get_secret("prod/database/url")
```

### Правила работы с секретами

| Правило | Описание |
|---------|----------|
| **Никогда не коммить** | .env в .gitignore |
| **Ротация** | Менять секреты каждые 90 дней |
| **Минимальные права** | API keys с минимальными permissions |
| **Разные секреты** | Разные ключи для dev/staging/prod |
| **Audit** | Логировать доступ к секретам |

---

## Audit Logging

```python
import logging
from datetime import datetime
from typing import Optional

audit_logger = logging.getLogger("audit")


class AuditLog:
    """Immutable audit log entry."""

    @staticmethod
    def log(
        action: str,
        user_id: Optional[int],
        resource_type: str,
        resource_id: Optional[int],
        details: dict = None,
        ip_address: str = None,
    ):
        """Log an audit event."""
        audit_logger.info(
            "AUDIT",
            extra={
                "timestamp": datetime.utcnow().isoformat(),
                "action": action,
                "user_id": user_id,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "details": details or {},
                "ip_address": ip_address,
            },
        )


# Использование:
AuditLog.log(
    action="DELETE",
    user_id=current_user.id,
    resource_type="client",
    resource_id=client_id,
    details={"reason": "User requested deletion"},
    ip_address=request.client.host,
)
```

---

## Password Hashing

```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password for storing."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a stored password against a provided password."""
    return pwd_context.verify(plain_password, hashed_password)


# Password requirements
def validate_password(password: str) -> bool:
    """Validate password meets requirements."""
    if len(password) < 8:
        return False
    if not any(c.isupper() for c in password):
        return False
    if not any(c.islower() for c in password):
        return False
    if not any(c.isdigit() for c in password):
        return False
    return True
```

---

## Security Checklist

### Development

- [ ] `.env` в `.gitignore`
- [ ] Разные секреты для dev/prod
- [ ] HTTPS даже локально (mkcert)
- [ ] Не использовать real data в dev

### Code Review

- [ ] Нет hardcoded secrets
- [ ] SQL через ORM или параметризацию
- [ ] User input санитизирован
- [ ] Проверка авторизации на каждом endpoint

### Deployment

- [ ] HTTPS only
- [ ] Security headers настроены
- [ ] Rate limiting включен
- [ ] Secrets в Vault / env vars
- [ ] Dependency scanning (pip-audit)

---

## См. также

- [ERROR_HANDLING.md](ERROR_HANDLING.md) — обработка ошибок авторизации
- [LOGGING_MONITORING.md](LOGGING_MONITORING.md) — audit logging
- [CONFIGURATION.md](CONFIGURATION.md) — управление секретами
