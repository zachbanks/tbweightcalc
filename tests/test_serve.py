"""tbcalc serve: the API and the bundled web app in one process (#69).

Tests go through ``cli.main()`` with patched argv. uvicorn's ``run`` is the process
boundary: a recorder stands in for it, so no server starts.
"""

from __future__ import annotations

import socket
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
import uvicorn
from fastapi import FastAPI
from starlette.testclient import TestClient

from tbweightcalc import cli


@dataclass
class ServerRecorder:
    calls: list[dict[str, Any]] = field(default_factory=list)

    def __call__(self, app: FastAPI, **kwargs: Any) -> None:
        self.calls.append({"app": app, **kwargs})

    def app(self) -> FastAPI:
        """The app of the one recorded start."""
        assert len(self.calls) == 1
        return self.calls[0]["app"]


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> ServerRecorder:
    recorder = ServerRecorder()
    monkeypatch.setattr(uvicorn, "run", recorder)
    return recorder


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in ("TBCALC_DATA_DIR", "DATA_DIR", "AUTH_MODE", "XDG_DATA_HOME", "WEB_DIST"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def run_main(monkeypatch: pytest.MonkeyPatch, *args: str) -> int:
    """Run ``tbcalc serve``; a free port is added unless the test picks one, so no test depends on port 8000."""
    if "--port" not in args:
        args = (*args, "--port", str(free_port()))
    monkeypatch.setattr(sys, "argv", ["tbcalc", "serve", *args])
    with pytest.raises(SystemExit) as exit_info:
        cli.main()
    code = exit_info.value.code
    return code if isinstance(code, int) else 1


def test_serve_listens_on_loopback_by_default_and_prints_the_url(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str]
) -> None:
    port = free_port()
    assert run_main(monkeypatch, "--port", str(port)) == 0

    assert len(server.calls) == 1
    assert server.calls[0]["host"] == "127.0.0.1"
    assert server.calls[0]["port"] == port
    assert f"http://127.0.0.1:{port}" in capsys.readouterr().out


