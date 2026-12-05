"""Quick tools: plate calculator and 1RM estimator (#19)."""

from __future__ import annotations

from typing import Any

import pytest
from starlette.testclient import TestClient

PLATES = "/api/v1/tools/plates"
ONE_RM = "/api/v1/tools/one-rm"


def _post(client: TestClient, url: str, body: dict[str, Any]) -> dict[str, Any]:
    response = client.post(url, json=body)
    assert response.status_code == 200, response.text
    return response.json()


def _error(client: TestClient, url: str, body: dict[str, Any]) -> str:
    response = client.post(url, json=body)
    assert response.status_code == 422, response.text
    return response.json()["detail"][0]["msg"]


def test_plates_per_side_heaviest_first(client: TestClient) -> None:
    result = _post(client, PLATES, {"weight": 320})

    assert result == {
        "weight": 320,
        "bar_weight": 45,
        "per_side": [45, 45, 45, 2.5],
        "loaded_weight": 320,
        "remainder": 0,
        "text": "(45 x 3) 2.5",
    }


@pytest.mark.parametrize(("weight", "text"), [(185, "45 25"), (225, "(45 x 2)"), (50, "2.5"), (405, "(45 x 4)")])
def test_plate_text_matches_the_program(client: TestClient, weight: float, text: str) -> None:
    assert _post(client, PLATES, {"weight": weight})["text"] == text


def test_exactly_the_bar_is_bar_only(client: TestClient) -> None:
    result = _post(client, PLATES, {"weight": 45})

    assert result["per_side"] == []
    assert result["loaded_weight"] == 45
    assert result["remainder"] == 0
    assert result["text"] == "Bar"


def test_unloadable_weight_reports_the_remainder(client: TestClient) -> None:
    result = _post(client, PLATES, {"weight": 187})

    assert result["per_side"] == [45, 25]
    assert result["loaded_weight"] == 185
    assert result["remainder"] == 2
    assert result["text"] == "45 25"


def test_lighter_bar(client: TestClient) -> None:
    result = _post(client, PLATES, {"weight": 135, "bar_weight": 35})

    assert result["bar_weight"] == 35
    assert result["per_side"] == [45, 5]
    assert result["loaded_weight"] == 135


def test_weight_below_the_bar_is_rejected(client: TestClient) -> None:
    assert "at least the bar" in _error(client, PLATES, {"weight": 40})


@pytest.mark.parametrize("body", [{"weight": 0}, {"weight": -5}, {"weight": 3000}, {"weight": 200, "bar_weight": -1}])
def test_out_of_range_plate_inputs_are_rejected(client: TestClient, body: dict[str, Any]) -> None:
    assert client.post(PLATES, json=body).status_code == 422


def test_one_rm_epley_with_percentages(client: TestClient) -> None:
    result = _post(client, ONE_RM, {"weight": 315, "reps": 5})

    assert result["one_rm"] == 368  # same as '315x5' in a program
    assert result["one_rm_exact"] == pytest.approx(367.5)
    assert [p["percent"] for p in result["percentages"]] == [70, 75, 80, 85, 90, 95, 100]
    assert result["percentages"][0] == {"percent": 70, "weight": 260}  # 257.6 rounded to 5 lb
    assert result["percentages"][-1] == {"percent": 100, "weight": 370}


def test_one_rep_returns_the_weight(client: TestClient) -> None:
    result = _post(client, ONE_RM, {"weight": 405, "reps": 1})

    assert result["one_rm"] == 405
    assert result["one_rm_exact"] == 405


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({"weight": 300, "reps": 0}, "Reps must be 1 to 30"),
        ({"weight": 300, "reps": 31}, "Reps must be 1 to 30"),
        ({"weight": 0, "reps": 5}, "greater than 0"),
    ],
)
def test_one_rm_rejects_bad_inputs(client: TestClient, body: dict[str, Any], message: str) -> None:
    assert message in _error(client, ONE_RM, body)
