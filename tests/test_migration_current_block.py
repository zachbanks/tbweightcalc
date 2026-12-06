"""The current block migration keeps existing Blocks, with no Current Block flag and no Current Week (#82)."""

from __future__ import annotations

from pathlib import Path

import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import Engine

from tbweightcalc.api.db import MIGRATIONS, make_engine, migrate

BEFORE = "5b2e9c1f7a30"  # bar options, the revision before Current Block


def _upgrade(engine: Engine, revision: str) -> None:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, revision)


def test_existing_blocks_are_not_current_and_start_at_their_first_week(tmp_path: Path) -> None:
    engine = make_engine(tmp_path / "old.db")
    _upgrade(engine, BEFORE)
    with engine.begin() as connection:
        connection.execute(
            sa.text("INSERT INTO user (id, login, display_name, created_at) VALUES (1, 'me', '', '2026-01-01')")
        )
        connection.execute(
            sa.text(
                "INSERT INTO block (id, user_id, title, start_date, template_id, template_version, core_version,"
                " weeks, lifts, program, created_at, updated_at) VALUES (7, 1, 'Old', '2026-01-05', 'max-strength',"
                " 1, '1.0', NULL, '[]', '{}', '2026-01-05', '2026-01-05')"
            )
        )

    migrate(engine)

    with engine.connect() as connection:
        row = connection.execute(sa.text("SELECT id, title, is_current, current_week FROM block")).one()
    assert tuple(row) == (7, "Old", 0, None)
