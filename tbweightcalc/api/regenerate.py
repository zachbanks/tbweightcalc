"""Regenerate a saved Block with the current math: preview a per-set diff, then confirm."""

from __future__ import annotations

from itertools import zip_longest

from fastapi import APIRouter
from pydantic import BaseModel, Field, ValidationError

from ..core import MAX_STRENGTH, LiftInput, Program, SetLine, build_program, program_from_dict, program_to_dict
from .auth import SessionDep, UserDep
from .blocks import block_out, core_version, owned_block
from .models import Block
from .programs import program_out
from .schemas import BlockOut, LiftIn, ProgramOut, SavedLift, SetOut
from .settings import SettingsDep

router = APIRouter(prefix="/blocks", tags=["blocks"])


class SetChange(BaseModel):
    """One set line that differs. ``before`` or ``after`` is null when only one side has the set."""

    week: int
    exercise: str
    set_number: int = Field(description="1-based position of the set in the lift's week")
    before: SetOut | None
    after: SetOut | None


class RegenerateOut(BaseModel):
    program: ProgramOut = Field(description="The program the current math builds")
    lifts: list[SavedLift]
    core_version: str
    previous_core_version: str
    changes: list[SetChange] = Field(description="Sets that differ from the saved snapshot; empty when none do")


@router.get("/{block_id}/regenerate", operation_id="previewRegenerateBlock")
def preview_regenerate(block_id: int, session: SessionDep, user: UserDep, settings: SettingsDep) -> RegenerateOut:
    """Build the Block again with the current math. Nothing is saved."""
    block = owned_block(session, user, block_id)
    lifts, program = _rebuild(block)
    return RegenerateOut(
        program=program_out(program, block.title, settings.formatting()),
        lifts=lifts,
        core_version=core_version(),
        previous_core_version=block.core_version,
        changes=diff_programs(program_from_dict(block.program), program),
    )


@router.post("/{block_id}/regenerate", operation_id="regenerateBlock")
def regenerate(block_id: int, session: SessionDep, user: UserDep, settings: SettingsDep) -> BlockOut:
    """Replace the snapshot with the current math and update the core version."""
    block = owned_block(session, user, block_id)
    lifts, program = _rebuild(block)
    block.lifts = [lift.model_dump() for lift in lifts]
    block.program = program_to_dict(program)
    block.template_version = MAX_STRENGTH.version
    block.core_version = core_version()
    session.commit()
    return block_out(block, settings)


def diff_programs(before: Program, after: Program) -> list[SetChange]:
    """Every set line that differs, matched by week, lift and position."""
    old, new = _sets_by_lift(before), _sets_by_lift(after)
    keys = list(old) + [key for key in new if key not in old]
    changes: list[SetChange] = []
    for week, exercise in keys:
        pairs = zip_longest(old.get((week, exercise), ()), new.get((week, exercise), ()))
        for number, (a, b) in enumerate(pairs, start=1):
            if a != b:
                change = SetChange(week=week, exercise=exercise, set_number=number, before=_set(a), after=_set(b))
                changes.append(change)
    return changes


def _sets_by_lift(program: Program) -> dict[tuple[int, str], tuple[SetLine, ...]]:
    return {(week.number, lift.exercise): lift.sets for week in program.weeks for lift in week.lifts}


def _set(line: SetLine | None) -> SetOut | None:
    if line is None:
        return None
    return SetOut(
        set_rep=line.set_rep, weight=line.weight, plate_breakdown=line.plate_breakdown, is_top_set=line.is_top_set
    )


def _rebuild(block: Block) -> tuple[list[SavedLift], Program]:
    lifts = [_reresolve(SavedLift.model_validate(lift)) for lift in block.lifts]
    inputs = [
        LiftInput(lift.exercise, lift.one_rm, lift.body_weight, lift.bar_weight, lift.bar_label) for lift in lifts
    ]
    return lifts, build_program(inputs, weeks=block.weeks)


def _reresolve(saved: SavedLift) -> SavedLift:
    """Read the typed 1RM again with the current parser; keep the saved total if it no longer reads."""
    try:
        lift = LiftIn.model_validate(saved.model_dump())
    except ValidationError:
        return saved
    return saved.model_copy(update={"one_rm": lift.one_rm})
