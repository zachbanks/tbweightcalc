"""bar options: fold a lift entered once per bar into one lift with bar options

Revision ID: 5b2e9c1f7a30
Revises: 716f48420d64
Create Date: 2026-12-06 12:30:00

Before bar options, a lift done on two bars (a Zercher squat on a standard
bar and on an axle) was entered twice in a Block. This folds each later
entry with the same exercise and 1RM into the first one's bar options, in
the saved inputs and in the program snapshot. The sets are kept as they
were saved; only their grouping changes. Bodyweight lifts are left alone.
"""

from __future__ import annotations

import json
from typing import Any

import sqlalchemy as sa
from alembic import op

revision = "5b2e9c1f7a30"
down_revision = "716f48420d64"
branch_labels = None
depends_on = None

MAX_BAR_OPTIONS = 3
Lift = dict[str, Any]


def upgrade() -> None:
    _rewrite(_fold)


def downgrade() -> None:
    _rewrite(_unfold)


def _rewrite(change: Any) -> None:
    connection = op.get_bind()
    rows = connection.execute(sa.text("SELECT id, lifts, program FROM block")).all()
    for block_id, lifts_json, program_json in rows:
        lifts, program = _load(lifts_json), _load(program_json)
        changed = change(lifts, program)
        if changed is None:
            continue
        connection.execute(
            sa.text("UPDATE block SET lifts = :lifts, program = :program WHERE id = :id"),
            {"lifts": json.dumps(changed[0]), "program": json.dumps(changed[1]), "id": block_id},
        )


def _load(value: Any) -> Any:
    return json.loads(value) if isinstance(value, str) else value


def _bar(lift: Lift) -> tuple[float, str | None]:
    return (lift.get("bar_weight", 45), lift.get("bar_label"))


def _merge_plan(lifts: list[Lift]) -> dict[int, int]:
    """Which lift (by index) folds into which earlier lift: same exercise and 1RM, a new bar, room left."""
    plan: dict[int, int] = {}
    first: dict[tuple[str, float], int] = {}
    for i, lift in enumerate(lifts):
        if lift.get("body_weight") is not None:
            continue
        key = (lift["exercise"], lift["one_rm"])
        if key not in first:
            first[key] = i
            continue
        main = first[key]
        bars = [_bar(lifts[main])] + [_bar(lifts[j]) for j, m in plan.items() if m == main]
        if _bar(lift) not in bars and len(bars) <= MAX_BAR_OPTIONS:
            plan[i] = main
    return plan


def _snapshot_matches(lifts: list[Lift], program: dict[str, Any]) -> bool:
    """The snapshot holds one entry per input lift, in order, in every week."""
    return all(
        len(week["lifts"]) == len(lifts)
        and all(w["exercise"] == lift["exercise"] for w, lift in zip(week["lifts"], lifts, strict=True))
        for week in program.get("weeks", [])
    )


def _fold(lifts: list[Lift], program: dict[str, Any]) -> tuple[list[Lift], dict[str, Any]] | None:
    plan = _merge_plan(lifts)
    if not plan or not _snapshot_matches(lifts, program):
        return None
    new_lifts = [dict(lift) for lift in lifts]
    for i, main in plan.items():
        weight, label = _bar(lifts[i])
        new_lifts[main].setdefault("extra_bars", []).append({"bar_weight": weight, "bar_label": label})
    for week in program["weeks"]:
        week_lifts = [dict(lift) for lift in week["lifts"]]
        for i, main in plan.items():
            moved = week_lifts[i]
            week_lifts[main].setdefault("alternates", []).append(
                {"bar_weight": moved["bar_weight"], "bar_label": moved["bar_label"], "sets": moved["sets"]}
            )
        week["lifts"] = [lift for i, lift in enumerate(week_lifts) if i not in plan]
    return [lift for i, lift in enumerate(new_lifts) if i not in plan], program


def _unfold(lifts: list[Lift], program: dict[str, Any]) -> tuple[list[Lift], dict[str, Any]] | None:
    if not any("extra_bars" in lift for lift in lifts):
        return None
    new_lifts: list[Lift] = []
    for lift in lifts:
        main = {k: v for k, v in lift.items() if k != "extra_bars"}
        new_lifts.append(main)
        for bar in lift.get("extra_bars", []):
            new_lifts.append({**main, "bar_weight": bar["bar_weight"], "bar_label": bar.get("bar_label")})
    for week in program.get("weeks", []):
        week_lifts: list[Lift] = []
        for lift in week["lifts"]:
            main = {k: v for k, v in lift.items() if k != "alternates"}
            week_lifts.append(main)
            week_lifts.extend({**main, **alternate} for alternate in lift.get("alternates", []))
        week["lifts"] = week_lifts
    return new_lifts, program
