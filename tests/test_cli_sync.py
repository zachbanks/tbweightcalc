"""The CLI talks to the API (#24): save to the server when it answers, tbcalc sync uploads the rest."""

from __future__ import annotations

import json
import sys
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest
from starlette.testclient import TestClient

from tbweightcalc import cli, remote
from tbweightcalc.config import Config
from tbweightcalc.remote import ApiClient, ApiUnreachable, Transport, resolve_api_url, urllib_transport
from tbweightcalc.sessions import SessionStore
from tbweightcalc.sync import ServerLink, session_fingerprint, sync

API_URL = "http://testserver"

SQUAT_BENCH: list[dict[str, Any]] = [
    {"exercise": "squat", "one_rm": 455, "body_weight": None, "bar_weight": 45.0, "bar_label": None},
    {"exercise": "bench press", "one_rm": 315, "body_weight": None, "bar_weight": 45.0, "bar_label": None},
]
WITH_PULLUP: list[dict[str, Any]] = [
    {"exercise": "deadlift", "one_rm": 500, "body_weight": None, "bar_weight": 60.0, "bar_label": "Trap Bar"},
    {"exercise": "weighted pullup", "one_rm": 297, "body_weight": 212, "bar_weight": 45.0, "bar_label": None},
]


def client_transport(client: TestClient) -> Transport:
    """Back the API client with the real app, in process."""

    def send(method: str, url: str, body: object | None = None, timeout: float = 10.0) -> tuple[int, Any]:
        response = client.request(method, url, json=body)
        return response.status_code, (response.json() if response.content else None)

    return send


def offline_transport(method: str, url: str, body: object | None = None, timeout: float = 10.0) -> tuple[int, Any]:
    raise ApiUnreachable("connection refused")


@pytest.fixture
def store(tmp_path: Path) -> SessionStore:
    return SessionStore(path=tmp_path / "sessions.json")


@pytest.fixture
def api(client: TestClient) -> ApiClient:
    return ApiClient(API_URL, client_transport(client))


# ---------------------------------------------------------------------------
# Config: api_url from the config file, TBCALC_API_URL or --api-url
# ---------------------------------------------------------------------------


def test_config_reads_api_url() -> None:
    assert Config.from_dict({"api_url": "https://tbcalc.example.ts.net"}).api_url == "https://tbcalc.example.ts.net"
    assert Config.from_dict({}).api_url is None


def test_api_url_option_beats_env_beats_config() -> None:
    env = {"TBCALC_API_URL": "http://env"}
    assert resolve_api_url("http://option", "http://config", env) == "http://option"
    assert resolve_api_url(None, "http://config", env) == "http://env"
    assert resolve_api_url(None, "http://config", {}) == "http://config"
    assert resolve_api_url(None, None, {}) is None
    assert resolve_api_url("", "http://config", {}) is None  # an empty option turns the server off


def test_client_accepts_a_base_url_with_the_api_prefix(client: TestClient) -> None:
    for base in (API_URL, f"{API_URL}/", f"{API_URL}/api/v1", f"{API_URL}/api/v1/"):
        assert ApiClient(base, client_transport(client)).is_reachable()


def test_client_is_not_reachable_when_the_transport_fails() -> None:
    assert not ApiClient(API_URL, offline_transport).is_reachable()


# ---------------------------------------------------------------------------
# Saving from the CLI: server when it answers, else local only
# ---------------------------------------------------------------------------


def test_saved_session_goes_to_the_server(store: SessionStore, api: ApiClient, client: TestClient) -> None:
    session = store.save_session("Spring Block", SQUAT_BENCH)
    note = ServerLink(api).push_session(store, session)

    blocks = client.get("/api/v1/blocks").json()
    assert len(blocks) == 1
    assert blocks[0]["title"] == "Spring Block"
    assert blocks[0]["start_date"] == session["created"]
    assert [lift["exercise"] for lift in blocks[0]["lifts"]] == ["squat", "bench press"]
    assert note == f"[Also saved to the server as Block {blocks[0]['id']}]"
    assert store.load_session("Spring Block")["remote_id"] == blocks[0]["id"]  # pyright: ignore[reportOptionalSubscript]


