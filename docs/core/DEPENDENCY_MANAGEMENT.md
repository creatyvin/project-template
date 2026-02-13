# Dependency Management

> **When to use:** When adding or updating packages, managing version pins, or evaluating new dependencies.
> **Trust Level:** 2 — AI explains dependency changes; human reviews security-sensitive packages.

Стратегия управления зависимостями для Python проектов.

---

## Version Pinning

### requirements.txt (Production)

```bash
# requirements.txt - pinned versions for reproducibility
fastapi==0.109.0
uvicorn[standard]==0.27.0
sqlalchemy[asyncio]==2.0.25
pydantic==2.5.3
pydantic-settings==2.1.0
alembic==1.13.1
httpx==0.26.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
```

### pyproject.toml (Development)

```toml
[project]
name = "myproject"
version = "1.0.0"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.109.0,<0.110.0",
    "uvicorn[standard]>=0.27.0",
    "sqlalchemy[asyncio]>=2.0.0,<3.0.0",
    "pydantic>=2.5.0,<3.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=4.1.0",
    "ruff>=0.1.0",
    "mypy>=1.8.0",
]
```

### Version Constraints

| Constraint | Meaning | Example |
|------------|---------|---------|
| `==1.2.3` | Exact version | Production deployments |
| `>=1.2.0` | Minimum version | When features needed |
| `>=1.2.0,<2.0.0` | Range | Compatible updates |
| `~=1.2.0` | Compatible release | `>=1.2.0,<1.3.0` |
| `^1.2.0` | Caret (Poetry) | `>=1.2.0,<2.0.0` |

---

## Dependency Files Structure

```
project/
├── requirements.txt          # Production dependencies (pinned)
├── requirements-dev.txt      # Development dependencies
├── requirements-test.txt     # Test dependencies
├── pyproject.toml           # Project metadata + optional deps
└── constraints.txt          # Version constraints for all
```

### requirements-dev.txt

```bash
# Development dependencies
-r requirements.txt

# Linting & formatting
ruff>=0.1.0
mypy>=1.8.0

# Testing
pytest>=8.0.0
pytest-asyncio>=0.23.0
pytest-cov>=4.1.0

# Debugging
ipdb>=0.13.0
```

### constraints.txt

```bash
# constraints.txt - shared constraints
# Use with: pip install -c constraints.txt -r requirements.txt

# Security fixes
cryptography>=41.0.0
urllib3>=2.0.0

# Known compatibility
numpy<2.0.0
```

---

## Updating Dependencies

### Check Outdated

```bash
# List outdated packages
pip list --outdated

# With pip-tools
pip-compile --upgrade --dry-run

# With uv
uv pip compile requirements.in --upgrade --dry-run
```

### Update Strategy

```bash
# 1. Update one package at a time
pip install --upgrade fastapi

# 2. Regenerate requirements.txt
pip freeze > requirements.txt

# 3. Run tests
pytest tests/ -v

# 4. Commit
git commit -am "chore(deps): update fastapi to 0.110.0"
```

### Automated Updates (Dependabot)

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/"
    schedule:
      interval: "weekly"
      day: "monday"
    open-pull-requests-limit: 5
    groups:
      development:
        patterns:
          - "pytest*"
          - "ruff"
          - "mypy"
      production:
        patterns:
          - "*"
        exclude-patterns:
          - "pytest*"
          - "ruff"
          - "mypy"
```

---

## Security Scanning

### pip-audit

```bash
# Install
pip install pip-audit

# Scan
pip-audit

# Scan requirements file
pip-audit -r requirements.txt

# Output JSON for CI
pip-audit --format json --output audit.json
```

### safety

```bash
# Install
pip install safety

# Scan
safety check

# Scan requirements file
safety check -r requirements.txt

# Ignore specific vulnerabilities
safety check --ignore 12345
```

### CI Integration

```yaml
# .github/workflows/security.yml
name: Security Scan

on:
  push:
    branches: [main]
  schedule:
    - cron: "0 0 * * *"  # Daily

jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: |
          pip install pip-audit safety
          pip install -r requirements.txt

      - name: Run pip-audit
        run: pip-audit

      - name: Run safety
        run: safety check
```

---

## License Compliance

### Check Licenses

```bash
# Install
pip install pip-licenses

# List all licenses
pip-licenses

# Output as table
pip-licenses --format=markdown

# Check for specific licenses
pip-licenses --fail-on="GPL"

# Export to CSV
pip-licenses --format=csv --output-file=licenses.csv
```

### License Policy

```python
# scripts/check_licenses.py
import subprocess
import sys

ALLOWED_LICENSES = {
    "MIT",
    "BSD",
    "Apache 2.0",
    "Apache Software License",
    "BSD License",
    "MIT License",
    "PSF",
    "Python Software Foundation License",
    "ISC",
}

