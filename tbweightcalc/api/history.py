"""1RM history: dated 1RM entries per lift. Saving a Block records its 1RMs."""

from __future__ import annotations

from datetime import date
from typing import cast

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core import Template
from .auth import SessionDep, UserDep
from .exercises import TemplateDep
from .history_schemas import ChangeUnit, EntryKind, OneRmEntryIn, OneRmEntryOut
from .models import Block, OneRmEntry
from .schemas import BODYWEIGHT_KIND, SavedLift, for_template

router = APIRouter(prefix="/one-rm-entries", tags=["history"])


@router.get("", operation_id="listOneRmEntries")
def list_entries(session: SessionDep, user: UserDep, exercise: str | None = None) -> list[OneRmEntryOut]:
    """Newest first."""
    query = select(OneRmEntry).where(OneRmEntry.user_id == user.id)
    if exercise is not None:
        query = query.where(OneRmEntry.exercise == exercise)
    entries = session.scalars(query.order_by(OneRmEntry.entry_date.desc(), OneRmEntry.id.desc())).all()
    return [entry_out(e) for e in entries]


@router.post("", operation_id="createOneRmEntry", status_code=status.HTTP_201_CREATED)
def create_entry(body: OneRmEntryIn, session: SessionDep, user: UserDep, template: TemplateDep) -> OneRmEntryOut:
    entry = OneRmEntry(user_id=user.id)
    _apply(entry, for_template(body, template))
    session.add(entry)
    session.commit()
    return entry_out(entry)


@router.put("/{entry_id}", operation_id="updateOneRmEntry")
def update_entry(
    entry_id: int, body: OneRmEntryIn, session: SessionDep, user: UserDep, template: TemplateDep
) -> OneRmEntryOut:
    entry = _owned_entry(session, user.id, entry_id)
    _apply(entry, for_template(body, template))
    entry.block_id = None
    session.commit()
    return entry_out(entry)


@router.delete("/{entry_id}", operation_id="deleteOneRmEntry", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(entry_id: int, session: SessionDep, user: UserDep) -> Response:
    session.delete(_owned_entry(session, user.id, entry_id))
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def record_block(session: Session, block: Block, template: Template) -> None:
    """Add a 'block' entry per lift, unless it equals that lift's latest entry. The caller commits."""
    for lift in (SavedLift.model_validate(raw) for raw in block.lifts):
        rule = template.rule(lift.exercise)
        body_weight = lift.body_weight if rule is not None and rule.kind == BODYWEIGHT_KIND else None
        weight = lift.one_rm - (body_weight or 0)
        latest = session.scalars(
            select(OneRmEntry)
            .where(OneRmEntry.user_id == block.user_id, OneRmEntry.exercise == lift.exercise)
            .order_by(OneRmEntry.entry_date.desc(), OneRmEntry.id.desc())
            .limit(1)
        ).first()
        if latest is not None and (latest.weight, latest.body_weight) == (weight, body_weight):
            continue
        session.add(
            OneRmEntry(
                user_id=block.user_id,
                exercise=lift.exercise,
                entry_date=block.start_date,
                kind="block",
                weight=weight,
                body_weight=body_weight,
                note=block.title,
                block_id=block.id,
            )
        )


def entry_out(entry: OneRmEntry) -> OneRmEntryOut:
    return OneRmEntryOut(
        id=entry.id,
        exercise=entry.exercise,
        entry_date=entry.entry_date,
        kind=cast(EntryKind, entry.kind),
        weight=entry.weight,
        body_weight=entry.body_weight,
        one_rm=entry.weight + (entry.body_weight or 0),
        reps=entry.reps,
        base=entry.base,
        change=entry.change,
        change_unit=cast(ChangeUnit | None, entry.change_unit),
        note=entry.note,
        block_id=entry.block_id,
    )


def _apply(entry: OneRmEntry, body: OneRmEntryIn) -> None:
    entry.exercise = body.exercise
    entry.entry_date = body.entry_date or date.today()
    entry.kind = body.kind
    entry.weight = body.resolved_weight()
    entry.body_weight = body.body_weight
    entry.base = body.weight if body.kind != "tested" else None
    entry.reps = body.reps if body.kind == "estimated" else None
    entry.change = body.change if body.kind == "adjusted" else None
    entry.change_unit = body.change_unit if body.kind == "adjusted" else None
    entry.note = body.note


def _owned_entry(session: Session, user_id: int, entry_id: int) -> OneRmEntry:
    entry = session.get(OneRmEntry, entry_id)
    if entry is None or entry.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "1RM entry not found")
    return entry