def test_session_with_bar_and_pullup_keeps_its_details(store: SessionStore, api: ApiClient, client: TestClient) -> None:
    session = store.save_session("Hinge Block", WITH_PULLUP)
    ServerLink(api).push_session(store, session)

    block_id = client.get("/api/v1/blocks").json()[0]["id"]
    lifts = client.get(f"/api/v1/blocks/{block_id}").json()["lifts"]
    assert lifts[0]["bar_weight"] == 60
    assert lifts[0]["bar_label"] == "Trap Bar"
    assert lifts[1]["body_weight"] == 212
    assert lifts[1]["one_rm"] == 297


def test_saving_the_same_session_twice_makes_one_block(store: SessionStore, api: ApiClient, client: TestClient) -> None:
    link = ServerLink(api)
    link.push_session(store, store.save_session("Spring Block", SQUAT_BENCH))
    note = link.push_session(store, store.save_session("Spring Block", SQUAT_BENCH))

    blocks = client.get("/api/v1/blocks").json()
    assert len(blocks) == 1
    assert note == f"[Already on the server as Block {blocks[0]['id']}]"


def test_offline_save_stays_local_and_says_so(store: SessionStore) -> None:
    session = store.save_session("Spring Block", SQUAT_BENCH)
    note = ServerLink(ApiClient(API_URL, offline_transport)).push_session(store, session)

    assert note == "[Server not reachable. Saved on this computer only. Run 'tbcalc sync' later.]"
    assert "remote_id" not in store.load_session("Spring Block")  # pyright: ignore[reportOperatorIssue]


def test_no_api_url_means_local_only_and_no_message(store: SessionStore) -> None:
    session = store.save_session("Spring Block", SQUAT_BENCH)
    assert ServerLink(None).push_session(store, session) == ""


def test_health_is_checked_once_per_link(store: SessionStore, client: TestClient) -> None:
    calls: list[str] = []
    inner = client_transport(client)

    def counting(method: str, url: str, body: object | None = None, timeout: float = 10.0) -> tuple[int, Any]:
        calls.append(url)
        return inner(method, url, body, timeout)

    link = ServerLink(ApiClient(API_URL, counting))
    link.push_session(store, store.save_session("A", SQUAT_BENCH))
    link.push_session(store, store.save_session("B", WITH_PULLUP))
    assert sum(url.endswith("/health") for url in calls) == 1


def test_server_rejection_is_reported(store: SessionStore, api: ApiClient) -> None:
    session = store.save_session("Bad", [{"exercise": "curl", "one_rm": 100, "bar_weight": 45.0}])
    note = ServerLink(api).push_session(store, session)
    assert note.startswith("[Server did not save it: ")
    assert "Unknown lift 'curl'" in note
    assert note.endswith("Saved on this computer only.]")


def test_saved_bar_goes_to_the_server(store: SessionStore, api: ApiClient, client: TestClient) -> None:
    bar = store.save_bar("Trap Bar", 60)
    note = ServerLink(api).push_bar(store, bar)

    remote_bars = client.get("/api/v1/bars").json()
    assert [(b["name"], b["weight"]) for b in remote_bars] == [("Trap Bar", 60)]
    assert note == "[Also saved bar 'Trap Bar' to the server]"
    assert store.list_bars()[0]["remote_id"] == remote_bars[0]["id"]


def test_saved_bar_updates_a_server_bar_with_the_same_name(
    store: SessionStore, api: ApiClient, client: TestClient
) -> None:
    client.post("/api/v1/bars", json={"name": "trap bar", "weight": 55})
    ServerLink(api).push_bar(store, store.save_bar("Trap Bar", 60))

    remote_bars = client.get("/api/v1/bars").json()
    assert [(b["name"], b["weight"]) for b in remote_bars] == [("Trap Bar", 60)]


# ---------------------------------------------------------------------------
# tbcalc sync
# ---------------------------------------------------------------------------


def test_sync_uploads_local_blocks_and_bars(store: SessionStore, api: ApiClient, client: TestClient) -> None:
    store.save_session("Spring Block", SQUAT_BENCH)
    store.save_session("Hinge Block", WITH_PULLUP)
    store.save_bar("Trap Bar", 60)

    report = sync(store, api)

    assert (report.uploaded_blocks, report.uploaded_bars, report.skipped, report.failures) == (2, 1, 0, [])
    assert report.lines() == ["Uploaded 2 Blocks and 1 bar."]
    assert sorted(b["title"] for b in client.get("/api/v1/blocks").json()) == ["Hinge Block", "Spring Block"]
    assert all("remote_id" in s for s in store.list_sessions())


