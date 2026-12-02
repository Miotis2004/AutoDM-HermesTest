#!/usr/bin/env bash
# AutoDM — run backend + frontend tests.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=== Backend tests ==="
(cd "$ROOT/backend" && uv run pytest -q)

echo "=== Frontend tests ==="
(cd "$ROOT/frontend" && npx ng test --watch=false --no-progress)
