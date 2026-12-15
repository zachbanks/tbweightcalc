"""Block start and end dates, and Finish Block (#97)."""

from __future__ import annotations

from datetime import date
from typing import Any

from starlette.testclient import TestClient

BLOCKS = "/api/v1/blocks"
SQUAT = [{"exercise": "squat", "one_rm_input": "315x5"}]


def _save(client: TestClient, **fields: Any) -> dict[str, Any]:
    response = client.post(BLOCKS, json={"lifts": SQUAT, **fields})
    assert response.status_code == 201, response.text
    return response.json()


def test_a_null_start_date_saves_a_block_that_is_not_started(client: TestClient) -> None:
    block = _save(client, title="Later", start_date=None)

    assert block["start_date"] is None
    assert client.get(f"{BLOCKS}/{block['id']}").json()["start_date"] is None


def test_an_omitted_start_date_still_means_today(client: TestClient) -> None:
    block = _save(client, title="Now")

    assert block["start_date"] == date.today().isoformat()


def test_a_block_not_started_sorts_by_its_created_date(client: TestClient) -> None:
    _save(client, title="Older", start_date="2026-01-05")
    _save(client, title="Planned", start_date=None)
    _save(client, title="Oldest", start_date="2025-06-01")

    titles = [b["title"] for b in client.get(BLOCKS).json()]

    assert titles == ["Planned", "Older", "Oldest"]


def test_the_current_block_fallback_uses_the_created_date_for_a_block_not_started(client: TestClient) -> None:
    planned = _save(client, title="Planned", start_date=None)
    _save(client, title="Older", start_date="2026-01-05")
    client.delete(f"{BLOCKS}/{_save(client, title='Gone', start_date='2025-01-01')['id']}")  # leaves no flag

    assert client.get(f"{BLOCKS}/current").json()["id"] == planned["id"]


def test_a_block_not_started_is_named_for_the_year_it_was_made(client: TestClient) -> None:
    settings = client.get("/api/v1/settings").json()
    assert client.put("/api/v1/settings", json={**settings, "title_template": "TB{year}-{n}"}).status_code == 200

    block = _save(client, start_date=None)

    assert block["title"] == f"TB{date.today().year}-01"


def _set_dates(client: TestClient, block_id: int, **dates: str | None) -> Any:
    return client.put(f"{BLOCKS}/{block_id}/dates", json=dates)


def test_a_blocks_start_and_end_dates_can_be_edited(client: TestClient) -> None:
    block = _save(client, title="B", start_date=None)

    response = _set_dates(client, block["id"], start_date="2026-01-05", end_date="2026-02-16")

    assert response.status_code == 204
    saved = client.get(f"{BLOCKS}/{block['id']}").json()
    assert (saved["start_date"], saved["end_date"]) == ("2026-01-05", "2026-02-16")
    listed = client.get(BLOCKS).json()[0]
    assert (listed["start_date"], listed["end_date"]) == ("2026-01-05", "2026-02-16")


def test_the_start_date_can_be_cleared(client: TestClient) -> None:
    block = _save(client, title="B", start_date="2026-01-05")

    assert _set_dates(client, block["id"], start_date=None, end_date=None).status_code == 204

    assert client.get(f"{BLOCKS}/{block['id']}").json()["start_date"] is None


def test_an_end_date_before_the_start_date_is_rejected(client: TestClient) -> None:
    block = _save(client, title="B", start_date="2026-02-01")

    response = _set_dates(client, block["id"], start_date="2026-02-01", end_date="2026-01-31")

    assert response.status_code == 422
    assert client.get(f"{BLOCKS}/{block['id']}").json()["end_date"] is None


def test_dates_of_a_missing_block_are_not_found(client: TestClient) -> None:
    assert _set_dates(client, 999, start_date=None, end_date=None).status_code == 404


def test_making_another_block_current_leaves_dates_alone(client: TestClient) -> None:
    old = _save(client, title="Old", start_date="2026-01-05")
    _save(client, title="New", start_date="2026-03-01")

    client.put(f"{BLOCKS}/{old['id']}/current")

    listed = {b["title"]: (b["start_date"], b["end_date"]) for b in client.get(BLOCKS).json()}
    assert listed == {"Old": ("2026-01-05", None), "New": ("2026-03-01", None)}


def test_block_dates_round_trip_through_export_and_import(client: TestClient) -> None:
    planned = _save(client, title="Planned", start_date=None)
    done = _save(client, title="Done", start_date="2026-01-05")
    _set_dates(client, done["id"], start_date="2026-01-05", end_date="2026-02-16")
    data = client.get("/api/v1/export").json()
    for block in (planned, done):
        client.delete(f"{BLOCKS}/{block['id']}")

    first = client.post("/api/v1/import", params={"apply": True}, json=data).json()
    again = client.post("/api/v1/import", params={"apply": True}, json=data).json()

    assert (first["blocks"]["added"], again["blocks"]["skipped"]) == (2, 2)
    listed = {b["title"]: (b["start_date"], b["end_date"]) for b in client.get(BLOCKS).json()}
    assert listed == {"Planned": (None, None), "Done": ("2026-01-05", "2026-02-16")}
