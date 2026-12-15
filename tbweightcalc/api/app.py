"""FastAPI application factory."""

from __future__ import annotations

import mimetypes
import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from tbweightcalc.paths import database_path as default_database_path

from . import (
    about,
    auth,
    bars,
    blocks,
    bodyweight,
    client_logs,
    data,
    exercises,
    history,
    programs,
    regenerate,
    settings,
    tools,
    training_sessions,
)
from .auth import DEFAULT_TRUSTED_PROXIES, AuthConfig, parse_auth_mode, parse_trusted_proxies
from .db import make_engine, migrate
from .log_config import configure_logging, request_id_middleware

API_PREFIX = "/api/v1"
# The built web app inside an installed wheel (scripts/build_dist.sh copies it in).
BUNDLED_WEB_DIST = Path(__file__).resolve().parent.parent / "webapp"


def create_app(
    web_dist: Path | None = None,
    database_path: Path | None = None,
    *,
    auth_mode: str | None = None,
    trusted_proxies: str | None = None,
) -> FastAPI:
    """Build the app.

    ``web_dist`` (or WEB_DIST, else the web app bundled in the package) is the built web app to serve at /.
    ``database_path`` (default: ``tbweightcalc.paths.database_path()``) is the SQLite file; it is migrated on startup.
    ``auth_mode`` (or AUTH_MODE, default single) and ``trusted_proxies`` (or TRUSTED_PROXIES,
    comma-separated IPs/CIDRs) select who the caller is; see ``auth``. LOG_LEVEL (default INFO) and
    LOG_FORMAT (text or json, default text) set up logging; see ``log_config``. Bad values raise ValueError.
    """
    configure_logging(os.environ.get("LOG_LEVEL", "INFO"), os.environ.get("LOG_FORMAT", "text"))
    auth_config = AuthConfig(
        mode=parse_auth_mode(auth_mode or os.environ.get("AUTH_MODE", "single")),
        trusted_proxies=parse_trusted_proxies(
            trusted_proxies
            if trusted_proxies is not None
            else os.environ.get("TRUSTED_PROXIES", DEFAULT_TRUSTED_PROXIES)
        ),
    )

    db_path = database_path or default_database_path()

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
    app.state.auth = auth_config
    app.middleware("http")(request_id_middleware)
    app.include_router(_api_router(), prefix=API_PREFIX)

    dist = _web_dist(web_dist)
    if dist.is_dir():
        _mount_web(app, dist)
    return app


def _web_dist(option: Path | None) -> Path:
    """The web app to serve: ``option``, then WEB_DIST, then the one bundled in the wheel."""
    if option:
        return option
    env = os.environ.get("WEB_DIST")
    return Path(env) if env else BUNDLED_WEB_DIST


def _api_router() -> APIRouter:
    router = APIRouter()
    router.include_router(programs.router)
    router.include_router(blocks.router)
    router.include_router(regenerate.router)
    router.include_router(bars.router)
    router.include_router(exercises.router)
    router.include_router(bodyweight.router)
    router.include_router(history.router)
    router.include_router(tools.router)
    router.include_router(auth.router)
    router.include_router(settings.router)
    router.include_router(about.router)
    router.include_router(data.router)
    router.include_router(client_logs.router)
    router.include_router(training_sessions.router)

    @router.get("/health", operation_id="health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return router


NO_CACHE = {"Cache-Control": "no-cache"}


def _mount_web(app: FastAPI, dist: Path) -> None:
    """Serve the single-page app: real files as-is, every other path gets index.html.

    Only /assets has hashed names, so every other file (index.html, sw.js, the manifest) is revalidated.
    """
    mimetypes.add_type("application/manifest+json", ".webmanifest")
    app.mount("/assets", StaticFiles(directory=dist / "assets", check_dir=False), name="assets")
    index = dist / "index.html"

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:
        if path == "api" or path.startswith("api/"):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")  # an unknown API path, not a page
        candidate = (dist / path).resolve()
        if path and candidate.is_file() and candidate.is_relative_to(dist.resolve()):
            return FileResponse(candidate, headers=NO_CACHE)
        return FileResponse(index, headers=NO_CACHE)
