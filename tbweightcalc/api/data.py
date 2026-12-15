"""Export all of a user's data as versioned JSON, and import it (or the CLI's sessions.json) without duplicates."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from typing import Annotated, Any, TypeVar, cast

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core import Template
from ..sync import block_payload
from .auth import SessionDep, UserDep
from .bars import bar_name_key
from .blocks import add_block, block_title, saved_lifts
from .data_schemas import (
    EXPORT_FORMAT,
    EXPORT_VERSION,
    ExportBar,
    ExportBlock,
    ExportBodyweight,
    ExportExercise,
    ExportFile,
    ExportLiftPreset,
    ExportOneRmEntry,
    ImportBlock,
    ImportBodyweight,
    ImportCount,
    ImportFile,
    ImportOneRmEntry,
    ImportReport,
    SettingsResult,
)
from .exercises import (
    MAX_EXERCISES,
    MAX_PRESETS,
    ExerciseIn,
    LiftPresetIn,
    name_key,
    user_exercises,
    user_presets,
    user_template,
)
from .models import Bar, Block, BodyweightEntry, CustomLiftPreset, Exercise, OneRmEntry, UserSettings
from .schemas import TEMPLATE_CONTEXT, BarIn, BlockIn
from .settings import OutputSettings, SettingsDep, user_titles

router = APIRouter(tags=["data"])

BlockKey = tuple[str, str, tuple[tuple[str, float], ...]]
OneRmKey = tuple[str, str, str, float, float | None, str]
UNKNOWN_FILE = "This is not a tbweightcalc export or a CLI sessions.json file"
MAX_IMPORT_BYTES = 10 * 1024 * 1024
MAX_IMPORT_BLOCKS = 5000
MAX_IMPORT_ITEMS = 50_000
K = TypeVar("K")
M = TypeVar("M", Bar, Block, BodyweightEntry, OneRmEntry, Exercise, CustomLiftPreset)
V = TypeVar("V", bound=BaseModel)

IMPORT_BODY: dict[str, Any] = {
    "required": True,
    "content": {
        "application/json": {
            "schema": {
                "type": "object",
                "additionalProperties": True,
                "description": "A tbweightcalc export, or the CLI's sessions.json",
                "title": "Body",
            }
        }
    },
}


@router.get("/export", operation_id="exportData")
def export_data(session: SessionDep, user: UserDep) -> ExportFile:
    """Everything you own, as one JSON file."""
    stored = session.get(UserSettings, user.id)
    return ExportFile(
        exported_at=datetime.now(timezone.utc),
        settings=OutputSettings.model_validate(stored, from_attributes=True) if stored else None,
        bars=[ExportBar(name=b.name, weight=b.weight) for b in _owned(session, Bar, user.id)],
        exercises=[ExportExercise.model_validate(e, from_attributes=True) for e in _owned(session, Exercise, user.id)],
        lift_presets=[
            ExportLiftPreset(name=p.name, exercises=list(p.exercises))
            for p in _owned(session, CustomLiftPreset, user.id)
        ],
        bodyweight=[
            ExportBodyweight(measured_on=e.measured_on, weight=e.weight)
            for e in _owned(session, BodyweightEntry, user.id)
        ],
        one_rm_entries=[_entry_out(e) for e in _owned(session, OneRmEntry, user.id)],
        blocks=[_block_out(b) for b in _owned(session, Block, user.id)],
    )


async def import_body(request: Request) -> dict[str, Any]:
    """The request body as a JSON object, read up to ``MAX_IMPORT_BYTES`` (413 beyond that)."""
    too_large = HTTPException(
        status.HTTP_413_CONTENT_TOO_LARGE, f"The file is too large (over {MAX_IMPORT_BYTES // (1024 * 1024)} MB)."
    )
    length = request.headers.get("content-length", "")
    if length.isdigit() and int(length) > MAX_IMPORT_BYTES:
        raise too_large
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > MAX_IMPORT_BYTES:
            raise too_large
    try:
        body: object = json.loads(bytes(raw))
    except (ValueError, RecursionError) as err:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The file is not valid JSON.") from err
    if not isinstance(body, dict):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{UNKNOWN_FILE}.")
    return cast("dict[str, Any]", body)


@router.post(
    "/import",
    operation_id="importData",
    openapi_extra={"requestBody": IMPORT_BODY},
    responses={status.HTTP_413_CONTENT_TOO_LARGE: {"description": "The file is over 10 MB"}},
)
def import_data(
    session: SessionDep,
    user: UserDep,
    settings: SettingsDep,
    body: Annotated[dict[str, Any], Depends(import_body)],
    apply: bool = False,
) -> ImportReport:
    """Add what is not in your account yet. Without ``apply=true`` this is a preview and saves nothing.

    Items that break the rules of the normal endpoints are left out and listed in ``errors``.
    """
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


def _read_export(body: dict[str, Any]) -> ImportFile:
    version = body.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Export version {version!r} is not valid: it must be a whole number from 1 to {EXPORT_VERSION}.",
        )
    if version > EXPORT_VERSION:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Export version {version} is newer than this app reads ({EXPORT_VERSION}). Update the app.",
        )
    try:
        data = ImportFile.model_validate(body)
    except ValidationError as err:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"The export file is damaged: {_reason(err)}"
        ) from err
    items = [data.blocks, data.bars, data.exercises, data.lift_presets, data.bodyweight, data.one_rm_entries]
    _check_counts(len(data.blocks), sum(len(i) for i in items))
    return data


def _check_counts(blocks: int, items: int) -> None:
    if blocks > MAX_IMPORT_BLOCKS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"Too many Blocks: {blocks} (at most {MAX_IMPORT_BLOCKS})."
        )
    if items > MAX_IMPORT_ITEMS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"Too many items: {items} (at most {MAX_IMPORT_ITEMS})."
        )


def _import_export(session: Session, user_id: int, data: ImportFile) -> ImportReport:
    report = _empty_report("export")
    _import_bars(session, user_id, _valid(BarIn, data.bars, "Bar", report.errors), report.bars)
    _import_exercises(session, user_id, _valid(ExerciseIn, data.exercises, "Exercise", report.errors), report)
    session.flush()
    template = user_template(session, user_id)
    context: dict[str, Any] = {TEMPLATE_CONTEXT: template}
    _import_presets(session, user_id, data.lift_presets, template, report)

    seen_weights = {(e.measured_on, e.weight) for e in _owned(session, BodyweightEntry, user_id)}
    for entry in _valid(ImportBodyweight, data.bodyweight, "Bodyweight", report.errors):
        if _add_key(seen_weights, (entry.day, entry.weight), report.bodyweight):
            session.add(BodyweightEntry(user_id=user_id, measured_on=entry.day, weight=entry.weight))

    existing_blocks = {
        _block_key(b.title, b.dated_on.isoformat(), b.lifts): b.id for b in _owned(session, Block, user_id)
    }
    block_ids: dict[int, int] = {}
    for item in _valid(ImportBlock, data.blocks, "Block", report.errors, context):
        lifts = [lift.model_dump() for lift in item.lifts]
        key = _block_key(item.title, (item.start_date or item.created_at.date()).isoformat(), lifts)
        if key in existing_blocks:
            report.blocks.skipped += 1
        else:
            block = Block(user_id=user_id, **item.model_dump(exclude={"ref", "lifts"}), lifts=lifts)
            session.add(block)
            session.flush()
            existing_blocks[key] = block.id
            report.blocks.added += 1
        block_ids[item.ref] = existing_blocks[key]

    seen_entries = {_entry_key(_entry_out(e)) for e in _owned(session, OneRmEntry, user_id)}
    for entry in _valid(ImportOneRmEntry, data.one_rm_entries, "1RM entry", report.errors, context):
        if _add_key(seen_entries, _entry_key(entry), report.one_rm_entries):
            values = entry.model_dump(exclude={"block_ref"})
            block_id = block_ids.get(entry.block_ref) if entry.block_ref is not None else None
            session.add(OneRmEntry(user_id=user_id, block_id=block_id, **values))

    report.settings = _import_settings(session, user_id, data.settings, report.errors)
    return report


def _valid(
    model: type[V], items: list[Any], kind: str, errors: list[str], context: dict[str, Any] | None = None
) -> list[V]:
    """The items that pass ``model`` (validated with ``context``); each one that fails adds a line to ``errors``."""
    valid: list[V] = []
    for number, raw in enumerate(items, start=1):
        try:
            valid.append(model.model_validate(raw, context=context))
        except ValidationError as err:
            name = _label(raw)
            errors.append(f"{kind} {number}{f' ({name!r})' if name else ''}: {_reason(err)}")
    return valid


def _label(raw: object) -> str:
    """A short name for an item in a message: its title, name or exercise, or ""."""
    if isinstance(raw, dict):
        fields = cast("dict[str, Any]", raw)
        name = fields.get("title", fields.get("name", fields.get("exercise")))
        if isinstance(name, str) and name.strip():
            return name if len(name) <= 40 else f"{name[:40]}…"
    return ""


def _reason(err: ValidationError) -> str:
    first = err.errors()[0]
    where = ".".join(str(part) for part in first["loc"])
    message = first["msg"].removeprefix("Value error, ")
    return f"{where}: {message}" if where else message


def _import_cli(session: Session, user_id: int, body: dict[str, Any], settings: OutputSettings) -> ImportReport:
    report = _empty_report("cli-sessions")
    raw_bars: object = body.get("bars") or []
    if not isinstance(raw_bars, list):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The sessions file is damaged: bars is not a list")
    bar_items = cast("list[Any]", raw_bars)
    raw_sessions: list[Any] = body["sessions"]
    _check_counts(len(raw_sessions), len(raw_sessions) + len(bar_items))
    _import_bars(session, user_id, _valid(BarIn, bar_items, "Bar", report.errors), report.bars)

    existing = {_block_key(b.title, b.dated_on.isoformat(), b.lifts) for b in _owned(session, Block, user_id)}
    template = user_template(session, user_id)
    for item in raw_sessions:
        name = repr(_label(item) or "?")
        try:
            payload = block_payload(cast("dict[str, Any]", item))
            block_in = BlockIn.model_validate(payload, context={TEMPLATE_CONTEXT: template})
        except ValidationError as err:
            report.errors.append(f"Session {name}: {_reason(err)}")
            continue
        except KeyError as err:
            report.errors.append(f"Session {name}: missing {err}")
            continue
        except (TypeError, AttributeError):
            report.errors.append(f"Session {name}: could not be read")
            continue
        start = block_in.chosen_start() or date.today()
        title = block_title(block_in, start, settings, user_titles(session, user_id))
        key = _block_key(title, start.isoformat(), saved_lifts(block_in))
        if key in existing:  # checked before saving, so a duplicate records no history
            report.blocks.skipped += 1
            continue
        add_block(session, user_id, block_in, settings, template)
        existing.add(key)
        report.blocks.added += 1
    return report


def _import_exercises(session: Session, user_id: int, exercises: list[ExerciseIn], report: ImportReport) -> None:
    names = {e.name_key for e in user_exercises(session, user_id)}
    for exercise in exercises:
        key = name_key(exercise.name)
        if key not in names and len(names) >= MAX_EXERCISES:
            report.errors.append(f"Exercise {exercise.name!r}: you can have at most {MAX_EXERCISES} exercises")
            continue
        if _add_key(names, key, report.exercises):
            session.add(Exercise(user_id=user_id, name=exercise.name, name_key=key, kind=exercise.kind))


def _import_presets(session: Session, user_id: int, items: list[Any], template: Template, report: ImportReport) -> None:
    names = {p.name_key for p in user_presets(session, user_id)}
    for preset in _valid(LiftPresetIn, items, "Lift preset", report.errors):
        key = name_key(preset.name)
        try:
            exercises = preset.canonical(template)
        except ValueError as err:
            report.errors.append(f"Lift preset {preset.name!r}: {err}")
            continue
        if key not in names and len(names) >= MAX_PRESETS:
            report.errors.append(f"Lift preset {preset.name!r}: you can have at most {MAX_PRESETS} presets")
            continue
        if _add_key(names, key, report.lift_presets):
            session.add(CustomLiftPreset(user_id=user_id, name=preset.name, name_key=key, exercises=exercises))


def _import_bars(session: Session, user_id: int, bars: list[BarIn], count: ImportCount) -> None:
    names = {b.name_key for b in _owned(session, Bar, user_id)}
    for bar in bars:
        key = bar_name_key(bar.name)
        if _add_key(names, key, count):
            session.add(Bar(user_id=user_id, name=bar.name, name_key=key, weight=bar.weight))


def _import_settings(session: Session, user_id: int, raw: dict[str, Any] | None, errors: list[str]) -> SettingsResult:
    if raw is None:
        return "none"
    try:
        incoming = OutputSettings.model_validate(raw)
    except ValidationError as err:
        errors.append(f"Settings: {_reason(err)}")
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
    return (title.strip().casefold(), start_date, tuple(_lift_key(lift) for lift in lifts))


def _lift_key(lift: dict[str, Any]) -> tuple[str, float]:
    """(exercise, 1RM); tolerant of a damaged saved lift, which then matches nothing that is imported."""
    one_rm: object = lift.get("one_rm")
    return str(lift.get("exercise")), float(one_rm) if isinstance(one_rm, (int, float)) else -1.0


def _block_out(block: Block) -> ExportBlock:
    return ExportBlock(
        ref=block.id,
        title=block.title,
        start_date=block.start_date,
        end_date=block.end_date,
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


def _entry_key(entry: ExportOneRmEntry | ImportOneRmEntry) -> OneRmKey:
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