def test_sync_twice_uploads_nothing_new(store: SessionStore, api: ApiClient, client: TestClient) -> None:
    store.save_session("Spring Block", SQUAT_BENCH)
    store.save_bar("Trap Bar", 60)
    sync(store, api)

    report = sync(store, api)

    assert (report.uploaded_blocks, report.uploaded_bars, report.skipped) == (0, 0, 2)
    assert report.lines() == ["Uploaded 0 Blocks and 0 bars.", "Skipped 2 already on the server."]
    assert len(client.get("/api/v1/blocks").json()) == 1
    assert len(client.get("/api/v1/bars").json()) == 1


def test_sync_detects_blocks_and_bars_made_elsewhere(store: SessionStore, api: ApiClient, client: TestClient) -> None:
    session = store.save_session("Spring Block", SQUAT_BENCH)
    store.save_bar("Trap Bar", 60)
    client.post(
        "/api/v1/blocks",
        json={"title": "Spring Block", "start_date": session["created"], "lifts": SQUAT_BENCH},
    )
    client.post("/api/v1/bars", json={"name": "TRAP BAR", "weight": 60})

    report = sync(store, api)

    assert (report.uploaded_blocks, report.uploaded_bars, report.skipped) == (0, 0, 2)
    assert len(client.get("/api/v1/blocks").json()) == 1
    assert len(client.get("/api/v1/bars").json()) == 1


def test_sync_uploads_an_edited_session_again(store: SessionStore, api: ApiClient, client: TestClient) -> None:
    store.save_session("Spring Block", SQUAT_BENCH)
    sync(store, api)
    store.save_session("Spring Block", [{**SQUAT_BENCH[0], "one_rm": 465}, SQUAT_BENCH[1]])

    assert sync(store, api).uploaded_blocks == 1
    assert len(client.get("/api/v1/blocks").json()) == 2


def test_sync_reports_failures_and_goes_on(store: SessionStore, api: ApiClient) -> None:
    store.save_session("Bad", [{"exercise": "curl", "one_rm": 100, "bar_weight": 45.0}])
    store.save_session("Good", SQUAT_BENCH)

    report = sync(store, api)

    assert report.uploaded_blocks == 1
    assert len(report.failures) == 1
    lines = report.lines()
    assert lines[0] == "Uploaded 1 Block and 0 bars."
    assert lines[1] == "Failed 1:"
    assert lines[2].startswith("  Block 'Bad': ")
    assert "Unknown lift 'curl'" in lines[2]


def test_sync_raises_when_the_server_is_not_reachable(store: SessionStore) -> None:
    store.save_session("Spring Block", SQUAT_BENCH)
    with pytest.raises(ApiUnreachable):
        sync(store, ApiClient(API_URL, offline_transport))


def test_fingerprint_ignores_case_and_number_type() -> None:
    a = {"name": "Spring Block ", "created": "2026-12-05", "lifts": [{"exercise": "squat", "one_rm": 455}]}
    b = {"name": "spring block", "created": "2026-12-05", "lifts": [{"exercise": "squat", "one_rm": 455.0}]}
    assert session_fingerprint(a) == session_fingerprint(b)


# ---------------------------------------------------------------------------
# CLI entry points
# ---------------------------------------------------------------------------


def default_config(*_args: object, **_kwargs: object) -> Config:
    return Config()


def do_nothing(*_args: object) -> None:
    return None


@pytest.fixture
def cli_env(monkeypatch: pytest.MonkeyPatch, store: SessionStore, client: TestClient) -> SessionStore:
    """Point the CLI at a temp store and at the in-process app."""
    monkeypatch.setattr(cli, "SessionStore", lambda: store)
    monkeypatch.setattr(cli, "load_config", default_config)
    monkeypatch.setattr(remote, "default_transport", client_transport(client))
    return store


def run_main(monkeypatch: pytest.MonkeyPatch, *args: str) -> int:
    monkeypatch.setattr(sys, "argv", ["tbcalc", *args])
    with pytest.raises(SystemExit) as exit_info:
        cli.main()
    return int(exit_info.value.code or 0)


def test_tbcalc_sync_prints_a_report(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cli_env: SessionStore
) -> None:
    cli_env.save_session("Spring Block", SQUAT_BENCH)
    cli_env.save_bar("Trap Bar", 60)

    assert run_main(monkeypatch, "sync", "--api-url", API_URL) == 0
    assert capsys.readouterr().out.splitlines() == [f"Syncing with {API_URL}", "Uploaded 1 Block and 1 bar."]


