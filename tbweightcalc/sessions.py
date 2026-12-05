from __future__ import annotations

import datetime
import json
import uuid
from pathlib import Path
from typing import Any, Optional

Record = dict[str, Any]


_DEFAULT_SESSIONS_FILE = Path("~/.config/tbcalc/sessions.json").expanduser()


class SessionStore:
    """Persistent storage for saved lift sessions."""

    def __init__(self, path: Path = _DEFAULT_SESSIONS_FILE):
        self.path = path

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"sessions": []}
        with open(self.path) as f:
            data: dict[str, Any] = json.load(f)
            return data

    def _save(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w") as f:
            json.dump(data, f, indent=2)

    def list_sessions(self) -> list[Record]:
        sessions: list[Record] = self._load()["sessions"]
        return sorted(sessions, key=lambda s: s.get("updated") or s["created"], reverse=True)

    def save_session(self, name: str, lifts: list[Record]) -> Record:
        """Save or update a session by name. Returns the saved session dict."""
        data = self._load()
        today = datetime.date.today().isoformat()

        stored: list[Record] = data["sessions"]
        for i, s in enumerate(stored):
            if s["name"].lower() == name.lower():
                updated: Record = {
                    "id": s["id"],
                    "name": s["name"],
                    "created": s["created"],
                    "updated": today,
                    "lifts": lifts,
                }
                stored[i] = updated
                self._save(data)
                return updated

        new_session: Record = {
            "id": str(uuid.uuid4())[:4],
            "name": name,
            "created": today,
            "lifts": lifts,
        }
        stored.append(new_session)
        self._save(data)
        return new_session

    def load_session(self, name_or_id: str) -> Optional[Record]:
        """Find a session by exact name, partial name, 1-based index, or id prefix."""
        sessions = self.list_sessions()
        lower = name_or_id.lower()

        for s in sessions:
            if s["name"].lower() == lower:
                return s

        for s in sessions:
            if lower in s["name"].lower():
                return s

        try:
            idx = int(name_or_id)
            if 1 <= idx <= len(sessions):
                return sessions[idx - 1]
        except ValueError:
            pass

        for s in sessions:
            if s["id"].startswith(name_or_id):
                return s

        return None

    def delete_session(self, name_or_id: str) -> bool:
        """Delete a session. Returns True if found and deleted."""
        data = self._load()
        session = self.load_session(name_or_id)
        if session is None:
            return False
        sessions: list[Record] = data["sessions"]
        data["sessions"] = [s for s in sessions if s["id"] != session["id"]]
        self._save(data)
        return True

    # ------------------------------------------------------------------
    # Custom bar management
    # ------------------------------------------------------------------

    def list_bars(self) -> list[Record]:
        """Return all saved custom bars as [{"name": str, "weight": float}, ...]."""
        bars: list[Record] = self._load().get("bars", [])
        return bars

    def save_bar(self, name: str, weight: float) -> Record:
        """Save or update a custom bar by name. Returns the saved bar dict."""
        data = self._load()
        bars: list[Record] = data.get("bars", [])
        bar: Record = {"name": name, "weight": float(weight)}
        for i, b in enumerate(bars):
            if b["name"].lower() == name.lower():
                bars[i] = bar
                data["bars"] = bars
                self._save(data)
                return bar
        bars.append(bar)
        data["bars"] = bars
        self._save(data)
        return bar

    def delete_bar(self, name: str) -> bool:
        """Delete a custom bar by name (case-insensitive). Returns True if found."""
        data = self._load()
        bars: list[Record] = data.get("bars", [])
        lower = name.lower()
        new_bars = [b for b in bars if b["name"].lower() != lower]
        if len(new_bars) == len(bars):
            return False
        data["bars"] = new_bars
        self._save(data)
        return True

    # ------------------------------------------------------------------
    # Server sync bookkeeping (see tbweightcalc.sync)
    # ------------------------------------------------------------------

    def mark_session_uploaded(self, session_id: str, remote_id: int) -> None:
        """Record the server Block id on a local session."""
        data = self._load()
        sessions: list[Record] = data["sessions"]
        for s in sessions:
            if s["id"] == session_id:
                s["remote_id"] = remote_id
        self._save(data)

    def mark_bar_uploaded(self, name: str, remote_id: int) -> None:
        """Record the server bar id on a local bar (name ignores case)."""
        data = self._load()
        bars: list[Record] = data.get("bars", [])
        for b in bars:
            if b["name"].lower() == name.lower():
                b["remote_id"] = remote_id
        self._save(data)
