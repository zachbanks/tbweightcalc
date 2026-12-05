"""FastAPI application factory."""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import blocks, programs, tools
from .db import make_engine, migrate

SUPPORTED_AUTH_MODES = ("single",)
API_PREFIX = "/api/v1"
DEFAULT_DATA_DIR = Path.home() / ".local" / "share" / "tbweightcalc"


def create_app(web_dist: Path | None = None, database_path: Path | None = None) -> FastAPI:
    """Build the app.

    ``web_dist`` (or WEB_DIST) is the built web app to serve at /. ``database_path``
    (or DATA_DIR/tbweightcalc.db) is the SQLite file; it is migrated on startup.
    """
    auth_mode = os.environ.get("AUTH_MODE", "single")
    if auth_mode not in SUPPORTED_AUTH_MODES:
        raise ValueError(f"AUTH_MODE {auth_mode!r} is not supported; use one of {SUPPORTED_AUTH_MODES}")

    db_path = database_path or Path(os.environ.get("DATA_DIR", DEFAULT_DATA_DIR)) / "tbweightcalc.db"

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        engine = make_engine(db_path)
        migrate(engine)
        app.state.engine = engine
        yield
        engine.dispose()

    app = FastAPI(
        lifespan=lifespan,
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
    router.include_router(programs.router)
    router.include_router(blocks.router)
    router.include_router(tools.router)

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
