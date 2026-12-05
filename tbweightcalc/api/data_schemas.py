"""Shapes of the data export file and the import report (#21)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from .settings import OutputSettings

EXPORT_FORMAT = "tbweightcalc-export"
EXPORT_VERSION = 1
SettingsResult = Literal["replaced", "unchanged", "none"]


class ExportBar(BaseModel):
    name: str
    weight: float


class ExportBodyweight(BaseModel):
    measured_on: date
    weight: float


class ExportBlock(BaseModel):
    ref: int = Field(description="Id in the exporting account; history entries point at it")
    title: str
    start_date: date
    template_id: str
    template_version: int
    core_version: str
    weeks: list[int] | None
    lifts: list[dict[str, Any]]
    program: dict[str, Any] = Field(description="The saved Program snapshot")
    created_at: datetime


class ExportOneRmEntry(BaseModel):
    exercise: str
    entry_date: date
    kind: str
    weight: float
    body_weight: float | None = None
    base: float | None = None
    reps: int | None = None
    change: float | None = None
    change_unit: str | None = None
    note: str = ""
    block_ref: int | None = Field(default=None, description="ref of the Block that recorded this entry")


class ExportFile(BaseModel):
    """Everything one user owns. Import accepts this file, or the CLI's sessions.json."""

    format: Literal["tbweightcalc-export"] = EXPORT_FORMAT
    version: int = EXPORT_VERSION
    exported_at: datetime
    settings: OutputSettings | None
    bars: list[ExportBar]
    bodyweight: list[ExportBodyweight]
    one_rm_entries: list[ExportOneRmEntry]
    blocks: list[ExportBlock]


class ImportCount(BaseModel):
    added: int = 0
    skipped: int = Field(default=0, description="Already in the account")


class ImportReport(BaseModel):
    source: Literal["export", "cli-sessions"]
    applied: bool = Field(description="False for a preview: nothing was saved")
    blocks: ImportCount
    bars: ImportCount
    bodyweight: ImportCount
    one_rm_entries: ImportCount
    settings: SettingsResult
    errors: list[str] = Field(default_factory=list, description="Items that could not be read; they are left out")
