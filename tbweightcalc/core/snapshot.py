"""Program snapshots: plain JSON-ready dicts that rebuild the exact Program.

Saved Blocks keep a snapshot so a reprint shows what was generated, even
after the math changes.
"""

from __future__ import annotations

import dataclasses
from typing import Any

from .program import BarSets, LiftWeek, Program, SetLine, Week


def program_to_dict(program: Program) -> dict[str, Any]:
    return dataclasses.asdict(program)


def program_from_dict(data: dict[str, Any]) -> Program:
    return Program(
        template_id=data["template_id"],
        template_version=data["template_version"],
        weeks=tuple(_week(w) for w in data["weeks"]),
    )


def _week(data: dict[str, Any]) -> Week:
    return Week(number=data["number"], percent=data["percent"], lifts=tuple(_lift(lift) for lift in data["lifts"]))


def _lift(data: dict[str, Any]) -> LiftWeek:
    return LiftWeek(
        exercise=data["exercise"],
        one_rm=data["one_rm"],
        body_weight=data["body_weight"],
        bar_weight=data["bar_weight"],
        bar_label=data["bar_label"],
        sets=tuple(SetLine(**s) for s in data["sets"]),
        # Snapshots from before bar options have no "alternates".
        alternates=tuple(_bar_sets(b) for b in data.get("alternates", [])),
    )


def _bar_sets(data: dict[str, Any]) -> BarSets:
    return BarSets(
        bar_weight=data["bar_weight"],
        bar_label=data["bar_label"],
        sets=tuple(SetLine(**s) for s in data["sets"]),
    )
