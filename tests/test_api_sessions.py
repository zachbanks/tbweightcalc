"""Sessions: offline-ready upsert by client UUID, tombstones and since-sync (#98)."""

from __future__ import annotations

import uuid
from typing import Any

from conftest import AppFactory
from starlette.testclient import TestClient

SESSIONS = "/api/v1/sessions"
ENTRIES = "/api/v1/one-rm-entries"
TRUSTED_PEER = ("127.0.0.1", 50000)


def _squat(**overrides: Any) -> dict[str, Any]:
    lift = {
        "exercise": "squat",
        "set_rep": "(3-5) x 5",
        "weight": 280.0,
        "sets_min": 3,
        "sets_max": 5,
        "sets_done": 4,
        "changed_weight": None,
        "bar": None,
        "bodyweight": None,
        "skipped": False,
        "notes": "",
    }
    return {**lift, **overrides}


def _strength(updated_at: str = "2026-12-14T18:00:00Z", **overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "kind": "strength",
        "started_at": "2026-12-14T17:30:00",
        "ended_at": None,
        "duration_minutes": 55,
        "effort": 7,
        "notes": "Felt strong",
        "block_id": None,
        "week": 1,
        "snapshot": {"lifts": [_squat()]},
        "updated_at": updated_at,
    }
    return {**body, **overrides}


def _put(client: TestClient, session_id: str, body: dict[str, Any], **kwargs: Any) -> Any:
    return client.put(f"{SESSIONS}/{session_id}", json=body, **kwargs)


def test_a_session_is_saved_under_the_client_uuid_with_its_snapshot(client: TestClient) -> None:
    session_id = str(uuid.uuid4())

    response = _put(client, session_id, _strength())

    assert response.status_code == 200
    saved = client.get(f"{SESSIONS}/{session_id}").json()
    assert saved["id"] == session_id
    assert saved["snapshot"] == {"lifts": [_squat()]}
    assert (saved["kind"], saved["started_at"], saved["duration_minutes"], saved["effort"]) == (
        "strength",
        "2026-12-14T17:30:00",
        55,
        7,
    )
    assert saved["deleted_at"] is None
    assert [s["id"] for s in client.get(SESSIONS).json()] == [session_id]


def test_a_newer_write_wins_and_an_older_one_is_ignored(client: TestClient) -> None:
    session_id = str(uuid.uuid4())
    _put(client, session_id, _strength("2026-12-14T18:00:00Z", notes="first"))

    newer = _put(client, session_id, _strength("2026-12-14T18:05:00Z", notes="newer"))
    older = _put(client, session_id, _strength("2026-12-14T18:01:00Z", notes="stale"))

    assert (newer.status_code, older.status_code) == (200, 200)
    assert older.json()["notes"] == "newer"
    assert client.get(f"{SESSIONS}/{session_id}").json()["notes"] == "newer"


def test_updated_at_with_an_offset_is_compared_in_utc(client: TestClient) -> None:
    session_id = str(uuid.uuid4())
    _put(client, session_id, _strength("2026-12-14T18:00:00Z", notes="utc"))

    # 13:30 in New York is 18:30 UTC: newer, so it wins.
    _put(client, session_id, _strength("2026-12-14T13:30:00-05:00", notes="new york"))

    saved = client.get(f"{SESSIONS}/{session_id}").json()
    assert saved["notes"] == "new york"
    assert saved["updated_at"] == "2026-12-14T18:30:00Z"


def test_a_delete_is_a_tombstone_that_beats_a_later_edit(client: TestClient) -> None:
    session_id = str(uuid.uuid4())
    _put(client, session_id, _strength("2026-12-14T18:00:00Z"))

    assert client.delete(f"{SESSIONS}/{session_id}").status_code == 204
    edit = _put(client, session_id, _strength("2030-01-01T00:00:00Z", notes="edited after delete"))

    assert edit.status_code == 200
    assert edit.json()["deleted_at"] is not None
    assert edit.json()["notes"] == "Felt strong"
    assert client.get(f"{SESSIONS}/{session_id}").status_code == 404
    assert client.get(SESSIONS).json() == []


def test_deleting_twice_is_fine_and_a_missing_session_is_not_found(client: TestClient) -> None:
    session_id = str(uuid.uuid4())
    _put(client, session_id, _strength())
    client.delete(f"{SESSIONS}/{session_id}")

    assert client.delete(f"{SESSIONS}/{session_id}").status_code == 204
    assert client.delete(f"{SESSIONS}/{uuid.uuid4()}").status_code == 404


