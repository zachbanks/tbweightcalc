"""Full New Block inputs through the API (#10)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from starlette.testclient import TestClient

from tbweightcalc.api import create_app

CALCULATE = "/api/v1/programs/calculate"
FIXTURE_DIR = Path(__file__).parent / "golden" / "fixtures"
SAMPLE_EVERY = 7  # every 7th golden program case keeps the HTTP test fast


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def _one_rm(client: TestClient, lift: dict[str, Any]) -> float:
    response = client.post(CALCULATE, json={"lifts": [lift], "weeks": [1]})
    assert response.status_code == 200, response.text
    return response.json()["weeks"][0]["lifts"][0]["one_rm"]


@pytest.mark.parametrize(
    ("text", "one_rm"),
    [
        ("455", 455),
        ("255.6", 256),
        ("315x5", 368),
        ("315 x 5", 368),
        ("300 + 5%", 315),
        ("300 - 10 lb", 290),
    ],
)
def test_one_rm_input_accepts_values_reps_and_expressions(client: TestClient, text: str, one_rm: float) -> None:
    assert _one_rm(client, {"exercise": "squat", "one_rm_input": text}) == one_rm


def test_weighted_pullup_input_is_added_weight_plus_bodyweight(client: TestClient) -> None:
    lift = {"exercise": "weighted pullup", "one_rm_input": "45x3", "body_weight": 200}

    assert _one_rm(client, lift) == 270  # (200 + 45) x 3 reps, Epley


def test_weighted_pullup_bodyweight_only(client: TestClient) -> None:
    lift = {"exercise": "weighted pullup", "one_rm_input": "bw", "body_weight": 180}

    assert _one_rm(client, lift) == 180


def test_unreadable_one_rm_input_names_the_lift(client: TestClient) -> None:
    body = {"lifts": [{"exercise": "squat", "one_rm": 300}, {"exercise": "deadlift", "one_rm_input": "lots"}]}

    response = client.post(CALCULATE, json=body)

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["loc"][:3] == ["body", "lifts", 1]
    assert "lots" in error["msg"]


def test_lift_needs_one_rm_or_one_rm_input(client: TestClient) -> None:
    response = client.post(CALCULATE, json={"lifts": [{"exercise": "squat"}]})

    assert response.status_code == 422


def test_per_lift_bar_weight(client: TestClient) -> None:
    body = {"lifts": [{"exercise": "squat", "one_rm": 300, "bar_weight": 35, "bar_label": "Women's Bar"}], "weeks": [1]}

    lift = client.post(CALCULATE, json=body).json()["weeks"][0]["lifts"][0]

    assert lift["bar_weight"] == 35
    assert lift["sets"][0]["weight"] == 35


def _golden_program_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for path in sorted(FIXTURE_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        cases.extend(c for c in data["cases"] if c["input"]["kind"] == "program" and not c["input"].get("formatting"))
    return cases[::SAMPLE_EVERY]


def test_api_output_matches_golden_fixtures(client: TestClient) -> None:
    cases = _golden_program_cases()
    assert len(cases) > 1000

    changed: list[str] = []
    for case in cases:
        given = case["input"]
        weeks = None if given["week"] == "all" else [int(given["week"])]
        response = client.post(CALCULATE, json={"lifts": given["lifts"], "weeks": weeks})
        field = "text" if given["format"] == "plain" else "markdown"
        if response.json()[field] != case["output"]:
            changed.append(case["id"])

    assert not changed, f"{len(changed)} of {len(cases)} cases differ, first: {changed[:5]}"
