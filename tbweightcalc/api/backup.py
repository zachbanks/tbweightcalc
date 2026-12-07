"""Online backup of the SQLite database, safe while the app is running.

    python -m tbweightcalc.api.backup -         # backup to stdout
    python -m tbweightcalc.api.backup out.db    # backup to a file

The database is the one the app uses: ``tbweightcalc.paths.database_path()`` (TBCALC_DATA_DIR or
DATA_DIR, else the OS data folder). Inside the container DATA_DIR=/data.
"""

from __future__ import annotations

import sqlite3
import sys
import tempfile
from pathlib import Path

from tbweightcalc.paths import database_path


def backup_database(source: Path, target: Path) -> None:
    """Copy ``source`` to ``target`` with SQLite's online backup API (consistent under WAL)."""
    src = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
    dst = sqlite3.connect(target)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("Usage: python -m tbweightcalc.api.backup <file | ->", file=sys.stderr)
        return 2
    source = database_path()
    if not source.exists():
        print(f"No database at {source}", file=sys.stderr)
        return 1
    if argv[0] != "-":
        backup_database(source, Path(argv[0]))
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "backup.db"
        backup_database(source, copy)
        sys.stdout.buffer.write(copy.read_bytes())
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
