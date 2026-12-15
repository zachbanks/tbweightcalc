"""Shapes of the data export file and the import report (#21)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationInfo, model_validator

from ..core import MAX_STRENGTH, LiftRule, program_from_dict, program_to_dict, render
from ..core.program import STANDARD_BAR_WEIGHT
from .bodyweight import BodyweightIn
from .exercises import ExerciseKind
from .history_schemas import ChangeUnit, EntryKind
from .schemas import (
    BODYWEIGHT_KIND,
    MAX_BAR_OPTIONS,
    MAX_REPS,
    BarOption,
    ProgramOut,
    SavedLift,
    lift_rule,
    needs_bodyweight,
    no_bar_options,
)
from .settings import OutputSettings

EXPORT_FORMAT = "tbweightcalc-export"
EXPORT_VERSION = 1
SettingsResult = Literal["replaced", "unchanged", "none"]


class ExportBar(BaseModel):
    name: str
    weight: float


class ExportExercise(BaseModel):
    name: str
    kind: ExerciseKind


class ExportLiftPreset(BaseModel):
    name: str
    exercises: list[str]


class ExportBodyweight(BaseModel):
    measured_on: date
    weight: float


class ExportBlock(BaseModel):
    ref: int = Field(description="Id in the exporting account; history entries point at it")
    title: str
    start_date: date | None = Field(description="Null means not started")
    end_date: date | None = None
    template_id: str
    template_version: int
    core_version: str
    weeks: list[int] | None
    lifts: list[dict[str, Any]]
    program: dict[str, Any] = Field(description="The saved Program snapshot")
    created_at: datetime


class ExportOneRmEntry(BaseModel):
    exercise: str
    entry_date: date
    kind: str
    weight: float
    body_weight: float | None = None
    base: float | None = None
    reps: int | None = None
    change: float | None = None
    change_unit: str | None = None
    note: str = ""
    block_ref: int | None = Field(default=None, description="ref of the Block that recorded this entry")


class ExportFile(BaseModel):
    """Everything one user owns. Import accepts this file, or the CLI's sessions.json."""

    format: Literal["tbweightcalc-export"] = EXPORT_FORMAT
    version: int = EXPORT_VERSION
    exported_at: datetime
    settings: OutputSettings | None
    bars: list[ExportBar]
    exercises: list[ExportExercise] = Field(default_factory=list[ExportExercise])
    lift_presets: list[ExportLiftPreset] = Field(default_factory=list[ExportLiftPreset])
    bodyweight: list[ExportBodyweight]
    one_rm_entries: list[ExportOneRmEntry]
    blocks: list[ExportBlock]


class ImportCount(BaseModel):
    added: int = 0
    skipped: int = Field(default=0, description="Already in the account")


class ImportReport(BaseModel):
    source: Literal["export", "cli-sessions"]
    applied: bool = Field(description="False for a preview: nothing was saved")
    blocks: ImportCount
    bars: ImportCount
    exercises: ImportCount = Field(default_factory=ImportCount)
    lift_presets: ImportCount = Field(default_factory=ImportCount)
    bodyweight: ImportCount
    one_rm_entries: ImportCount
    settings: SettingsResult
    errors: list[str] = Field(default_factory=list, description="Items that could not be read; they are left out")


# Import reads the file in two steps: ``ImportFile`` checks the shape (else the whole file is rejected), then
# each item is checked on its own with the rules the normal endpoints use (bars: ``BarIn``); a bad item is
# reported and left out.


class ImportFile(BaseModel):
    """The shape of an export file, with the items not yet checked."""

    format: Literal["tbweightcalc-export"]
    version: int
    exported_at: datetime
    settings: dict[str, Any] | None
    bars: list[Any]
    exercises: list[Any] = Field(default_factory=list[Any])
    lift_presets: list[Any] = Field(default_factory=list[Any])
    bodyweight: list[Any]
    one_rm_entries: list[Any]
    blocks: list[Any]


class ImportBodyweight(BodyweightIn):
    @model_validator(mode="after")
    def _dated(self) -> ImportBodyweight:
        if self.measured_on is None:
            raise ValueError("Give the date")
        return self

    @property
    def day(self) -> date:
        assert self.measured_on is not None  # checked by _dated
        return self.measured_on


