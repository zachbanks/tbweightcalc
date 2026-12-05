"""HTTP API: stateless program calculation (#9)."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import AppFactory
from starlette.testclient import TestClient

from tbweightcalc.api import create_app
from tbweightcalc.core import LiftInput, build_program, render

CALCULATE = "/api/v1/programs/calculate"


def test_calculate_returns_every_week_of_the_program(client: TestClient) -> None:
    response = client.post(CALCULATE, json={"lifts": [{"exercise": "squat", "one_rm": 455}]})

    assert response.status_code == 200
    weeks = response.json()["weeks"]
    assert [(w["number"], w["percent"]) for w in weeks] == [(1, 70), (2, 80), (3, 90), (4, 75), (5, 85), (6, 95)]


def test_calculate_sets_match_the_core(client: TestClient) -> None:
    response = client.post(CALCULATE, json={"lifts": [{"exercise": "squat", "one_rm": 455}], "weeks": [3]})

    expected = build_program([LiftInput("squat", 455)], weeks=[3]).weeks[0].lifts[0].sets
    sets = response.json()["weeks"][0]["lifts"][0]["sets"]
    assert [(s["set_rep"], s["weight"], s["plate_breakdown"], s["is_top_set"]) for s in sets] == [
        (s.set_rep, s.weight, s.plate_breakdown, s.is_top_set) for s in expected
    ]


def test_calculate_includes_plain_text_for_notes(client: TestClient) -> None:
    body = {"lifts": [{"exercise": "bench press", "one_rm": 250}], "weeks": [1], "title": "Block 1"}

    response = client.post(CALCULATE, json=body)

    expected = render(build_program([LiftInput("bench press", 250)], weeks=[1]), "plain", title="Block 1")
    assert response.json()["text"] == expected


def test_calculate_weighted_pullup_needs_bodyweight(client: TestClient) -> None:
    response = client.post(CALCULATE, json={"lifts": [{"exercise": "weighted pullup", "one_rm": 267}]})

    assert response.status_code == 422


def test_calculate_rejects_an_unknown_lift(client: TestClient) -> None:
    response = client.post(CALCULATE, json={"lifts": [{"exercise": "curl", "one_rm": 100}]})

    assert response.status_code == 422


def test_calculate_rejects_an_unknown_week(client: TestClient) -> None:
    response = client.post(CALCULATE, json={"lifts": [{"exercise": "squat", "one_rm": 300}], "weeks": [7]})

    assert response.status_code == 422


def test_lifts_lists_template_lifts_and_presets(client: TestClient) -> None:
    body = client.get("/api/v1/lifts").json()

    assert "squat" in [lift["exercise"] for lift in body["lifts"]]
    classic = {"key": "classic", "name": "Classic", "exercises": ["squat", "bench press", "deadlift"], "custom": False}
    assert classic in body["presets"]


def test_openapi_is_published(client: TestClient) -> None:
    assert CALCULATE in client.get("/api/v1/openapi.json").json()["paths"]


def test_unsupported_auth_mode_fails_at_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTH_MODE", "local")

    with pytest.raises(ValueError, match="AUTH_MODE"):
        create_app()


@pytest.fixture
def web_dist(tmp_path: Path) -> Path:
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "index.html").write_text("<div id=root></div>")
    (tmp_path / "favicon.svg").write_text("<svg/>")
    return tmp_path


def test_serves_the_web_app_for_client_side_routes(make_app: AppFactory, web_dist: Path) -> None:
    client = TestClient(make_app(web_dist=web_dist))

    assert client.get("/").text == "<div id=root></div>"
    assert client.get("/blocks/12").text == "<div id=root></div>"
    assert client.get("/assets/app.js").text == "console.log(1)"
    assert client.get("/favicon.svg").text == "<svg/>"


def test_web_app_does_not_shadow_the_api(make_app: AppFactory, web_dist: Path) -> None:
    client = TestClient(make_app(web_dist=web_dist))

    assert client.get("/api/v1/health").json() == {"status": "ok"}


def test_unknown_api_paths_are_a_json_404_not_the_web_app(make_app: AppFactory, web_dist: Path) -> None:
    client = TestClient(make_app(web_dist=web_dist))

    for path in ("/api/v1/nope", "/api/v1/blocks/1/nope", "/api/nope", "/api"):
        response = client.get(path)
        assert response.status_code == 404, path
        assert response.headers["content-type"] == "application/json", path


def test_web_app_does_not_serve_files_outside_dist(make_app: AppFactory, web_dist: Path) -> None:
    (web_dist.parent / "secret.txt").write_text("secret")
    client = TestClient(make_app(web_dist=web_dist))

    assert client.get("/..%2Fsecret.txt").text == "<div id=root></div>"


def test_serves_the_pwa_files_with_the_right_types(make_app: AppFactory, web_dist: Path) -> None:
    (web_dist / "sw.js").write_text("self.skipWaiting()")
    (web_dist / "manifest.webmanifest").write_text("{}")
    client = TestClient(make_app(web_dist=web_dist))

    worker = client.get("/sw.js")
    manifest = client.get("/manifest.webmanifest")

    assert "javascript" in worker.headers["content-type"]
    assert manifest.headers["content-type"].startswith("application/manifest+json")
    assert worker.headers["cache-control"] == "no-cache"
    assert client.get("/blocks/1").headers["cache-control"] == "no-cache"
