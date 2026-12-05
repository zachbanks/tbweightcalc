"""Bodyweight log (#16)."""

from __future__ import annotations

from datetime import date

from conftest import AppFactory
from starlette.testclient import TestClient

BODYWEIGHT = "/api/v1/bodyweight"
TRUSTED_PEER = ("127.0.0.1", 50000)


def test_bodyweight_crud(client: TestClient) -> None:
    assert client.get(BODYWEIGHT).json() == []

    created = client.post(BODYWEIGHT, json={"measured_on": "2026-12-01", "weight": 201.5})
    assert created.status_code == 201
    entry = created.json()
    assert entry == {"id": entry["id"], "measured_on": "2026-12-01", "weight": 201.5}

    updated = client.put(f"{BODYWEIGHT}/{entry['id']}", json={"measured_on": "2026-12-02", "weight": 200}).json()
    assert updated == {"id": entry["id"], "measured_on": "2026-12-02", "weight": 200}
    assert client.get(BODYWEIGHT).json() == [updated]

    assert client.delete(f"{BODYWEIGHT}/{entry['id']}").status_code == 204
    assert client.get(BODYWEIGHT).json() == []
    assert client.delete(f"{BODYWEIGHT}/{entry['id']}").status_code == 404
    assert client.put(f"{BODYWEIGHT}/{entry['id']}", json={"measured_on": "2026-12-02", "weight": 1}).status_code == 404


def test_entries_are_listed_newest_first(client: TestClient) -> None:
    for day, weight in [("2026-11-01", 205), ("2026-12-01", 200), ("2026-11-15", 202)]:
        client.post(BODYWEIGHT, json={"measured_on": day, "weight": weight})

    assert [e["weight"] for e in client.get(BODYWEIGHT).json()] == [200, 202, 205]


def test_measured_on_defaults_to_today(client: TestClient) -> None:
    entry = client.post(BODYWEIGHT, json={"weight": 199}).json()

    assert entry["measured_on"] == date.today().isoformat()


def test_bodyweight_input_is_validated(client: TestClient) -> None:
    assert client.post(BODYWEIGHT, json={"weight": 0}).status_code == 422
    assert client.post(BODYWEIGHT, json={"weight": 1001}).status_code == 422
    assert client.post(BODYWEIGHT, json={"measured_on": "not a date", "weight": 200}).status_code == 422


def test_users_see_only_their_own_entries(make_app: AppFactory) -> None:
    alice, bob = {"Tailscale-User-Login": "alice@example.com"}, {"Tailscale-User-Login": "bob@example.com"}
    client = TestClient(make_app(auth_mode="tailscale"), client=TRUSTED_PEER)
    with client:
        entry_id = client.post(BODYWEIGHT, json={"weight": 180}, headers=alice).json()["id"]

        assert client.get(BODYWEIGHT, headers=bob).json() == []
        assert client.put(f"{BODYWEIGHT}/{entry_id}", json={"weight": 1}, headers=bob).status_code == 404
        assert client.delete(f"{BODYWEIGHT}/{entry_id}", headers=bob).status_code == 404
        assert [e["weight"] for e in client.get(BODYWEIGHT, headers=alice).json()] == [180]