def test_tbcalc_sync_uses_the_env_url(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cli_env: SessionStore
) -> None:
    monkeypatch.setenv("TBCALC_API_URL", API_URL)
    assert run_main(monkeypatch, "sync") == 0
    assert "Uploaded 0 Blocks and 0 bars." in capsys.readouterr().out


def test_tbcalc_sync_fails_when_the_server_is_not_reachable(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cli_env: SessionStore
) -> None:
    monkeypatch.setattr(remote, "default_transport", offline_transport)
    assert run_main(monkeypatch, "sync", "--api-url", API_URL) == 1
    assert capsys.readouterr().out.splitlines()[-1] == f"Server not reachable at {API_URL}. Nothing uploaded."


def test_tbcalc_sync_needs_an_api_url(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cli_env: SessionStore
) -> None:
    assert run_main(monkeypatch, "sync") == 2
    assert "No server URL" in capsys.readouterr().out


def test_tbcalc_sync_exits_non_zero_on_failures(
    monkeypatch: pytest.MonkeyPatch, cli_env: SessionStore, capsys: pytest.CaptureFixture[str]
) -> None:
    cli_env.save_session("Bad", [{"exercise": "curl", "one_rm": 100, "bar_weight": 45.0}])
    assert run_main(monkeypatch, "sync", "--api-url", API_URL) == 1
    assert "Failed 1:" in capsys.readouterr().out


def test_save_bar_flag_saves_to_the_server(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cli_env: SessionStore, client: TestClient
) -> None:
    monkeypatch.setattr(sys, "argv", ["tbcalc", "--api-url", API_URL, "--save-bar", "Axle", "25"])
    cli.main()
    assert "[Also saved bar 'Axle' to the server]" in capsys.readouterr().out
    assert [b["name"] for b in client.get("/api/v1/bars").json()] == ["Axle"]


def test_save_session_flag_saves_flag_lifts_to_the_server(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cli_env: SessionStore, client: TestClient
) -> None:
    monkeypatch.setattr(cli, "save_program_pdf", do_nothing)
    monkeypatch.setattr(cli, "copy_to_clipboard", do_nothing)
    monkeypatch.setattr(
        sys, "argv", ["tbcalc", "--api-url", API_URL, "-sq", "455", "--title", "T", "--save-session", "Flags"]
    )
    cli.main()

    out = capsys.readouterr().out
    assert "[Saved session 'Flags'" in out
    assert "[Also saved to the server as Block" in out
    assert cli_env.load_session("Flags")["lifts"][0]["one_rm"] == 455  # pyright: ignore[reportOptionalSubscript]
    assert [b["title"] for b in client.get("/api/v1/blocks").json()] == ["Flags"]


def test_save_bar_offline_says_so(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cli_env: SessionStore
) -> None:
    monkeypatch.setattr(remote, "default_transport", offline_transport)
    monkeypatch.setattr(sys, "argv", ["tbcalc", "--api-url", API_URL, "--save-bar", "Axle", "25"])
    cli.main()
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "[Saved bar 'Axle' (25#)]",
        "[Server not reachable. Saved on this computer only. Run 'tbcalc sync' later.]",
    ]
    assert cli_env.list_bars() == [{"name": "Axle", "weight": 25.0}]


# ---------------------------------------------------------------------------
# urllib transport against a real HTTP server
# ---------------------------------------------------------------------------


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self._reply(200, {"status": "ok", "path": self.path})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length))
        self._reply(409, {"detail": f"exists: {body['name']}"})

    def _reply(self, status: int, payload: object) -> None:
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: Any) -> None:
        return


@pytest.fixture
def http_url() -> Iterator[str]:
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def test_urllib_transport_sends_and_reads_json(http_url: str) -> None:
    assert urllib_transport("GET", f"{http_url}/api/v1/health") == (200, {"status": "ok", "path": "/api/v1/health"})
    assert urllib_transport("POST", f"{http_url}/api/v1/bars", {"name": "Axle"}) == (409, {"detail": "exists: Axle"})


def test_urllib_transport_raises_when_nothing_listens(http_url: str) -> None:
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    port = server.server_address[1]
    server.server_close()
    with pytest.raises(ApiUnreachable):
        urllib_transport("GET", f"http://127.0.0.1:{port}/api/v1/health", timeout=2)
