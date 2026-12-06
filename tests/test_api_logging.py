"""App logging (#82): request IDs, structured lines, and the client log endpoint."""

from __future__ import annotations

import json
import logging
import sys
from typing import Any

import pytest
from starlette.testclient import TestClient

from tbweightcalc.api.log_config import JsonFormatter, TextFormatter, configure_logging

HEALTH = "/api/v1/health"
CLIENT_LOGS = "/api/v1/client-logs"


def test_a_response_carries_a_new_request_id(client: TestClient) -> None:
    first = client.get(HEALTH).headers["X-Request-ID"]
    second = client.get(HEALTH).headers["X-Request-ID"]

    assert len(first) >= 8
    assert first != second


def test_a_given_request_id_is_kept(client: TestClient) -> None:
    response = client.get(HEALTH, headers={"X-Request-ID": "phone-abc123"})

    assert response.headers["X-Request-ID"] == "phone-abc123"


def test_an_unsafe_request_id_is_replaced(client: TestClient) -> None:
    response = client.get(HEALTH, headers={"X-Request-ID": "bad id\nforged line"})

    assert response.headers["X-Request-ID"] != "bad id\nforged line"
    assert "\n" not in response.headers["X-Request-ID"]


def test_each_request_logs_one_line_with_its_id(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="tbweightcalc"):
        response = client.get(HEALTH, headers={"X-Request-ID": "req-1"})

    lines = [r for r in caplog.records if r.getMessage() == "http.request"]
    assert len(lines) == 1
    line = lines[0].__dict__
    assert line["request_id"] == "req-1"
    assert line["method"] == "GET"
    assert line["route"] == "/api/v1/health"
    assert line["status"] == response.status_code
    assert isinstance(line["duration_ms"], float)


def test_the_logged_route_hides_ids(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="tbweightcalc"):
        client.get("/api/v1/blocks/4242")

    line = next(r for r in caplog.records if r.getMessage() == "http.request")
    assert line.__dict__["route"] == "/api/v1/blocks/{block_id}"


def _record(**extra: object) -> logging.LogRecord:
    record = logging.LogRecord("tbweightcalc.api.blocks", logging.INFO, __file__, 1, "block.created", None, None)
    record.__dict__.update(extra)
    return record


def test_json_lines_hold_the_event_level_and_context() -> None:
    line = json.loads(JsonFormatter().format(_record(block_id=7, request_id="req-1")))

    assert line["event"] == "block.created"
    assert line["level"] == "info"
    assert line["logger"] == "tbweightcalc.api.blocks"
    assert line["block_id"] == 7
    assert line["request_id"] == "req-1"
    assert "time" in line


def test_json_lines_hold_the_stack_trace_of_an_error() -> None:
    try:
        raise ValueError("boom")
    except ValueError:
        record = logging.LogRecord("tbweightcalc", logging.ERROR, __file__, 1, "x.failed", None, sys.exc_info())

    line = json.loads(JsonFormatter().format(record))

    assert "ValueError: boom" in line["exc_info"]


def test_text_lines_are_key_value_pairs() -> None:
    text = TextFormatter().format(_record(block_id=7, request_id="req-1"))

    assert "INFO" in text
    assert "block.created" in text
    assert "block_id=7" in text
    assert "request_id=req-1" in text


def test_configure_sets_the_level_and_format(monkeypatch: pytest.MonkeyPatch) -> None:
    configure_logging(level="DEBUG", fmt="json")
    logger = logging.getLogger("tbweightcalc")

    assert logger.level == logging.DEBUG
    assert any(isinstance(h.formatter, JsonFormatter) for h in logger.handlers)

    configure_logging(level="INFO", fmt="text")

    assert logger.level == logging.INFO
    assert len(logger.handlers) == 1
    assert isinstance(logger.handlers[0].formatter, TextFormatter)


def test_configure_rejects_an_unknown_level_or_format() -> None:
    with pytest.raises(ValueError, match="LOG_LEVEL"):
        configure_logging(level="LOUD", fmt="text")
    with pytest.raises(ValueError, match="LOG_FORMAT"):
        configure_logging(level="INFO", fmt="xml")


def test_client_logs_are_relogged_with_the_request_id(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    body: dict[str, Any] = {
        "entries": [
            {"level": "error", "event": "week.sync_failed", "message": "network down", "context": {"block_id": 3}},
            {"level": "warn", "event": "wakelock.denied", "message": "", "context": {}},
        ]
    }
    with caplog.at_level(logging.INFO, logger="tbweightcalc"):
        response = client.post(CLIENT_LOGS, json=body, headers={"X-Request-ID": "web-9"})

    assert response.status_code == 204
    client_lines = [r for r in caplog.records if r.name == "tbweightcalc.client"]
    assert [r.getMessage() for r in client_lines] == ["week.sync_failed", "wakelock.denied"]
    assert [r.levelno for r in client_lines] == [logging.ERROR, logging.WARNING]
    assert client_lines[0].__dict__["block_id"] == 3
    assert client_lines[0].__dict__["client_message"] == "network down"
    assert client_lines[0].__dict__["request_id"] == "web-9"


@pytest.mark.parametrize(
    "entry",
    [
        {"level": "debug", "event": "x", "message": "", "context": {}},
        {"level": "error", "event": "", "message": "", "context": {}},
        {"level": "error", "event": "x", "message": "m" * 501, "context": {}},
        {"level": "error", "event": "x", "message": "", "context": {"nested": {"a": 1}}},
        {"level": "error", "event": "x", "message": "", "context": {f"k{i}": i for i in range(21)}},
    ],
)
def test_client_logs_reject_bad_entries(client: TestClient, entry: dict[str, object]) -> None:
    response = client.post(CLIENT_LOGS, json={"entries": [entry]})

    assert response.status_code == 422


def test_client_logs_take_at_most_20_entries(client: TestClient) -> None:
    entry: dict[str, Any] = {"level": "warn", "event": "x", "message": "", "context": {}}

    response = client.post(CLIENT_LOGS, json={"entries": [entry] * 21})

    assert response.status_code == 422


def test_client_context_cannot_overwrite_record_fields(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    forged = {"request_id": "forged", "levelname": "DEBUG"}
    entry: dict[str, Any] = {"level": "warn", "event": "x", "message": "", "context": forged}
    with caplog.at_level(logging.INFO, logger="tbweightcalc"):
        response = client.post(CLIENT_LOGS, json={"entries": [entry]}, headers={"X-Request-ID": "real"})

    assert response.status_code == 204
    line = next(r for r in caplog.records if r.name == "tbweightcalc.client")
    assert line.__dict__["request_id"] == "real"
    assert line.levelname == "WARNING"
