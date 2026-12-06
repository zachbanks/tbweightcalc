"""Saved Blocks (#13)."""

from __future__ import annotations

from typing import Any

import pytest
from starlette.testclient import TestClient

from tbweightcalc.api import blocks as blocks_module
from tbweightcalc.core import LiftInput, build_program, render

BLOCKS = "/api/v1/blocks"


def _block(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "title": "Block 1",
        "start_date": "2026-12-07",
        "lifts": [
            {"exercise": "squat", "one_rm_input": "315x5"},
            {"exercise": "weighted pullup", "one_rm_input": "45x3", "body_weight": 200},
        ],
    }
    body.update(overrides)
    return body


def test_create_stores_inputs_and_a_program_snapshot(client: TestClient) -> None:
    response = client.post(BLOCKS, json=_block())

    assert response.status_code == 201
    block = response.json()
    assert block["title"] == "Block 1"
    assert block["start_date"] == "2026-12-07"
    assert block["template_id"] == "max-strength"
    assert block["template_version"] == 1
    assert block["core_version"]
    assert block["lifts"][0] == {
        "exercise": "squat",
        "one_rm": 368,
        "one_rm_input": "315x5",
        "body_weight": None,
        "bar_weight": 45,
        "bar_label": None,
        "extra_bars": [],
    }
    assert len(block["program"]["weeks"]) == 6
    expected = build_program([LiftInput("squat", 368), LiftInput("weighted pullup", 270, body_weight=200)])
    assert block["program"]["text"] == render(expected, "plain", title="Block 1")


def test_list_is_newest_first_with_a_summary(client: TestClient) -> None:
    client.post(BLOCKS, json=_block(title="Old", start_date="2026-01-05"))
    client.post(BLOCKS, json=_block(title="New", start_date="2026-03-02"))

    blocks = client.get(BLOCKS).json()

    assert [b["title"] for b in blocks] == ["New", "Old"]
    assert blocks[0]["lifts"] == [
        {"exercise": "squat", "one_rm": 368, "bars": []},
        {"exercise": "weighted pullup", "one_rm": 270, "bars": []},
    ]
    assert "program" not in blocks[0]


def test_get_and_delete(client: TestClient) -> None:
    block_id = client.post(BLOCKS, json=_block()).json()["id"]

    assert client.get(f"{BLOCKS}/{block_id}").json()["id"] == block_id
    assert client.delete(f"{BLOCKS}/{block_id}").status_code == 204
    assert client.get(f"{BLOCKS}/{block_id}").status_code == 404
    assert client.delete(f"{BLOCKS}/{block_id}").status_code == 404


def test_reprint_renders_the_snapshot_not_a_recalculation(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    block_id = client.post(BLOCKS, json=_block(lifts=[{"exercise": "squat", "one_rm": 300}])).json()["id"]

    def broken_build(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("reprint must not recalculate")

    monkeypatch.setattr(blocks_module, "build_program", broken_build)
    reprint = client.get(f"{BLOCKS}/{block_id}").json()

    assert reprint["program"]["text"].startswith("Block 1")


def test_title_defaults_when_blank(client: TestClient) -> None:
    block = client.post(BLOCKS, json=_block(title=None)).json()

    assert block["title"] == "Tactical Barbell Max Strength: 2026-12-07"


def test_blocks_survive_an_app_restart(make_app: Any) -> None:
    first, second = TestClient(make_app()), TestClient(make_app())
    with first:
        first.post(BLOCKS, json=_block())
    with second:
        assert len(second.get(BLOCKS).json()) == 1