FORBIDDEN_LICENSES = {
    "GPL",
    "LGPL",
    "AGPL",
}


def check_licenses():
    result = subprocess.run(
        ["pip-licenses", "--format=json"],
        capture_output=True,
        text=True,
    )
    packages = json.loads(result.stdout)

    violations = []
    for pkg in packages:
        license_name = pkg["License"]
        if any(forbidden in license_name for forbidden in FORBIDDEN_LICENSES):
            violations.append(f"{pkg['Name']}: {license_name}")

    if violations:
        print("License violations found:")
        for v in violations:
            print(f"  - {v}")
        sys.exit(1)

    print("All licenses OK")


if __name__ == "__main__":
    check_licenses()
```

---

## Internal Packages

### Private Package Index

```bash
# pip.conf or requirements.txt
--extra-index-url https://pypi.mycompany.com/simple/
mycompany-utils==1.0.0
```

### Git Dependencies

```bash
# requirements.txt
git+https://github.com/org/private-repo.git@v1.0.0#egg=private-package

# With SSH
git+ssh://git@github.com/org/private-repo.git@v1.0.0#egg=private-package

# Specific branch
git+https://github.com/org/repo.git@feature-branch#egg=package
```

### Local Packages

```bash
# Editable install for development
pip install -e ./libs/shared-utils

# In requirements.txt
-e ./libs/shared-utils
```

---

## pip-tools Workflow

### Setup

```bash
pip install pip-tools
```

### Files

```
requirements.in      # Input: what you want
requirements.txt     # Output: what to install (generated)
```

### Workflow

```bash
# 1. Edit requirements.in
echo "fastapi>=0.109.0" >> requirements.in

# 2. Compile to requirements.txt
pip-compile requirements.in

# 3. Install
pip-sync requirements.txt

# 4. Upgrade all
pip-compile --upgrade requirements.in

# 5. Upgrade specific package
pip-compile --upgrade-package fastapi requirements.in
```

### requirements.in Example

```bash
# requirements.in - human-readable dependencies

# Web framework
fastapi>=0.109.0
uvicorn[standard]

# Database
sqlalchemy[asyncio]>=2.0.0
alembic

# Validation
pydantic>=2.0.0
pydantic-settings

# HTTP client
httpx

# Security
python-jose[cryptography]
passlib[bcrypt]
```

---

## uv (Fast Alternative)

### Basic Usage

```bash
# Install
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create venv
uv venv

# Install dependencies
uv pip install -r requirements.txt

# Compile requirements
uv pip compile requirements.in -o requirements.txt

# Sync (install exact versions)
uv pip sync requirements.txt
```

### Why uv?

- 10-100x faster than pip
- Written in Rust
- Drop-in pip replacement
- Better resolver

---

## Conflict Resolution

### Diagnose Conflicts

```bash
# Show dependency tree
pip install pipdeptree
pipdeptree

# Show conflicts
pipdeptree --warn fail

# Show reverse dependencies
pipdeptree --reverse --packages sqlalchemy
```

### Common Solutions

```python
# 1. Pin to compatible version
sqlalchemy>=2.0.0,<2.1.0

# 2. Use constraints file
# constraints.txt
numpy==1.26.0

# Install with constraints
pip install -c constraints.txt -r requirements.txt

# 3. Override in pyproject.toml
[tool.poetry.dependencies]
numpy = "^1.26.0"

# 4. Exclude transitive dependency
pip install package --no-deps
pip install specific-dependency==version
```

---

## Best Practices

### Do

- Pin exact versions in production
- Use pip-tools or uv for compilation
- Run security scans in CI
- Update dependencies regularly
- Document why specific versions are pinned

### Don't

- Use `pip freeze > requirements.txt` blindly
- Ignore security warnings
- Mix pip and conda
- Install untrusted packages
- Pin to exact versions in libraries

---

## Checklist

### Setup

- [ ] requirements.txt with pinned versions
- [ ] requirements-dev.txt for dev tools
- [ ] pyproject.toml for project metadata
- [ ] pip-tools or uv configured

### Security

- [ ] pip-audit in CI
- [ ] Dependabot enabled
- [ ] License check configured
- [ ] Private packages secured

### Maintenance

- [ ] Weekly/monthly update schedule
- [ ] Changelog for dependency updates
- [ ] Tests run after updates
- [ ] Breaking changes documented

---

## См. также

- [TOOLING.md](TOOLING.md) — uv, pip-tools setup
- [SECURITY.md](SECURITY.md) — vulnerability scanning
- [DEPLOYMENT.md](DEPLOYMENT.md) — Docker dependencies
