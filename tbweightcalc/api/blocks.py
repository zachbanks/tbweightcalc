"""Saved Blocks: create, list, get, delete. Reprints render from the snapshot; saving records 1RM history."""

from __future__ import annotations

from datetime import date
from importlib.metadata import version
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core import MAX_STRENGTH, Template, build_program, program_from_dict, program_to_dict
from .auth import SessionDep, UserDep
from .exercises import TemplateDep
from .history import record_block
from .models import Block
from .output import FILE_RESPONSES, file_response
from .programs import program_out
from .schemas import BlockIn, BlockOut, BlockSummary, LiftSummary, SavedLift, for_template
from .settings import OutputSettings, SettingsDep

router = APIRouter(prefix="/blocks", tags=["blocks"])


def core_version() -> str:
    return version("tbweightcalc")


@router.post("", operation_id="createBlock", status_code=status.HTTP_201_CREATED)
def create_block(
    body: BlockIn, session: SessionDep, user: UserDep, settings: SettingsDep, template: TemplateDep
) -> BlockOut:
    block = add_block(session, user.id, for_template(body, template), settings, template)
    session.commit()
    return block_out(block, settings)


def add_block(session: Session, user_id: int, body: BlockIn, settings: OutputSettings, template: Template) -> Block:
    """Build and add a Block with its 1RM history entries. The caller commits.

    ``body`` must be checked against ``template`` (the user's exercises) already.
    """
    start = body.start_date or date.today()
    lifts = [lift.to_core() for lift in body.lifts]
    program = build_program(lifts, weeks=body.weeks, template=template)
    block = Block(
        user_id=user_id,
        title=block_title(body, start, settings),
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


def block_title(body: BlockIn, start: date, settings: OutputSettings) -> str:
    """The title a Block is saved with: as given, else the settings' default for ``start``."""
    return (body.title or "").strip() or settings.title_for(start)


def saved_lifts(body: BlockIn) -> list[dict[str, Any]]:
    """The lifts as a Block saves them."""
    return [SavedLift.model_validate(lift.model_dump()).model_dump() for lift in body.lifts]


@router.get("", operation_id="listBlocks")
def list_blocks(session: SessionDep, user: UserDep) -> list[BlockSummary]:
    blocks = session.scalars(
        select(Block).where(Block.user_id == user.id).order_by(Block.start_date.desc(), Block.id.desc())
    ).all()
    return [
        BlockSummary(
            id=b.id,
            title=b.title,
            start_date=b.start_date,
            created_at=b.created_at,
            lifts=[
                LiftSummary(exercise=lift.exercise, one_rm=lift.one_rm, bars=lift.bar_names())
                for lift in _saved_lifts(b)
            ],
        )
        for b in blocks
    ]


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
        created_at=block.created_at,
        updated_at=block.updated_at,
        template_id=block.template_id,
        template_version=block.template_version,
        core_version=block.core_version,
        weeks=block.weeks,
        lifts=_saved_lifts(block),
        program=program_out(program, block.title, settings.formatting()),
    )


def _saved_lifts(block: Block) -> list[SavedLift]:
    return [SavedLift.model_validate(lift) for lift in block.lifts]
