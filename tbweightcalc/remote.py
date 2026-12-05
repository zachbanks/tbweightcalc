"""A small client for the tbweightcalc API, for the CLI.

Stdlib only (urllib + json): the base install has no HTTP client. The API trusts
the Tailscale identity headers in ``tailscale`` mode, so no token is sent.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Mapping
from typing import Any, Protocol, cast

ENV_API_URL = "TBCALC_API_URL"
API_PREFIX = "/api/v1"
HEALTH_TIMEOUT = 2.0
REQUEST_TIMEOUT = 10.0


class ApiUnreachable(Exception):
    """The server did not answer: no network, wrong host, or timeout."""


class ApiError(Exception):
    """The server answered with an error status."""

    def __init__(self, status: int, reason: str) -> None:
        super().__init__(reason)
        self.status = status
        self.reason = reason


BAD_RESPONSE = "unexpected response from the server"


def bad_response(status: int) -> ApiError:
    """A 2xx answer whose body is not what the endpoint returns (wrong server, proxy page, newer API)."""
    return ApiError(status, BAD_RESPONSE)


class Transport(Protocol):
    """Send one request. Returns (status, JSON body or None). Raises ApiUnreachable."""

    def __call__(
        self, method: str, url: str, body: object | None = None, timeout: float = REQUEST_TIMEOUT
    ) -> tuple[int, Any]: ...


def urllib_transport(
    method: str, url: str, body: object | None = None, timeout: float = REQUEST_TIMEOUT
) -> tuple[int, Any]:
    data = None if body is None else json.dumps(body).encode()
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, _decode(response.read())
    except urllib.error.HTTPError as err:
        return err.code, _decode(err.read())
    except (OSError, ValueError) as err:  # URLError and timeouts are OSErrors; ValueError: bad URL
        reason: object = getattr(err, "reason", None) or err
        raise ApiUnreachable(str(reason)) from err


def _decode(raw: bytes) -> Any:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return None


default_transport: Transport = urllib_transport


def resolve_api_url(
    option: str | None, config_value: str | None, environ: Mapping[str, str] = os.environ
) -> str | None:
    """The server URL: --api-url, else TBCALC_API_URL, else the config file. Empty means none."""
    for value in (option, environ.get(ENV_API_URL), config_value):
        if value is not None:
            return value.strip() or None
    return None


def _field(body: Any, key: str) -> Any:
    """body[key] when the body is a JSON object, else None."""
    return cast("dict[str, Any]", body).get(key) if isinstance(body, dict) else None


def error_reason(status: int, body: Any) -> str:
    """A short reason from a FastAPI error body."""
    detail = _field(body, "detail")
    if isinstance(detail, str):
        return detail
    if isinstance(detail, list):
        messages = [str(item.get("msg", item)) if isinstance(item, dict) else str(item) for item in detail]  # pyright: ignore[reportUnknownVariableType, reportUnknownMemberType, reportUnknownArgumentType]
        return "; ".join(messages)
    return f"HTTP {status}"


class ApiClient:
    """The API endpoints the CLI uses."""

    def __init__(self, base_url: str, transport: Transport | None = None) -> None:
        base = base_url.strip().rstrip("/")
        if base.endswith(API_PREFIX):
            base = base[: -len(API_PREFIX)]
        self.base_url = base
        self._transport = transport

    def is_reachable(self) -> bool:
        try:
            status, body = self._send("GET", "/health", timeout=HEALTH_TIMEOUT)
        except ApiUnreachable:
            return False
        return status == 200 and _field(body, "status") == "ok"

    def list_bars(self) -> list[dict[str, Any]]:
        return self._call_list("GET", "/bars")

    def create_bar(self, name: str, weight: float) -> dict[str, Any]:
        return self._call_object("POST", "/bars", {"name": name, "weight": weight})

    def update_bar(self, bar_id: int, name: str, weight: float) -> dict[str, Any]:
        return self._call_object("PUT", f"/bars/{bar_id}", {"name": name, "weight": weight})

    def list_blocks(self) -> list[dict[str, Any]]:
        return self._call_list("GET", "/blocks")

    def create_block(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._call_object("POST", "/blocks", payload)

    def _call_list(self, method: str, path: str) -> list[dict[str, Any]]:
        """A 2xx JSON list of objects, else ApiError."""
        status, data = self._call(method, path)
        if not isinstance(data, list) or not all(isinstance(item, dict) for item in cast("list[Any]", data)):
            raise bad_response(status)
        return cast("list[dict[str, Any]]", data)

    def _call_object(self, method: str, path: str, body: object | None = None) -> dict[str, Any]:
        """A 2xx JSON object, else ApiError."""
        status, data = self._call(method, path, body)
        if not isinstance(data, dict):
            raise bad_response(status)
        return cast("dict[str, Any]", data)

    def _call(self, method: str, path: str, body: object | None = None) -> tuple[int, Any]:
        status, data = self._send(method, path, body)
        if not 200 <= status < 300:
            raise ApiError(status, error_reason(status, data))
        return status, data

    def _send(
        self, method: str, path: str, body: object | None = None, timeout: float = REQUEST_TIMEOUT
    ) -> tuple[int, Any]:
        transport = self._transport or default_transport  # looked up at call time, so tests can swap it
        return transport(method, f"{self.base_url}{API_PREFIX}{path}", body, timeout)
