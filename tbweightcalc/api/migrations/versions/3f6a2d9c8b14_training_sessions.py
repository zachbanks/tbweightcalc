"""training sessions: the Session log

Revision ID: 3f6a2d9c8b14
Revises: c4d1e8a2b7f3
Create Date: 2026-12-14 20:00:00
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "3f6a2d9c8b14"
down_revision = "c4d1e8a2b7f3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "training_session",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("effort", sa.Integer(), nullable=True),
        sa.Column("notes", sa.String(length=2000), nullable=False),
        sa.Column("block_id", sa.Integer(), nullable=True),
        sa.Column("week", sa.Integer(), nullable=True),
        sa.Column("snapshot", sa.JSON(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("changed_at", sa.DateTime(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["block_id"], ["block.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("training_session", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_training_session_user_id"), ["user_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_training_session_started_at"), ["started_at"], unique=False)
        batch_op.create_index(batch_op.f("ix_training_session_block_id"), ["block_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_training_session_changed_at"), ["changed_at"], unique=False)


def downgrade() -> None:
    op.drop_table("training_session")
