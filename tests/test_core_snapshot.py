"""Program snapshots: a saved Program rebuilds exactly (#13)."""

from __future__ import annotations

import json

from tbweightcalc.core import LiftInput, build_program, program_from_dict, program_to_dict, render


def test_program_round_trips_through_json() -> None:
    program = build_program(
        [
            LiftInput("squat", 455, bar_weight=35, bar_label="Axle Bar"),
            LiftInput("weighted pullup", 267, body_weight=200),
        ]
    )

    restored = program_from_dict(json.loads(json.dumps(program_to_dict(program))))

    assert restored == program
    assert render(restored, "plain") == render(program, "plain")
