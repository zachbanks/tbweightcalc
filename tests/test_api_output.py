"""Output formats from the API: JSON, plain text, Markdown and PDF (#11)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from starlette.testclient import TestClient

CALCULATE = "/api/v1/programs/calculate"
FIXTURES = Path(__file__).parent / "golden" / "fixtures"
LIFTS = [{"exercise": "squat", "one_rm": 455}, {"exercise": "bench press", "one_rm": 250}]


def _golden_case(fmt: str) -> dict[str, Any]:
    for path in sorted(FIXTURES.glob("*.json")):
        for case in json.loads(path.read_text(encoding="utf-8"))["cases"]:
            given = case["input"]
            if given["kind"] == "program" and given["format"] == fmt and not given.get("formatting"):
                return case
    raise AssertionError(f"no golden {fmt} program case")


@pytest.mark.parametrize(("fmt", "media_type"), [("text", "text/plain"), ("markdown", "text/markdown")])
def test_text_formats_match_the_golden_fixtures(client: TestClient, fmt: str, media_type: str) -> None:
    case = _golden_case("plain" if fmt == "text" else "markdown")
    given = case["input"]
    weeks = None if given["week"] == "all" else [int(given["week"])]

    response = client.post(CALCULATE, params={"format": fmt}, json={"lifts": given["lifts"], "weeks": weeks})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith(media_type)
    assert response.text == case["output"]


def test_pdf_format_returns_a_named_pdf(client: TestClient) -> None:
    response = client.post(CALCULATE, params={"format": "pdf"}, json={"lifts": LIFTS, "title": "Block 7: Heavy"})

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")
    assert 'filename="block-7-heavy.pdf"' in response.headers["content-disposition"]


def test_json_is_the_default(client: TestClient) -> None:
    response = client.post(CALCULATE, json={"lifts": LIFTS})

    assert response.headers["content-type"] == "application/json"
    assert len(response.json()["weeks"]) == 6


def test_unknown_format_is_rejected(client: TestClient) -> None:
    assert client.post(CALCULATE, params={"format": "docx"}, json={"lifts": LIFTS}).status_code == 422


def test_saved_block_exports_from_its_snapshot(client: TestClient) -> None:
    block = client.post("/api/v1/blocks", json={"lifts": LIFTS, "title": "Winter Block"}).json()

    pdf = client.get(f"/api/v1/blocks/{block['id']}/export", params={"format": "pdf"})
    text = client.get(f"/api/v1/blocks/{block['id']}/export", params={"format": "text"})

    assert pdf.headers["content-type"] == "application/pdf"
    assert 'filename="winter-block.pdf"' in pdf.headers["content-disposition"]
    assert text.text == block["program"]["text"]


def test_export_of_a_missing_block_is_404(client: TestClient) -> None:
    assert client.get("/api/v1/blocks/999/export", params={"format": "pdf"}).status_code == 404
