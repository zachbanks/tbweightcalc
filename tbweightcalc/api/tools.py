"""Quick tools: plate breakdown and 1RM estimate, without a Block."""

from __future__ import annotations

from fastapi import APIRouter

from ..exercise_set import ExerciseSet, format_plates, get_plate_list
from ..onerm import calculate_one_rm, epley_one_rm
from .schemas import OneRmIn, OneRmOut, PercentOut, PlatesIn, PlatesOut

router = APIRouter(prefix="/tools")

PERCENTAGES = range(70, 101, 5)


@router.post("/plates", operation_id="calculatePlates")
def plates(body: PlatesIn) -> PlatesOut:
    """Plates per side for a total weight. ``remainder`` is what the plates can't make."""
    per_side = get_plate_list(body.weight, body.bar_weight)
    loaded = body.bar_weight + 2 * sum(per_side)
    return PlatesOut(
        weight=body.weight,
        bar_weight=body.bar_weight,
        per_side=per_side,
        loaded_weight=loaded,
        remainder=round(body.weight - loaded, 2),
        text=format_plates(per_side),
    )


@router.post("/one-rm", operation_id="estimateOneRm")
def one_rm(body: OneRmIn) -> OneRmOut:
    """Estimate a 1RM from weight x reps (Epley), with 70% to 100% of it."""
    estimate = calculate_one_rm(body.weight, body.reps)
    return OneRmOut(
        one_rm=estimate,
        one_rm_exact=round(epley_one_rm(body.weight, body.reps), 2),
        percentages=[PercentOut(percent=p, weight=ExerciseSet.round_weight(estimate * p / 100)) for p in PERCENTAGES],
    )
