"""PDF output (#8): Typst renders the program with the bundled JetBrains Mono.

Text checks read the PDF back with pypdf. Page images are compared to the
approved baselines in tests/pdf_baselines/. Regenerate them after an approved
layout change with:

    UPDATE_PDF_BASELINES=1 uv run pytest tests/test_pdf.py
"""

from __future__ import annotations

import datetime
import io
import os
import sys
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pytest
from PIL import Image, ImageChops
from pypdf import PdfReader

from tbweightcalc import cli
from tbweightcalc.config import Config, FormattingConfig
from tbweightcalc.core import LiftInput, Program, build_program, render, render_pdf

BASELINE_DIR = Path(__file__).parent / "pdf_baselines"
UPDATE_BASELINES = os.environ.get("UPDATE_PDF_BASELINES") == "1"
BASELINE_DPI = 40
# A pixel "differs" when its grey level moves more than this (0-255).
PIXEL_THRESHOLD = 64
# Share of pixels allowed to differ: absorbs rasteriser anti-aliasing noise,
# far below what a moved line or changed weight would cause.
MAX_DIFF_RATIO = 0.002

TITLE = "Max Strength README Example"
GENERATED = datetime.date(2026, 1, 1)
README_LIFTS = [
    LiftInput("squat", 455),
    LiftInput("bench press", 250),
    LiftInput("deadlift", 300),
    LiftInput("weighted pullup", 267, body_weight=200),
]


@pytest.fixture(scope="module")
def program() -> Program:
    return build_program(README_LIFTS)


@pytest.fixture(scope="module")
def pdf(program: Program) -> bytes:
    return render_pdf(program, title=TITLE, generated=GENERATED)


def _pages_text(pdf: bytes) -> list[str]:
    return [page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages]


def _fonts_by_line(pdf: bytes, page_index: int) -> dict[str, set[str]]:
    """Map each text run on a page to the fonts it is drawn with."""
    runs: dict[str, set[str]] = {}

    def visit(text: str, _cm: Any, _tm: Any, font_dict: Any, _size: Any) -> None:
        if text.strip() and font_dict:
            runs.setdefault(text.strip(), set()).add(str(font_dict["/BaseFont"]))

    PdfReader(io.BytesIO(pdf)).pages[page_index].extract_text(visitor_text=visit)
    return runs


def test_render_pdf_returns_pdf_bytes(pdf: bytes) -> None:
    assert pdf.startswith(b"%PDF-")


def test_render_dispatches_pdf_format_to_typst(program: Program) -> None:
    pdf = render(program, "pdf", title=TITLE)

    assert pdf.startswith(b"%PDF-")
    assert _pages_text(pdf)[0].startswith(TITLE)


def test_title_is_on_the_first_page_only(pdf: bytes) -> None:
    pages = _pages_text(pdf)

    assert pages[0].splitlines()[0] == TITLE
    assert all(TITLE not in page for page in pages[1:])


def test_one_week_per_page_in_order(pdf: bytes, program: Program) -> None:
    pages = _pages_text(pdf)

    assert len(pages) == 6
    for page, week in zip(pages, program.weeks, strict=True):
        headings = [line for line in page.splitlines() if line.startswith("WEEK ")]
        assert headings == [f"WEEK {week.number} - {week.percent}%"]


def test_every_page_has_the_footer(pdf: bytes) -> None:
    for number, page in enumerate(_pages_text(pdf), start=1):
        assert "Generated 2026-01-01" in page
        assert f"Page {number}" in page


def test_lift_headings_and_one_rm_lines(pdf: bytes) -> None:
    page = _pages_text(pdf)[0]

    for heading in ("SQUAT", "BENCH PRESS", "DEADLIFT", "WEIGHTED PULLUP"):
        assert heading in page.splitlines()
    assert "1RM: 455 lbs" in page
    assert "1RM: 67 lbs @ BW of 200 lbs" in page


