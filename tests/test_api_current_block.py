"""The Current Block and its Current Week (#82)."""

from __future__ import annotations

import logging
from typing import Any

import pytest
from starlette.testclient import TestClient

from tbweightcalc.api.log_config import context_of

BLOCKS = "/api/v1/blocks"
CURRENT = f"{BLOCKS}/current"


def _save(client: TestClient, title: str = "Block 1", start: str = "2026-12-07", **extra: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "title": title,
        "start_date": start,
        "lifts": [{"exercise": "squat", "one_rm_input": "315x5"}],
        **extra,
    }
    response = client.post(BLOCKS, json=body)
    assert response.status_code == 201
    return response.json()


def test_no_blocks_means_no_current_block(client: TestClient) -> None:
    response = client.get(CURRENT)

    assert response.status_code == 200
    assert response.json() is None


def test_a_saved_block_becomes_current_at_its_first_week(client: TestClient) -> None:
    _save(client, "Old")
    new = _save(client, "New")

    current = client.get(CURRENT).json()

    assert current["id"] == new["id"]
    assert current["is_current"] is True
    assert current["current_week"] is None
    assert new["is_current"] is True


def test_only_one_block_is_current(client: TestClient) -> None:
    old = _save(client, "Old")
    _save(client, "New")

    listed = {b["title"]: b["is_current"] for b in client.get(BLOCKS).json()}

    assert listed == {"New": True, "Old": False}
    assert client.get(f"{BLOCKS}/{old['id']}").json()["is_current"] is False


def test_make_current_moves_the_flag(client: TestClient) -> None:
    old = _save(client, "Old")
    new = _save(client, "New")

    response = client.put(f"{BLOCKS}/{old['id']}/current")

    assert response.status_code == 204
    assert client.get(CURRENT).json()["id"] == old["id"]
    assert client.get(f"{BLOCKS}/{new['id']}").json()["is_current"] is False


def test_make_current_on_a_missing_block_is_404(client: TestClient) -> None:
    assert client.put(f"{BLOCKS}/999/current").status_code == 404


def test_deleting_the_current_block_falls_back_to_the_latest_start_date(client: TestClient) -> None:
    _save(client, "Early", "2026-01-05")
    late = _save(client, "Late", "2026-06-01")
    middle = _save(client, "Middle", "2026-03-02")
    assert client.get(CURRENT).json()["id"] == middle["id"]

    client.delete(f"{BLOCKS}/{middle['id']}")
    current = client.get(CURRENT).json()

    assert current["id"] == late["id"]
    assert current["is_current"] is False  # a fallback, not a flagged Block


def test_set_the_current_week(client: TestClient) -> None:
    block = _save(client)

    response = client.put(f"{BLOCKS}/{block['id']}/week", json={"week": 3})

    assert response.status_code == 204
    assert client.get(CURRENT).json()["current_week"] == 3
    assert client.get(f"{BLOCKS}/{block['id']}").json()["current_week"] == 3


def test_each_block_keeps_its_own_week(client: TestClient) -> None:
    old = _save(client, "Old")
    new = _save(client, "New")
    client.put(f"{BLOCKS}/{old['id']}/week", json={"week": 5})
    client.put(f"{BLOCKS}/{new['id']}/week", json={"week": 2})

    client.put(f"{BLOCKS}/{old['id']}/current")

    assert client.get(CURRENT).json()["current_week"] == 5


@pytest.mark.parametrize("week", [0, 7, -1])
def test_a_week_outside_the_template_is_rejected(client: TestClient, week: int) -> None:
    block = _save(client)

    assert client.put(f"{BLOCKS}/{block['id']}/week", json={"week": week}).status_code == 422


def test_a_week_outside_a_partial_block_is_rejected(client: TestClient) -> None:
    block = _save(client, weeks=[2, 4])

    assert client.put(f"{BLOCKS}/{block['id']}/week", json={"week": 3}).status_code == 422
    assert client.put(f"{BLOCKS}/{block['id']}/week", json={"week": 4}).status_code == 204


def test_set_week_on_a_missing_block_is_404(client: TestClient) -> None:
    assert client.put(f"{BLOCKS}/999/week", json={"week": 1}).status_code == 404


def test_import_does_not_change_the_current_block(client: TestClient) -> None:
    restored = _save(client, "Restored")
    exported = client.get("/api/v1/export").json()
    client.delete(f"{BLOCKS}/{restored['id']}")
    kept = _save(client, "Kept")

    response = client.post("/api/v1/import", params={"apply": True}, json=exported)

    assert response.json()["blocks"] == {"added": 1, "skipped": 0}
    assert client.get(CURRENT).json()["id"] == kept["id"]
    flagged = [b["title"] for b in client.get(BLOCKS).json() if b["is_current"]]
    assert flagged == ["Kept"]


def test_current_block_events_are_logged_with_ids_only(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="tbweightcalc"):
        block = _save(client, "Secret Title")
        client.put(f"{BLOCKS}/{block['id']}/current")
        client.put(f"{BLOCKS}/{block['id']}/week", json={"week": 2})

    events = {r.getMessage(): r.__dict__ for r in caplog.records}
    assert events["block.created"]["block_id"] == block["id"]
    assert events["block.made_current"]["block_id"] == block["id"]
    assert events["block.week_set"]["week"] == 2
    for record in caplog.records:
        flat = f"{record.getMessage()} {context_of(record)}"
        assert "Secret Title" not in flat
        assert "315" not in flat and "368" not in flat  # no 1RM or input weight
