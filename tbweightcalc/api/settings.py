"""Per-user output settings: weight format, bar indicator and the default title (#20)."""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator

from ..config import FormattingConfig
from .auth import SessionDep, UserDep
from .models import UserSettings

WeightUnit = Literal["lbs", "pounds_sign", "pounds"]
DateFormat = Literal["%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%B %d, %Y", "%b %d, %Y", "%d %B %Y"]
DATE_PLACEHOLDER = "{date}"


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
        description=f"Title for an untitled Block or PDF; {DATE_PLACEHOLDER} becomes the date",
    )
    date_format: DateFormat = Field(default="%Y-%m-%d", description="strftime format for the date in the title")

    @field_validator("bar_indicator", "title_template")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Enter some text")
        return value

    def formatting(self) -> FormattingConfig:
        return FormattingConfig(
            weight_unit=self.weight_unit,
            show_weight_decimals=self.show_weight_decimals,
            bar_indicator=self.bar_indicator,
        )

    def title_for(self, day: date) -> str:
        return self.title_template.replace(DATE_PLACEHOLDER, day.strftime(self.date_format))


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
