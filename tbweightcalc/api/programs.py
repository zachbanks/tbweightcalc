"""Stateless calculation: programs from lift inputs, nothing saved."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Response

from ..config import FormattingConfig
from ..core import LIFT_PRESETS, MAX_STRENGTH, Program, build_program, program_to_dict, render
from .auth import SessionDep, UserDep
from .exercises import TemplateDep, preset_key, user_exercises, user_presets
from .output import FILE_RESPONSES, OutputFormat, file_response
from .schemas import CalculateIn, LiftInfo, LiftsOut, PresetOut, ProgramOut, for_template
from .settings import SettingsDep, user_titles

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
def calculate(
    body: CalculateIn,
    session: SessionDep,
    user: UserDep,
    settings: SettingsDep,
    template: TemplateDep,
    format: OutputFormat = "json",
) -> ProgramOut | Response:
    """Calculate a Max Strength program in the user's output settings. Nothing is saved.

    Lifts can be built-in or the user's custom exercises. An untitled PDF gets the title from the settings'
    title template.
    """
    body = for_template(body, template)
    program = build_program([lift.to_core() for lift in body.lifts], weeks=body.weeks, template=template)
    formatting = settings.formatting()
    if format == "json":
        return program_out(program, body.title, formatting)
    untitled_pdf = not body.title and format == "pdf"
    title = settings.title_for(date.today(), user_titles(session, user.id)) if untitled_pdf else body.title
    return file_response(program, title, format, formatting)


@router.get("/lifts", operation_id="listLifts")
def lifts(session: SessionDep, user: UserDep, template: TemplateDep) -> LiftsOut:
    """Lifts the template supports, then your custom exercises; the lift presets, then yours."""
    custom = {e.name for e in user_exercises(session, user.id)}
    return LiftsOut(
        lifts=[
            LiftInfo(exercise=name, kind=rule.kind, custom=name in custom and name not in MAX_STRENGTH.lifts)
            for name, rule in template.lifts.items()
        ],
        presets=[
            *(PresetOut(key=p.key, name=p.name, exercises=list(p.exercises)) for p in LIFT_PRESETS),
            *(
                PresetOut(key=preset_key(p), name=p.name, exercises=list(p.exercises), custom=True)
                for p in user_presets(session, user.id)
            ),
        ],
    )