class ImportLift(SavedLift):
    """A saved lift, within the bounds ``LiftIn`` accepts."""

    one_rm: float = Field(gt=0, le=2000)
    one_rm_input: str | None = Field(default=None, max_length=40)
    body_weight: float | None = Field(default=None, gt=0, le=1000)
    bar_weight: float = Field(default=STANDARD_BAR_WEIGHT, ge=0, le=100)
    bar_label: str | None = Field(default=None, max_length=40)
    extra_bars: list[BarOption] = Field(default_factory=list, max_length=MAX_BAR_OPTIONS)

    @model_validator(mode="after")
    def _check(self, info: ValidationInfo) -> ImportLift:
        rule = _known_rule(self.exercise, info)
        if rule.kind == BODYWEIGHT_KIND and self.body_weight is None:
            raise ValueError(needs_bodyweight(self.exercise))
        if rule.kind == BODYWEIGHT_KIND and self.extra_bars:
            raise ValueError(no_bar_options(self.exercise))
        return self


def _known_rule(exercise: str, info: ValidationInfo) -> LiftRule:
    """The rule for a built-in lift or (in the import's context) one of the user's exercises."""
    rule = lift_rule(exercise, info)
    if rule is None:
        raise ValueError(f"Unknown lift {exercise!r}")
    return rule


class ImportBlock(BaseModel):
    ref: int
    title: str = Field(min_length=1, max_length=120)
    start_date: date | None
    end_date: date | None = None
    template_id: str
    template_version: int = Field(ge=1)
    core_version: str = Field(max_length=40)
    weeks: list[int] | None
    lifts: list[ImportLift] = Field(min_length=1, max_length=10)
    program: dict[str, Any]
    created_at: datetime

    @model_validator(mode="after")
    def _check(self) -> ImportBlock:
        self.title = self.title.strip()
        if not self.title:
            raise ValueError("Give the Block a title")
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("The end date is before the start date")
        if self.template_id != MAX_STRENGTH.id or self.template_version > MAX_STRENGTH.version:
            raise ValueError(f"Unknown template {self.template_id!r} version {self.template_version}")
        for week in self.weeks or []:
            if week not in MAX_STRENGTH.week_percentages:
                raise ValueError(f"Week must be one of {list(MAX_STRENGTH.weeks)}, got {week}")
        self.program = _checked_program(self.program, self.template_id)
        return self


def _checked_program(data: dict[str, Any], template_id: str) -> dict[str, Any]:
    """The snapshot as saved, after checking it rebuilds a Program that renders; else ValueError."""
    try:
        ProgramOut.model_validate({**data, "text": "", "markdown": ""})
        program = program_from_dict(data)
        render(program, "plain")
        render(program, "markdown")
    except Exception as err:  # any failure means a snapshot that would break the Block's pages
        raise ValueError("The saved program can't be read") from err
    if program.template_id != template_id:
        raise ValueError("The saved program is for another template")
    return program_to_dict(program)


class ImportOneRmEntry(BaseModel):
    """A 1RM entry as exported, within the bounds ``OneRmEntryIn`` accepts."""

    exercise: str
    entry_date: date
    kind: EntryKind
    weight: float = Field(ge=0, le=2000)
    body_weight: float | None = Field(default=None, gt=0, le=1000)
    base: float | None = Field(default=None, ge=0, le=2000)
    reps: int | None = Field(default=None, ge=1, le=MAX_REPS)
    change: float | None = Field(default=None, ge=-1000, le=1000)
    change_unit: ChangeUnit | None = None
    note: str = Field(default="", max_length=500)
    block_ref: int | None = None

    @model_validator(mode="after")
    def _check(self, info: ValidationInfo) -> ImportOneRmEntry:
        if _known_rule(self.exercise, info).kind == BODYWEIGHT_KIND:
            if self.body_weight is None:
                raise ValueError(needs_bodyweight(self.exercise))
        elif self.weight <= 0:
            raise ValueError("Weight must be more than 0")
        else:
            self.body_weight = None
        self.note = self.note.strip()
        return self
