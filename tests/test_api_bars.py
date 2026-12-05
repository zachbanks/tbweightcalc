"""Named bars (#14)."""

from __future__ import annotations

from starlette.testclient import TestClient

BARS = "/api/v1/bars"


def test_bars_crud(client: TestClient) -> None:
    assert client.get(BARS).json() == []

    created = client.post(BARS, json={"name": "Axle Bar - 25#", "weight": 25})
    assert created.status_code == 201
    bar = created.json()
    assert bar == {"id": bar["id"], "name": "Axle Bar - 25#", "weight": 25}

    updated = client.put(f"{BARS}/{bar['id']}", json={"name": "Axle Bar", "weight": 27.5}).json()
    assert updated["weight"] == 27.5
    assert client.get(BARS).json() == [updated]

    assert client.delete(f"{BARS}/{bar['id']}").status_code == 204
    assert client.get(BARS).json() == []
    assert client.delete(f"{BARS}/{bar['id']}").status_code == 404


def test_bars_are_listed_by_name(client: TestClient) -> None:
    for name in ["Trap Bar", "axle bar", "Safety Squat Bar"]:
        client.post(BARS, json={"name": name, "weight": 60})

    assert [b["name"] for b in client.get(BARS).json()] == ["axle bar", "Safety Squat Bar", "Trap Bar"]


def test_bar_names_are_unique_ignoring_case(client: TestClient) -> None:
    client.post(BARS, json={"name": "Axle Bar", "weight": 25})

    response = client.post(BARS, json={"name": " axle bar ", "weight": 30})

    assert response.status_code == 409
    assert "Axle Bar" in response.json()["detail"]


def test_bar_input_is_validated(client: TestClient) -> None:
    assert client.post(BARS, json={"name": "", "weight": 25}).status_code == 422
    assert client.post(BARS, json={"name": "Heavy", "weight": 0}).status_code == 422
    assert client.post(BARS, json={"name": "Heavy", "weight": 150}).status_code == 422


def test_a_named_bar_labels_the_lift_heading(client: TestClient) -> None:
    body = {"lifts": [{"exercise": "deadlift", "one_rm": 300, "bar_weight": 25, "bar_label": "Axle Bar"}], "weeks": [1]}

    text = client.post("/api/v1/programs/calculate", json=body).json()["text"]

    assert "DEADLIFT (Axle Bar - 25 lbs)" in text
