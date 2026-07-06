#!/bin/bash
set -e

echo "=== Harness Initialization ==="

if [ -f "pyproject.toml" ]; then
  echo "=== Installing dependencies (uv sync) ==="
  uv sync

  echo "=== Lint (uv run ruff check .) ==="
  uv run ruff check .

  echo "=== Tests (uv run pytest) ==="
  uv run pytest
else
  echo "No pyproject.toml found yet."
  echo "feat-001 (Project Setup) has not been completed — see feature_list.json and docs/ARCHITECTURE.md."
fi

echo "=== Verification Complete ==="
echo ""
echo "Next steps:"
echo "1. Read feature_list.json to see current feature state"
echo "2. Pick ONE unfinished feature to work on"
echo "3. Implement only that feature"
echo "4. Re-run verification before claiming done"
