"""The Alembic migrations build exactly the schema the models describe."""

from __future__ import annotations

from pathlib import Path

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from tbweightcalc.api.db import make_engine, migrate
from tbweightcalc.api.models import Base


def test_migrations_match_the_models(tmp_path: Path) -> None:
    engine = make_engine(tmp_path / "schema.db")
    migrate(engine)

    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)

    assert diff == [], "Models changed: run `uv run python scripts/new_migration.py '<message>'`"
