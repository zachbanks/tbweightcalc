"""Bar options: one lift, one 1RM, sets for each bar (core seam: build_program + render)."""

import datetime
import json
from typing import Any

from tbweightcalc.core import Bar, LiftInput, build_program, program_from_dict, program_to_dict, render
from tbweightcalc.core.pdf import program_document

AXLE = Bar(weight=25.0, label="Axle Bar")


def _zercher(*extra: Bar) -> LiftInput:
    return LiftInput("zercher squat", 307, extra_bars=extra)


def _week1(lift: LiftInput) -> str:
    return render(build_program([lift], weeks=[1]), "plain")


def test_one_heading_and_one_1rm_line_for_all_bars() -> None:
    output = _week1(_zercher(AXLE))

    assert output.count("ZERCHER SQUAT") == 1
    assert output.count("1RM: 307 lbs") == 1


def test_each_bar_gets_a_label_and_its_own_sets() -> None:
    lines = _week1(_zercher(AXLE)).split("\n")

    standard = lines.index("Standard bar - 45 lbs")
    axle = lines.index("Axle Bar - 25 lbs")
    assert standard < axle
    assert lines[standard + 1] == "• 2 x 5 - 45 lbs - Bar"
    assert lines[axle + 1] == "• 2 x 5 - 25 lbs - Bar"


def test_a_lift_with_one_bar_renders_as_before() -> None:
    lift = LiftInput("zercher squat", 307, bar_weight=25.0, bar_label="Axle Bar")

    assert _week1(lift).split("\n")[2] == "ZERCHER SQUAT (Axle Bar - 25 lbs)"


def test_bar_options_round_trip_through_a_snapshot() -> None:
    program = build_program([_zercher(AXLE)], weeks=[1])

    restored = program_from_dict(json.loads(json.dumps(program_to_dict(program))))

    assert restored == program


def test_old_snapshot_without_bar_options_still_loads() -> None:
    data = program_to_dict(build_program([LiftInput("squat", 400)], weeks=[1]))
    for week in data["weeks"]:
        for lift in week["lifts"]:
            del lift["alternates"]

    restored = program_from_dict(data)

    assert render(restored, "plain") == _week1(LiftInput("squat", 400))


def test_pdf_document_groups_sets_by_bar() -> None:
    doc = program_document(build_program([_zercher(AXLE)], weeks=[1]), "T", datetime.date(2026, 12, 6))
    # Round-trip through JSON, as program.typ reads it, to get plain typed data.
    lift: dict[str, Any] = json.loads(json.dumps(doc))["weeks"][0]["lifts"][0]
    groups: list[dict[str, Any]] = lift["groups"]

    assert lift["heading"] == "ZERCHER SQUAT"
    assert [g["label"] for g in groups] == ["Standard bar - 45 lbs", "Axle Bar - 25 lbs"]
    assert groups[1]["sets"][0]["text"] == "2 x 5 - 25 lbs - Bar"
