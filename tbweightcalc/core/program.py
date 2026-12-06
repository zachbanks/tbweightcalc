"""Build a structured Program from lift inputs and a template."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from ..exercise_cluster import ExerciseCluster
from ..exercise_set import ExerciseSet
from .template import MAX_STRENGTH, Template

STANDARD_BAR_WEIGHT = 45.0


@dataclass(frozen=True)
class Bar:
    """A bar to load: its weight in lb and an optional name ("Axle Bar")."""

    weight: float = STANDARD_BAR_WEIGHT
    label: str | None = None


@dataclass(frozen=True)
class LiftInput:
    """One lift to program. ``one_rm`` is the total 1RM in lb.

    For the weighted pull-up, ``one_rm`` is bodyweight plus added weight and
    ``body_weight`` is required.
    """

    exercise: str
    one_rm: int | float
    body_weight: int | float | None = None
    bar_weight: float = STANDARD_BAR_WEIGHT
    bar_label: str | None = None
    extra_bars: tuple[Bar, ...] = ()


@dataclass(frozen=True)
class SetLine:
    """One set line, for example "(3-5) x 5" at 320 lb with "(45 x 3) 2.5".

    ``weight`` is the load in lb (the added weight for a weighted pull-up).
    ``plate_breakdown`` is None when the line shows no plates, and
    "Bodyweight" when a weighted pull-up has no added weight.
    """

    set_rep: str
    weight: float
    plate_breakdown: str | None
    is_top_set: bool

    @property
    def is_bodyweight(self) -> bool:
        return self.plate_breakdown == "Bodyweight" and self.weight <= 0


@dataclass(frozen=True)
class BarSets:
    """The sets of a lift on one more bar (a bar option)."""

    bar_weight: float
    bar_label: str | None
    sets: tuple[SetLine, ...]


@dataclass(frozen=True)
class LiftWeek:
    """One lift in one week. ``sets`` are on the main bar; ``alternates`` on each bar option."""

    exercise: str
    one_rm: int | float
    body_weight: int | float | None
    bar_weight: float
    bar_label: str | None
    sets: tuple[SetLine, ...]
    alternates: tuple[BarSets, ...] = ()


@dataclass(frozen=True)
class Week:
    number: int
    percent: int
    lifts: tuple[LiftWeek, ...]


@dataclass(frozen=True)
class Program:
    template_id: str
    template_version: int
    weeks: tuple[Week, ...]


def build_program(
    lifts: Sequence[LiftInput],
    weeks: Sequence[int] | None = None,
    template: Template = MAX_STRENGTH,
) -> Program:
    """Calculate every set for each lift in each week.

    ``weeks`` defaults to every week of the template, in order.
    Raises ValueError for a week the template does not have.
    """
    selected = tuple(weeks) if weeks is not None else template.weeks
    for week in selected:
        if week not in template.week_percentages:
            raise ValueError(f"Week must be one of {list(template.weeks)}, got {week}")

    return Program(
        template_id=template.id,
        template_version=template.version,
        weeks=tuple(_build_week(lifts, week, template) for week in selected),
    )


def _build_week(lifts: Sequence[LiftInput], week: int, template: Template) -> Week:
    return Week(
        number=week,
        percent=template.week_percentages[week],
        lifts=tuple(_build_lift_week(lift, week, template) for lift in lifts),
    )


def _build_lift_week(lift: LiftInput, week: int, template: Template) -> LiftWeek:
    return LiftWeek(
        exercise=lift.exercise,
        one_rm=lift.one_rm,
        body_weight=lift.body_weight,
        bar_weight=lift.bar_weight,
        bar_label=lift.bar_label,
        sets=_sets(lift, Bar(lift.bar_weight, lift.bar_label), week, template),
        alternates=tuple(BarSets(bar.weight, bar.label, _sets(lift, bar, week, template)) for bar in lift.extra_bars),
    )


def _sets(lift: LiftInput, bar: Bar, week: int, template: Template) -> tuple[SetLine, ...]:
    cluster = ExerciseCluster(
        week=week,
        exercise=lift.exercise,
        oneRepMax=lift.one_rm,
        body_weight=lift.body_weight,
        bar_weight=bar.weight,
        bar_label=bar.label,
        template=template,
    )
    last = len(cluster.sets) - 1
    return tuple(_set_line(s, is_top_set=i == last) for i, s in enumerate(cluster.sets))


def bar_groups(lift: LiftWeek) -> tuple[BarSets, ...]:
    """Every bar of ``lift`` with its sets, the main bar first."""
    return (BarSets(lift.bar_weight, lift.bar_label, lift.sets), *lift.alternates)


def _set_line(s: ExerciseSet, *, is_top_set: bool) -> SetLine:
    # ExerciseSet is untyped legacy code; pin the types at this boundary.
    info = cast("dict[str, str]", s.describe())  # pyright: ignore[reportUnknownMemberType]
    weight = cast(float, s.weight)
    if weight <= 0 and s.bar is False:
        breakdown = cast("str | None", s.plate_breakdown)  # "Bodyweight" stands in for the weight
    else:
        breakdown = info["plate_breakdown"] or None
    return SetLine(set_rep=info["set_rep"], weight=weight, plate_breakdown=breakdown, is_top_set=is_top_set)
