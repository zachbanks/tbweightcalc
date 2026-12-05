"""Online SQLite backup of the app database (python -m tbweightcalc.api.backup)."""

from __future__ import annotations

import sqlite3
import subprocess
import sys
from pathlib import Path

from tbweightcalc.api.backup import backup_database


def _make_db(path: Path) -> None:
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE block (id INTEGER PRIMARY KEY, title TEXT)")
        db.execute("INSERT INTO block (title) VALUES ('Winter')")


def test_backup_copies_the_database_while_it_is_open(tmp_path: Path) -> None:
    source = tmp_path / "tbweightcalc.db"
    _make_db(source)
    live = sqlite3.connect(source)  # the app keeps a connection open
    live.execute("INSERT INTO block (title) VALUES ('Spring')")
    live.commit()

    target = tmp_path / "copy.db"
    backup_database(source, target)
    live.close()

    with sqlite3.connect(target) as copy:
        assert copy.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert copy.execute("SELECT count(*) FROM block").fetchone() == (2,)


def test_command_writes_the_backup_to_stdout(tmp_path: Path) -> None:
    _make_db(tmp_path / "tbweightcalc.db")

    result = subprocess.run(
        [sys.executable, "-m", "tbweightcalc.api.backup", "-"],
        env={"DATA_DIR": str(tmp_path), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        check=True,
    )

    assert result.stdout.startswith(b"SQLite format 3\x00")


def test_command_fails_clearly_without_a_database(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "tbweightcalc.api.backup", "-"],
        env={"DATA_DIR": str(tmp_path), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert "No database" in result.stderr
