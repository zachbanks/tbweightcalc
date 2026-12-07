"""The bar options migration folds a lift entered twice (once per bar) into one lift with bar options."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import Engine

from tbweightcalc.api.db import MIGRATIONS, make_engine

BEFORE = "716f48420d64"


def _alembic(engine: Engine, action: str, revision: str) -> None:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        getattr(command, action)(config, revision)


def _lift(exercise: str, one_rm: float, bar_weight: float = 45, bar_label: str | None = None) -> dict[str, Any]:
    return {
        "exercise": exercise,
        "one_rm": one_rm,
        "body_weight": None,
        "bar_weight": bar_weight,
        "bar_label": bar_label,
    }


def _week_lift(lift: dict[str, Any], top: float) -> dict[str, Any]:
    return {**lift, "sets": [{"sets": "3-5", "reps": 5, "weight": top, "plates": ""}]}


def _block_with(engine: Engine, lifts: list[dict[str, Any]], tops: list[float]) -> None:
    program = {
        "template_id": "max_strength",
        "template_version": 1,
        "weeks": [
            {"number": 1, "percent": 70, "lifts": [_week_lift(lift, t) for lift, t in zip(lifts, tops, strict=True)]}
        ],
    }
    with engine.begin() as c:
        c.execute(sa.text("INSERT INTO user (id, login, display_name, created_at) VALUES (1, 'a', 'A', '2026-01-01')"))
        c.execute(
            sa.text(
                "INSERT INTO block (user_id, title, start_date, template_id, template_version, core_version,"
                " weeks, lifts, program, created_at, updated_at) VALUES (1, 'TB', '2026-07-13', 'max_strength', 1,"
                " '1', NULL, :lifts, :program, '2026-07-13', '2026-07-13')"
            ),
            {"lifts": json.dumps(lifts), "program": json.dumps(program)},
        )


def _saved(engine: Engine) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    with engine.connect() as c:
        lifts, program = c.execute(sa.text("SELECT lifts, program FROM block")).one()
    return json.loads(lifts), json.loads(program)


def _migrated(tmp_path: Path, lifts: list[dict[str, Any]], tops: list[float]) -> Engine:
    engine = make_engine(tmp_path / "t.db")
    _alembic(engine, "upgrade", BEFORE)
    _block_with(engine, lifts, tops)
    _alembic(engine, "upgrade", "head")
    return engine


def test_a_lift_entered_once_per_bar_becomes_one_lift_with_bar_options(tmp_path: Path) -> None:
    lifts = [_lift("zercher squat", 307), _lift("bench press", 300), _lift("zercher squat", 307, 25, "Axle Bar")]
    engine = _migrated(tmp_path, lifts, [215, 210, 215])

    saved, program = _saved(engine)

    assert [lift["exercise"] for lift in saved] == ["zercher squat", "bench press"]
    assert saved[0]["bar_weight"] == 45
    assert saved[0]["extra_bars"] == [{"bar_weight": 25, "bar_label": "Axle Bar"}]
    [zercher, bench] = program["weeks"][0]["lifts"]
    assert bench["exercise"] == "bench press"
    assert zercher["alternates"] == [
        {"bar_weight": 25, "bar_label": "Axle Bar", "sets": [{"sets": "3-5", "reps": 5, "weight": 215, "plates": ""}]}
    ]


def test_the_same_lift_with_a_different_1rm_stays_two_lifts(tmp_path: Path) -> None:
    lifts = [_lift("zercher squat", 307), _lift("zercher squat", 290, 25, "Axle Bar")]
    engine = _migrated(tmp_path, lifts, [215, 205])

    saved, program = _saved(engine)

    assert len(saved) == 2
    assert len(program["weeks"][0]["lifts"]) == 2


def test_downgrade_splits_bar_options_back_into_lifts(tmp_path: Path) -> None:
    lifts = [_lift("zercher squat", 307), _lift("zercher squat", 307, 25, "Axle Bar")]
    engine = _migrated(tmp_path, lifts, [215, 215])

    _alembic(engine, "downgrade", BEFORE)

    saved, program = _saved(engine)
    assert saved == lifts
    assert [lift["bar_label"] for lift in program["weeks"][0]["lifts"]] == [None, "Axle Bar"]
    assert all("alternates" not in lift for lift in program["weeks"][0]["lifts"])
