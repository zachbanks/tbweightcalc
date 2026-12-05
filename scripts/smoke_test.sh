#!/usr/bin/env bash
# Smoke test a running app: health endpoint, calculate endpoint and the web app.
# Usage: scripts/smoke_test.sh [base-url]   (default http://127.0.0.1:8000)
# Waits up to SMOKE_TIMEOUT seconds (default 60) for the app to come up.
set -euo pipefail

base_url="${1:-http://127.0.0.1:8000}"
base_url="${base_url%/}"
timeout="${SMOKE_TIMEOUT:-60}"

fail() {
  echo "FAIL: $*" >&2
  exit 1
}

echo "Waiting for $base_url/api/v1/health ..."
deadline=$((SECONDS + timeout))
until health="$(curl -fsS "$base_url/api/v1/health" 2>/dev/null)"; do
  if ((SECONDS >= deadline)); then
    fail "no healthy response within ${timeout}s"
  fi
  sleep 1
done
[[ "$health" == *'"status":"ok"'* ]] || fail "unexpected health response: $health"
echo "ok   health: $health"

body_file="$(mktemp)"
trap 'rm -f "$body_file"' EXIT
status="$(curl -sS -o "$body_file" -w '%{http_code}' \
  -H 'Content-Type: application/json' \
  -d '{"lifts":[{"exercise":"squat","one_rm":455}]}' \
  "$base_url/api/v1/programs/calculate")"
[[ "$status" == 200 ]] || fail "calculate returned HTTP $status: $(cat "$body_file")"
grep -q 'SQUAT' "$body_file" || fail "calculate response has no SQUAT: $(head -c 500 "$body_file")"
echo "ok   calculate: HTTP 200 with SQUAT"

index="$(curl -fsS "$base_url/")" || fail "web app not served at /"
[[ "$index" == *'<div id="root">'* ]] || fail "/ is not the web app: $(head -c 300 <<<"$index")"
echo "ok   web app served at /"

echo "Smoke test passed."
