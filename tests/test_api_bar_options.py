"""Bar options on a Block lift through the API: one lift, one 1RM, sets per bar."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from conftest import AppFactory
from starlette.testclient import TestClient

from tbweightcalc.api.regenerate import diff_programs
from tbweightcalc.core import Bar, LiftInput, build_program

BLOCKS = "/api/v1/blocks"
CALCULATE = "/api/v1/programs/calculate"
AXLE = {"bar_weight": 25, "bar_label": "Axle Bar"}


def _zercher(**overrides: Any) -> dict[str, Any]:
    return {"exercise": "zercher squat", "one_rm": 307, "extra_bars": [AXLE], **overrides}


def _block(*lifts: dict[str, Any]) -> dict[str, Any]:
    return {"title": "TB2026-05", "start_date": "2026-12-07", "weeks": [1], "lifts": list(lifts)}


def test_calculate_returns_sets_for_each_bar(client: TestClient) -> None:
    response = client.post(CALCULATE, json={"lifts": [_zercher()], "weeks": [1]})

    assert response.status_code == 200, response.text
    lift = response.json()["weeks"][0]["lifts"][0]
    assert lift["sets"][0]["weight"] == 45
    [axle] = lift["alternates"]
    assert (axle["bar_weight"], axle["bar_label"]) == (25, "Axle Bar")
    assert axle["sets"][0]["weight"] == 25
    assert "Axle Bar - 25 lbs" in response.json()["text"]


def test_a_block_saves_bar_options_and_lists_one_lift_with_its_bars(client: TestClient) -> None:
    created = client.post(BLOCKS, json=_block(_zercher(), {"exercise": "bench press", "one_rm": 300}))
    assert created.status_code == 201, created.text
    assert created.json()["lifts"][0]["extra_bars"] == [AXLE]

    [summary] = client.get(BLOCKS).json()
    assert summary["lifts"] == [
        {"exercise": "zercher squat", "one_rm": 307, "bars": ["Standard", "Axle Bar"]},
        {"exercise": "bench press", "one_rm": 300, "bars": []},
    ]


def test_a_block_with_bar_options_records_one_history_entry(client: TestClient) -> None:
    client.post(BLOCKS, json=_block(_zercher()))

    entries = client.get("/api/v1/one-rm-entries", params={"exercise": "zercher squat"}).json()
    assert len(entries) == 1


def test_a_bodyweight_lift_takes_no_bar_options(client: TestClient) -> None:
    lift = {"exercise": "weighted pullup", "one_rm_input": "45", "body_weight": 200, "extra_bars": [AXLE]}

    response = client.post(CALCULATE, json={"lifts": [lift]})

    assert response.status_code == 422
    assert "bar" in response.text.lower()


def test_at_most_three_bar_options(client: TestClient) -> None:
    response = client.post(CALCULATE, json={"lifts": [_zercher(extra_bars=[AXLE] * 4)]})

    assert response.status_code == 422


def test_regenerate_keeps_bar_options(client: TestClient) -> None:
    block = client.post(BLOCKS, json=_block(_zercher())).json()

    response = client.post(f"{BLOCKS}/{block['id']}/regenerate")

    assert response.status_code == 200, response.text
    lift = response.json()["program"]["weeks"][0]["lifts"][0]
    assert [a["bar_label"] for a in lift["alternates"]] == ["Axle Bar"]


def test_regenerate_preview_lists_changes_on_bar_options() -> None:
    before = build_program([LiftInput("zercher squat", 307, extra_bars=(Bar(25.0, "Axle Bar"),))], weeks=[1])
    after = build_program([LiftInput("zercher squat", 307, extra_bars=(Bar(35.0, "Axle Bar"),))], weeks=[1])

    changes = diff_programs(before, after)

    assert changes
    assert {c.exercise for c in changes} == {"zercher squat (Axle Bar)"}


def _two_clients(make_app: AppFactory, tmp_path: Path) -> tuple[TestClient, TestClient]:
    """A source and an empty target app, each with its own database."""
    return TestClient(make_app()), TestClient(make_app(database_path=tmp_path / "target.db"))


def test_bar_options_survive_export_and_import(make_app: AppFactory, tmp_path: Path) -> None:
    source, target = _two_clients(make_app, tmp_path)
    with source, target:
        source.post(BLOCKS, json=_block(_zercher()))
        data = source.get("/api/v1/export").json()

        result = target.post("/api/v1/import", params={"apply": True}, json=data)

        assert result.status_code == 200, result.text
        [block] = target.get(BLOCKS).json()
        assert block["lifts"][0]["bars"] == ["Standard", "Axle Bar"]


def test_import_rejects_bar_options_on_a_bodyweight_lift(make_app: AppFactory, tmp_path: Path) -> None:
    source, target = _two_clients(make_app, tmp_path)
    with source, target:
        source.post(BLOCKS, json=_block({"exercise": "weighted pullup", "one_rm_input": "45", "body_weight": 200}))
        data = source.get("/api/v1/export").json()
        data["blocks"][0]["lifts"][0]["extra_bars"] = [AXLE]

        report: dict[str, Any] = target.post("/api/v1/import", params={"apply": True}, json=data).json()

        assert report["blocks"] == {"added": 0, "skipped": 0}
        errors: list[str] = report["errors"]
        assert any("bar" in e for e in errors)
        assert target.get(BLOCKS).json() == []
