"""Where tbweightcalc keeps its data (the SQLite database).

Standard library only, so the CLI can use it without loading the API stack.
"""

from __future__ import annotations

import os
from pathlib import Path

DATABASE_NAME = "tbweightcalc.db"
APP_DIR_NAME = "tbweightcalc"
LOCAL_SHARE = Path(".local") / "share"


def data_dir() -> Path:
    """DATA_DIR, else ~/.local/share/tbweightcalc. Resolved on each call (never at import)."""
    value = os.environ.get("DATA_DIR", "").strip()
    return Path(value).expanduser() if value else Path.home() / LOCAL_SHARE / APP_DIR_NAME


def database_path() -> Path:
    """The SQLite file inside :func:`data_dir`."""
    return data_dir() / DATABASE_NAME
