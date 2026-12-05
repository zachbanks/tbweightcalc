"""Regenerate a Block with a diff preview (#18)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import pytest
from conftest import AppFactory
from starlette.testclient import TestClient

from tbweightcalc.api import blocks as blocks_module
from tbweightcalc.api.regenerate import diff_programs
from tbweightcalc.core import MAX_STRENGTH, LiftInput, Program, Template, build_program, render

BLOCKS = "/api/v1/blocks"
BLOCK = {
    "title": "Old math",
    "start_date": "2026-01-05",
    "lifts": [{"exercise": "squat", "one_rm_input": "315x5"}, {"exercise": "bench press", "one_rm": 250}],
}


def _old_math(monkeypatch: pytest.MonkeyPatch, client: TestClient) -> int:
    """Save a Block as an older core would have: squat 20 lb heavier, an old version."""
    real_build = blocks_module.build_program

    def heavier_squat(
        lifts: Sequence[LiftInput], weeks: Sequence[int] | None = None, template: Template = MAX_STRENGTH
    ) -> Program:
        changed = [replace(lift, one_rm=lift.one_rm + 20) if lift.exercise == "squat" else lift for lift in lifts]
        return real_build(changed, weeks=weeks, template=template)

    with monkeypatch.context() as patch:
        patch.setattr(blocks_module, "build_program", heavier_squat)
        patch.setattr(blocks_module, "core_version", lambda: "0.0.1")
        return client.post(BLOCKS, json=BLOCK).json()["id"]


def test_preview_returns_the_new_program_and_a_per_set_diff(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    block_id = _old_math(monkeypatch, client)

    preview = client.get(f"{BLOCKS}/{block_id}/regenerate").json()

    expected = build_program([LiftInput("squat", 368), LiftInput("bench press", 250)])
    assert preview["program"]["text"] == render(expected, "plain", title="Old math")
    assert preview["core_version"] == blocks_module.core_version()
    assert preview["previous_core_version"] == "0.0.1"
    changes: list[dict[str, Any]] = preview["changes"]
    assert changes, "the heavier squat must show as changed sets"
    assert {c["exercise"] for c in changes} == {"squat"}
    first = changes[0]
    assert first["week"] == 1
    assert first["set_number"] >= 1
    assert first["before"]["weight"] > first["after"]["weight"]
    assert all(c["before"] != c["after"] for c in changes)


def test_preview_changes_nothing(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    block_id = _old_math(monkeypatch, client)
    before = client.get(f"{BLOCKS}/{block_id}").json()

    client.get(f"{BLOCKS}/{block_id}/regenerate")

    assert client.get(f"{BLOCKS}/{block_id}").json() == before


def test_confirm_replaces_the_snapshot_and_the_core_version(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    block_id = _old_math(monkeypatch, client)
    preview = client.get(f"{BLOCKS}/{block_id}/regenerate").json()

    response = client.post(f"{BLOCKS}/{block_id}/regenerate")

    assert response.status_code == 200
    block = response.json()
    assert block["program"] == preview["program"]
    assert block["core_version"] == blocks_module.core_version()
    assert block["title"] == "Old math"
    assert block["start_date"] == "2026-01-05"
    assert client.get(f"{BLOCKS}/{block_id}").json()["program"] == preview["program"]
    assert client.get(f"{BLOCKS}/{block_id}/regenerate").json()["changes"] == []


def test_regenerate_keeps_the_chosen_weeks(client: TestClient) -> None:
    block_id = client.post(BLOCKS, json={**BLOCK, "weeks": [3]}).json()["id"]

    block = client.post(f"{BLOCKS}/{block_id}/regenerate").json()

    assert [w["number"] for w in block["program"]["weeks"]] == [3]


def test_regenerate_an_unknown_block_is_404(client: TestClient) -> None:
    assert client.get(f"{BLOCKS}/999/regenerate").status_code == 404
    assert client.post(f"{BLOCKS}/999/regenerate").status_code == 404


def test_users_cannot_regenerate_another_users_block(make_app: AppFactory) -> None:
    alice, bob = {"Tailscale-User-Login": "alice@example.com"}, {"Tailscale-User-Login": "bob@example.com"}
    client = TestClient(make_app(auth_mode="tailscale"), client=("127.0.0.1", 50000))
    with client:
        block_id = client.post(BLOCKS, json=BLOCK, headers=alice).json()["id"]

        assert client.get(f"{BLOCKS}/{block_id}/regenerate", headers=bob).status_code == 404
        assert client.post(f"{BLOCKS}/{block_id}/regenerate", headers=bob).status_code == 404


def test_diff_lists_sets_of_a_lift_only_one_side_has() -> None:
    old = build_program([LiftInput("squat", 300), LiftInput("deadlift", 400)], weeks=[1])
    new = build_program([LiftInput("squat", 300)], weeks=[1])

    changes = diff_programs(old, new)

    assert changes and {c.exercise for c in changes} == {"deadlift"}
    assert all(c.after is None and c.before is not None for c in changes)
    assert [c.set_number for c in changes] == list(range(1, len(changes) + 1))


def test_diff_of_equal_programs_is_empty() -> None:
    program = build_program([LiftInput("squat", 300)])

    assert diff_programs(program, program) == []