def test_top_set_line_is_bold(pdf: bytes, program: Program) -> None:
    squat = program.weeks[0].lifts[0]
    top = next(s for s in squat.sets if s.is_top_set)
    warmup = squat.sets[0]
    runs = _fonts_by_line(pdf, 0)

    top_text = f"{top.set_rep} - {top.weight:g} lbs - {top.plate_breakdown}"
    warmup_text = f"{warmup.set_rep} - {warmup.weight:g} lbs - {warmup.plate_breakdown}"
    assert any("JetBrainsMono-Bold" in font for font in runs[top_text])
    assert all("JetBrainsMono-Regular" in font for font in runs[warmup_text])


def test_only_bundled_fonts_are_embedded(pdf: bytes) -> None:
    fonts: set[str] = set()
    for index in range(6):
        for names in _fonts_by_line(pdf, index).values():
            fonts |= names
    assert fonts
    assert all("JetBrainsMono" in font for font in fonts)


def test_pdf_respects_formatting_options() -> None:
    program = build_program([LiftInput("squat", 455, bar_label="SSB", bar_weight=65)], weeks=[1])
    formatting = FormattingConfig(weight_unit="pounds_sign")

    pages = _pages_text(render_pdf(program, formatting=formatting, title="Formatted"))

    assert len(pages) == 1
    assert "SQUAT (SSB - 65#)" in pages[0]
    assert "1RM: 455#" in pages[0]


def test_pdf_text_needs_no_escaping() -> None:
    title = "#1 $q* _y_ <t> \\ @r"
    program = build_program([LiftInput("squat", 455)], weeks=[1])

    page = _pages_text(render_pdf(program, title=title))[0]

    assert page.splitlines()[0] == title


def test_cli_pdf_flag_writes_typst_pdf(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    pdf_path = tmp_path / "out" / "program.pdf"
    argv = ["tbcalc", "-sq", "455", "--title", "CLI PDF", "--pdf", str(pdf_path)]

    def no_clipboard(_text: str) -> None:
        return None

    def empty_config(*_args: object, **_kwargs: object) -> Config:
        return Config.from_dict({})

    monkeypatch.setattr(cli, "copy_to_clipboard", no_clipboard)
    monkeypatch.setattr(cli, "load_config", empty_config)
    monkeypatch.setattr(sys, "argv", argv)

    cli.main()

    pdf = pdf_path.read_bytes()
    pages = _pages_text(pdf)
    assert len(pages) == 6
    assert pages[0].splitlines()[0] == "CLI PDF"
    assert any("JetBrainsMono-Regular" in font for fonts in _fonts_by_line(pdf, 0).values() for font in fonts)


def _page_images(pdf: bytes) -> list[Image.Image]:
    """Rasterise each PDF page to greyscale with pdfium (as a viewer would)."""
    document = pdfium.PdfDocument(pdf)
    try:
        images: list[Image.Image] = []
        for index in range(len(document)):
            # pypdfium2's render() is untyped: treat the page as Any.
            page: Any = document[index]
            bitmap: Any = page.render(scale=BASELINE_DPI / 72)
            image: Image.Image = bitmap.to_pil()
            images.append(image.convert("L"))
        return images
    finally:
        document.close()


def _load_baseline(path: Path) -> Image.Image:
    image = Image.open(path)
    try:
        return image.convert("L")
    finally:
        image.close()


def _diff_ratio(actual: Image.Image, expected: Image.Image) -> float:
    histogram = ImageChops.difference(actual, expected).histogram()
    changed = sum(histogram[PIXEL_THRESHOLD + 1 :])
    return changed / (actual.width * actual.height)


def test_page_images_match_approved_baselines(pdf: bytes) -> None:
    images = _page_images(pdf)
    if UPDATE_BASELINES:
        BASELINE_DIR.mkdir(exist_ok=True)
        for old in BASELINE_DIR.glob("page-*.png"):
            old.unlink()
        for number, image in enumerate(images, start=1):
            image.save(BASELINE_DIR / f"page-{number}.png", optimize=True)

    baselines = sorted(BASELINE_DIR.glob("page-*.png"))
    assert len(baselines) == len(images) == 6
    for number, image in enumerate(images, start=1):
        expected = _load_baseline(BASELINE_DIR / f"page-{number}.png")
        assert image.size == expected.size, f"page {number} size changed"
        ratio = _diff_ratio(image, expected)
        assert ratio <= MAX_DIFF_RATIO, f"page {number}: {ratio:.2%} of pixels differ from the baseline"
