#!/bin/bash
# Pre-commit validation script
# Run this before committing to ensure code quality
# Usage: ./scripts/validate.sh

set -e

echo "=== Running validation ==="
echo ""

# Step 1: Lint
echo "--- Step 1: Lint (ruff) ---"
if command -v ruff &> /dev/null; then
    ruff check src/
    echo "✓ Lint passed"
else
    echo "⚠ ruff not installed, skipping lint"
fi
echo ""

# Step 2: Type check
echo "--- Step 2: Type Check (mypy) ---"
if command -v mypy &> /dev/null; then
    mypy src/ --ignore-missing-imports
    echo "✓ Type check passed"
else
    echo "⚠ mypy not installed, skipping type check"
fi
echo ""

# Step 3: Tests
echo "--- Step 3: Tests (pytest) ---"
if command -v pytest &> /dev/null; then
    pytest tests/ -v --tb=short
    echo "✓ Tests passed"
else
    echo "⚠ pytest not installed, skipping tests"
fi
echo ""

echo "=== Validation complete ==="