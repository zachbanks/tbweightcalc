"""Request and response models for /api/v1."""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator

from ..core import MAX_STRENGTH
from ..core.program import STANDARD_BAR_WEIGHT

WEIGHTED_PULLUP = "weighted pullup"


class LiftIn(BaseModel):
    """One lift. ``one_rm`` is the total 1RM in lb (bodyweight + added for a weighted pull-up)."""

    exercise: str
    one_rm: float = Field(gt=0, le=2000)
    body_weight: float | None = Field(default=None, gt=0, le=1000)
    bar_weight: float = Field(default=STANDARD_BAR_WEIGHT, ge=0, le=100)
    bar_label: str | None = Field(default=None, max_length=40)

    @model_validator(mode="after")
    def _check(self) -> LiftIn:
        if MAX_STRENGTH.rule(self.exercise) is None:
            raise ValueError(f"Unknown lift {self.exercise!r}")
        if self.exercise == WEIGHTED_PULLUP and self.body_weight is None:
            raise ValueError("A weighted pull-up needs body_weight")
        return self


class CalculateIn(BaseModel):
    lifts: list[LiftIn] = Field(min_length=1, max_length=10)
    weeks: list[int] | None = None
    title: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def _check_weeks(self) -> CalculateIn:
        for week in self.weeks or []:
            if week not in MAX_STRENGTH.week_percentages:
                raise ValueError(f"Week must be one of {list(MAX_STRENGTH.weeks)}, got {week}")
        return self


class SetOut(BaseModel):
    set_rep: str
    weight: float
    plate_breakdown: str | None
    is_top_set: bool


class LiftWeekOut(BaseModel):
    exercise: str
    one_rm: float
    body_weight: float | None
    bar_weight: float
    bar_label: str | None
    sets: list[SetOut]


class WeekOut(BaseModel):
    number: int
    percent: int
    lifts: list[LiftWeekOut]


class ProgramOut(BaseModel):
    template_id: str
    template_version: int
    weeks: list[WeekOut]
    text: str = Field(description="Plain text for phone notes")
    markdown: str


class LiftInfo(BaseModel):
    exercise: str
    kind: str


class PresetOut(BaseModel):
    key: str
    name: str
    exercises: list[str]


class LiftsOut(BaseModel):
    lifts: list[LiftInfo]
    presets: list[PresetOut]
