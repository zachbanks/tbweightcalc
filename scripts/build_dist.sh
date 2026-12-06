#!/usr/bin/env bash
# Build the wheel and sdist with the web app inside, so `tbcalc serve` serves it (#69).
# Needs pnpm (corepack) and uv. Output: dist/.
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"
bundle="$repo/tbweightcalc/webapp"

echo "==> Building the web app"
(cd "$repo/web" && pnpm install --frozen-lockfile && pnpm build)

echo "==> Copying it into the package ($bundle)"
rm -rf "$bundle"
# Remove the copy when done: a leftover one would be served by a source checkout run without WEB_DIST.
trap 'rm -rf "$bundle"' EXIT
cp -R "$repo/web/dist" "$bundle"

echo "==> Building the wheel and sdist"
rm -rf "$repo/dist"
(cd "$repo" && uv build)

# Fail here, not at install time, when the wheel lost the web app.
wheel="$(ls "$repo"/dist/tbweightcalc-*.whl)"
contents="$(python3 -m zipfile -l "$wheel")"
[[ "$contents" == *"tbweightcalc/webapp/index.html"* ]] \
  || { echo "FAIL: $wheel has no tbweightcalc/webapp/index.html" >&2; exit 1; }
echo "==> Built $(basename "$wheel") with the web app"
