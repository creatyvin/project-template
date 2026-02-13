# Python Tooling Guide

> **When to use:** When setting up development tools, running linters, configuring formatters, or troubleshooting tool issues.
> **Trust Level:** 1 — Tooling setup is low-risk and can be auto-approved.

Стандартные инструменты для Python проектов.

---

## Package Management

### uv (Рекомендуется)

Быстрый менеджер пакетов на Rust от Astral (создатели ruff):

```bash
# Установка
curl -LsSf https://astral.sh/uv/install.sh | sh

# Создание виртуального окружения
uv venv

# Установка зависимостей
uv pip install -r requirements.txt

# Добавление пакета
uv pip install fastapi

# Компиляция requirements.txt из requirements.in
uv pip compile requirements.in -o requirements.txt
```

### pip (Стандартный)

```bash
# Установка зависимостей
pip install -r requirements.txt

# Установка в dev режиме
pip install -e .

# Обновление пакета
pip install --upgrade fastapi
```

### poetry (Альтернатива)

```bash
# Инициализация проекта
poetry init

# Добавление зависимости
poetry add fastapi

# Установка всех зависимостей
poetry install
```

---

## Linting & Formatting

### ruff (Рекомендуется)

Быстрый linter + formatter (заменяет flake8, isort, black):

```bash
# Проверка
ruff check src/

# Автоисправление
ruff check src/ --fix

# Форматирование
ruff format src/

# Проверка + форматирование
ruff check src/ --fix && ruff format src/
```

**Конфигурация `pyproject.toml`:**

```toml
[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = [
    "E",      # pycodestyle errors
    "W",      # pycodestyle warnings
    "F",      # Pyflakes
    "I",      # isort
    "B",      # flake8-bugbear
    "C4",     # flake8-comprehensions
    "UP",     # pyupgrade
]
ignore = [
    "E501",   # line too long (handled by formatter)
]

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
```

---

## Type Checking

### mypy

Статическая проверка типов:

```bash
# Базовая проверка
mypy src/

# Строгий режим
mypy src/ --strict

# Игнорировать отсутствующие stubs
mypy src/ --ignore-missing-imports
```

**Конфигурация `pyproject.toml`:**

```toml
[tool.mypy]
python_version = "3.11"
strict = true
ignore_missing_imports = true
disallow_untyped_defs = true
warn_return_any = true
warn_unused_ignores = true

[[tool.mypy.overrides]]
module = "tests.*"
disallow_untyped_defs = false
```

---

## Testing

### pytest

Стандартный фреймворк для тестов:

```bash
# Запустить все тесты
pytest tests/ -v

# Запустить конкретный файл
pytest tests/test_clients.py -v

# Запустить конкретный тест
pytest tests/test_clients.py::test_create_client -v

# С coverage
pytest tests/ --cov=src --cov-report=html

# Показать только failed
pytest tests/ --tb=short

# Параллельное выполнение (требует pytest-xdist)
pytest tests/ -n auto
```

**Конфигурация `pyproject.toml`:**

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]
addopts = "-v --tb=short"
```

### pytest-asyncio

Для async тестов:

```python
import pytest
from unittest.mock import AsyncMock

@pytest.mark.asyncio
async def test_create_client():
    """Test client creation."""
    # Arrange
    repo = AsyncMock()
    repo.create.return_value = Client(id=1, name="Test")
    service = ClientService(repo)

    # Act
    client = await service.create({"name": "Test"})

    # Assert
    assert client.id == 1
    repo.create.assert_called_once()
```

### nox (Multi-version testing)

Автоматизация тестирования на разных версиях Python:

```python
# noxfile.py
import nox

@nox.session(python=["3.10", "3.11", "3.12"])
def tests(session):
    """Run tests on multiple Python versions."""
    session.install("-r", "requirements.txt")
    session.install("pytest", "pytest-asyncio", "pytest-cov")
    session.run("pytest", "tests/", "-v")

@nox.session
def lint(session):
    """Run linting."""
    session.install("ruff")
    session.run("ruff", "check", "src/")
    session.run("ruff", "format", "--check", "src/")

@nox.session
def typecheck(session):
    """Run type checking."""
    session.install("-r", "requirements.txt")
    session.install("mypy")
    session.run("mypy", "src/")
```

```bash
# Запустить все сессии
nox

# Запустить конкретную сессию
nox -s tests

# Запустить на конкретной версии Python
nox -s tests-3.11
```

---

## Pre-commit Hooks

Автоматическая проверка перед коммитом:

**.pre-commit-config.yaml:**

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.4.4
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.10.0
    hooks:
      - id: mypy
        additional_dependencies:
          - pydantic>=2.0
          - sqlalchemy>=2.0
        args: [--ignore-missing-imports]

  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
```

```bash
# Установка hooks
pre-commit install

# Запустить на всех файлах
pre-commit run --all-files

# Обновить hooks до последних версий
pre-commit autoupdate
```

---

## CI/CD Templates

### GitHub Actions

**.github/workflows/ci.yml:**

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.11", "3.12"]

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}

      - name: Install uv
        uses: astral-sh/setup-uv@v2

      - name: Install dependencies
        run: |
          uv venv
          uv pip install -r requirements.txt
          uv pip install pytest pytest-asyncio pytest-cov ruff mypy

      - name: Lint
        run: |
          source .venv/bin/activate
          ruff check src/
          ruff format --check src/

      - name: Type check
        run: |
          source .venv/bin/activate
          mypy src/ --ignore-missing-imports

      - name: Test
        run: |
          source .venv/bin/activate
          pytest tests/ -v --cov=src --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v4
        with:
          file: ./coverage.xml
```

---

## Полезные команды

```bash
# Полная проверка проекта
ruff check src/ --fix && ruff format src/ && mypy src/ && pytest tests/ -v

# Создать requirements.txt из pyproject.toml
pip-compile pyproject.toml -o requirements.txt

# Обновить все зависимости
pip-compile --upgrade pyproject.toml -o requirements.txt

# Проверить outdated пакеты
pip list --outdated

# Очистить кэш
pip cache purge
ruff clean
mypy --cache-dir /dev/null src/
```

---

## См. также

- [DEVELOPMENT_WORKFLOW.md](DEVELOPMENT_WORKFLOW.md) — Git workflow и шаблоны модулей
- [SELF_VALIDATION.md](SELF_VALIDATION.md) — Чеклисты перед коммитом
- [PROJECT_GUIDELINES.md](PROJECT_GUIDELINES.md) — Стандарты кода
