"""Custom exercises use the standard Max Strength sets of their kind (#55)."""

from __future__ import annotations

import pytest

from tbweightcalc.core import MAX_STRENGTH, LiftInput, build_program, render


def test_custom_barbell_exercise_uses_the_press_rule() -> None:
    template = MAX_STRENGTH.with_exercises({"Pin Press": "barbell"})

    assert template.rule("Pin Press") == MAX_STRENGTH.rule("bench press")
    assert template.set_schemes("Pin Press", 3) == MAX_STRENGTH.set_schemes("overhead press", 3)


def test_custom_bodyweight_exercise_uses_the_weighted_pullup_rule() -> None:
    template = MAX_STRENGTH.with_exercises({"Weighted Dip": "bodyweight"})

    assert template.rule("Weighted Dip") == MAX_STRENGTH.rule("weighted pullup")


def test_with_exercises_keeps_the_template_identity_and_builtins() -> None:
    template = MAX_STRENGTH.with_exercises({"Pin Press": "barbell", "squat": "bodyweight"})

    assert (template.id, template.version, template.weeks) == (
        MAX_STRENGTH.id,
        MAX_STRENGTH.version,
        MAX_STRENGTH.weeks,
    )
    assert template.rule("squat") == MAX_STRENGTH.rule("squat")
    assert MAX_STRENGTH.rule("Pin Press") is None
    assert MAX_STRENGTH.with_exercises({}) is MAX_STRENGTH


def test_unknown_kind_is_rejected() -> None:
    with pytest.raises(ValueError, match="kind"):
        MAX_STRENGTH.with_exercises({"Sled": "sled"})


def test_build_program_with_custom_exercises_matches_the_builtin_of_its_kind() -> None:
    template = MAX_STRENGTH.with_exercises({"Pin Press": "barbell", "Weighted Dip": "bodyweight"})

    custom = build_program(
        [LiftInput("Pin Press", 200), LiftInput("Weighted Dip", 250, body_weight=200)], template=template
    )
    builtin = build_program([LiftInput("bench press", 200), LiftInput("weighted pullup", 250, body_weight=200)])

    for got, want in zip(custom.weeks, builtin.weeks, strict=True):
        assert [lift.sets for lift in got.lifts] == [lift.sets for lift in want.lifts]
    text = render(custom, "plain")
    assert "PIN PRESS" in text
    assert "WEIGHTED DIP" in text
