"""Export all of a user's data as versioned JSON, and import it (or the CLI's sessions.json) without duplicates."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, TypeVar, cast

from fastapi import APIRouter, Body, HTTPException, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..sync import block_payload
from .auth import SessionDep, UserDep
from .blocks import add_block
from .data_schemas import (
    EXPORT_FORMAT,
    EXPORT_VERSION,
    ExportBar,
    ExportBlock,
    ExportBodyweight,
    ExportFile,
    ExportOneRmEntry,
    ImportCount,
    ImportReport,
    SettingsResult,
)
from .models import Bar, Block, BodyweightEntry, OneRmEntry, UserSettings
from .schemas import BlockIn
from .settings import OutputSettings, SettingsDep

router = APIRouter(tags=["data"])

BlockKey = tuple[str, str, tuple[tuple[str, float], ...]]
OneRmKey = tuple[str, str, str, float, float | None, str]
UNKNOWN_FILE = "This is not a tbweightcalc export or a CLI sessions.json file"
K = TypeVar("K")
M = TypeVar("M", Bar, Block, BodyweightEntry, OneRmEntry)


@router.get("/export", operation_id="exportData")
def export_data(session: SessionDep, user: UserDep) -> ExportFile:
    """Everything you own, as one JSON file."""
    stored = session.get(UserSettings, user.id)
    return ExportFile(
        exported_at=datetime.now(timezone.utc),
        settings=OutputSettings.model_validate(stored, from_attributes=True) if stored else None,
        bars=[ExportBar(name=b.name, weight=b.weight) for b in _owned(session, Bar, user.id)],
        bodyweight=[
            ExportBodyweight(measured_on=e.measured_on, weight=e.weight)
            for e in _owned(session, BodyweightEntry, user.id)
        ],
        one_rm_entries=[_entry_out(e) for e in _owned(session, OneRmEntry, user.id)],
        blocks=[_block_out(b) for b in _owned(session, Block, user.id)],
    )


@router.post("/import", operation_id="importData")
def import_data(
    session: SessionDep,
    user: UserDep,
    settings: SettingsDep,
    body: dict[str, Any] = Body(description="A tbweightcalc export, or the CLI's sessions.json"),  # noqa: B008
    apply: bool = False,
) -> ImportReport:
    """Add what is not in your account yet. Without ``apply=true`` this is a preview and saves nothing."""
    if body.get("format") == EXPORT_FORMAT:
        report = _import_export(session, user.id, _read_export(body))
    elif isinstance(body.get("sessions"), list):
        report = _import_cli(session, user.id, body, settings)
    else:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{UNKNOWN_FILE}.")
    if apply:
        session.commit()
    else:
        session.rollback()
    report.applied = apply
    return report


def _read_export(body: dict[str, Any]) -> ExportFile:
    version = body.get("version")
    if not isinstance(version, int) or version > EXPORT_VERSION:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Export version {version} is newer than this app reads ({EXPORT_VERSION}). Update the app.",
        )
    try:
        return ExportFile.model_validate(body)
    except ValidationError as err:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"The export file is damaged: {err}") from err


def _import_export(session: Session, user_id: int, data: ExportFile) -> ImportReport:
    report = _empty_report("export")
    _import_bars(session, user_id, data.bars, report.bars)

    seen_weights = {(e.measured_on, e.weight) for e in _owned(session, BodyweightEntry, user_id)}
    for entry in data.bodyweight:
        if _add_key(seen_weights, (entry.measured_on, entry.weight), report.bodyweight):
            session.add(BodyweightEntry(user_id=user_id, measured_on=entry.measured_on, weight=entry.weight))

    existing_blocks = {
        _block_key(b.title, b.start_date.isoformat(), b.lifts): b.id for b in _owned(session, Block, user_id)
    }
    block_ids: dict[int, int] = {}
    for item in data.blocks:
        key = _block_key(item.title, item.start_date.isoformat(), item.lifts)
        if key in existing_blocks:
            report.blocks.skipped += 1
        else:
            block = Block(user_id=user_id, **item.model_dump(exclude={"ref"}))
            session.add(block)
            session.flush()
            existing_blocks[key] = block.id
            report.blocks.added += 1
        block_ids[item.ref] = existing_blocks[key]

    seen_entries = {_entry_key(_entry_out(e)) for e in _owned(session, OneRmEntry, user_id)}
    for entry in data.one_rm_entries:
        if _add_key(seen_entries, _entry_key(entry), report.one_rm_entries):
            values = entry.model_dump(exclude={"block_ref"})
            block_id = block_ids.get(entry.block_ref) if entry.block_ref is not None else None
            session.add(OneRmEntry(user_id=user_id, block_id=block_id, **values))

    report.settings = _import_settings(session, user_id, data.settings)
    return report


def _import_cli(session: Session, user_id: int, body: dict[str, Any], settings: OutputSettings) -> ImportReport:
    report = _empty_report("cli-sessions")
    bars: list[ExportBar] = []
    raw_bars: list[Any] = body.get("bars") or []
    for raw in raw_bars:
        try:
            bars.append(ExportBar.model_validate(raw))
        except ValidationError:
            report.errors.append(f"Bar {raw!r} could not be read")
    _import_bars(session, user_id, bars, report.bars)

    existing = {_block_key(b.title, b.start_date.isoformat(), b.lifts) for b in _owned(session, Block, user_id)}
    raw_sessions: list[Any] = body["sessions"]
    for item in raw_sessions:
        if not isinstance(item, dict):
            report.errors.append(f"Session {item!r} could not be read")
            continue
        raw = cast("dict[str, Any]", item)
        name = str(raw.get("name", "?"))
        try:
            block_in = BlockIn.model_validate(block_payload(raw))
        except (ValidationError, KeyError, TypeError) as err:
            reason = err.errors()[0]["msg"] if isinstance(err, ValidationError) else f"missing {err}"
            report.errors.append(f"Session {name!r}: {reason}")
            continue
        block = add_block(session, user_id, block_in, settings)
        key = _block_key(block.title, block.start_date.isoformat(), block.lifts)
        if key in existing:
            session.delete(block)  # also drops the history entries it just recorded
            session.flush()
            report.blocks.skipped += 1
        else:
            existing.add(key)
            report.blocks.added += 1
    return report


def _import_bars(session: Session, user_id: int, bars: list[ExportBar], count: ImportCount) -> None:
    names = {b.name_key for b in _owned(session, Bar, user_id)}
    for bar in bars:
        key = bar.name.strip().casefold()
        if _add_key(names, key, count):
            session.add(Bar(user_id=user_id, name=bar.name.strip(), name_key=key, weight=bar.weight))


def _import_settings(session: Session, user_id: int, incoming: OutputSettings | None) -> SettingsResult:
    if incoming is None:
        return "none"
    row = session.get(UserSettings, user_id)
    current = OutputSettings.model_validate(row, from_attributes=True) if row else OutputSettings()
    if row is not None and current == incoming:
        return "unchanged"
    row = row or UserSettings(user_id=user_id)
    for name, value in incoming.model_dump().items():
        setattr(row, name, value)
    session.add(row)
    return "replaced"


def _add_key(seen: set[K], key: K, count: ImportCount) -> bool:
    """True (and remember the key) when it is new; else count it as skipped."""
    if key in seen:
        count.skipped += 1
        return False
    seen.add(key)
    count.added += 1
    return True


def _owned(session: Session, model: type[M], user_id: int) -> list[M]:
    return list(session.scalars(select(model).where(model.user_id == user_id).order_by(model.id)))


def _block_key(title: str, start_date: str, lifts: list[dict[str, Any]]) -> BlockKey:
    return (title.strip().casefold(), start_date, tuple((str(x["exercise"]), float(x["one_rm"])) for x in lifts))


def _block_out(block: Block) -> ExportBlock:
    return ExportBlock(
        ref=block.id,
        title=block.title,
        start_date=block.start_date,
        template_id=block.template_id,
        template_version=block.template_version,
        core_version=block.core_version,
        weeks=block.weeks,
        lifts=block.lifts,
        program=block.program,
        created_at=block.created_at,
    )


def _entry_out(entry: OneRmEntry) -> ExportOneRmEntry:
    return ExportOneRmEntry(
        exercise=entry.exercise,
        entry_date=entry.entry_date,
        kind=entry.kind,
        weight=entry.weight,
        body_weight=entry.body_weight,
        base=entry.base,
        reps=entry.reps,
        change=entry.change,
        change_unit=entry.change_unit,
        note=entry.note,
        block_ref=entry.block_id,
    )


def _entry_key(entry: ExportOneRmEntry) -> OneRmKey:
    return (entry.exercise, entry.entry_date.isoformat(), entry.kind, entry.weight, entry.body_weight, entry.note)


def _empty_report(source: str) -> ImportReport:
    return ImportReport.model_validate(
        {
            "source": source,
            "applied": False,
            "blocks": {},
            "bars": {},
            "bodyweight": {},
            "one_rm_entries": {},
            "settings": "none",
        }
    )
