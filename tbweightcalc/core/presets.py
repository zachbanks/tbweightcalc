"""Lift presets: common lift combinations to start a Block quickly.

A lift preset only picks lifts. The Template decides the numbers.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LiftPreset:
    key: str
    name: str
    exercises: tuple[str, ...]


LIFT_PRESETS: tuple[LiftPreset, ...] = (
    LiftPreset("classic", "Classic", ("squat", "bench press", "deadlift")),
    LiftPreset("front-squat-block", "Front-Squat Block", ("front squat", "overhead press", "deadlift")),
    LiftPreset("zercher-block", "Zercher Block", ("zercher squat", "bench press", "deadlift")),
)
