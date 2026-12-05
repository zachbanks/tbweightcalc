from __future__ import annotations


def calculate_one_rm(weight: float, reps: int) -> int:
    if weight <= 0:
        raise ValueError("Weight must be positive.")
    if reps < 1:
        raise ValueError("Reps must be at least 1.")

    return int(round(epley_one_rm(weight, reps)))


def epley_one_rm(weight: float, reps: int) -> float:
    """Unrounded 1RM estimate (Epley). One rep is the weight itself."""
    if reps == 1:
        return weight
    return weight * (1 + reps / 30.0)
