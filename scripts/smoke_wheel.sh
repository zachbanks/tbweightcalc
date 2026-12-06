#!/usr/bin/env bash
# Smoke test an installed wheel: install it in a clean environment, run
# `tbcalc serve`, and check it from outside the process (#69).
# Usage: scripts/smoke_wheel.sh [path/to/tbweightcalc-*.whl]   (default: the newest in dist/)
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"
wheel="${1:-$(ls -t "$repo"/dist/tbweightcalc-*.whl 2>/dev/null | head -n 1)}"
[[ -f "$wheel" ]] || { echo "FAIL: no wheel found; run scripts/build_dist.sh first" >&2; exit 1; }

work="$(mktemp -d)"
server_pid=""
cleanup() {
  local status=$?
  if [[ -n "$server_pid" ]]; then
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
  fi
  rm -rf "$work"
  exit "$status"
}
trap cleanup EXIT

fail() {
  echo "FAIL: $*" >&2
  [[ -f "$work/serve.log" ]] && sed 's/^/  serve: /' "$work/serve.log" >&2
  exit 1
}

# Wait for health, failing at once if the server process exits.
wait_healthy() {
  local url="$1" deadline=$((SECONDS + ${SMOKE_TIMEOUT:-30}))
  until curl -fsS "$url/api/v1/health" >/dev/null 2>&1; do
    kill -0 "$server_pid" 2>/dev/null || fail "tbcalc serve exited"
    ((SECONDS < deadline)) || fail "no healthy response from $url"
    sleep 0.5
  done
}

free_port() {
  python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'
}

echo "Installing $(basename "$wheel") in a clean environment ..."
uv venv --quiet "$work/venv"
uv pip install --quiet --python "$work/venv/bin/python" "$wheel"
tbcalc="$work/venv/bin/tbcalc"

# Run 1: defaults (loopback), with a temporary data directory.
port="$(free_port)"
data="$work/data"
TBCALC_DATA_DIR="$data" AUTH_MODE=single "$tbcalc" serve --port "$port" >"$work/serve.log" 2>&1 &
server_pid=$!
wait_healthy "http://127.0.0.1:$port"
"$repo/scripts/smoke_test.sh" "http://127.0.0.1:$port" || fail "smoke test failed"
grep -q "running at http://127.0.0.1:$port" "$work/serve.log" || fail "startup did not print the loopback URL"
grep -qF "Data directory: $data" "$work/serve.log" || fail "startup did not print the data directory"
[[ -f "$data/tbweightcalc.db" ]] || fail "no database in the data directory"
grep -q "open to your network" "$work/serve.log" && fail "loopback run printed the network warning"
echo "ok   loopback default, data directory, no network warning"
kill "$server_pid" 2>/dev/null || true
wait "$server_pid" 2>/dev/null || true
server_pid=""

# Run 2: open to the network prints the warning.
port="$(free_port)"
TBCALC_DATA_DIR="$data" AUTH_MODE=single "$tbcalc" serve --host 0.0.0.0 --port "$port" >"$work/serve.log" 2>&1 &
server_pid=$!
wait_healthy "http://127.0.0.1:$port"
grep -q "open to your network" "$work/serve.log" || fail "network run did not print the warning"
echo "ok   --host 0.0.0.0 prints the network warning"
echo "PASS: installed wheel works"
