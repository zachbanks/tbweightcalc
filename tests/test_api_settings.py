"""Per-user output settings and About (#20)."""

from __future__ import annotations

from collections.abc import Iterator
from importlib.metadata import version
from typing import Any

import pytest
from conftest import AppFactory
from starlette.testclient import TestClient

SETTINGS = "/api/v1/settings"
CALCULATE = "/api/v1/programs/calculate"
BLOCKS = "/api/v1/blocks"
DEFAULTS = {
    "weight_unit": "lbs",
    "show_weight_decimals": False,
    "bar_indicator": "bar",
    "title_template": "Tactical Barbell Max Strength: {date}",
    "date_format": "%Y-%m-%d",
}
POUNDS_SIGN = {**DEFAULTS, "weight_unit": "pounds_sign", "show_weight_decimals": True, "bar_indicator": "barbell"}
LIFTS = [{"exercise": "squat", "one_rm": 300, "bar_weight": 35}]


def _settings(**overrides: Any) -> dict[str, Any]:
    return {**DEFAULTS, **overrides}


def test_settings_default_to_the_cli_defaults(client: TestClient) -> None:
    assert client.get(SETTINGS).json() == DEFAULTS


def test_settings_save_and_read_back(client: TestClient) -> None:
    saved = client.put(SETTINGS, json=POUNDS_SIGN)

    assert saved.status_code == 200
    assert saved.json() == POUNDS_SIGN
    assert client.get(SETTINGS).json() == POUNDS_SIGN


@pytest.mark.parametrize(
    "bad",
    [
        {"weight_unit": "kg"},
        {"bar_indicator": ""},
        {"title_template": ""},
        {"title_template": "x" * 121},
        {"date_format": "%Q"},
    ],
)
def test_bad_settings_are_rejected(client: TestClient, bad: dict[str, Any]) -> None:
    assert client.put(SETTINGS, json=_settings(**bad)).status_code == 422


def test_weight_format_applies_to_calculated_text_and_markdown(client: TestClient) -> None:
    client.put(SETTINGS, json=POUNDS_SIGN)

    program = client.post(CALCULATE, json={"lifts": LIFTS, "weeks": [1]}).json()

    assert "SQUAT (35.0# barbell)" in program["text"]
    assert "1RM: 300.0#" in program["text"]
    assert "### SQUAT (35.0# barbell)" in program["markdown"]
    assert " lbs" not in program["text"]


@pytest.mark.parametrize("fmt", ["text", "markdown"])
def test_weight_format_applies_to_files(client: TestClient, fmt: str) -> None:
    client.put(SETTINGS, json=_settings(weight_unit="pounds"))

    response = client.post(CALCULATE, params={"format": fmt}, json={"lifts": LIFTS, "weeks": [1]})

    assert "1RM: 300 pounds" in response.text


def test_settings_apply_to_pdf_output(client: TestClient) -> None:
    default_pdf = client.post(CALCULATE, params={"format": "pdf"}, json={"lifts": LIFTS, "title": "T"}).content
    client.put(SETTINGS, json=POUNDS_SIGN)

    styled_pdf = client.post(CALCULATE, params={"format": "pdf"}, json={"lifts": LIFTS, "title": "T"}).content

    assert styled_pdf.startswith(b"%PDF")
    assert styled_pdf != default_pdf


def test_title_template_names_an_untitled_block(client: TestClient) -> None:
    client.put(SETTINGS, json=_settings(title_template="TB Max - {date}", date_format="%B %d, %Y"))

    block = client.post(BLOCKS, json={"lifts": LIFTS, "start_date": "2026-01-21"}).json()

    assert block["title"] == "TB Max - January 21, 2026"
    assert block["program"]["text"].startswith("TB Max - January 21, 2026")


def test_title_template_names_an_untitled_pdf(client: TestClient) -> None:
    client.put(SETTINGS, json=_settings(title_template="Training {date}", date_format="%d/%m/%Y"))

    response = client.post(CALCULATE, params={"format": "pdf"}, json={"lifts": LIFTS})

    assert response.content.startswith(b"%PDF")
    assert 'filename="training-' in response.headers["content-disposition"]


def test_block_text_and_export_use_the_current_settings(client: TestClient) -> None:
    block = client.post(BLOCKS, json={"lifts": LIFTS, "weeks": [1], "title": "Mine"}).json()
    client.put(SETTINGS, json=POUNDS_SIGN)

    reprint = client.get(f"{BLOCKS}/{block['id']}").json()
    export = client.get(f"{BLOCKS}/{block['id']}/export", params={"format": "markdown"})

    assert "1RM: 300.0#" in reprint["program"]["text"]
    assert "1RM: 300.0#" in export.text


@pytest.fixture
def tailscale(make_app: AppFactory) -> Iterator[TestClient]:
    test_client = TestClient(make_app(auth_mode="tailscale"), client=("127.0.0.1", 50000))
    with test_client:
        yield test_client


def test_settings_are_per_user(tailscale: TestClient) -> None:
    alice = {"Tailscale-User-Login": "alice@example.com"}
    bob = {"Tailscale-User-Login": "bob@example.com"}

    tailscale.put(SETTINGS, json=POUNDS_SIGN, headers=alice)

    assert tailscale.get(SETTINGS, headers=alice).json() == POUNDS_SIGN
    assert tailscale.get(SETTINGS, headers=bob).json() == DEFAULTS
    text = tailscale.post(CALCULATE, json={"lifts": LIFTS, "weeks": [1]}, headers=bob).json()["text"]
    assert "1RM: 300 lbs" in text


def test_about_gives_the_version(client: TestClient) -> None:
    about = client.get("/api/v1/about").json()

    assert about["version"] == version("tbweightcalc")
    assert about["repository_url"] == "https://github.com/zachbanks/tbweightcalc"
