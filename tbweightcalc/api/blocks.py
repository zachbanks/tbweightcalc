"""Saved Blocks: create, list, get, delete. Reprints render from the snapshot; saving records 1RM history."""

from __future__ import annotations

import logging
from datetime import date
from importlib.metadata import version
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ..core import MAX_STRENGTH, Template, build_program, program_from_dict, program_to_dict
from .auth import SessionDep, UserDep
from .exercises import TemplateDep
from .history import record_block
from .models import Block
from .output import FILE_RESPONSES, file_response
from .programs import program_out
from .schemas import (
    BlockDatesIn,
    BlockIn,
    BlockOut,
    BlockSummary,
    CurrentWeekIn,
    LiftSummary,
    NextTitle,
    SavedLift,
    for_template,
)
from .settings import OutputSettings, SettingsDep, user_titles

router = APIRouter(prefix="/blocks", tags=["blocks"])
logger = logging.getLogger(__name__)
# Block.dated_on in SQL: the start date, else the created date for a Block not started yet.
BLOCK_DATE = func.coalesce(Block.start_date, func.date(Block.created_at))


def core_version() -> str:
    return version("tbweightcalc")


@router.post("", operation_id="createBlock", status_code=status.HTTP_201_CREATED)
def create_block(
    body: BlockIn, session: SessionDep, user: UserDep, settings: SettingsDep, template: TemplateDep
) -> BlockOut:
    block = add_block(session, user.id, for_template(body, template), settings, template)
    make_current(session, block)
    session.commit()
    logger.info("block.created", extra={"block_id": block.id, "lift_count": len(block.lifts)})
    return block_out(block, settings)


def add_block(session: Session, user_id: int, body: BlockIn, settings: OutputSettings, template: Template) -> Block:
    """Build and add a Block with its 1RM history entries. The caller commits.

    ``body`` must be checked against ``template`` (the user's exercises) already.
    """
    start = body.chosen_start()
    lifts = [lift.to_core() for lift in body.lifts]
    program = build_program(lifts, weeks=body.weeks, template=template)
    block = Block(
        user_id=user_id,
        title=block_title(body, start or date.today(), settings, user_titles(session, user_id)),
        start_date=start,
        template_id=MAX_STRENGTH.id,
        template_version=MAX_STRENGTH.version,
        core_version=core_version(),
        weeks=body.weeks,
        lifts=saved_lifts(body),
        program=program_to_dict(program),
    )
    session.add(block)
    session.flush()
    record_block(session, block, template)
    return block


def block_title(body: BlockIn, start: date, settings: OutputSettings, taken: list[str]) -> str:
    """The title a Block is saved with: as given, else the settings' template for ``start``.

    ``taken`` are the user's Block titles, which give the next Block number.
    """
    return (body.title or "").strip() or settings.title_for(start, taken)


def saved_lifts(body: BlockIn) -> list[dict[str, Any]]:
    """The lifts as a Block saves them."""
    return [SavedLift.model_validate(lift.model_dump()).model_dump() for lift in body.lifts]


@router.get("", operation_id="listBlocks")
def list_blocks(session: SessionDep, user: UserDep) -> list[BlockSummary]:
    blocks = session.scalars(
        select(Block).where(Block.user_id == user.id).order_by(BLOCK_DATE.desc(), Block.id.desc())
    ).all()
    return [
        BlockSummary(
            id=b.id,
            title=b.title,
            start_date=b.start_date,
            end_date=b.end_date,
            created_at=b.created_at,
            lifts=[
                LiftSummary(exercise=lift.exercise, one_rm=lift.one_rm, bars=lift.bar_names())
                for lift in _saved_lifts(b)
            ],
            is_current=b.is_current,
        )
        for b in blocks
    ]


@router.get("/next-title", operation_id="getNextBlockTitle")
def get_next_title(
    session: SessionDep, user: UserDep, settings: SettingsDep, start_date: date | None = None
) -> NextTitle:
    """The name the title template gives a Block starting on ``start_date`` (default today)."""
    return NextTitle(title=settings.title_for(start_date or date.today(), user_titles(session, user.id)))


