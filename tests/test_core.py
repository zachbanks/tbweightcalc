"""Core seam: build_program() gives a structured Program; render() gives text.

The golden fixtures are the source of truth for the rendered text. The
structured checks use known-good values from the README example.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

import pytest

from tbweightcalc.config import Config
from tbweightcalc.core import MAX_STRENGTH, LiftInput, build_program, render

FIXTURE_DIR = Path(__file__).parent / "golden" / "fixtures"


def _program_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for path in sorted(FIXTURE_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        cases.extend(c for c in data["cases"] if c["input"]["kind"] == "program")
    return cases


def _render_through_core(case_input: dict[str, Any]) -> str:
    lifts = [LiftInput(**lift) for lift in case_input["lifts"]]
    week = case_input["week"]
    weeks = None if week == "all" else [int(week)]
    config = Config.from_dict({"formatting": case_input.get("formatting", {})})
    program = build_program(lifts, weeks=weeks, template=MAX_STRENGTH)
    text_format: Literal["plain", "markdown"] = case_input["format"]
    return render(program, text_format, formatting=config.formatting)


def test_core_reproduces_every_golden_program_case():
    cases = _program_cases()
    assert len(cases) > 5000
    changed = [c["id"] for c in cases if _render_through_core(c["input"]) != c["output"]]
    assert not changed, f"{len(changed)} of {len(cases)} cases differ, first: {changed[:5]}"


def test_program_has_six_weeks_with_max_strength_percentages():
    program = build_program([LiftInput("squat", 455)])

    assert [(w.number, w.percent) for w in program.weeks] == [
        (1, 70),
        (2, 80),
        (3, 90),
        (4, 75),
        (5, 85),
        (6, 95),
    ]


def test_single_week_program_holds_only_that_week():
    program = build_program([LiftInput("deadlift", 300)], weeks=[3])

    assert [w.number for w in program.weeks] == [3]


def test_squat_week_one_sets_match_readme_example():
    program = build_program([LiftInput("squat", 455)], weeks=[1])
    squat = program.weeks[0].lifts[0]

    rows = [(s.set_rep, s.weight, s.plate_breakdown, s.is_top_set) for s in squat.sets]
    assert rows == [
        ("2 x 5", 45, "Bar", False),
        ("1 x 5", 135, "45", False),
        ("1 x 3", 190, "45 25 2.5", False),
        ("1 x 2", 255, "(45 x 2) 15", False),
        ("(3-5) x 5", 320, "(45 x 3) 2.5", True),
    ]


def test_weighted_pullup_keeps_added_weight_and_bodyweight_apart():
    program = build_program([LiftInput("weighted pullup", 267, body_weight=200)], weeks=[1])
    wpu = program.weeks[0].lifts[0]

    assert (wpu.one_rm, wpu.body_weight) == (267, 200)
    assert [(s.set_rep, s.weight, s.plate_breakdown) for s in wpu.sets] == [("(3-5) x 5", 0, "Bodyweight")]


def test_custom_bar_is_carried_to_the_lift():
    program = build_program([LiftInput("zercher squat", 315, bar_weight=25.0, bar_label="Axle Bar")], weeks=[2])
    lift = program.weeks[0].lifts[0]

    assert (lift.bar_weight, lift.bar_label) == (25.0, "Axle Bar")


def test_unknown_week_is_rejected():
    with pytest.raises(ValueError, match="Week"):
        build_program([LiftInput("squat", 455)], weeks=[7])


def test_unknown_render_format_is_rejected():
    program = build_program([LiftInput("squat", 455)], weeks=[1])

    with pytest.raises(ValueError, match="format"):
        render(program, "html")
