"""Request and response models for /api/v1."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, TypeVar, cast

from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, ValidationError, ValidationInfo, field_validator, model_validator

from ..core import MAX_STRENGTH, Bar, LiftInput, LiftRule, Template, parse_one_rm_string, parse_weighted_pullup_string
from ..core.program import STANDARD_BAR_WEIGHT

WEIGHTED_PULLUP = "weighted pullup"
BODYWEIGHT_KIND = "wpu"
MAX_EXERCISE_NAME = 40
TEMPLATE_CONTEXT = "template"
"""Validation context key: the Template (built-in plus the user's custom exercises) lifts are checked against."""

M = TypeVar("M", bound=BaseModel)


def context_template(info: ValidationInfo) -> Template | None:
    context = cast(object, info.context)
    if isinstance(context, dict):
        template = cast("dict[str, object]", context).get(TEMPLATE_CONTEXT)
        if isinstance(template, Template):
            return template
    return None


def lift_rule(exercise: str, info: ValidationInfo) -> LiftRule | None:
    """The rule for ``exercise`` in the context's Template; ValueError when that Template lacks it.

    Without a context only built-in lifts are known, and any other name gives None: it may be a custom
    exercise, which the endpoint checks again with ``for_template``.
    """
    template = context_template(info)
    rule = (template or MAX_STRENGTH).rule(exercise)
    if rule is None and template is not None:
        raise ValueError(f"Unknown lift {exercise!r}")
    return rule


def needs_bodyweight(exercise: str) -> str:
    return "A weighted pull-up needs bodyweight" if exercise == WEIGHTED_PULLUP else f"{exercise} needs bodyweight"


def no_bar_options(exercise: str) -> str:
    return f"{exercise} uses no bar, so it can't have more bars"


def for_template(value: M, template: Template, loc: tuple[str | int, ...] = ("body",)) -> M:
    """``value`` checked again against ``template`` (the user's exercises); a 422 like FastAPI's when it fails."""
    try:
        return type(value).model_validate(value.model_dump(exclude_unset=True), context={TEMPLATE_CONTEXT: template})
    except ValidationError as err:
        errors: list[dict[str, Any]] = [
            {**issue, "loc": (*loc, *issue["loc"])} for issue in err.errors(include_url=False)
        ]
        raise RequestValidationError(errors) from err


ONE_RM_INPUT_HELP = "Use 455, 315x5, 300 + 5% or 300 - 10"
WPU_INPUT_HELP = "Use added weight: 45, 45x3, bw or bwx5"


MAX_BAR_OPTIONS = 3


class BarOption(BaseModel):
    """One more bar a lift can be done on (a bar option), for example an axle when the gym has one."""

    bar_weight: float = Field(default=STANDARD_BAR_WEIGHT, ge=0, le=100)
    bar_label: str | None = Field(default=None, max_length=40)

    def to_core(self) -> Bar:
        return Bar(self.bar_weight, self.bar_label)


class LiftIn(BaseModel):
    """One lift. Give ``one_rm`` (total lb) or ``one_rm_input`` (text, as typed in the CLI).

    For a weighted pull-up, ``one_rm`` is bodyweight + added weight, while ``one_rm_input``
    is the added weight only (``45x3``, ``bw``) and needs ``body_weight``.
    """

    exercise: str = Field(max_length=MAX_EXERCISE_NAME)
    one_rm: float | None = Field(default=None, gt=0, le=2000)
    one_rm_input: str | None = Field(default=None, max_length=40)
    body_weight: float | None = Field(default=None, gt=0, le=1000)
    bar_weight: float = Field(default=STANDARD_BAR_WEIGHT, ge=0, le=100)
    bar_label: str | None = Field(default=None, max_length=40)
    extra_bars: list[BarOption] = Field(
        default_factory=list, max_length=MAX_BAR_OPTIONS, description="More bars to show the sets for"
    )

    @model_validator(mode="after")
    def _check(self, info: ValidationInfo) -> LiftIn:
        rule = lift_rule(self.exercise, info)
        if rule is None:
            return self  # maybe a custom exercise: checked with for_template
        is_pullup = rule.kind == BODYWEIGHT_KIND
        if is_pullup and self.body_weight is None:
            raise ValueError(needs_bodyweight(self.exercise))
        if is_pullup and self.extra_bars:
            raise ValueError(no_bar_options(self.exercise))
        if self.one_rm_input is not None:
            self.one_rm = self._resolve(self.one_rm_input, is_pullup)
        if self.one_rm is None:
            raise ValueError("Enter a 1RM")
        return self

    def _resolve(self, text: str, is_pullup: bool) -> float:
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
        extra = tuple(bar.to_core() for bar in self.extra_bars)
        return LiftInput(self.exercise, self.one_rm, self.body_weight, self.bar_weight, self.bar_label, extra)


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


class BarSetsOut(BaseModel):
    bar_weight: float
    bar_label: str | None
    sets: list[SetOut]


class LiftWeekOut(BaseModel):
    exercise: str
    one_rm: float
    body_weight: float | None
    bar_weight: float
    bar_label: str | None
    sets: list[SetOut]
    alternates: list[BarSetsOut] = Field(default_factory=list, description="The sets on each bar option")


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
    kind: str = Field(description="'barbell', or 'wpu' for added weight over bodyweight")
    custom: bool = Field(default=False, description="One of your exercises")


class PresetOut(BaseModel):
    key: str
    name: str
    exercises: list[str]
    custom: bool = Field(default=False, description="One of your lift presets")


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
    """A Block to save. An omitted ``start_date`` means today; an explicit null means not started."""

    start_date: date | None = None

    def chosen_start(self) -> date | None:
        """The start date to save: as given, null when sent as null, else today."""
        if self.start_date is None and "start_date" not in self.model_fields_set:
            return date.today()
        return self.start_date


class SavedLift(BaseModel):
    """A lift as saved: ``one_rm`` is the resolved total, ``one_rm_input`` the text as typed."""

    exercise: str
    one_rm: float
    one_rm_input: str | None = None
    body_weight: float | None = None
    bar_weight: float = STANDARD_BAR_WEIGHT
    bar_label: str | None = None
    extra_bars: list[BarOption] = Field(default_factory=list)

    def bar_names(self) -> list[str]:
        """Each bar's short name ("Standard", "Axle Bar", "35 lb") when the lift has bar options, else none."""
        if not self.extra_bars:
            return []
        main = BarOption(bar_weight=self.bar_weight, bar_label=self.bar_label)
        return [_bar_name(bar) for bar in (main, *self.extra_bars)]


def _bar_name(bar: BarOption) -> str:
    if bar.bar_label:
        return bar.bar_label
    return "Standard" if bar.bar_weight == STANDARD_BAR_WEIGHT else f"{bar.bar_weight:g} lb"


class LiftSummary(BaseModel):
    exercise: str
    one_rm: float
    bars: list[str] = Field(default_factory=list, description="The bars' names, when the lift has bar options")


class BlockSummary(BaseModel):
    id: int
    title: str
    start_date: date | None = Field(description="Null means not started")
    end_date: date | None
    created_at: datetime
    lifts: list[LiftSummary]
    is_current: bool = Field(description="True for the Current Block")


class BlockOut(BaseModel):
    id: int
    title: str
    start_date: date | None = Field(description="Null means not started")
    end_date: date | None
    created_at: datetime
    updated_at: datetime
    template_id: str
    template_version: int
    core_version: str
    weeks: list[int] | None
    lifts: list[SavedLift]
    program: ProgramOut
    is_current: bool = Field(description="True for the Current Block")
    current_week: int | None = Field(description="The Week the lifter is on; null means the Block's first Week")


class NextTitle(BaseModel):
    title: str = Field(description="The title an untitled Block starting on that date gets now")


class BlockDatesIn(BaseModel):
    """A Block's dates. A null start date means not started; the end date may not be before the start."""

    start_date: date | None
    end_date: date | None

    @model_validator(mode="after")
    def _check(self) -> BlockDatesIn:
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError(f"The end date ({self.end_date}) is before the start date ({self.start_date})")
        return self


class CurrentWeekIn(BaseModel):
    week: int = Field(description="One of the Block's Weeks")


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