def test_users_see_and_change_only_their_own_sessions(make_app: AppFactory) -> None:
    alice, bob = {"Tailscale-User-Login": "alice@example.com"}, {"Tailscale-User-Login": "bob@example.com"}
    client = TestClient(make_app(auth_mode="tailscale"), client=TRUSTED_PEER)
    with client:
        session_id = str(uuid.uuid4())
        _put(client, session_id, _strength(), headers=alice)

        assert client.get(SESSIONS, headers=bob).json() == []
        assert client.get(f"{SESSIONS}/{session_id}", headers=bob).status_code == 404
        assert _put(client, session_id, _strength("2030-01-01T00:00:00Z"), headers=bob).status_code == 404
        assert client.delete(f"{SESSIONS}/{session_id}", headers=bob).status_code == 404
        assert client.get(f"{SESSIONS}/{session_id}", headers=alice).json()["notes"] == "Felt strong"


def test_since_returns_changes_after_a_sync_point_including_tombstones(client: TestClient) -> None:
    kept, deleted, late = (str(uuid.uuid4()) for _ in range(3))
    _put(client, kept, _strength())
    _put(client, deleted, _strength())
    sync_point = max(s["changed_at"] for s in client.get(SESSIONS).json())

    client.delete(f"{SESSIONS}/{deleted}")
    _put(client, late, _strength())

    changes = client.get(SESSIONS, params={"since": sync_point}).json()
    assert {s["id"]: s["deleted_at"] is not None for s in changes} == {deleted: True, late: False}


def _other(started_at: str, kind: str = "other") -> dict[str, Any]:
    return _strength(kind=kind, started_at=started_at, week=None, snapshot=None)


def test_sessions_filter_by_kind_and_date_range_newest_first(client: TestClient) -> None:
    ids = {name: str(uuid.uuid4()) for name in ("mon", "wed", "fri", "sun")}
    _put(client, ids["mon"], _strength(started_at="2026-12-07T06:00:00"))
    _put(client, ids["wed"], _other("2026-12-09T19:00:00", kind="lss"))
    _put(client, ids["fri"], _strength(started_at="2026-12-11T06:00:00"))
    _put(client, ids["sun"], _other("2026-12-13T23:30:00"))

    def listed(**params: str) -> list[str]:
        names = {v: k for k, v in ids.items()}
        return [names[s["id"]] for s in client.get(SESSIONS, params=params).json()]

    assert listed() == ["sun", "fri", "wed", "mon"]
    assert listed(kind="strength") == ["fri", "mon"]
    assert listed(date_from="2026-12-09", date_to="2026-12-13") == ["sun", "fri", "wed"]
    assert listed(kind="lss", date_to="2026-12-08") == []


def _block(client: TestClient, **headers: str) -> int:
    body = {"title": "B", "lifts": [{"exercise": "squat", "one_rm_input": "400"}]}
    response = client.post("/api/v1/blocks", json=body, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def test_a_session_keeps_its_snapshot_when_its_block_is_deleted(client: TestClient) -> None:
    block_id = _block(client)
    session_id = str(uuid.uuid4())
    _put(client, session_id, _strength(block_id=block_id))
    assert client.get(f"{SESSIONS}/{session_id}").json()["block_id"] == block_id

    client.delete(f"/api/v1/blocks/{block_id}")

    saved = client.get(f"{SESSIONS}/{session_id}").json()
    assert (saved["block_id"], saved["week"], saved["snapshot"]) == (None, 1, {"lifts": [_squat()]})


def test_another_users_block_is_never_linked(make_app: AppFactory) -> None:
    alice, bob = {"Tailscale-User-Login": "alice@example.com"}, {"Tailscale-User-Login": "bob@example.com"}
    client = TestClient(make_app(auth_mode="tailscale"), client=TRUSTED_PEER)
    with client:
        alices_block = _block(client, **alice)
        session_id = str(uuid.uuid4())

        saved = _put(client, session_id, _strength(block_id=alices_block), headers=bob).json()

        assert saved["block_id"] is None


def test_a_weight_change_never_adds_a_1rm_entry(client: TestClient) -> None:
    block_id = _block(client)
    before = client.get(ENTRIES).json()
    assert len(before) == 1  # the Block's own 1RM

    _put(client, str(uuid.uuid4()), _strength(block_id=block_id, snapshot={"lifts": [_squat(changed_weight=300)]}))

    assert client.get(ENTRIES).json() == before


def test_a_session_is_validated(client: TestClient) -> None:
    def status_of(**overrides: Any) -> int:
        return _put(client, str(uuid.uuid4()), _strength(**overrides)).status_code

    assert status_of(snapshot={"lifts": [_squat(sets_done=6)]}) == 422
    assert status_of(snapshot={"lifts": [_squat(sets_min=6)]}) == 422
    assert status_of(effort=11) == 422
    assert status_of(kind="yoga") == 422
    assert status_of(snapshot=None) == 422
    assert status_of(kind="lss") == 422  # only Strength Sessions have a snapshot and a Week
    assert client.put(f"{SESSIONS}/not-a-uuid", json=_strength()).status_code == 422
