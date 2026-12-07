"""App logging: structured lines with a request ID on each, written to stdout.

``configure_logging`` sets up the ``tbweightcalc`` logger once per app. ``LOG_LEVEL`` (default INFO)
and ``LOG_FORMAT`` (``text`` or ``json``, default text) choose the level and the line shape.

Log an event name as the message and the context as ``extra`` key-value pairs, with IDs only:

    logger.info("block.created", extra={"block_id": block.id})

Never log weights, bodyweight, titles, logins, passwords or tokens.
"""

from __future__ import annotations

import json
import logging
import re
import sys
import time
import uuid
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

from fastapi import Request, Response

ROOT_LOGGER = "tbweightcalc"
REQUEST_ID_HEADER = "X-Request-ID"
LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
FORMATS = ("text", "json")

# Letters, digits, '.', '_' and '-' only, so a client cannot forge log lines through the header.
_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")
# Attributes every LogRecord has; anything else on a record is context from ``extra``.
RECORD_FIELDS = frozenset(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {"message", "asctime"}

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
logger = logging.getLogger(f"{ROOT_LOGGER}.http")


class _RequestIdFilter(logging.Filter):
    """Adds the current request ID to each record that does not have one."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = request_id_var.get()
        return True


def context_of(record: logging.LogRecord) -> dict[str, Any]:
    """The key-value context on ``record``: its ``extra`` fields."""
    return {key: value for key, value in vars(record).items() if key not in RECORD_FIELDS}


class JsonFormatter(logging.Formatter):
    """One JSON object per line: time, level, logger, event, the context, and the stack trace of an error."""

    def format(self, record: logging.LogRecord) -> str:
        line: dict[str, Any] = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            "logger": record.name,
            "event": record.getMessage(),
            **context_of(record),
        }
        if record.exc_info:
            line["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(line, default=str)


class TextFormatter(logging.Formatter):
    """``2026-12-06T10:00:00 INFO tbweightcalc.api.blocks block.created block_id=7 request_id=ab12``."""

    def format(self, record: logging.LogRecord) -> str:
        stamp = datetime.fromtimestamp(record.created).isoformat(timespec="seconds")
        pairs = " ".join(f"{key}={value}" for key, value in context_of(record).items())
        text = f"{stamp} {record.levelname} {record.name} {record.getMessage()} {pairs}".rstrip()
        if record.exc_info:
            text += "\n" + self.formatException(record.exc_info)
        return text


def configure_logging(level: str, fmt: str) -> None:
    """Send the ``tbweightcalc`` logger to stdout at ``level`` in ``fmt``. Calling it again replaces the setup.

    Raises:
        ValueError: ``level`` is not a logging level or ``fmt`` is not text or json.
    """
    level_name = level.strip().upper()
    if level_name not in LEVELS:
        raise ValueError(f"LOG_LEVEL must be one of {', '.join(LEVELS)}, got {level!r}")
    format_name = fmt.strip().lower()
    if format_name not in FORMATS:
        raise ValueError(f"LOG_FORMAT must be one of {', '.join(FORMATS)}, got {fmt!r}")

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter() if format_name == "json" else TextFormatter())
    handler.addFilter(_RequestIdFilter())
    root = logging.getLogger(ROOT_LOGGER)
    for old in list(root.handlers):
        root.removeHandler(old)
    root.addHandler(handler)
    root.setLevel(level_name)
    if not any(isinstance(f, _RequestIdFilter) for f in root.filters):
        root.addFilter(_RequestIdFilter())


def request_id_from(header: str | None) -> str:
    """The client's request ID when it is safe to log, else a new one."""
    if header and _SAFE_REQUEST_ID.fullmatch(header):
        return header
    return uuid.uuid4().hex[:16]


async def request_id_middleware(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    """Give each request an ID for its log lines and its response, and log one line when it ends."""
    request_id = request_id_from(request.headers.get(REQUEST_ID_HEADER))
    token = request_id_var.set(request_id)
    started = time.perf_counter()
    try:
        response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = request_id
        _log_request(request, response.status_code, started)
        return response
    except Exception:
        logger.exception("http.unhandled_error", extra=_request_fields(request, 500, started))
        raise
    finally:
        request_id_var.reset(token)


def _route_template(request: Request) -> str:
    """The path with each path parameter put back as ``{name}`` (/api/v1/blocks/{block_id}).

    Lines then group by endpoint, and IDs stay in their own fields.
    """
    names = {str(value): name for name, value in request.path_params.items()}
    segments = request.url.path.split("/")
    return "/".join(f"{{{names[s]}}}" if s in names else s for s in segments)


def _log_request(request: Request, status: int, started: float) -> None:
    level = logging.WARNING if status >= 500 else logging.INFO
    logger.log(level, "http.request", extra=_request_fields(request, status, started))


def _request_fields(request: Request, status: int, started: float) -> dict[str, Any]:
    return {
        "method": request.method,
        "route": _route_template(request),
        "status": status,
        "duration_ms": round((time.perf_counter() - started) * 1000, 2),
    }