@router.get("/current", operation_id="getCurrentBlock")
def get_current_block(session: SessionDep, user: UserDep, settings: SettingsDep) -> BlockOut | None:
    """The Current Block; else the Block with the latest start (or created) date; else null with no Blocks."""
    newest_first = (Block.is_current.desc(), BLOCK_DATE.desc(), Block.id.desc())
    block = session.scalars(select(Block).where(Block.user_id == user.id).order_by(*newest_first).limit(1)).first()
    return block_out(block, settings) if block else None


@router.put("/{block_id}/current", operation_id="makeBlockCurrent", status_code=status.HTTP_204_NO_CONTENT)
def make_block_current(block_id: int, session: SessionDep, user: UserDep) -> Response:
    """Make the Block the Current Block. Clears the flag on the user's other Blocks."""
    make_current(session, owned_block(session, user, block_id))
    session.commit()
    logger.info("block.made_current", extra={"block_id": block_id})
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{block_id}/week", operation_id="setCurrentWeek", status_code=status.HTTP_204_NO_CONTENT)
def set_current_week(block_id: int, body: CurrentWeekIn, session: SessionDep, user: UserDep) -> Response:
    """Set the Block's Current Week. The week must be one of the Block's Weeks (422 otherwise)."""
    block = owned_block(session, user, block_id)
    weeks = block.weeks or list(MAX_STRENGTH.weeks)
    if body.week not in weeks:
        logger.info("block.week_rejected", extra={"block_id": block_id, "week": body.week})
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"Week must be one of {weeks} for this Block, got {body.week}"
        )
    block.current_week = body.week
    session.commit()
    logger.info("block.week_set", extra={"block_id": block_id, "week": body.week})
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{block_id}/dates", operation_id="setBlockDates", status_code=status.HTTP_204_NO_CONTENT)
def set_block_dates(block_id: int, body: BlockDatesIn, session: SessionDep, user: UserDep) -> Response:
    """Set the Block's start and end dates. Finish Block sends today's date as the end date."""
    block = owned_block(session, user, block_id)
    block.start_date, block.end_date = body.start_date, body.end_date
    session.commit()
    logger.info("block.dates_set", extra={"block_id": block_id, "started": bool(body.start_date)})
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def make_current(session: Session, block: Block) -> None:
    """Flag ``block`` as the Current Block and clear the user's others. The caller commits."""
    session.execute(update(Block).where(Block.user_id == block.user_id, Block.id != block.id).values(is_current=False))
    block.is_current = True


@router.get("/{block_id}", operation_id="getBlock")
def get_block(block_id: int, session: SessionDep, user: UserDep, settings: SettingsDep) -> BlockOut:
    return block_out(owned_block(session, user, block_id), settings)


@router.get("/{block_id}/export", operation_id="exportBlock", responses=FILE_RESPONSES, response_class=Response)
def export_block(
    block_id: int,
    session: SessionDep,
    user: UserDep,
    settings: SettingsDep,
    format: Literal["text", "markdown", "pdf"] = "pdf",
) -> Response:
    """The saved program as a file, rendered from the snapshot in the user's output settings."""
    block = owned_block(session, user, block_id)
    return file_response(program_from_dict(block.program), block.title, format, settings.formatting())


@router.delete("/{block_id}", operation_id="deleteBlock", status_code=status.HTTP_204_NO_CONTENT)
def delete_block(block_id: int, session: SessionDep, user: UserDep) -> Response:
    session.delete(owned_block(session, user, block_id))
    session.commit()
    logger.info("block.deleted", extra={"block_id": block_id})
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def owned_block(session: SessionDep, user: UserDep, block_id: int) -> Block:
    block = session.get(Block, block_id)
    if block is None or block.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Block not found")
    return block


def block_out(block: Block, settings: OutputSettings) -> BlockOut:
    program = program_from_dict(block.program)
    return BlockOut(
        id=block.id,
        title=block.title,
        start_date=block.start_date,
        end_date=block.end_date,
        created_at=block.created_at,
        updated_at=block.updated_at,
        template_id=block.template_id,
        template_version=block.template_version,
        core_version=block.core_version,
        weeks=block.weeks,
        lifts=_saved_lifts(block),
        program=program_out(program, block.title, settings.formatting()),
        is_current=block.is_current,
        current_week=block.current_week,
    )


def _saved_lifts(block: Block) -> list[SavedLift]:
    return [SavedLift.model_validate(lift) for lift in block.lifts]
