#!/usr/bin/env bash
# Nightly backup of the tbweightcalc database. Runs on the Docker host from
# launchd (com.zachbanks.tbweightcalc-backup.plist) or cron.
#
# The copy is made inside the running app container with SQLite's online
# backup API (python -m tbweightcalc.api.backup), because the live database
# is in WAL mode. Output: gzipped SQLite files in $TBCALC_BACKUP_DIR; files
# older than $TBCALC_BACKUP_KEEP days are removed.
set -euo pipefail
export PATH="$PATH:/usr/local/bin:/opt/homebrew/bin"

STACK="${TBCALC_STACK:-$HOME/docker/tbweightcalc}"
DEST="${TBCALC_BACKUP_DIR:-$HOME/backups/tbweightcalc}"
KEEP="${TBCALC_BACKUP_KEEP:-30}"

mkdir -p "$DEST"
stamp="$(date +%Y-%m-%d_%H%M%S)"
tmp="$DEST/.tbweightcalc-$stamp.db.partial"
trap 'rm -f "$tmp"' EXIT

cd "$STACK"
docker compose exec -T app python -m tbweightcalc.api.backup - > "$tmp"

# Check the host copy too: this catches a truncated stream.
if [[ "$(sqlite3 "$tmp" 'PRAGMA integrity_check')" != "ok" ]]; then
  echo "$(date) backup failed integrity check" >&2
  exit 1
fi
blocks="$(sqlite3 "$tmp" 'SELECT count(*) FROM block')"

gzip -9 -c "$tmp" > "$DEST/tbweightcalc-$stamp.db.gz"
find "$DEST" -name 'tbweightcalc-*.db.gz' -mtime "+$KEEP" -delete
echo "$(date) ok: tbweightcalc-$stamp.db.gz ($blocks blocks)"
