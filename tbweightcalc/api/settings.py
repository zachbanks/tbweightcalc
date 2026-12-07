"""Per-user output settings: weight format, bar indicator and the default title (#20)."""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import FormattingConfig
from .auth import SessionDep, UserDep
from .models import Block, UserSettings

WeightUnit = Literal["lbs", "pounds_sign", "pounds"]
DateFormat = Literal["%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%B %d, %Y", "%b %d, %Y", "%d %B %Y"]
DATE_PLACEHOLDER = "{date}"
YEAR_PLACEHOLDER = "{year}"
NUMBER_PLACEHOLDER = "{n}"
PLACEHOLDERS = (DATE_PLACEHOLDER, YEAR_PLACEHOLDER, NUMBER_PLACEHOLDER)


class OutputSettings(BaseModel):
    """How text, Markdown and PDF output looks. The defaults match the CLI."""

    weight_unit: WeightUnit = Field(
        default="lbs", description="lbs: '135 lbs', pounds_sign: '135#', pounds: '135 pounds'"
    )
    show_weight_decimals: bool = Field(default=False, description="Show 135 as '135.0'")
    bar_indicator: str = Field(default="bar", min_length=1, max_length=40, description="'SQUAT (35 lbs bar)'")
    title_template: str = Field(
        default=f"Tactical Barbell Max Strength: {DATE_PLACEHOLDER}",
        min_length=1,
        max_length=120,
        description=(
            f"Title for an untitled Block or PDF; {DATE_PLACEHOLDER} becomes the date, {YEAR_PLACEHOLDER} the"
            f" start year, {NUMBER_PLACEHOLDER} the Block number (01, 02, ...;"
            f" restarts each year with {YEAR_PLACEHOLDER})"
        ),
    )
    date_format: DateFormat = Field(default="%Y-%m-%d", description="strftime format for the date in the title")

    @field_validator("bar_indicator", "title_template")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Enter some text")
        return value

    @field_validator("title_template")
    @classmethod
    def _known_placeholders(cls, value: str) -> str:
        unknown = sorted(set(re.findall(r"\{[^{}]*\}", value)) - set(PLACEHOLDERS))
        if unknown:
            raise ValueError(f"Unknown placeholder {', '.join(unknown)}; use {', '.join(PLACEHOLDERS)}")
        return value

    def formatting(self) -> FormattingConfig:
        return FormattingConfig(
            weight_unit=self.weight_unit,
            show_weight_decimals=self.show_weight_decimals,
            bar_indicator=self.bar_indicator,
        )

    def title_for(self, day: date, taken: Iterable[str] = ()) -> str:
        """The template filled in for a Block starting on ``day``; ``taken`` are the user's Block titles."""
        number = next_number(self._scheme(day), taken) if NUMBER_PLACEHOLDER in self.title_template else 0
        return self._fill(day, f"{number:02d}")

    def _fill(self, day: date, number: str) -> str:
        return (
            self.title_template.replace(DATE_PLACEHOLDER, day.strftime(self.date_format))
            .replace(YEAR_PLACEHOLDER, str(day.year))
            .replace(NUMBER_PLACEHOLDER, number)
        )

    def _scheme(self, day: date) -> re.Pattern[str]:
        """Titles made by this template for ``day``'s year, with the Block number as group 1."""
        marker = "\0"
        literal = re.escape(self._fill(day, marker)).replace(re.escape(marker), r"(\d+)", 1)
        return re.compile(literal.replace(re.escape(marker), r"\d+"))


def next_number(scheme: re.Pattern[str], taken: Iterable[str]) -> int:
    """1 + the highest Block number among ``taken`` titles that follow ``scheme``; extra text after it is allowed."""
    numbers = (int(match.group(1)) for title in taken if (match := scheme.match(title)))
    return max(numbers, default=0) + 1


def user_titles(session: Session, user_id: int) -> list[str]:
    """The user's Block titles, which give the next Block number."""
    return list(session.scalars(select(Block.title).where(Block.user_id == user_id)))


def output_settings(session: SessionDep, user: UserDep) -> OutputSettings:
    row = session.get(UserSettings, user.id)
    if row is None:
        return OutputSettings()
    return OutputSettings.model_validate(row, from_attributes=True)


SettingsDep = Annotated[OutputSettings, Depends(output_settings)]

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", operation_id="getSettings")
def get_settings(settings: SettingsDep) -> OutputSettings:
    return settings


@router.put("", operation_id="updateSettings")
def update_settings(body: OutputSettings, session: SessionDep, user: UserDep) -> OutputSettings:
    row = session.get(UserSettings, user.id) or UserSettings(user_id=user.id)
    for name, value in body.model_dump().items():
        setattr(row, name, value)
    session.add(row)
    session.commit()
    return body
