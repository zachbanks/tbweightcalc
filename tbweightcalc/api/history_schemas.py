"""Request and response models for 1RM history (/one-rm-entries)."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, ValidationInfo, model_validator

from ..onerm import calculate_one_rm
from .schemas import BODYWEIGHT_KIND, MAX_EXERCISE_NAME, MAX_REPS, lift_rule, needs_bodyweight

EntryKind = Literal["tested", "estimated", "adjusted", "block"]
ChangeUnit = Literal["lb", "percent"]


class OneRmEntryIn(BaseModel):
    """A manual 1RM entry.

    - ``tested``: ``weight`` is the 1RM.
    - ``estimated``: ``weight`` x ``reps`` (Epley).
    - ``adjusted``: ``weight`` is the base; add ``change`` lb or percent.

    For the weighted pull-up (and custom bodyweight exercises), ``weight`` is the added weight and
    ``body_weight`` is required.
    """

    exercise: str = Field(max_length=MAX_EXERCISE_NAME)
    entry_date: date | None = Field(default=None, description="Defaults to today")
    kind: Literal["tested", "estimated", "adjusted"]
    weight: float = Field(ge=0, le=2000)
    reps: int | None = Field(default=None, ge=1, le=MAX_REPS)
    change: float | None = Field(default=None, ge=-1000, le=1000)
    change_unit: ChangeUnit = "lb"
    body_weight: float | None = Field(default=None, gt=0, le=1000)
    note: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def _check(self, info: ValidationInfo) -> OneRmEntryIn:
        rule = lift_rule(self.exercise, info)
        if rule is None:
            return self  # maybe a custom exercise: checked with for_template
        is_pullup = rule.kind == BODYWEIGHT_KIND
        if is_pullup:
            if self.body_weight is None:
                raise ValueError(needs_bodyweight(self.exercise))
        else:
            self.body_weight = None
            if self.weight <= 0:
                raise ValueError("Weight must be more than 0")
        if self.kind == "estimated" and self.reps is None:
            raise ValueError("Enter the reps")
        if self.kind == "adjusted" and self.change is None:
            raise ValueError("Enter the change")
        resolved = self.resolved_weight()
        if resolved < 0 or (not is_pullup and resolved <= 0) or resolved > 2000:
            raise ValueError("The 1RM must be more than 0")
        self.note = self.note.strip()
        return self

    def resolved_weight(self) -> float:
        """The 1RM (added weight for the weighted pull-up)."""
        if self.kind == "estimated":
            assert self.reps is not None
            body = self.body_weight or 0
            total = self.weight + body
            return calculate_one_rm(total, self.reps) - body if total > 0 else 0
        if self.kind == "adjusted":
            change = self.change or 0
            value = self.weight * (1 + change / 100) if self.change_unit == "percent" else self.weight + change
            return round(value * 2) / 2
        return self.weight


class OneRmEntryOut(BaseModel):
    id: int
    exercise: str
    entry_date: date
    kind: EntryKind
    weight: float = Field(description="The 1RM, or the added weight for the weighted pull-up")
    body_weight: float | None
    one_rm: float = Field(description="Total 1RM: weight plus bodyweight for the weighted pull-up")
    reps: int | None
    base: float | None = Field(description="Set weight (estimated) or base (adjusted)")
    change: float | None
    change_unit: ChangeUnit | None
    note: str
    block_id: int | None
