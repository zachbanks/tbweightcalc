"""FastAPI application factory."""

from __future__ import annotations

import dataclasses
import os
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ..core import LIFT_PRESETS, MAX_STRENGTH, LiftInput, build_program, render
from .schemas import CalculateIn, LiftInfo, LiftsOut, PresetOut, ProgramOut

SUPPORTED_AUTH_MODES = ("single",)
API_PREFIX = "/api/v1"


def create_app(web_dist: Path | None = None) -> FastAPI:
    """Build the app. ``web_dist`` (or WEB_DIST) is the built web app to serve at /."""
    auth_mode = os.environ.get("AUTH_MODE", "single")
    if auth_mode not in SUPPORTED_AUTH_MODES:
        raise ValueError(f"AUTH_MODE {auth_mode!r} is not supported; use one of {SUPPORTED_AUTH_MODES}")

    app = FastAPI(
        title="tbweightcalc",
        summary="Tactical Barbell Max Strength calculator (unofficial)",
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
    )
    app.include_router(_api_router(), prefix=API_PREFIX)

    dist = web_dist or (Path(os.environ["WEB_DIST"]) if os.environ.get("WEB_DIST") else None)
    if dist and dist.is_dir():
        _mount_web(app, dist)
    return app


def _api_router() -> APIRouter:
    router = APIRouter()

    @router.post("/programs/calculate", operation_id="calculateProgram")
    def calculate(body: CalculateIn) -> ProgramOut:
        """Calculate a Max Strength program. Nothing is saved."""
        lifts = [LiftInput(**lift.model_dump()) for lift in body.lifts]
        program = build_program(lifts, weeks=body.weeks)
        return ProgramOut.model_validate(
            {
                **dataclasses.asdict(program),
                "text": render(program, "plain", title=body.title),
                "markdown": render(program, "markdown", title=body.title),
            }
        )

    @router.get("/lifts", operation_id="listLifts")
    def lifts() -> LiftsOut:
        """Lifts the template supports, and the lift presets."""
        return LiftsOut(
            lifts=[LiftInfo(exercise=name, kind=rule.kind) for name, rule in MAX_STRENGTH.lifts.items()],
            presets=[PresetOut(key=p.key, name=p.name, exercises=list(p.exercises)) for p in LIFT_PRESETS],
        )

    @router.get("/health", operation_id="health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return router


def _mount_web(app: FastAPI, dist: Path) -> None:
    """Serve the single-page app: real files as-is, every other path gets index.html."""
    app.mount("/assets", StaticFiles(directory=dist / "assets", check_dir=False), name="assets")
    index = dist / "index.html"

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:
        candidate = (dist / path).resolve()
        if path and candidate.is_file() and candidate.is_relative_to(dist.resolve()):
            return FileResponse(candidate)
        return FileResponse(index)
