"""Database tables (SQLAlchemy 2.0 typed ORM). Every user-owned row carries ``user_id``."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class Block(Base):
    """A saved Block: the inputs as given and a snapshot of the generated Program."""

    __tablename__ = "block"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    # None means not started yet; dated_on then uses the created date.
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    template_id: Mapped[str] = mapped_column(String(40))
    template_version: Mapped[int]
    core_version: Mapped[str] = mapped_column(String(40))
    weeks: Mapped[list[int] | None] = mapped_column(JSON)
    lifts: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    program: Mapped[dict[str, Any]] = mapped_column(JSON)
    # The Current Block: at most one per user (the API keeps it so). Its Current Week; None is the first Week.
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    current_week: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)

    @property
    def dated_on(self) -> date:
        """The start date, or the created date for a Block not started yet. Needs a flushed Block."""
        return self.start_date or self.created_at.date()


class Bar(Base):
    """A named bar (for example 'Axle Bar', 25 lb). ``name_key`` is the case-folded name, unique per user."""

    __tablename__ = "bar"
    __table_args__ = (UniqueConstraint("user_id", "name_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(60))
    name_key: Mapped[str] = mapped_column(String(60))
    weight: Mapped[float] = mapped_column(Float)


class Exercise(Base):
    """A custom exercise. ``kind`` is 'barbell' or 'bodyweight'; ``name_key`` is the case-folded name."""

    __tablename__ = "exercise"
    __table_args__ = (UniqueConstraint("user_id", "name_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(40))
    name_key: Mapped[str] = mapped_column(String(40))
    kind: Mapped[str] = mapped_column(String(20))


class CustomLiftPreset(Base):
    """A custom Lift preset: a name and an ordered list of exercise names (built-in or custom)."""

    __tablename__ = "lift_preset"
    __table_args__ = (UniqueConstraint("user_id", "name_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(40))
    name_key: Mapped[str] = mapped_column(String(40))
    exercises: Mapped[list[str]] = mapped_column(JSON)


class BodyweightEntry(Base):
    """A dated bodyweight (lb). The weighted pull-up uses the latest one."""

    __tablename__ = "bodyweight_entry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id", ondelete="CASCADE"), index=True)
    measured_on: Mapped[date] = mapped_column(Date, index=True)
    weight: Mapped[float] = mapped_column(Float)


class OneRmEntry(Base):
    """A dated 1RM for one lift. ``weight`` is the 1RM, or the added weight for the weighted pull-up.

    ``base``, ``reps``, ``change`` and ``change_unit`` keep the inputs of estimated and adjusted entries.
    """

    __tablename__ = "one_rm_entry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id", ondelete="CASCADE"), index=True)
    exercise: Mapped[str] = mapped_column(String(40))
    entry_date: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(String(20))
    weight: Mapped[float] = mapped_column(Float)
    body_weight: Mapped[float | None] = mapped_column(Float, nullable=True)
    base: Mapped[float | None] = mapped_column(Float, nullable=True)
    reps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    change: Mapped[float | None] = mapped_column(Float, nullable=True)
    change_unit: Mapped[str | None] = mapped_column(String(10), nullable=True)
    note: Mapped[str] = mapped_column(String(500), default="")
    block_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("block.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class TrainingSession(Base):
    """A Session: one dated workout of one kind. Named so it does not clash with the database session.

    ``id`` is a UUID the client makes, so a Session can be saved offline first. ``updated_at`` is the
    client's edit time (the newer write wins); ``changed_at`` is the server's time of the last accepted
    write, which ``?since=`` sync uses. ``deleted_at`` is a tombstone: once set, later writes are ignored.
    """

    __tablename__ = "training_session"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    # Local wall-clock time, as the lifter saw it.
    started_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    effort: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str] = mapped_column(String(2000), default="")
    block_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("block.id", ondelete="SET NULL"), nullable=True, index=True
    )
    week: Mapped[int | None] = mapped_column(Integer, nullable=True)
    snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime)
    changed_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class UserSettings(Base):
    """How one user's text, Markdown and PDF output looks. No row means the defaults."""

    __tablename__ = "user_settings"

    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), primary_key=True)
    weight_unit: Mapped[str] = mapped_column(String(20))
    show_weight_decimals: Mapped[bool] = mapped_column(Boolean)
    bar_indicator: Mapped[str] = mapped_column(String(40))
    title_template: Mapped[str] = mapped_column(String(120))
    date_format: Mapped[str] = mapped_column(String(40))
