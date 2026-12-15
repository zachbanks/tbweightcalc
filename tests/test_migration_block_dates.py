"""The block dates migration keeps every Block's start date and gives it no end date (#97)."""

from __future__ import annotations

from pathlib import Path

import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import Engine

from tbweightcalc.api.db import MIGRATIONS, make_engine, migrate

BEFORE = "9a39c506c1d9"  # Current Block and Week, the revision before block dates


def _upgrade(engine: Engine, revision: str) -> None:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, revision)


def test_existing_blocks_keep_their_start_date_and_have_no_end_date(tmp_path: Path) -> None:
    engine = make_engine(tmp_path / "old.db")
    _upgrade(engine, BEFORE)
    with engine.begin() as connection:
        connection.execute(
            sa.text("INSERT INTO user (id, login, display_name, created_at) VALUES (1, 'me', '', '2026-01-01')")
        )
        connection.execute(
            sa.text(
                "INSERT INTO block (id, user_id, title, start_date, template_id, template_version, core_version,"
                " weeks, lifts, program, is_current, current_week, created_at, updated_at) VALUES (7, 1, 'Old',"
                " '2026-01-05', 'max-strength', 1, '1.0', NULL, '[]', '{}', 1, 3, '2026-01-05', '2026-01-05')"
            )
        )

    migrate(engine)

    with engine.connect() as connection:
        row = connection.execute(
            sa.text("SELECT id, title, start_date, end_date, is_current, current_week FROM block")
        ).one()
    assert tuple(row) == (7, "Old", "2026-01-05", None, 1, 3)


def test_downgrade_gives_a_block_not_started_its_created_date(tmp_path: Path) -> None:
    engine = make_engine(tmp_path / "new.db")
    migrate(engine)
    with engine.begin() as connection:
        connection.execute(
            sa.text("INSERT INTO user (id, login, display_name, created_at) VALUES (1, 'me', '', '2026-01-01')")
        )
        connection.execute(
            sa.text(
                "INSERT INTO block (id, user_id, title, start_date, end_date, template_id, template_version,"
                " core_version, weeks, lifts, program, is_current, current_week, created_at, updated_at) VALUES"
                " (8, 1, 'Planned', NULL, NULL, 'max-strength', 1, '1.0', NULL, '[]', '{}', 0, 1,"
                " '2026-03-02 10:00:00', '2026-03-02 10:00:00')"
            )
        )

    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, BEFORE)

    with engine.connect() as connection:
        start = connection.execute(sa.text("SELECT start_date FROM block WHERE id = 8")).scalar_one()
        columns = {c["name"] for c in sa.inspect(connection).get_columns("block")}
    assert (start, "end_date" in columns) == ("2026-03-02", False)
