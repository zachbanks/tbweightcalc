"""Sessions: the training log. Offline-ready writes keyed by a client-made UUID (ADR 0007)."""

from __future__ import annotations

import logging
import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select

from .auth import SessionDep, UserDep
from .models import Block, TrainingSession, utcnow

router = APIRouter(prefix="/sessions", tags=["sessions"])
logger = logging.getLogger(__name__)

SessionKind = Literal["strength", "hic", "lss", "other"]


class LiftLog(BaseModel):
    """One planned Lift as logged: its Working sets and what the lifter did."""

    exercise: str = Field(max_length=40)
    set_rep: str = Field(max_length=40, description="The planned Working set, e.g. '(3-5) x 5'")
    weight: float = Field(ge=0, le=2000, description="The planned weight (added weight for the weighted pull-up)")
    sets_min: int = Field(ge=0, le=20)
    sets_max: int = Field(ge=0, le=20)
    sets_done: int = Field(ge=0, le=20)
    changed_weight: float | None = Field(default=None, ge=0, le=2000, description="Never changes 1RM history")
    bar: str | None = Field(default=None, max_length=60)
    bodyweight: float | None = Field(default=None, gt=0, le=1000)
    skipped: bool = False
    notes: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def _sets_fit_the_range(self) -> LiftLog:
        if not self.sets_min <= self.sets_max or self.sets_done > self.sets_max:
            raise ValueError("Sets must satisfy sets_min <= sets_max and sets_done <= sets_max")
        return self


class StrengthSnapshot(BaseModel):
    """The plan a Strength Session was logged against, with each Lift's log."""

    lifts: list[LiftLog] = Field(max_length=10)


class SessionIn(BaseModel):
    """A Session as the client saved it. ``updated_at`` is the client's edit time; the newer write wins."""

    kind: SessionKind
    started_at: datetime = Field(description="Local wall-clock time, no offset")
    ended_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=0, le=1440)
    effort: int | None = Field(default=None, ge=1, le=10)
    notes: str = Field(default="", max_length=2000)
    block_id: int | None = None
    week: int | None = None
    snapshot: StrengthSnapshot | None = None
    updated_at: datetime

    @model_validator(mode="after")
    def _strength_has_a_plan(self) -> SessionIn:
        strength = self.kind == "strength"
        if strength and self.snapshot is None:
            raise ValueError("A Strength Session needs a snapshot")
        if not strength and (self.snapshot is not None or self.block_id is not None or self.week is not None):
            raise ValueError("Only a Strength Session has a Block, a Week and a snapshot")
        return self


class SessionOut(SessionIn):
    id: str
    changed_at: datetime = Field(description="Server time of the last accepted write; pass it to ?since=")
    deleted_at: datetime | None = Field(description="Set when the Session was deleted (a tombstone)")


@router.put("/{session_id}", operation_id="putSession")
def put_session(session_id: uuid.UUID, body: SessionIn, session: SessionDep, user: UserDep) -> SessionOut:
    """Create or update a Session under its client-made UUID."""
    # A Block of another user (or one deleted meanwhile, offline) is not linked; the snapshot still holds.
    if body.block_id is not None and _owned_block_id(session, user.id, body.block_id) is None:
        body = body.model_copy(update={"block_id": None})
    row = _owned(session, user.id, session_id)
    if row is None:
        row = TrainingSession(id=str(session_id), user_id=user.id)
        session.add(row)
    elif row.deleted_at or row.updated_at >= _naive_utc(body.updated_at):
        return _out(row)  # deleted, or an older (or repeated) write: keep what the server has
    _apply(row, body)
    row.changed_at = _naive_utc(utcnow())
    session.commit()
    logger.info("session.saved", extra={"session_kind": body.kind})
    return _out(row)


@router.delete("/{session_id}", operation_id="deleteSession", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: uuid.UUID, session: SessionDep, user: UserDep) -> Response:
    """Delete a Session. It stays as a tombstone so the delete beats any later edit from another device."""
    row = _owned(session, user.id, session_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    if row.deleted_at is None:
        row.deleted_at = row.changed_at = _naive_utc(utcnow())
        session.commit()
        logger.info("session.deleted")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("", operation_id="listSessions")
def list_sessions(
    session: SessionDep,
    user: UserDep,
    kind: SessionKind | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    since: datetime | None = None,
) -> list[SessionOut]:
    """Sessions newest first. Dates are inclusive and match the start date.

    With ``since`` (a ``changed_at`` from an earlier response), only Sessions changed after it come back,
    deleted ones included, so a device can sync.
    """
    query = select(TrainingSession).where(TrainingSession.user_id == user.id)
    if since is None:
        query = query.where(TrainingSession.deleted_at.is_(None))
    else:
        query = query.where(TrainingSession.changed_at > _naive_utc(since))
    if kind:
        query = query.where(TrainingSession.kind == kind)
    if date_from:
        query = query.where(TrainingSession.started_at >= datetime.combine(date_from, time()))
    if date_to:
        query = query.where(TrainingSession.started_at < datetime.combine(date_to + timedelta(days=1), time()))
    query = query.order_by(TrainingSession.started_at.desc(), TrainingSession.id)
    return [_out(row) for row in session.scalars(query).all()]


@router.get("/{session_id}", operation_id="getSession")
def get_session(session_id: uuid.UUID, session: SessionDep, user: UserDep) -> SessionOut:
    row = _owned(session, user.id, session_id)
    if row is None or row.deleted_at:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    return _out(row)


def _owned(session: SessionDep, user_id: int, session_id: uuid.UUID) -> TrainingSession | None:
    """The user's Session with that id, or None when there is none. Another user's Session is not found."""
    row = session.get(TrainingSession, str(session_id))
    if row is not None and row.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    return row


def _owned_block_id(session: SessionDep, user_id: int, block_id: int) -> int | None:
    return session.scalar(select(Block.id).where(Block.id == block_id, Block.user_id == user_id))


def _apply(row: TrainingSession, body: SessionIn) -> None:
    row.kind, row.effort, row.notes = body.kind, body.effort, body.notes
    row.started_at, row.ended_at = body.started_at.replace(tzinfo=None), _wall(body.ended_at)
    row.duration_minutes, row.block_id, row.week = body.duration_minutes, body.block_id, body.week
    row.snapshot = body.snapshot.model_dump() if body.snapshot else None
    row.updated_at = _naive_utc(body.updated_at)


def _wall(value: datetime | None) -> datetime | None:
    return value.replace(tzinfo=None) if value else None


def _naive_utc(value: datetime) -> datetime:
    """UTC without an offset, as SQLite stores it. A naive value is taken as UTC already."""
    return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value


def _aware(value: datetime | None) -> datetime | None:
    return value.replace(tzinfo=timezone.utc) if value else None


def _out(row: TrainingSession) -> SessionOut:
    return SessionOut(
        id=row.id,
        kind=row.kind,  # pyright: ignore[reportArgumentType]
        started_at=row.started_at,
        ended_at=row.ended_at,
        duration_minutes=row.duration_minutes,
        effort=row.effort,
        notes=row.notes,
        block_id=row.block_id,
        week=row.week,
        snapshot=StrengthSnapshot.model_validate(row.snapshot) if row.snapshot else None,
        updated_at=row.updated_at.replace(tzinfo=timezone.utc),
        changed_at=row.changed_at.replace(tzinfo=timezone.utc),
        deleted_at=_aware(row.deleted_at),
    )
