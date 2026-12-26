#!/usr/bin/env bash
# Starts PostgreSQL, the API and the dashboard, all inside this folder. Ctrl+C stops all three.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v node >/dev/null || { echo "Install Node.js 22 or newer first: https://nodejs.org"; exit 1; }
export UV_PYTHON_INSTALL_DIR="$PWD/.local/python" UV_CACHE_DIR="$PWD/.local/uv-cache" UV_PROJECT_ENVIRONMENT="$PWD/backend/.venv"
UV="$(command -v uv || true)"
if [ -z "$UV" ]; then
  UV="$PWD/.local/boot/bin/uv"
  [ -x "$UV" ] || { python3 -m venv .local/boot && .local/boot/bin/pip install -q uv; }
fi
"$UV" sync --quiet --project backend --python 3.12
[ -d frontend/node_modules ] || npm ci --prefix frontend --no-fund --no-audit
[ -f .env ] || cp .env.example .env

PIDS=()
stop() { trap - EXIT INT TERM; for p in "${PIDS[@]:-}"; do [ -n "$p" ] && kill "$p" 2>/dev/null || true; done; wait 2>/dev/null || true; }
trap stop EXIT INT TERM

if [ -z "${DATABASE_URL:-}" ] && ! grep -Eq '^DATABASE_URL=.+' .env; then
  backend/.venv/bin/python scripts/localdb.py > .local/db-url & PIDS+=($!)
  for _ in $(seq 60); do grep -q '^postgresql' .local/db-url 2>/dev/null && break; sleep 0.5; done
  DATABASE_URL="$(grep '^postgresql' .local/db-url)" || { echo "The local database did not start"; exit 1; }
  export DATABASE_URL
fi
(cd backend && .venv/bin/alembic upgrade head)
(cd backend && exec .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000) & PIDS+=($!)
(cd frontend && exec node_modules/.bin/next dev --hostname 127.0.0.1 --port 3000) & PIDS+=($!)
echo "ProductOS: http://localhost:3000"
while :; do for p in "${PIDS[@]}"; do kill -0 "$p" 2>/dev/null || exit 1; done; sleep 1; done
