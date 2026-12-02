#!/usr/bin/env bash
# AutoDM — stop the application.
set -euo pipefail
PORT="${AUTODM_PORT:-8124}"
PIDS="$(lsof -ti :$PORT 2>/dev/null || true)"
if [ -z "$PIDS" ]; then
  echo "No AutoDM process listening on port $PORT"
  exit 0
fi
echo "Stopping AutoDM process(es): $PIDS"
echo "$PIDS" | xargs kill 2>/dev/null || true
sleep 1
PIDS="$(lsof -ti :$PORT 2>/dev/null || true)"
if [ -n "$PIDS" ]; then
  echo "Force-stopping…"
  echo "$PIDS" | xargs kill -9 2>/dev/null || true
fi
echo "Stopped."
