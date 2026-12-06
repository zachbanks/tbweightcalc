"""Regenerate a saved Block with the current math: preview a per-set diff, then confirm."""

from __future__ import annotations

from itertools import zip_longest

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, ValidationError

from ..core import (
    MAX_STRENGTH,
    LiftInput,
    Program,
    SetLine,
    Template,
    build_program,
    program_from_dict,
    program_to_dict,
)
from .auth import SessionDep, UserDep
from .blocks import block_out, core_version, owned_block
from .exercises import TemplateDep
from .models import Block
from .programs import program_out
from .schemas import BODYWEIGHT_KIND, TEMPLATE_CONTEXT, BlockOut, LiftIn, ProgramOut, SavedLift, SetOut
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
def preview_regenerate(
    block_id: int, session: SessionDep, user: UserDep, settings: SettingsDep, template: TemplateDep
) -> RegenerateOut:
    """Build the Block again with the current math. Nothing is saved.

    422 when a lift is a custom exercise that no longer exists.
    """
    block = owned_block(session, user, block_id)
    lifts, program = _rebuild(block, template)
    return RegenerateOut(
        program=program_out(program, block.title, settings.formatting()),
        lifts=lifts,
        core_version=core_version(),
        previous_core_version=block.core_version,
        changes=diff_programs(program_from_dict(block.program), program),
    )


@router.post("/{block_id}/regenerate", operation_id="regenerateBlock")
def regenerate(
    block_id: int, session: SessionDep, user: UserDep, settings: SettingsDep, template: TemplateDep
) -> BlockOut:
    """Replace the snapshot with the current math and update the core version."""
    block = owned_block(session, user, block_id)
    lifts, program = _rebuild(block, template)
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
    """Sets per (week, lift); a bar option's sets are listed as "<lift> (<bar>)"."""
    sets: dict[tuple[int, str], tuple[SetLine, ...]] = {}
    for week in program.weeks:
        for lift in week.lifts:
            sets[(week.number, lift.exercise)] = lift.sets
            for option in lift.alternates:
                bar = option.bar_label or f"{option.bar_weight:g} lb bar"
                sets[(week.number, f"{lift.exercise} ({bar})")] = option.sets
    return sets


def _set(line: SetLine | None) -> SetOut | None:
    if line is None:
        return None
    return SetOut(
        set_rep=line.set_rep, weight=line.weight, plate_breakdown=line.plate_breakdown, is_top_set=line.is_top_set
    )


def _rebuild(block: Block, template: Template) -> tuple[list[SavedLift], Program]:
    saved = [SavedLift.model_validate(lift) for lift in block.lifts]
    missing = [lift.exercise for lift in saved if template.rule(lift.exercise) is None]
    if missing:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"{missing[0]!r} is no longer one of your exercises, so this Block can't be regenerated. "
            "Add the exercise again to regenerate it; the saved Block is unchanged.",
        )
    for lift in saved:
        rule = template.rule(lift.exercise)
        if rule is not None and rule.kind == BODYWEIGHT_KIND and lift.body_weight is None:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                f"{lift.exercise!r} is now a bodyweight exercise and this Block has no bodyweight for it, "
                "so it can't be regenerated; the saved Block is unchanged.",
            )
    lifts = [_reresolve(lift, template) for lift in saved]
    inputs = [
        LiftInput(
            lift.exercise,
            lift.one_rm,
            lift.body_weight,
            lift.bar_weight,
            lift.bar_label,
            tuple(bar.to_core() for bar in lift.extra_bars),
        )
        for lift in lifts
    ]
    return lifts, build_program(inputs, weeks=block.weeks, template=template)


def _reresolve(saved: SavedLift, template: Template) -> SavedLift:
    """Read the typed 1RM again with the current parser; keep the saved total if it no longer reads."""
    try:
        lift = LiftIn.model_validate(saved.model_dump(), context={TEMPLATE_CONTEXT: template})
    except ValidationError:
        return saved
    return saved.model_copy(update={"one_rm": lift.one_rm})
