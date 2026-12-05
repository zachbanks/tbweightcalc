"""Program templates: the rules that turn a 1RM into sets, as plain data.

A Template holds everything that decides the numbers for one Tactical
Barbell program: the percentage for each week, the warm-up sets for each
lift, and the working sets for each week. Max Strength is the only template
in v1.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TypeVar

K = TypeVar("K")
V = TypeVar("V")


@dataclass(frozen=True)
class SetScheme:
    """One prescribed set line, for example 1 x 5 at 40% or (3-5) x 5.

    ``min_sets``/``min_reps`` are None for a fixed count; set them to give a
    range such as (3-5). ``multiplier`` is the share of the working weight.
    """

    max_sets: int
    max_reps: int
    multiplier: float = 1.0
    min_sets: int | None = None
    min_reps: int | None = None


@dataclass(frozen=True)
class LiftRule:
    """How one lift is calculated.

    ``kind`` is "barbell" (warm-ups, plate math on a bar) or "wpu" (weighted
    pull-up: added weight over bodyweight, no warm-ups).
    """

    kind: str
    warmup: str | None
    working: str


@dataclass(frozen=True)
class Template:
    id: str
    version: int
    name: str
    week_percentages: Mapping[int, int]
    lifts: Mapping[str, LiftRule]
    warmups: Mapping[str, tuple[SetScheme, ...]]
    working_sets: Mapping[str, Mapping[int, tuple[SetScheme, ...]]]
    weeks: tuple[int, ...] = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "weeks", tuple(sorted(self.week_percentages)))

    def with_exercises(self, exercises: Mapping[str, str]) -> Template:
        """This template plus custom exercises (name -> kind in ``EXERCISE_KINDS``).

        A custom exercise uses the standard sets of its kind: ``barbell`` the press
        rule (as bench press), ``bodyweight`` the weighted pull-up rule. A built-in
        name keeps its own rule. Raises ValueError for an unknown kind.
        """
        if not exercises:
            return self
        custom: dict[str, LiftRule] = {}
        for name, kind in exercises.items():
            rule = CUSTOM_LIFT_RULES.get(kind)
            if rule is None:
                raise ValueError(f"Exercise kind must be one of {list(EXERCISE_KINDS)}, got {kind!r}")
            if name not in self.lifts:
                custom[name] = rule
        return dataclasses.replace(self, lifts=_frozen({**self.lifts, **custom}))

    def week_multiplier(self, week: int) -> float:
        return self.week_percentages[week] / 100

    def rule(self, exercise: str) -> LiftRule | None:
        return self.lifts.get(exercise)

    def set_schemes(self, exercise: str, week: int) -> list[SetScheme]:
        """Warm-up sets (barbell lifts only) followed by the working sets."""
        rule = self.rule(exercise)
        if rule is None:
            return []
        warmups = self.warmups[rule.warmup] if rule.warmup else ()
        return [*warmups, *self.working_sets[rule.working][week]]


def _frozen(mapping: dict[K, V]) -> Mapping[K, V]:
    return MappingProxyType(mapping)


def _weekly(default: tuple[SetScheme, ...], **overrides: tuple[SetScheme, ...]) -> Mapping[int, tuple[SetScheme, ...]]:
    weeks = {week: overrides.get(f"week{week}", default) for week in range(1, 7)}
    return _frozen(weeks)


_SQUAT_WARMUP = (
    SetScheme(2, 5, 0.0),
    SetScheme(1, 5, 0.4),
    SetScheme(1, 3, 0.6),
    SetScheme(1, 2, 0.8),
)
_PRESS_WARMUP = (
    SetScheme(2, 5, 0.0),
    SetScheme(1, 5, 0.5),
    SetScheme(1, 3, 0.7),
    SetScheme(1, 2, 0.9),
)
_DEADLIFT_WARMUP = (
    SetScheme(2, 5, 0.4),
    SetScheme(1, 3, 0.6),
    SetScheme(1, 2, 0.85),
)

_SQUAT_WORKING = _weekly(
    (SetScheme(5, 5, min_sets=3),),
    week3=(SetScheme(4, 3, min_sets=3),),
    week5=(SetScheme(5, 3, min_sets=3),),
    week6=(SetScheme(4, 2, min_sets=3, min_reps=1),),
)
_DEADLIFT_WORKING = _weekly(
    (SetScheme(3, 5, min_sets=1),),
    week3=(SetScheme(3, 3, min_sets=1),),
    week5=(SetScheme(3, 3, min_sets=1),),
    week6=(SetScheme(3, 2, min_sets=1, min_reps=1),),
)

EXERCISE_KINDS = ("barbell", "bodyweight")
"""Kinds of custom exercise: on a bar with plates, or added weight over bodyweight."""

CUSTOM_LIFT_RULES: Mapping[str, LiftRule] = _frozen(
    {
        "barbell": LiftRule("barbell", "press", "squat"),
        "bodyweight": LiftRule("wpu", None, "squat"),
    }
)

MAX_STRENGTH = Template(
    id="max-strength",
    version=1,
    name="Max Strength",
    week_percentages=_frozen({1: 70, 2: 80, 3: 90, 4: 75, 5: 85, 6: 95}),
    lifts=_frozen(
        {
            "squat": LiftRule("barbell", "squat", "squat"),
            "front squat": LiftRule("barbell", "squat", "squat"),
            "zercher squat": LiftRule("barbell", "squat", "squat"),
            "bench press": LiftRule("barbell", "press", "squat"),
            "overhead press": LiftRule("barbell", "press", "squat"),
            "deadlift": LiftRule("barbell", "deadlift", "deadlift"),
            "zercher deadlift": LiftRule("barbell", "deadlift", "deadlift"),
            "trap bar deadlift": LiftRule("barbell", "deadlift", "deadlift"),
            "rdl": LiftRule("barbell", "deadlift", "deadlift"),
            "weighted pullup": LiftRule("wpu", None, "squat"),
        }
    ),
    warmups=_frozen({"squat": _SQUAT_WARMUP, "press": _PRESS_WARMUP, "deadlift": _DEADLIFT_WARMUP}),
    working_sets=_frozen({"squat": _SQUAT_WORKING, "deadlift": _DEADLIFT_WORKING}),
)
