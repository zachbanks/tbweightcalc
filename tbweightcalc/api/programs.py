"""Stateless calculation: programs from lift inputs, nothing saved."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Response

from ..config import FormattingConfig
from ..core import LIFT_PRESETS, MAX_STRENGTH, Program, build_program, program_to_dict, render
from .output import FILE_RESPONSES, OutputFormat, file_response
from .schemas import CalculateIn, LiftInfo, LiftsOut, PresetOut, ProgramOut
from .settings import SettingsDep

router = APIRouter()


def program_out(program: Program, title: str | None, formatting: FormattingConfig | None = None) -> ProgramOut:
    """The structured program plus its plain text and Markdown renderings."""
    return ProgramOut.model_validate(
        {
            **program_to_dict(program),
            "text": render(program, "plain", formatting=formatting, title=title),
            "markdown": render(program, "markdown", formatting=formatting, title=title),
        }
    )


@router.post(
    "/programs/calculate", operation_id="calculateProgram", response_model=ProgramOut, responses=FILE_RESPONSES
)
def calculate(body: CalculateIn, settings: SettingsDep, format: OutputFormat = "json") -> ProgramOut | Response:
    """Calculate a Max Strength program in the user's output settings. Nothing is saved.

    An untitled PDF gets the title from the settings' title template.
    """
    program = build_program([lift.to_core() for lift in body.lifts], weeks=body.weeks)
    formatting = settings.formatting()
    if format == "json":
        return program_out(program, body.title, formatting)
    title = body.title or (settings.title_for(date.today()) if format == "pdf" else None)
    return file_response(program, title, format, formatting)


@router.get("/lifts", operation_id="listLifts")
def lifts() -> LiftsOut:
    """Lifts the template supports, and the lift presets."""
    return LiftsOut(
        lifts=[LiftInfo(exercise=name, kind=rule.kind) for name, rule in MAX_STRENGTH.lifts.items()],
        presets=[PresetOut(key=p.key, name=p.name, exercises=list(p.exercises)) for p in LIFT_PRESETS],
    )
