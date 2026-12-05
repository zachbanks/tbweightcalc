"""Custom exercises and custom lift presets (#55)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import ExitStack
from pathlib import Path
from typing import Any

import pytest
from conftest import AppFactory
from starlette.testclient import TestClient

EXERCISES = "/api/v1/exercises"
PRESETS = "/api/v1/lift-presets"
LIFTS = "/api/v1/lifts"
CALCULATE = "/api/v1/programs/calculate"
BLOCKS = "/api/v1/blocks"
ENTRIES = "/api/v1/one-rm-entries"


def _exercise(client: TestClient, name: str, kind: str = "barbell") -> dict[str, Any]:
    response = client.post(EXERCISES, json={"name": name, "kind": kind})
    assert response.status_code == 201, response.text
    return response.json()


def _sets(program: dict[str, Any]) -> list[list[dict[str, Any]]]:
    return [lift["sets"] for week in program["weeks"] for lift in week["lifts"]]


# ---------------------------------------------------------------- exercises


def test_exercises_crud(client: TestClient) -> None:
    assert client.get(EXERCISES).json() == []

    created = _exercise(client, "  Pin   Press ")
    assert created == {"id": created["id"], "name": "Pin Press", "kind": "barbell"}

    renamed = client.put(f"{EXERCISES}/{created['id']}", json={"name": "Pin Press High", "kind": "barbell"})
    assert renamed.json()["name"] == "Pin Press High"
    assert client.get(EXERCISES).json() == [renamed.json()]

    assert client.delete(f"{EXERCISES}/{created['id']}").status_code == 204
    assert client.get(EXERCISES).json() == []
    assert client.delete(f"{EXERCISES}/{created['id']}").status_code == 404


def test_exercise_names_are_unique_ignoring_case_and_cannot_be_builtins(client: TestClient) -> None:
    _exercise(client, "Pin Press")

    assert client.post(EXERCISES, json={"name": "pin press", "kind": "bodyweight"}).status_code == 409
    builtin = client.post(EXERCISES, json={"name": "Bench  Press", "kind": "barbell"})
    assert builtin.status_code == 422
    assert "built-in" in builtin.json()["detail"][0]["msg"]
    assert client.post(EXERCISES, json={"name": "Weighted Pullup", "kind": "bodyweight"}).status_code == 422


def test_exercise_input_is_validated(client: TestClient) -> None:
    assert client.post(EXERCISES, json={"name": "   ", "kind": "barbell"}).status_code == 422
    assert client.post(EXERCISES, json={"name": "x" * 41, "kind": "barbell"}).status_code == 422
    assert client.post(EXERCISES, json={"name": "Sled", "kind": "sled"}).status_code == 422


def test_exercise_count_is_limited(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from tbweightcalc.api import exercises

    monkeypatch.setattr(exercises, "MAX_EXERCISES", 2)
    _exercise(client, "A")
    _exercise(client, "B")

    assert client.post(EXERCISES, json={"name": "C", "kind": "barbell"}).status_code == 409


def test_lifts_include_custom_exercises_and_presets(client: TestClient) -> None:
    _exercise(client, "Pin Press")
    _exercise(client, "Weighted Dip", "bodyweight")
    preset = client.post(PRESETS, json={"name": "Dip Day", "exercises": ["squat", "Weighted Dip"]}).json()

    body = client.get(LIFTS).json()

    assert {"exercise": "Pin Press", "kind": "barbell", "custom": True} in body["lifts"]
    assert {"exercise": "Weighted Dip", "kind": "wpu", "custom": True} in body["lifts"]
    assert {"exercise": "squat", "kind": "barbell", "custom": False} in body["lifts"]
    assert body["presets"][-1] == {
        "key": f"custom-{preset['id']}",
        "name": "Dip Day",
        "exercises": ["squat", "Weighted Dip"],
        "custom": True,
    }
    assert body["presets"][0]["key"] == "classic"


# ---------------------------------------------------------------- presets


def test_presets_crud(client: TestClient) -> None:
    _exercise(client, "Pin Press")

    created = client.post(PRESETS, json={"name": "Press Block", "exercises": ["squat", "pin press", "deadlift"]})
    assert created.status_code == 201, created.text
    preset = created.json()
    assert preset == {
        "id": preset["id"],
        "key": f"custom-{preset['id']}",
        "name": "Press Block",
        "exercises": ["squat", "Pin Press", "deadlift"],
    }

    updated = client.put(f"{PRESETS}/{preset['id']}", json={"name": "Press", "exercises": ["deadlift", "Pin Press"]})
    assert updated.json()["exercises"] == ["deadlift", "Pin Press"]
    assert client.get(PRESETS).json() == [updated.json()]

    assert client.delete(f"{PRESETS}/{preset['id']}").status_code == 204
    assert client.get(PRESETS).json() == []


def test_preset_input_is_validated(client: TestClient) -> None:
    client.post(PRESETS, json={"name": "Mine", "exercises": ["squat"]})

    def status(body: dict[str, Any]) -> int:
        return client.post(PRESETS, json=body).status_code

    assert status({"name": "Empty", "exercises": []}) == 422
    assert status({"name": "Too many", "exercises": [f"lift {n}" for n in range(11)]}) == 422
    assert status({"name": "Unknown", "exercises": ["curl"]}) == 422
    assert status({"name": "Twice", "exercises": ["squat", "Squat"]}) == 422
    assert status({"name": " ", "exercises": ["squat"]}) == 422
    assert status({"name": "mine", "exercises": ["deadlift"]}) == 409
    assert status({"name": "Classic", "exercises": ["deadlift"]}) == 422
    assert status({"name": "custom", "exercises": ["deadlift"]}) == 422


def test_renaming_an_exercise_updates_presets_and_history_but_not_blocks(client: TestClient) -> None:
    exercise = _exercise(client, "Pin Press")
    preset = client.post(PRESETS, json={"name": "Press", "exercises": ["Pin Press", "squat"]}).json()
    block = client.post(BLOCKS, json={"title": "Old", "lifts": [{"exercise": "Pin Press", "one_rm": 200}]}).json()

    client.put(f"{EXERCISES}/{exercise['id']}", json={"name": "Spoto Press", "kind": "barbell"})

    assert client.get(f"{PRESETS}").json()[0]["exercises"] == ["Spoto Press", "squat"]
    assert [e["exercise"] for e in client.get(ENTRIES).json()] == ["Spoto Press"]
    saved = client.get(f"{BLOCKS}/{block['id']}").json()
    assert saved["lifts"][0]["exercise"] == "Pin Press"
    assert "PIN PRESS" in saved["program"]["text"]
    assert preset["id"] == client.get(PRESETS).json()[0]["id"]


def test_an_exercise_used_by_a_preset_cannot_be_deleted(client: TestClient) -> None:
    exercise = _exercise(client, "Pin Press")
    client.post(PRESETS, json={"name": "Press", "exercises": ["Pin Press"]})

    response = client.delete(f"{EXERCISES}/{exercise['id']}")

    assert response.status_code == 409
    assert "Press" in response.json()["detail"]


# ---------------------------------------------------------------- programs, Blocks, history


def test_calculate_with_custom_exercises_uses_the_standard_sets_of_their_kind(client: TestClient) -> None:
    _exercise(client, "Pin Press")
    _exercise(client, "Weighted Dip", "bodyweight")

    custom = client.post(
        CALCULATE,
        json={"lifts": [{"exercise": "Pin Press", "one_rm_input": "200"},
                        {"exercise": "Weighted Dip", "one_rm_input": "45x3", "body_weight": 200}]},
    )  # fmt: skip
    builtin = client.post(
        CALCULATE,
        json={"lifts": [{"exercise": "bench press", "one_rm_input": "200"},
                        {"exercise": "weighted pullup", "one_rm_input": "45x3", "body_weight": 200}]},
    )  # fmt: skip

    assert custom.status_code == 200, custom.text
    assert _sets(custom.json()) == _sets(builtin.json())
    assert "WEIGHTED DIP" in custom.json()["text"]
    assert custom.json()["weeks"][0]["lifts"][1]["one_rm"] == builtin.json()["weeks"][0]["lifts"][1]["one_rm"]


def test_custom_bodyweight_exercise_needs_bodyweight(client: TestClient) -> None:
    _exercise(client, "Weighted Dip", "bodyweight")

    response = client.post(CALCULATE, json={"lifts": [{"exercise": "Weighted Dip", "one_rm_input": "45"}]})

    assert response.status_code == 422
    issue = response.json()["detail"][0]
    assert issue["loc"] == ["body", "lifts", 0]
    assert "bodyweight" in issue["msg"]


def test_unknown_lift_is_still_rejected_where_it_was(client: TestClient) -> None:
    response = client.post(
        CALCULATE, json={"lifts": [{"exercise": "squat", "one_rm": 300}, {"exercise": "curl", "one_rm": 50}]}
    )

    assert response.status_code == 422
    issue = response.json()["detail"][0]
    assert issue["loc"] == ["body", "lifts", 1]
    assert issue["msg"] == "Value error, Unknown lift 'curl'"


def test_another_users_exercises_are_unknown(make_app: AppFactory) -> None:
    tailscale = TestClient(make_app(auth_mode="tailscale"), client=("127.0.0.1", 50000))
    with tailscale:
        alice = {"Tailscale-User-Login": "alice@example.com"}
        bob = {"Tailscale-User-Login": "bob@example.com"}
        tailscale.post(EXERCISES, json={"name": "Pin Press", "kind": "barbell"}, headers=alice)

        assert tailscale.get(EXERCISES, headers=bob).json() == []
        body = {"lifts": [{"exercise": "Pin Press", "one_rm": 200}]}
        assert tailscale.post(CALCULATE, json=body, headers=bob).status_code == 422
        assert tailscale.post(CALCULATE, json=body, headers=alice).status_code == 200


def test_block_with_a_custom_exercise_saves_history(client: TestClient) -> None:
    _exercise(client, "Weighted Dip", "bodyweight")
    lifts = [{"exercise": "Weighted Dip", "one_rm_input": "45", "body_weight": 200}]

    response = client.post(BLOCKS, json={"title": "Dips", "start_date": "2026-11-01", "lifts": lifts})

    assert response.status_code == 201, response.text
    [entry] = client.get(ENTRIES, params={"exercise": "Weighted Dip"}).json()
    assert (entry["weight"], entry["body_weight"], entry["kind"]) == (45, 200, "block")


def test_manual_history_entry_for_a_custom_exercise(client: TestClient) -> None:
    _exercise(client, "Weighted Dip", "bodyweight")
    _exercise(client, "Pin Press")
    dip = {"exercise": "Weighted Dip", "kind": "tested", "weight": 0, "body_weight": 200}

    assert client.post(ENTRIES, json=dip).status_code == 201
    assert client.post(ENTRIES, json={**dip, "body_weight": None}).status_code == 422
    assert client.post(ENTRIES, json={"exercise": "Pin Press", "kind": "tested", "weight": 200}).status_code == 201
    assert client.post(ENTRIES, json={"exercise": "curl", "kind": "tested", "weight": 50}).status_code == 422


def test_a_block_keeps_working_after_its_custom_exercise_is_deleted(client: TestClient) -> None:
    exercise = _exercise(client, "Pin Press")
    block = client.post(BLOCKS, json={"title": "Old", "lifts": [{"exercise": "Pin Press", "one_rm": 200}]}).json()

    assert client.delete(f"{EXERCISES}/{exercise['id']}").status_code == 204

    saved = client.get(f"{BLOCKS}/{block['id']}")
    assert saved.status_code == 200
    assert saved.json()["program"] == block["program"]
    assert [b["lifts"][0]["exercise"] for b in client.get(BLOCKS).json()] == ["Pin Press"]
    for fmt in ("text", "markdown", "pdf"):
        assert client.get(f"{BLOCKS}/{block['id']}/export", params={"format": fmt}).status_code == 200
    for method in (client.get, client.post):
        response = method(f"{BLOCKS}/{block['id']}/regenerate")
        assert response.status_code == 422
        assert "Pin Press" in response.json()["detail"]


def test_regenerate_a_block_with_a_custom_exercise(client: TestClient) -> None:
    _exercise(client, "Pin Press")
    block = client.post(BLOCKS, json={"lifts": [{"exercise": "Pin Press", "one_rm_input": "200"}]}).json()

    preview = client.get(f"{BLOCKS}/{block['id']}/regenerate")

    assert preview.status_code == 200, preview.text
    assert preview.json()["changes"] == []
    assert client.post(f"{BLOCKS}/{block['id']}/regenerate").status_code == 200


# ---------------------------------------------------------------- export and import


@pytest.fixture
def stack() -> Iterator[ExitStack]:
    with ExitStack() as s:
        yield s


def _fill(client: TestClient) -> None:
    _exercise(client, "Pin Press")
    _exercise(client, "Weighted Dip", "bodyweight")
    client.post(PRESETS, json={"name": "Dip Day", "exercises": ["Pin Press", "Weighted Dip"]})
    lifts = [{"exercise": "Pin Press", "one_rm": 200}, {"exercise": "Weighted Dip", "one_rm": 250, "body_weight": 200}]
    client.post(BLOCKS, json={"title": "Dips", "start_date": "2026-11-01", "lifts": lifts})


def test_export_includes_exercises_and_presets(client: TestClient) -> None:
    _fill(client)

    data = client.get("/api/v1/export").json()

    assert data["version"] == 1
    assert data["exercises"] == [
        {"name": "Pin Press", "kind": "barbell"},
        {"name": "Weighted Dip", "kind": "bodyweight"},
    ]
    assert data["lift_presets"] == [{"name": "Dip Day", "exercises": ["Pin Press", "Weighted Dip"]}]


def test_import_restores_exercises_presets_and_their_blocks(
    make_app: AppFactory, stack: ExitStack, tmp_path: Path
) -> None:
    source = TestClient(make_app())
    stack.enter_context(source)
    _fill(source)
    data = source.get("/api/v1/export").json()
    target = TestClient(make_app(database_path=tmp_path / "target.db"))
    stack.enter_context(target)

    report = target.post("/api/v1/import", params={"apply": True}, json=data).json()

    assert report["errors"] == []
    assert report["exercises"] == {"added": 2, "skipped": 0}
    assert report["lift_presets"] == {"added": 1, "skipped": 0}
    assert report["blocks"] == {"added": 1, "skipped": 0}
    assert target.get(EXERCISES).json() == source.get(EXERCISES).json()
    assert [p["exercises"] for p in target.get(PRESETS).json()] == [["Pin Press", "Weighted Dip"]]
    assert {e["exercise"] for e in target.get(ENTRIES).json()} == {"Pin Press", "Weighted Dip"}

    again = target.post("/api/v1/import", params={"apply": True}, json=data).json()
    assert again["exercises"] == {"added": 0, "skipped": 2}
    assert again["lift_presets"] == {"added": 0, "skipped": 1}


def test_import_checks_each_exercise_and_preset(client: TestClient) -> None:
    data = client.get("/api/v1/export").json()
    data["exercises"] = [
        {"name": "Squat", "kind": "barbell"},
        {"name": "Sled", "kind": "sled"},
        {"name": "Pin Press", "kind": "barbell"},
    ]
    data["lift_presets"] = [{"name": "Bad", "exercises": ["curl"]}, {"name": "Good", "exercises": ["Pin Press"]}]
    data["blocks"] = []

    report = client.post("/api/v1/import", params={"apply": True}, json=data).json()

    assert report["exercises"] == {"added": 1, "skipped": 0}
    assert report["lift_presets"] == {"added": 1, "skipped": 0}
    assert len(report["errors"]) == 3
    assert any("Squat" in e and "built-in" in e for e in report["errors"])
    assert any("Bad" in e and "curl" in e for e in report["errors"])


def test_import_of_a_file_without_exercises_still_works(client: TestClient) -> None:
    data = client.get("/api/v1/export").json()
    del data["exercises"], data["lift_presets"]

    report = client.post("/api/v1/import", json=data)

    assert report.status_code == 200
    assert report.json()["exercises"] == {"added": 0, "skipped": 0}
