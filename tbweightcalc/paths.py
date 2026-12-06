"""Where tbweightcalc keeps its data (the SQLite database).

Standard library only, so the CLI can use it without loading the API stack.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

DATABASE_NAME = "tbweightcalc.db"
APP_DIR_NAME = "tbweightcalc"
LOCAL_SHARE = Path(".local") / "share"


def _env_path(name: str) -> Path | None:
    value = os.environ.get(name, "").strip()
    return Path(value).expanduser() if value else None


def _legacy_default() -> Path:
    """The default before OS data folders: ~/.local/share/tbweightcalc on every platform."""
    return Path.home() / LOCAL_SHARE / APP_DIR_NAME


def _os_default() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_DIR_NAME
    if sys.platform == "win32":
        return (_env_path("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / APP_DIR_NAME
    return (_env_path("XDG_DATA_HOME") or Path.home() / LOCAL_SHARE) / APP_DIR_NAME


def data_dir(option: str | None = None) -> Path:
    """The data directory: ``option``, then TBCALC_DATA_DIR, then DATA_DIR, then the OS data folder.

    An existing database at the old default (~/.local/share/tbweightcalc) wins over the OS data folder,
    so installs from before OS data folders keep their data. Resolved on each call (never at import),
    so a changed environment or home directory is honoured.
    """
    if option:
        return Path(option).expanduser()
    for name in ("TBCALC_DATA_DIR", "DATA_DIR"):
        path = _env_path(name)
        if path:
            return path
    legacy = _legacy_default()
    if (legacy / DATABASE_NAME).is_file():
        return legacy
    return _os_default()


def database_path(option: str | None = None) -> Path:
    """The SQLite file inside :func:`data_dir`."""
    return data_dir(option) / DATABASE_NAME
