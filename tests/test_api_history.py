"""1RM history (#15)."""

from __future__ import annotations

from typing import Any

from conftest import AppFactory
from starlette.testclient import TestClient

ENTRIES = "/api/v1/one-rm-entries"
BLOCKS = "/api/v1/blocks"


def _entry(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {"exercise": "squat", "entry_date": "2026-11-01", "kind": "tested", "weight": 400}
    body.update(overrides)
    return body


def _block(start: str, *lifts: dict[str, Any]) -> dict[str, Any]:
    return {"title": f"Block {start}", "start_date": start, "lifts": list(lifts)}


def test_entries_crud(client: TestClient) -> None:
    assert client.get(ENTRIES).json() == []

    created = client.post(ENTRIES, json=_entry(note="Meet day"))
    assert created.status_code == 201
    entry = created.json()
    assert entry == {
        "id": entry["id"],
        "exercise": "squat",
        "entry_date": "2026-11-01",
        "kind": "tested",
        "weight": 400,
        "body_weight": None,
        "one_rm": 400,
        "reps": None,
        "base": None,
        "change": None,
        "change_unit": None,
        "note": "Meet day",
        "block_id": None,
    }

    updated = client.put(f"{ENTRIES}/{entry['id']}", json=_entry(weight=405, entry_date="2026-11-02")).json()
    assert (updated["one_rm"], updated["entry_date"], updated["note"]) == (405, "2026-11-02", "")
    assert client.get(ENTRIES).json() == [updated]

    assert client.delete(f"{ENTRIES}/{entry['id']}").status_code == 204
    assert client.get(ENTRIES).json() == []
    assert client.delete(f"{ENTRIES}/{entry['id']}").status_code == 404
    assert client.put(f"{ENTRIES}/{entry['id']}", json=_entry()).status_code == 404


def test_estimated_entry_uses_epley(client: TestClient) -> None:
    entry = client.post(ENTRIES, json=_entry(kind="estimated", weight=300, reps=5)).json()

    assert (entry["one_rm"], entry["weight"], entry["base"], entry["reps"]) == (350, 350, 300, 5)


def test_adjusted_entry_adds_pounds_or_percent(client: TestClient) -> None:
    pounds = client.post(ENTRIES, json=_entry(kind="adjusted", weight=300, change=-10, change_unit="lb")).json()
    percent = client.post(ENTRIES, json=_entry(kind="adjusted", weight=300, change=2.5, change_unit="percent")).json()

    assert (pounds["one_rm"], pounds["base"], pounds["change"], pounds["change_unit"]) == (290, 300, -10, "lb")
    assert percent["one_rm"] == 307.5


def test_weighted_pullup_keeps_added_weight_and_bodyweight_apart(client: TestClient) -> None:
    tested = client.post(ENTRIES, json=_entry(exercise="weighted pullup", weight=45, body_weight=200)).json()
    estimated = client.post(
        ENTRIES, json=_entry(exercise="weighted pullup", kind="estimated", weight=45, reps=5, body_weight=200)
    ).json()

    assert (tested["weight"], tested["body_weight"], tested["one_rm"]) == (45, 200, 245)
    assert (estimated["weight"], estimated["body_weight"], estimated["one_rm"]) == (86, 200, 286)


def test_bodyweight_only_pullup_is_allowed(client: TestClient) -> None:
    entry = client.post(ENTRIES, json=_entry(exercise="weighted pullup", weight=0, body_weight=180)).json()

    assert (entry["weight"], entry["one_rm"]) == (0, 180)


def test_entries_are_validated(client: TestClient) -> None:
    assert client.post(ENTRIES, json=_entry(exercise="curl")).status_code == 422
    assert client.post(ENTRIES, json=_entry(weight=0)).status_code == 422
    assert client.post(ENTRIES, json=_entry(kind="estimated")).status_code == 422
    assert client.post(ENTRIES, json=_entry(kind="estimated", reps=31)).status_code == 422
    assert client.post(ENTRIES, json=_entry(kind="adjusted")).status_code == 422
    assert client.post(ENTRIES, json=_entry(kind="adjusted", change=-400)).status_code == 422
    assert client.post(ENTRIES, json=_entry(exercise="weighted pullup", weight=45)).status_code == 422
    assert client.post(ENTRIES, json=_entry(kind="block")).status_code == 422


def test_bodyweight_is_dropped_for_barbell_lifts(client: TestClient) -> None:
    assert client.post(ENTRIES, json=_entry(body_weight=200)).json()["body_weight"] is None


def test_list_is_newest_first_and_filters_by_lift(client: TestClient) -> None:
    client.post(ENTRIES, json=_entry(entry_date="2026-10-01", weight=380))
    client.post(ENTRIES, json=_entry(entry_date="2026-12-01", weight=410))
    client.post(ENTRIES, json=_entry(exercise="deadlift", weight=500))

    assert [e["one_rm"] for e in client.get(ENTRIES).json()] == [410, 500, 380]
    assert [e["one_rm"] for e in client.get(ENTRIES, params={"exercise": "squat"}).json()] == [410, 380]


def test_saving_a_block_adds_an_entry_per_lift(client: TestClient) -> None:
    block = client.post(
        BLOCKS,
        json=_block(
            "2026-12-07",
            {"exercise": "squat", "one_rm_input": "315x5"},
            {"exercise": "weighted pullup", "one_rm_input": "45", "body_weight": 200},
        ),
    ).json()

    entries = {e["exercise"]: e for e in client.get(ENTRIES).json()}
    assert entries["squat"]["kind"] == "block"
    assert entries["squat"]["one_rm"] == 368
    assert entries["squat"]["entry_date"] == "2026-12-07"
    assert entries["squat"]["block_id"] == block["id"]
    assert entries["squat"]["note"] == "Block 2026-12-07"
    assert (entries["weighted pullup"]["weight"], entries["weighted pullup"]["body_weight"]) == (45, 200)


def test_saving_a_block_skips_a_lift_that_equals_its_latest_entry(client: TestClient) -> None:
    client.post(ENTRIES, json=_entry(entry_date="2026-11-01", weight=400))
    client.post(BLOCKS, json=_block("2026-12-07", {"exercise": "squat", "one_rm": 400}))
    assert len(client.get(ENTRIES).json()) == 1

    client.post(BLOCKS, json=_block("2027-01-18", {"exercise": "squat", "one_rm": 410}))
    client.post(BLOCKS, json=_block("2027-03-01", {"exercise": "squat", "one_rm": 400}))
    assert [e["one_rm"] for e in client.get(ENTRIES).json()] == [400, 410, 400]


def test_a_pullup_with_new_bodyweight_is_a_new_entry(client: TestClient) -> None:
    lift = {"exercise": "weighted pullup", "one_rm_input": "45", "body_weight": 200}
    client.post(BLOCKS, json=_block("2026-12-07", lift))
    client.post(BLOCKS, json=_block("2027-01-18", {**lift, "body_weight": 195}))

    assert [e["body_weight"] for e in client.get(ENTRIES).json()] == [195, 200]


def test_deleting_a_block_keeps_its_entries(client: TestClient) -> None:
    block = client.post(BLOCKS, json=_block("2026-12-07", {"exercise": "squat", "one_rm": 400})).json()
    client.delete(f"{BLOCKS}/{block['id']}")

    [entry] = client.get(ENTRIES).json()
    assert (entry["one_rm"], entry["block_id"]) == (400, None)


def test_entries_belong_to_one_user(make_app: AppFactory) -> None:
    alice = {"Tailscale-User-Login": "alice@example.com"}
    bob = {"Tailscale-User-Login": "bob@example.com"}
    client = TestClient(make_app(auth_mode="tailscale"), client=("127.0.0.1", 50000))
    with client:
        entry = client.post(ENTRIES, json=_entry(), headers=alice).json()
        client.post(BLOCKS, json=_block("2026-12-07", {"exercise": "squat", "one_rm": 410}), headers=alice)

        assert client.get(ENTRIES, headers=bob).json() == []
        assert client.put(f"{ENTRIES}/{entry['id']}", json=_entry(), headers=bob).status_code == 404
        assert client.delete(f"{ENTRIES}/{entry['id']}", headers=bob).status_code == 404

        client.post(BLOCKS, json=_block("2026-12-08", {"exercise": "squat", "one_rm": 400}), headers=bob)
        assert len(client.get(ENTRIES, headers=bob).json()) == 1
        assert len(client.get(ENTRIES, headers=alice).json()) == 2
