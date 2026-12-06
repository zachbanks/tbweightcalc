"""Render a Program as a PDF with Typst and the bundled JetBrains Mono.

The layout lives in ``program.typ``. It reads the program as JSON data, so no
text needs escaping. Only the bundled fonts are used, so the PDF is the same
on every machine.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import TYPE_CHECKING

import typst

from ...formatting import PlainFormatter
from ..program import LiftWeek, Program, bar_groups
from ..render import bar_option_label, lift_heading, one_rm_line, set_item

if TYPE_CHECKING:
    from ...config import FormattingConfig

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "program.typ"
FONTS_DIR = HERE / "fonts"


class _Unstyled(PlainFormatter):
    """Plain text with no bullet: the template adds bullets and bold itself."""

    def list_item(self, text: str) -> str:
        return text


def default_title(today: datetime.date) -> str:
    return f"Tactical Barbell Max Strength: {today:%Y-%m-%d}"


def render_pdf(
    program: Program,
    formatting: FormattingConfig | None = None,
    title: str | None = None,
    generated: datetime.date | None = None,
) -> bytes:
    """Return the program as PDF bytes: title on page 1, one week per page.

    ``generated`` is the footer date (default today); ``title`` defaults to
    the dated Max Strength title.
    """
    today = generated or datetime.date.today()
    data = program_document(program, title or default_title(today), today, formatting)
    return typst.compile(
        str(TEMPLATE),
        root=str(HERE),
        font_paths=[str(FONTS_DIR)],
        ignore_system_fonts=True,
        sys_inputs={"data": json.dumps(data)},
    )


def _groups(lift: LiftWeek, fmt: PlainFormatter) -> list[dict[str, object]]:
    """The sets per bar; ``label`` is None when the lift has one bar (its heading names it)."""
    return [
        {
            "label": bar_option_label(g.bar_weight, g.bar_label, fmt) if lift.alternates else None,
            "sets": [{"text": set_item(s, fmt), "top": s.is_top_set} for s in g.sets],
        }
        for g in bar_groups(lift)
    ]


def program_document(
    program: Program,
    title: str,
    generated: datetime.date,
    formatting: FormattingConfig | None = None,
) -> dict[str, object]:
    """Return the program as the JSON data program.typ reads."""
    fmt = _Unstyled(formatting_config=formatting)
    weeks = [
        {
            "heading": f"WEEK {week.number} - {week.percent}%",
            "lifts": [
                {
                    "heading": lift_heading(lift, fmt),
                    "one_rm": one_rm_line(lift, fmt),
                    "groups": _groups(lift, fmt),
                }
                for lift in week.lifts
            ],
        }
        for week in program.weeks
    ]
    return {"title": title, "generated": f"{generated:%Y-%m-%d}", "weeks": weeks}
