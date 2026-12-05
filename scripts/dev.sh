#!/usr/bin/env bash
# Start the API (http://127.0.0.1:8000) and the web app (http://localhost:5173) together.
# Ctrl-C stops both. The web dev server proxies /api to the API and is reachable
# from other devices on the network (Vite prints the address).
set -euo pipefail
cd "$(dirname "$0")/.."

API_PORT="${API_PORT:-8000}"

uv sync --quiet
[ -d web/node_modules ] || (cd web && pnpm install --frozen-lockfile)

DATA_DIR="${DATA_DIR:-.data}" uv run uvicorn tbweightcalc.api:create_app --factory --reload --reload-dir tbweightcalc \
  --host 127.0.0.1 --port "$API_PORT" &
api_pid=$!
trap 'kill "$api_pid" 2>/dev/null || true' EXIT INT TERM

cd web
TBCALC_API_URL="http://127.0.0.1:$API_PORT" pnpm dev
