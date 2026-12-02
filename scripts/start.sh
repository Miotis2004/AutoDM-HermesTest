#!/usr/bin/env bash
# AutoDM — start the production application.
# Serves the compiled Angular app from the FastAPI backend on 127.0.0.1:8124.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/backend"

if [ ! -d .venv ]; then
  echo "Creating backend virtual environment…"
  uv venv --python 3.12
  uv pip install --python .venv/bin/python fastapi uvicorn pydantic sqlalchemy alembic pytest httpx python-multipart jsonschema
fi

if [ ! -d "$ROOT/frontend/node_modules" ]; then
  echo "Installing frontend dependencies…"
  (cd "$ROOT/frontend" && npm install)
fi

if [ ! -d "$ROOT/frontend/dist/frontend/browser" ]; then
  echo "Building frontend…"
  (cd "$ROOT/frontend" && npx ng build)
fi

echo "Starting AutoDM on http://127.0.0.1:8124 …"
exec uv run uvicorn autodm.api.main:app --host 127.0.0.1 --port 8124
