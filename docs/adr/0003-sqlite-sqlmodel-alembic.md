# SQLite with SQLModel and Alembic

Saved data (Blocks, 1RM history, bodyweight, bars, settings) lives in one
SQLite file on a Docker volume. Models use SQLModel (Pydantic + SQLAlchemy,
so API schemas and tables share types). Every schema change is an Alembic
migration.

v1 has one user and very low write volume. SQLite needs no extra service,
and the homelab nightly backup copies one file.

## Considered Options

- PostgreSQL. Rejected for v1: an extra container to run and back up, with no
  gain at this scale. SQLAlchemy keeps a later move open.
- JSON files, as the CLI uses today. Rejected: no queries for history or
  comparison, and no safe schema changes.

## Consequences

- A Block stores a JSON snapshot of its generated program. Reprints render
  from the snapshot, not from a new calculation, so a later rule change does
  not alter an old Block.
- Weights are stored in pounds with a unit field, so kg can come later
  without a data migration.
