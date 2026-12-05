"""Send saved Blocks (the CLI's sessions) and named bars to the API.

A local session counts as on the server when a server Block has the same
fingerprint: title (case and outer spaces ignored), start date, and each
lift's exercise and 1RM, in order. The server id goes on the local record
after an upload, but the fingerprint decides, so nothing is uploaded twice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .remote import ApiClient, ApiError, ApiUnreachable
from .sessions import SessionStore

Fingerprint = tuple[str, str, tuple[tuple[str, float], ...]]

OFFLINE_NOTE = "[Server not reachable. Saved on this computer only. Run 'tbcalc sync' later.]"
_LIFT_FIELDS = ("exercise", "one_rm", "body_weight", "bar_weight", "bar_label")


def _fingerprint(title: str, start_date: str, lifts: list[dict[str, Any]]) -> Fingerprint:
    return (
        title.strip().casefold(),
        start_date,
        tuple((str(lift["exercise"]), float(lift["one_rm"])) for lift in lifts),
    )


def session_fingerprint(session: dict[str, Any]) -> Fingerprint:
    return _fingerprint(session["name"], session["created"], session["lifts"])


def block_fingerprint(block: dict[str, Any]) -> Fingerprint:
    """Fingerprint of a server Block summary (GET /blocks)."""
    return _fingerprint(block["title"], block["start_date"], block["lifts"])


def block_payload(session: dict[str, Any]) -> dict[str, Any]:
    """POST /blocks body for a local session. All weeks; the start date is the day it was made."""
    lifts = [{key: lift[key] for key in _LIFT_FIELDS if lift.get(key) is not None} for lift in session["lifts"]]
    return {"title": session["name"], "start_date": session["created"], "lifts": lifts}


def _remote_blocks(api: ApiClient) -> dict[Fingerprint, int]:
    return {block_fingerprint(block): int(block["id"]) for block in api.list_blocks()}


def _remote_bars(api: ApiClient) -> dict[str, dict[str, Any]]:
    return {str(bar["name"]).casefold(): bar for bar in api.list_bars()}


class ServerLink:
    """Saves to the server when an API URL is set and the server answers.

    The health check runs once, at the first save. Each push returns one line
    for the user, or "" when no API URL is set.
    """

    def __init__(self, api: ApiClient | None) -> None:
        self.api = api
        self._online: bool | None = None

    def online(self) -> bool:
        if self.api is None:
            return False
        if self._online is None:
            self._online = self.api.is_reachable()
        return self._online

    def push_session(self, store: SessionStore, session: dict[str, Any]) -> str:
        if self.api is None:
            return ""
        if not self.online():
            return OFFLINE_NOTE
        try:
            remote_id = _remote_blocks(self.api).get(session_fingerprint(session))
            if remote_id is not None:
                store.mark_session_uploaded(session["id"], remote_id)
                return f"[Already on the server as Block {remote_id}]"
            block = self.api.create_block(block_payload(session))
        except ApiUnreachable:
            return OFFLINE_NOTE
        except ApiError as err:
            return f"[Server did not save it: {err.reason}. Saved on this computer only.]"
        store.mark_session_uploaded(session["id"], int(block["id"]))
        return f"[Also saved to the server as Block {block['id']}]"

    def push_bar(self, store: SessionStore, bar: dict[str, Any]) -> str:
        if self.api is None:
            return ""
        if not self.online():
            return OFFLINE_NOTE
        name, weight = str(bar["name"]), float(bar["weight"])
        try:
            existing = _remote_bars(self.api).get(name.casefold())
            if existing is None:
                saved = self.api.create_bar(name, weight)
            else:
                saved = self.api.update_bar(int(existing["id"]), name, weight)
        except ApiUnreachable:
            return OFFLINE_NOTE
        except ApiError as err:
            return f"[Server did not save the bar: {err.reason}. Saved on this computer only.]"
        store.mark_bar_uploaded(name, int(saved["id"]))
        return f"[Also saved bar '{name}' to the server]"


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


@dataclass
class SyncReport:
    uploaded_blocks: int = 0
    uploaded_bars: int = 0
    skipped: int = 0
    failures: list[str] = field(default_factory=list[str])

    def lines(self) -> list[str]:
        lines = [f"Uploaded {_plural(self.uploaded_blocks, 'Block')} and {_plural(self.uploaded_bars, 'bar')}."]
        if self.skipped:
            lines.append(f"Skipped {self.skipped} already on the server.")
        if self.failures:
            lines.append(f"Failed {len(self.failures)}:")
            lines.extend(f"  {failure}" for failure in self.failures)
        return lines


def sync(store: SessionStore, api: ApiClient) -> SyncReport:
    """Upload local bars and sessions that are not on the server. Raises ApiUnreachable if it does not answer."""
    if not api.is_reachable():
        raise ApiUnreachable(f"No answer from {api.base_url}")
    report = SyncReport()

    remote_bars = _remote_bars(api)
    for bar in store.list_bars():
        name = str(bar["name"])
        existing = remote_bars.get(name.casefold())
        try:
            if existing is None:
                existing = api.create_bar(name, float(bar["weight"]))
                remote_bars[name.casefold()] = existing
                report.uploaded_bars += 1
            else:
                report.skipped += 1
        except (ApiError, ApiUnreachable) as err:
            report.failures.append(f"Bar '{name}': {_reason(err)}")
            continue
        store.mark_bar_uploaded(name, int(existing["id"]))

    remote_blocks = _remote_blocks(api)
    for session in reversed(store.list_sessions()):  # oldest first
        fingerprint = session_fingerprint(session)
        remote_id = remote_blocks.get(fingerprint)
        try:
            if remote_id is None:
                remote_id = int(api.create_block(block_payload(session))["id"])
                remote_blocks[fingerprint] = remote_id
                report.uploaded_blocks += 1
            else:
                report.skipped += 1
        except (ApiError, ApiUnreachable) as err:
            report.failures.append(f"Block '{session['name']}': {_reason(err)}")
            continue
        store.mark_session_uploaded(session["id"], remote_id)
    return report


def _reason(err: ApiError | ApiUnreachable) -> str:
    return err.reason if isinstance(err, ApiError) else f"server not reachable ({err})"
