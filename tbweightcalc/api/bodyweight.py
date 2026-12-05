"""Bodyweight log: dated entries, newest first. New Block uses the latest for the weighted pull-up."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from .auth import SessionDep, UserDep
from .models import BodyweightEntry

router = APIRouter(prefix="/bodyweight", tags=["bodyweight"])


class BodyweightIn(BaseModel):
    """A bodyweight in lb. ``measured_on`` defaults to today."""

    measured_on: date | None = None
    weight: float = Field(gt=0, le=1000)


class BodyweightOut(BaseModel):
    id: int
    measured_on: date
    weight: float


@router.get("", operation_id="listBodyweight")
def list_bodyweight(session: SessionDep, user: UserDep) -> list[BodyweightOut]:
    """Entries newest first: the first one is the latest bodyweight."""
    query = (
        select(BodyweightEntry)
        .where(BodyweightEntry.user_id == user.id)
        .order_by(BodyweightEntry.measured_on.desc(), BodyweightEntry.id.desc())
    )
    return [_out(entry) for entry in session.scalars(query).all()]


@router.post("", operation_id="createBodyweight", status_code=status.HTTP_201_CREATED)
def create_bodyweight(body: BodyweightIn, session: SessionDep, user: UserDep) -> BodyweightOut:
    entry = BodyweightEntry(user_id=user.id, measured_on=body.measured_on or date.today(), weight=body.weight)
    session.add(entry)
    session.commit()
    return _out(entry)


@router.put("/{entry_id}", operation_id="updateBodyweight")
def update_bodyweight(entry_id: int, body: BodyweightIn, session: SessionDep, user: UserDep) -> BodyweightOut:
    entry = _owned_entry(session, user.id, entry_id)
    entry.measured_on, entry.weight = body.measured_on or entry.measured_on, body.weight
    session.commit()
    return _out(entry)


@router.delete("/{entry_id}", operation_id="deleteBodyweight", status_code=status.HTTP_204_NO_CONTENT)
def delete_bodyweight(entry_id: int, session: SessionDep, user: UserDep) -> Response:
    session.delete(_owned_entry(session, user.id, entry_id))
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _out(entry: BodyweightEntry) -> BodyweightOut:
    return BodyweightOut(id=entry.id, measured_on=entry.measured_on, weight=entry.weight)


def _owned_entry(session: SessionDep, user_id: int, entry_id: int) -> BodyweightEntry:
    entry = session.get(BodyweightEntry, entry_id)
    if entry is None or entry.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bodyweight entry not found")
    return entry
