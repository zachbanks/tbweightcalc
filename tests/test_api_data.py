"""Export and import of all user data, and import of CLI sessions.json (#21)."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import ExitStack
from pathlib import Path
from typing import Any

import pytest
from conftest import AppFactory
from starlette.testclient import TestClient

EXPORT = "/api/v1/export"
IMPORT = "/api/v1/import"
TRUSTED_PEER = ("127.0.0.1", 50000)
Opener = Callable[[TestClient], TestClient]


@pytest.fixture
def open_client() -> Iterator[Opener]:
    """Start clients (and their app lifespans) that close when the test ends."""
    with ExitStack() as stack:
        yield stack.enter_context


CLI_SESSIONS: dict[str, Any] = {
    "sessions": [
        {
            "id": "a1b2",
            "name": "Winter Block",
            "created": "2026-01-05",
            "lifts": [
                {"exercise": "squat", "one_rm": 405, "remote_id": None},
                {"exercise": "deadlift", "one_rm": 455, "bar_weight": 25, "bar_label": "Axle Bar"},
            ],
        }
    ],
    "bars": [{"name": "Axle Bar", "weight": 25}],
}


def _fill(client: TestClient) -> None:
    client.post("/api/v1/bars", json={"name": "Trap Bar", "weight": 60})
    client.post("/api/v1/bodyweight", json={"measured_on": "2026-11-01", "weight": 201})
    client.post(
        "/api/v1/one-rm-entries",
        json={"exercise": "bench press", "entry_date": "2026-11-02", "kind": "tested", "weight": 255, "note": "PR"},
    )
    client.put("/api/v1/settings", json={"weight_unit": "pounds_sign", "show_weight_decimals": False,
                                         "bar_indicator": "bar", "title_template": "TB {date}",
                                         "date_format": "%Y-%m-%d"})  # fmt: skip
    client.post("/api/v1/blocks", json={"title": "Fall", "start_date": "2026-11-03",
                                        "lifts": [{"exercise": "squat", "one_rm": 400}]})  # fmt: skip


def _counts(client: TestClient) -> dict[str, int]:
    return {
        "blocks": len(client.get("/api/v1/blocks").json()),
        "bars": len(client.get("/api/v1/bars").json()),
        "bodyweight": len(client.get("/api/v1/bodyweight").json()),
        "one_rm_entries": len(client.get("/api/v1/one-rm-entries").json()),
    }


def test_export_is_versioned_and_complete(client: TestClient) -> None:
    _fill(client)

    data = client.get(EXPORT).json()

    assert data["format"] == "tbweightcalc-export"
    assert data["version"] == 1
    assert [b["name"] for b in data["bars"]] == ["Trap Bar"]
    assert data["bodyweight"] == [{"measured_on": "2026-11-01", "weight": 201}]
    assert data["settings"]["title_template"] == "TB {date}"
    assert data["blocks"][0]["title"] == "Fall"
    assert data["blocks"][0]["program"]["weeks"]
    assert {e["kind"] for e in data["one_rm_entries"]} == {"tested", "block"}


def test_import_into_an_empty_account_restores_everything(
    make_app: AppFactory, open_client: Opener, tmp_path: Path
) -> None:
    source = open_client(TestClient(make_app()))
    _fill(source)
    data = source.get(EXPORT).json()
    target = open_client(TestClient(make_app(database_path=tmp_path / "target.db")))

    preview = target.post(IMPORT, json=data)
    assert preview.json()["applied"] is False
    assert _counts(target) == {"blocks": 0, "bars": 0, "bodyweight": 0, "one_rm_entries": 0}

    result = target.post(IMPORT, params={"apply": True}, json=data).json()

    assert result["applied"] is True
    assert result["blocks"] == {"added": 1, "skipped": 0}
    assert _counts(target) == _counts(source)
    block_id = target.get("/api/v1/blocks").json()[0]["id"]
    assert target.get(f"/api/v1/blocks/{block_id}").json()["program"]["weeks"] == data["blocks"][0]["program"]["weeks"]
    assert target.get("/api/v1/settings").json()["title_template"] == "TB {date}"


def test_import_twice_adds_nothing(client: TestClient) -> None:
    _fill(client)
    data = client.get(EXPORT).json()
    before = _counts(client)

    result = client.post(IMPORT, params={"apply": True}, json=data).json()

    assert _counts(client) == before
    assert all(result[k]["added"] == 0 for k in ("blocks", "bars", "bodyweight", "one_rm_entries"))
    assert result["blocks"]["skipped"] == 1


def test_imported_history_points_at_the_imported_block(
    make_app: AppFactory, open_client: Opener, tmp_path: Path
) -> None:
    source = open_client(TestClient(make_app()))
    _fill(source)
    target = open_client(TestClient(make_app(database_path=tmp_path / "target.db")))

    target.post(IMPORT, params={"apply": True}, json=source.get(EXPORT).json())

    block_id = target.get("/api/v1/blocks").json()[0]["id"]
    from_block = [e for e in target.get("/api/v1/one-rm-entries").json() if e["kind"] == "block"]
    assert [e["block_id"] for e in from_block] == [block_id]


def test_cli_sessions_import_preview_then_apply(client: TestClient) -> None:
    client.post("/api/v1/bars", json={"name": "axle bar", "weight": 25})

    preview = client.post(IMPORT, json=CLI_SESSIONS).json()
    assert preview["source"] == "cli-sessions"
    assert preview["blocks"] == {"added": 1, "skipped": 0}
    assert preview["bars"] == {"added": 0, "skipped": 1}
    assert client.get("/api/v1/blocks").json() == []

    client.post(IMPORT, params={"apply": True}, json=CLI_SESSIONS)

    [block] = client.get("/api/v1/blocks").json()
    assert block["title"] == "Winter Block"
    assert block["start_date"] == "2026-01-05"
    full = client.get(f"/api/v1/blocks/{block['id']}").json()
    assert "Axle Bar" in full["program"]["text"]
    assert client.post(IMPORT, params={"apply": True}, json=CLI_SESSIONS).json()["blocks"]["skipped"] == 1


def test_unknown_files_are_rejected(client: TestClient) -> None:
    response = client.post(IMPORT, json={"hello": "world"})

    assert response.status_code == 422
    assert "tbweightcalc export" in response.text


def test_broken_cli_sessions_are_reported_and_skipped(client: TestClient) -> None:
    bad = {"name": "Bad", "created": "2026-01-01", "lifts": [{"exercise": "curl", "one_rm": 1}]}
    data: dict[str, Any] = {"sessions": [bad, {"name": "No date", "lifts": []}, *CLI_SESSIONS["sessions"]]}

    report = client.post(IMPORT, params={"apply": True}, json=data).json()

    assert report["blocks"] == {"added": 1, "skipped": 0}
    assert [e.split(":")[0] for e in report["errors"]] == ["Session 'Bad'", "Session 'No date'"]


def test_newer_export_versions_are_rejected(client: TestClient) -> None:
    response = client.post(IMPORT, json={"format": "tbweightcalc-export", "version": 99})

    assert response.status_code == 422
    assert "version 99" in response.text


def test_export_holds_only_your_data(make_app: AppFactory, open_client: Opener) -> None:
    app = make_app(auth_mode="tailscale", trusted_proxies="127.0.0.1")
    alice = open_client(TestClient(app, client=TRUSTED_PEER, headers={"Tailscale-User-Login": "alice@example.com"}))
    bob = open_client(TestClient(app, client=TRUSTED_PEER, headers={"Tailscale-User-Login": "bob@example.com"}))
    _fill(alice)

    data = bob.get(EXPORT).json()

    assert data["blocks"] == [] and data["bars"] == [] and data["bodyweight"] == [] and data["one_rm_entries"] == []
