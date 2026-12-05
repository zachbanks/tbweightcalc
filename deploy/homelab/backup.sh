#!/usr/bin/env bash
# Nightly backup of the tbweightcalc database. Runs on the Docker host from
# launchd (com.zachbanks.tbweightcalc-backup.plist) or cron.
#
# The copy is made inside the running app container with SQLite's online
# backup API (python -m tbweightcalc.api.backup), because the live database
# is in WAL mode. Output: gzipped SQLite files in $TBCALC_BACKUP_DIR; files
# older than $TBCALC_BACKUP_KEEP days are removed.
#
# The launchd job logs to $TBCALC_BACKUP_DIR/backup.log, which launchd opens
# before this script runs: create the directory before loading the job.
set -euo pipefail
export PATH="$PATH:/usr/local/bin:/opt/homebrew/bin"

STACK="${TBCALC_STACK:-$HOME/docker/tbweightcalc}"
DEST="${TBCALC_BACKUP_DIR:-$HOME/backups/tbweightcalc}"
KEEP="${TBCALC_BACKUP_KEEP:-30}"

mkdir -p "$DEST"
stamp="$(date +%Y-%m-%d_%H%M%S)"
tmp="$DEST/.tbweightcalc-$stamp.db.partial"
out="$DEST/tbweightcalc-$stamp.db.gz"
gz_tmp="$DEST/.tbweightcalc-$stamp.db.gz.partial"
# The copy is in WAL mode, so reading it with sqlite3 creates -wal/-shm files.
trap 'rm -f "$tmp" "$tmp-wal" "$tmp-shm" "$gz_tmp"' EXIT

cd "$STACK"
docker compose exec -T app python -m tbweightcalc.api.backup - > "$tmp"

# Check the host copy too: this catches a truncated stream.
if [[ "$(sqlite3 "$tmp" 'PRAGMA integrity_check')" != "ok" ]]; then
  echo "$(date) backup failed integrity check" >&2
  exit 1
fi
blocks="$(sqlite3 "$tmp" 'SELECT count(*) FROM block')"

# Compress to a partial file and rename on success, so a failed gzip (full
# disk) never leaves a truncated .db.gz that looks like a good backup.
gzip -9 -c "$tmp" > "$gz_tmp"
mv "$gz_tmp" "$out"
find "$DEST" -name 'tbweightcalc-*.db.gz' -mtime "+$KEEP" -delete
echo "$(date) ok: $(basename "$out") ($blocks blocks)"
