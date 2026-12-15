"""block dates: optional start date, end date

Revision ID: c4d1e8a2b7f3
Revises: 9a39c506c1d9
Create Date: 2026-12-14 10:00:00
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "c4d1e8a2b7f3"
down_revision = "9a39c506c1d9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("block", schema=None) as batch_op:
        batch_op.alter_column("start_date", existing_type=sa.Date(), nullable=True)
        batch_op.add_column(sa.Column("end_date", sa.Date(), nullable=True))


def downgrade() -> None:
    # Blocks that were never started get their created date back, so the NOT NULL holds.
    op.execute("UPDATE block SET start_date = date(created_at) WHERE start_date IS NULL")
    with op.batch_alter_table("block", schema=None) as batch_op:
        batch_op.drop_column("end_date")
        batch_op.alter_column("start_date", existing_type=sa.Date(), nullable=False)
