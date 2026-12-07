"""tbcalc serve: run the API and the bundled web app in one process."""

from __future__ import annotations

import argparse
import errno
import ipaddress
import socket
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from tbweightcalc.paths import database_path

if TYPE_CHECKING:
    from fastapi import FastAPI

    from tbweightcalc.api.auth import AuthMode

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
ALL_ADDRESSES = {"0.0.0.0", "::"}
NETWORK_WARNING = (
    "Warning: the app is open to your network and has no password, "
    "so anyone who can reach this address can read and change your data."
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tbcalc serve", description="Run the tbweightcalc web app and API.")
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"Address to listen on (default {DEFAULT_HOST})")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Port to listen on (default {DEFAULT_PORT})")
    parser.add_argument(
        "--data-dir", help="Where to keep the database (default: TBCALC_DATA_DIR, DATA_DIR, or the OS data folder)"
    )
    return parser


def is_loopback(host: str) -> bool:
    """True when only this computer can reach ``host``."""
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _browser_url(host: str, port: int) -> str:
    """The URL to open on this computer. An all-addresses bind is reached through loopback."""
    shown = DEFAULT_HOST if host in ALL_ADDRESSES else host
    if ":" in shown:
        shown = f"[{shown}]"
    return f"http://{shown}:{port}"


def _print_startup(app: FastAPI, host: str, port: int, data: Path) -> None:
    mode: AuthMode = app.state.auth.mode
    print(f"tbweightcalc is running at {_browser_url(host, port)}")
    print(f"Data directory: {data}")
    print(f"Auth mode: {mode}")
    if mode == "single" and not is_loopback(host):
        print(NETWORK_WARNING)


class ServeError(Exception):
    """A problem the user can fix before the server starts; the message says how."""


def check_can_listen(host: str, port: int) -> None:
    """Raise ServeError when ``host:port`` cannot be bound, so the user gets a clear message, not a traceback.

    The probe socket is closed before uvicorn binds; another process could take the port in between,
    and uvicorn then reports that itself.
    """
    try:
        family, kind, proto, _, address = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)[0]
    except socket.gaierror as error:
        raise ServeError(f"Cannot listen on {host!r}: {error.strerror}. Check --host.") from error
    with socket.socket(family, kind, proto) as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # as uvicorn does, so TIME_WAIT is no error
        try:
            probe.bind(address)
        except OSError as error:
            if error.errno == errno.EADDRINUSE:
                raise ServeError(f"Port {port} is already in use. Pick another with --port.") from error
            raise ServeError(f"Cannot listen on {host}:{port}: {error.strerror}. Check --host.") from error


def run_serve(argv: list[str]) -> int:
    """Parse ``argv`` (the words after ``serve``), start the server, return the exit code."""
    import uvicorn

    from tbweightcalc.api import create_app

    args = _parser().parse_args(argv)
    database = database_path(args.data_dir)
    try:
        check_can_listen(args.host, args.port)
        app = create_app(database_path=database)
    except (ServeError, ValueError) as error:  # ValueError: bad AUTH_MODE or TRUSTED_PROXIES
        print(f"tbcalc serve: {error}", file=sys.stderr)
        return 2
    _print_startup(app, args.host, args.port, database.parent)
    uvicorn.run(app, host=args.host, port=args.port, proxy_headers=False)
    return 0
