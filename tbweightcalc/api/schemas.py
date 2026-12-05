"""Request and response models for /api/v1."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator, model_validator

from ..core import MAX_STRENGTH, LiftInput, parse_one_rm_string, parse_weighted_pullup_string
from ..core.program import STANDARD_BAR_WEIGHT

WEIGHTED_PULLUP = "weighted pullup"


ONE_RM_INPUT_HELP = "Use 455, 315x5, 300 + 5% or 300 - 10"
WPU_INPUT_HELP = "Use added weight: 45, 45x3, bw or bwx5"


class LiftIn(BaseModel):
    """One lift. Give ``one_rm`` (total lb) or ``one_rm_input`` (text, as typed in the CLI).

    For a weighted pull-up, ``one_rm`` is bodyweight + added weight, while ``one_rm_input``
    is the added weight only (``45x3``, ``bw``) and needs ``body_weight``.
    """

    exercise: str
    one_rm: float | None = Field(default=None, gt=0, le=2000)
    one_rm_input: str | None = Field(default=None, max_length=40)
    body_weight: float | None = Field(default=None, gt=0, le=1000)
    bar_weight: float = Field(default=STANDARD_BAR_WEIGHT, ge=0, le=100)
    bar_label: str | None = Field(default=None, max_length=40)

    @model_validator(mode="after")
    def _check(self) -> LiftIn:
        if MAX_STRENGTH.rule(self.exercise) is None:
            raise ValueError(f"Unknown lift {self.exercise!r}")
        if self.exercise == WEIGHTED_PULLUP and self.body_weight is None:
            raise ValueError("A weighted pull-up needs bodyweight")
        if self.one_rm_input is not None:
            self.one_rm = self._resolve(self.one_rm_input)
        if self.one_rm is None:
            raise ValueError("Enter a 1RM")
        return self

    def _resolve(self, text: str) -> float:
        is_pullup = self.exercise == WEIGHTED_PULLUP
        try:
            if is_pullup:
                value = parse_weighted_pullup_string(self.body_weight or 0, text)
            else:
                value = parse_one_rm_string(text)
        except ValueError:
            value = None
        if value is None or not 0 < value <= 2000:
            raise ValueError(f"Can't read {text!r}. {WPU_INPUT_HELP if is_pullup else ONE_RM_INPUT_HELP}")
        return value

    def to_core(self) -> LiftInput:
        assert self.one_rm is not None  # set by _check
        return LiftInput(self.exercise, self.one_rm, self.body_weight, self.bar_weight, self.bar_label)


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


class PlatesIn(BaseModel):
    weight: float = Field(gt=0, le=2000, description="Total weight to load, bar included (lb)")
    bar_weight: float = Field(default=STANDARD_BAR_WEIGHT, ge=0, le=100)

    @model_validator(mode="after")
    def _check(self) -> PlatesIn:
        if self.weight < self.bar_weight:
            raise ValueError(f"Weight must be at least the bar ({self.bar_weight:g} lb)")
        return self


class PlatesOut(BaseModel):
    weight: float
    bar_weight: float
    per_side: list[float] = Field(description="Plates on each side of the bar, heaviest first")
    loaded_weight: float = Field(description="What the bar and plates actually weigh")
    remainder: float = Field(description="Weight the plates can't make (weight - loaded_weight)")
    text: str = Field(description="Plate breakdown as the program prints it, e.g. '(45 x 3) 2.5' or 'Bar'")


MAX_REPS = 30


class OneRmIn(BaseModel):
    weight: float = Field(gt=0, le=2000)
    reps: int = Field(description=f"1 to {MAX_REPS}")

    @field_validator("reps")
    @classmethod
    def _check_reps(cls, reps: int) -> int:
        if not 1 <= reps <= MAX_REPS:
            raise ValueError(f"Reps must be 1 to {MAX_REPS}")
        return reps


class PercentOut(BaseModel):
    percent: int
    weight: float


class OneRmOut(BaseModel):
    one_rm: float = Field(description="Estimated 1RM, rounded to the pound as programs use it")
    one_rm_exact: float
    percentages: list[PercentOut] = Field(description="70% to 100% of the 1RM, rounded to 5 lb")


class BlockIn(CalculateIn):
    """A Block to save. ``start_date`` defaults to today."""

    start_date: date | None = None


class SavedLift(BaseModel):
    """A lift as saved: ``one_rm`` is the resolved total, ``one_rm_input`` the text as typed."""

    exercise: str
    one_rm: float
    one_rm_input: str | None = None
    body_weight: float | None = None
    bar_weight: float = STANDARD_BAR_WEIGHT
    bar_label: str | None = None


class LiftSummary(BaseModel):
    exercise: str
    one_rm: float


class BlockSummary(BaseModel):
    id: int
    title: str
    start_date: date
    created_at: datetime
    lifts: list[LiftSummary]


class BlockOut(BaseModel):
    id: int
    title: str
    start_date: date
    created_at: datetime
    updated_at: datetime
    template_id: str
    template_version: int
    core_version: str
    weeks: list[int] | None
    lifts: list[SavedLift]
    program: ProgramOut


class BarIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    weight: float = Field(gt=0, le=100)

    @model_validator(mode="after")
    def _strip(self) -> BarIn:
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("Give the bar a name")
        return self


class BarOut(BaseModel):
    id: int
    name: str
    weight: float
