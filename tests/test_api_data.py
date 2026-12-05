"""Export and import of all user data, and import of CLI sessions.json (#21)."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import ExitStack
from pathlib import Path
from typing import Any

import pytest
from conftest import AppFactory
from starlette.testclient import TestClient

from tbweightcalc.api import data as data_module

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


def _empty_export(**items: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "format": "tbweightcalc-export",
        "version": 1,
        "exported_at": "2026-12-01T00:00:00Z",
        "settings": None,
        "bars": [],
        "bodyweight": [],
        "one_rm_entries": [],
        "blocks": [],
    }
    return {**base, **items}


GOOD_ENTRY: dict[str, Any] = {"exercise": "bench press", "entry_date": "2026-11-02", "kind": "tested", "weight": 255}
GOOD_ITEMS: dict[str, Any] = {
    "bars": {"name": "Good Bar", "weight": 30},
    "bodyweight": {"measured_on": "2026-02-02", "weight": 190},
    "one_rm_entries": GOOD_ENTRY,
}
LIST_PATHS = {"bars": "/api/v1/bars", "bodyweight": "/api/v1/bodyweight", "one_rm_entries": "/api/v1/one-rm-entries"}


@pytest.mark.parametrize(
    ("section", "item"),
    [
        ("bars", {"name": "x" * 1000, "weight": 25}),
        ("bars", {"name": "   ", "weight": 25}),
        ("bars", {"name": "Neg", "weight": -5}),
        ("bars", {"name": "Heavy", "weight": 1000}),
        ("bodyweight", {"measured_on": "2026-01-01", "weight": -1}),
        ("bodyweight", {"measured_on": "2026-01-01", "weight": 5000}),
        ("one_rm_entries", {**GOOD_ENTRY, "kind": "evil"}),
        ("one_rm_entries", {**GOOD_ENTRY, "exercise": "curl"}),
        ("one_rm_entries", {**GOOD_ENTRY, "note": "n" * 10000}),
        ("one_rm_entries", {**GOOD_ENTRY, "weight": -10}),
        ("one_rm_entries", {**GOOD_ENTRY, "change_unit": "furlongs"}),
        ("one_rm_entries", {**GOOD_ENTRY, "reps": 500}),
        ("one_rm_entries", {"exercise": "bench press"}),
        ("one_rm_entries", "not an entry"),
    ],
)
def test_invalid_export_items_are_reported_and_skipped(client: TestClient, section: str, item: Any) -> None:
    data = _empty_export(**{section: [item, GOOD_ITEMS[section]]})

    response = client.post(IMPORT, params={"apply": True}, json=data)

    assert response.status_code == 200
    assert response.json()[section] == {"added": 1, "skipped": 0}
    assert len(response.json()["errors"]) == 1
    assert len(client.get(LIST_PATHS[section]).json()) == 1


def _bad_blocks(block: dict[str, Any]) -> list[Any]:
    program: dict[str, Any] = block["program"]
    return [
        {**block, "title": "t" * 5000},
        {**block, "title": "  "},
        {**block, "template_id": "evil"},
        {**block, "template_version": 99},
        {**block, "weeks": [42]},
        {**block, "core_version": "v" * 500},
        {**block, "lifts": [{"exercise": "squat"}]},
        {**block, "lifts": [{"exercise": "curl", "one_rm": 100}]},
        {**block, "lifts": [{"exercise": "squat", "one_rm": 99999}]},
        {**block, "lifts": []},
        {**block, "program": {"junk": True}},
        {**block, "program": {**program, "weeks": [{"number": 1}]}},
        {**block, "program": {**program, "weeks": "nope"}},
        {**block, "program": {**program, "template_id": "evil"}},
        "not a block",
    ]


def test_invalid_export_blocks_are_reported_and_skipped(
    make_app: AppFactory, open_client: Opener, tmp_path: Path
) -> None:
    source = open_client(TestClient(make_app()))
    _fill(source)
    [block] = source.get(EXPORT).json()["blocks"]
    bad = _bad_blocks(block)
    target = open_client(TestClient(make_app(database_path=tmp_path / "target.db")))

    for apply in (False, True):
        response = target.post(IMPORT, params={"apply": apply}, json=_empty_export(blocks=[*bad, block]))
        assert response.status_code == 200
        report = response.json()
        assert report["blocks"] == {"added": 1, "skipped": 0}
        assert len(report["errors"]) == len(bad)
        assert all(e.startswith("Block") for e in report["errors"])

    [saved] = target.get("/api/v1/blocks").json()
    assert target.get(f"/api/v1/blocks/{saved['id']}").status_code == 200


def test_invalid_settings_are_reported_and_skipped(client: TestClient) -> None:
    data = _empty_export(settings={"title_template": "x" * 5000})

    report = client.post(IMPORT, params={"apply": True}, json=data).json()

    assert report["settings"] == "none"
    assert [e.split(":")[0] for e in report["errors"]] == ["Settings"]
    assert client.get("/api/v1/settings").json()["title_template"] != "x" * 5000


@pytest.mark.parametrize(
    "broken", [{"bars": "nope"}, {"blocks": {"a": 1}}, {"bodyweight": None}, {"exported_at": "not a date"}]
)
def test_structurally_broken_exports_are_rejected(client: TestClient, broken: dict[str, Any]) -> None:
    response = client.post(IMPORT, json={**_empty_export(), **broken})

    assert response.status_code == 422
    assert "damaged" in response.text


@pytest.mark.parametrize("version", [0, -1, "1", 1.5, True, None])
def test_bad_export_versions_are_rejected(client: TestClient, version: Any) -> None:
    response = client.post(IMPORT, json={**_empty_export(), "version": version})

    assert response.status_code == 422
    assert "version" in response.json()["detail"].lower()


def test_too_many_items_are_rejected(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(data_module, "MAX_IMPORT_BLOCKS", 2)
    monkeypatch.setattr(data_module, "MAX_IMPORT_ITEMS", 5)
    bars = [{"name": f"Bar {i}", "weight": 20} for i in range(6)]
    sessions = [CLI_SESSIONS["sessions"][0]] * 3

    responses = [
        client.post(IMPORT, json=_empty_export(bars=bars)),
        client.post(IMPORT, json=_empty_export(blocks=[{}] * 3)),
        client.post(IMPORT, json={"sessions": sessions}),
        client.post(IMPORT, json={"sessions": [], "bars": bars}),
    ]

    assert [r.status_code for r in responses] == [422] * 4
    assert all("too many" in r.json()["detail"].lower() for r in responses)


def test_import_body_size_is_capped(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(data_module, "MAX_IMPORT_BYTES", 1000)
    payload = _empty_export(bars=[{"name": f"Bar {i}", "weight": 20} for i in range(100)])

    response = client.post(IMPORT, json=payload)

    assert response.status_code == 413
    assert "too large" in response.json()["detail"].lower()


def test_import_body_size_is_capped_without_content_length(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(data_module, "MAX_IMPORT_BYTES", 1000)
    body = b'{"sessions": [' + b"1," * 1000 + b"1]}"

    def chunks() -> Iterator[bytes]:
        for start in range(0, len(body), 100):
            yield body[start : start + 100]

    response = client.post(IMPORT, content=chunks(), headers={"Content-Type": "application/json"})

    assert response.status_code == 413


@pytest.mark.parametrize("body", [b"{not json", b"[1, 2]", b'"text"', b"", b"\xff\xfe"])
def test_import_rejects_bodies_that_are_not_a_json_object(client: TestClient, body: bytes) -> None:
    response = client.post(IMPORT, content=body, headers={"Content-Type": "application/json"})

    assert response.status_code == 422


def test_cli_import_of_an_existing_block_leaves_no_history(client: TestClient) -> None:
    client.post("/api/v1/blocks", json={"title": "Block A", "start_date": "2026-01-01",
                                        "lifts": [{"exercise": "squat", "one_rm": 300}]})  # fmt: skip
    client.post("/api/v1/one-rm-entries",
                json={"exercise": "squat", "entry_date": "2026-02-01", "kind": "tested", "weight": 320})  # fmt: skip
    before = client.get("/api/v1/one-rm-entries").json()
    sessions = {"sessions": [{"name": "Block A", "created": "2026-01-01",
                              "lifts": [{"exercise": "squat", "one_rm": 300}]}]}  # fmt: skip

    report = client.post(IMPORT, params={"apply": True}, json=sessions).json()

    assert report["blocks"] == {"added": 0, "skipped": 1}
    assert client.get("/api/v1/one-rm-entries").json() == before
    assert len(client.get("/api/v1/blocks").json()) == 1


def test_imported_bar_names_match_case_and_space_insensitively(client: TestClient) -> None:
    client.post("/api/v1/bars", json={"name": "Axle Bar", "weight": 25})
    data = _empty_export(bars=[{"name": "  aXLE BAR ", "weight": 25}])

    report = client.post(IMPORT, params={"apply": True}, json=data).json()

    assert report["bars"] == {"added": 0, "skipped": 1}
    assert client.post("/api/v1/bars", json={"name": " AXLE BAR ", "weight": 25}).status_code == 409
