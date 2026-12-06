"""Warnings and errors from the web app, written to the server log with the request ID (#82).

The browser batches its warn and error lines and posts them here, so problems on a phone show up in
the container logs. Entries hold an event name, a short message and flat ID-style context only.
"""

from __future__ import annotations

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, status
from pydantic import BaseModel, Field, StringConstraints

from .auth import UserDep
from .log_config import RECORD_FIELDS

router = APIRouter(tags=["logs"])
logger = logging.getLogger("tbweightcalc.client")

MAX_ENTRIES = 20
MAX_CONTEXT_KEYS = 20
MAX_MESSAGE = 500
_LEVELS = {"warn": logging.WARNING, "error": logging.ERROR}
# Keys a LogRecord already has (and the request ID), which client context must not replace.
_RESERVED = RECORD_FIELDS | {"request_id"}

EventName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_.]{1,80}$")]
ContextKey = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{1,40}$")]
ContextValue = str | int | float | bool


class ClientLogEntry(BaseModel):
    level: Literal["warn", "error"]
    event: EventName = Field(description="Dotted event name, for example week.sync_failed")
    message: str = Field(default="", max_length=MAX_MESSAGE)
    context: dict[ContextKey, ContextValue] = Field(default_factory=dict, max_length=MAX_CONTEXT_KEYS)


class ClientLogsIn(BaseModel):
    entries: list[ClientLogEntry] = Field(min_length=1, max_length=MAX_ENTRIES)


@router.post("/client-logs", operation_id="postClientLogs", status_code=status.HTTP_204_NO_CONTENT)
def post_client_logs(body: ClientLogsIn, user: UserDep) -> None:
    """Write each entry to the ``tbweightcalc.client`` logger at its level."""
    for entry in body.entries:
        extra = {key: value for key, value in entry.context.items() if key not in _RESERVED}
        extra["client_message"] = entry.message
        extra["user_id"] = user.id
        logger.log(_LEVELS[entry.level], entry.event, extra=extra)
