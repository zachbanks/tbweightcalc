"""Block naming scheme: {year} and {n} in the title template (#91)."""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi.testclient import TestClient

SETTINGS = "/api/v1/settings"
BLOCKS = "/api/v1/blocks"
LIFTS = [{"exercise": "squat", "one_rm": 300}]


def _use_template(client: TestClient, template: str) -> None:
    settings = client.get(SETTINGS).json()
    assert client.put(SETTINGS, json={**settings, "title_template": template}).status_code == 200


def _save(client: TestClient, start: str, title: str | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {"lifts": LIFTS, "start_date": start}
    if title is not None:
        body["title"] = title
    response = client.post(BLOCKS, json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_the_first_block_of_a_year_is_number_01(client: TestClient) -> None:
    _use_template(client, "TB{year}-{n}")

    assert _save(client, "2026-01-05")["title"] == "TB2026-01"


def test_the_next_number_follows_the_highest_one_used_that_year(client: TestClient) -> None:
    _use_template(client, "TB{year}-{n}")
    _save(client, "2026-01-05", "TB2026-02 D2")
    _save(client, "2026-01-05", "TB2026-02 Home")  # two Blocks share number 02
    _save(client, "2026-03-02", "TB2026-04")
    _save(client, "2025-11-03", "TB2025-09")  # another year
    _save(client, "2026-03-02", "Deload")  # a custom name, not in the scheme

    assert _save(client, "2026-04-13")["title"] == "TB2026-05"
    assert _save(client, "2027-01-04")["title"] == "TB2027-01"


def test_without_year_the_numbers_run_across_years(client: TestClient) -> None:
    _use_template(client, "Block {n}")
    _save(client, "2025-06-02", "Block 07")

    assert _save(client, "2026-01-05")["title"] == "Block 08"


def test_an_unknown_placeholder_is_rejected(client: TestClient) -> None:
    settings = client.get(SETTINGS).json()

    response = client.put(SETTINGS, json={**settings, "title_template": "TB{year}-{num}"})

    assert response.status_code == 422
    assert "{num}" in response.text


def test_next_title_gives_the_name_an_untitled_block_will_get(client: TestClient) -> None:
    _use_template(client, "TB{year}-{n}")
    _save(client, "2026-01-05", "TB2026-04")

    response = client.get(f"{BLOCKS}/next-title", params={"start_date": "2026-04-13"})

    assert response.status_code == 200
    assert response.json() == {"title": "TB2026-05"}
    assert _save(client, "2026-04-13")["title"] == "TB2026-05"


def test_an_untitled_pdf_gets_the_next_number(client: TestClient) -> None:
    year = date.today().year
    _use_template(client, "TB{year}-{n}")
    _save(client, date.today().isoformat(), f"TB{year}-04")

    response = client.post("/api/v1/programs/calculate", params={"format": "pdf"}, json={"lifts": LIFTS})

    assert f'filename="tb{year}-05' in response.headers["content-disposition"].lower()