def test_help_names_the_defaults(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_main(monkeypatch, "--help") == 0

    help_text = " ".join(capsys.readouterr().out.split())
    assert "default 127.0.0.1" in help_text
    assert "default 8000" in help_text


def start_app(server: ServerRecorder) -> None:
    """Run the recorded app's startup, which creates and migrates the database."""
    client = TestClient(server.app())
    with client:
        assert client.get("/api/v1/health").status_code == 200


def test_serve_keeps_data_in_tbcalc_data_dir_and_prints_it(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    data_dir = tmp_path / "lifter-data"
    monkeypatch.setenv("TBCALC_DATA_DIR", str(data_dir))

    assert run_main(monkeypatch) == 0
    start_app(server)

    assert (data_dir / "tbweightcalc.db").is_file()
    assert str(data_dir) in capsys.readouterr().out


def printed_data_dir(capsys: pytest.CaptureFixture[str]) -> Path:
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith("Data directory: ")]
    assert len(lines) == 1
    return Path(lines[0].removeprefix("Data directory: "))


def test_data_dir_option_beats_the_environment(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    monkeypatch.setenv("TBCALC_DATA_DIR", str(tmp_path / "from-env"))

    assert run_main(monkeypatch, "--data-dir", str(tmp_path / "from-flag")) == 0

    assert printed_data_dir(capsys) == tmp_path / "from-flag"


def test_tbcalc_data_dir_beats_data_dir_and_data_dir_still_works(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "docker-style"))
    assert run_main(monkeypatch) == 0
    assert printed_data_dir(capsys) == tmp_path / "docker-style"

    monkeypatch.setenv("TBCALC_DATA_DIR", str(tmp_path / "tbcalc-style"))
    assert run_main(monkeypatch) == 0
    assert printed_data_dir(capsys) == tmp_path / "tbcalc-style"


def test_macos_default_is_application_support(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")

    assert run_main(monkeypatch) == 0

    assert printed_data_dir(capsys) == tmp_path / "home" / "Library" / "Application Support" / "tbweightcalc"


def test_macos_keeps_an_existing_database_at_the_old_default(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    old_dir = tmp_path / "home" / ".local" / "share" / "tbweightcalc"
    old_dir.mkdir(parents=True)
    (old_dir / "tbweightcalc.db").write_bytes(b"")

    assert run_main(monkeypatch) == 0

    assert printed_data_dir(capsys) == old_dir


def test_linux_default_follows_xdg_data_home(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    assert run_main(monkeypatch) == 0
    assert printed_data_dir(capsys) == tmp_path / "home" / ".local" / "share" / "tbweightcalc"

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    assert run_main(monkeypatch) == 0
    assert printed_data_dir(capsys) == tmp_path / "xdg" / "tbweightcalc"


def test_windows_default_is_local_app_data(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local-app-data"))

    assert run_main(monkeypatch) == 0

    assert printed_data_dir(capsys) == tmp_path / "local-app-data" / "tbweightcalc"


@pytest.mark.parametrize("platform", ["linux", "win32"])
def test_an_existing_database_at_the_old_default_wins_on_every_os(
    monkeypatch: pytest.MonkeyPatch,
    server: ServerRecorder,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
    platform: str,
) -> None:
    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local-app-data"))
    old_dir = tmp_path / "home" / ".local" / "share" / "tbweightcalc"
    old_dir.mkdir(parents=True)
    (old_dir / "tbweightcalc.db").write_bytes(b"")

    assert run_main(monkeypatch) == 0

    assert printed_data_dir(capsys) == old_dir


NETWORK_WARNING = "anyone who can reach"


def test_startup_prints_the_auth_mode(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_main(monkeypatch) == 0
    assert "Auth mode: single" in capsys.readouterr().out

    monkeypatch.setenv("AUTH_MODE", "tailscale")
    assert run_main(monkeypatch) == 0
    assert "Auth mode: tailscale" in capsys.readouterr().out


def test_host_option_opens_the_app_to_the_network_with_a_warning(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str]
) -> None:
    port = free_port()
    assert run_main(monkeypatch, "--host", "0.0.0.0", "--port", str(port)) == 0

    assert server.calls[0]["host"] == "0.0.0.0"
    assert server.calls[0]["port"] == port
    assert NETWORK_WARNING in capsys.readouterr().out


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "::1"])
def test_loopback_hosts_print_no_network_warning(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str], host: str
) -> None:
    assert run_main(monkeypatch, "--host", host) == 0
    assert NETWORK_WARNING not in capsys.readouterr().out


def test_tailscale_mode_prints_no_network_warning(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("AUTH_MODE", "tailscale")
    assert run_main(monkeypatch, "--host", "0.0.0.0") == 0
    assert NETWORK_WARNING not in capsys.readouterr().out


def test_port_in_use_is_a_clear_error_and_starts_nothing(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str]
) -> None:
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        port = taken.getsockname()[1]

        assert run_main(monkeypatch, "--port", str(port)) != 0

    assert server.calls == []
    error = capsys.readouterr().err
    assert f"Port {port} is already in use" in error
    assert "--port" in error


def test_bad_auth_mode_is_a_clear_error_and_starts_nothing(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("AUTH_MODE", "nonsense")

    assert run_main(monkeypatch) != 0

    assert server.calls == []
    assert "AUTH_MODE 'nonsense' is not supported" in capsys.readouterr().err


def test_serve_serves_the_web_app_from_web_dist(
    monkeypatch: pytest.MonkeyPatch, server: ServerRecorder, tmp_path: Path
) -> None:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text('<div id="root">web-dist-marker</div>')
    monkeypatch.setenv("WEB_DIST", str(dist))

    assert run_main(monkeypatch) == 0

    client = TestClient(server.app())
    with client:
        assert "web-dist-marker" in client.get("/").text
