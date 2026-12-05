"""Typst PDF proof of concept (#6): build the same program with Typst and pandoc.

Throwaway spike. Writes two PDFs side by side for a paper comparison:

    uv run --with typst python spikes/typst-poc/render.py [OUT_DIR]

Lifts: the README example (squat 455, bench 250, deadlift 300, weighted
pull-up 267 at 200 lb bodyweight), all six weeks.
"""

from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

import typst

from tbweightcalc.core import LiftInput, build_program, render
from tbweightcalc.core.program import Program
from tbweightcalc.core.render import _lift_heading, _one_rm_line, _set_item
from tbweightcalc.formatting import PlainFormatter
from tbweightcalc.program import markdown_to_pdf

HERE = Path(__file__).resolve().parent
TITLE = "TB Typst PoC"
LIFTS = [
    LiftInput("squat", 455),
    LiftInput("bench press", 250),
    LiftInput("deadlift", 300),
    LiftInput("weighted pullup", 267, body_weight=200),
]


class _Unstyled(PlainFormatter):
    """Plain text with no bullet: Typst adds bullets and bold itself."""

    def list_item(self, text: str) -> str:
        return text


def program_document(program: Program, title: str) -> dict[str, object]:
    """Return the program as the JSON data program.typ reads."""
    fmt = _Unstyled()
    weeks = []
    for week in program.weeks:
        lifts = [
            {
                "heading": _lift_heading(lift, fmt),
                "one_rm": _one_rm_line(lift, fmt),
                "sets": [{"text": _set_item(s, fmt), "top": s.is_top_set} for s in lift.sets],
            }
            for lift in week.lifts
        ]
        weeks.append({"heading": f"WEEK {week.number} - {week.percent}%", "lifts": lifts})
    return {"title": title, "generated": f"{datetime.date.today():%Y-%m-%d}", "weeks": weeks}


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    program = build_program(LIFTS)

    data_path = HERE / "program.json"
    data_path.write_text(json.dumps(program_document(program, TITLE), indent=1), encoding="utf-8")
    typst_pdf = out_dir / "typst.pdf"
    typst.compile(str(HERE / "program.typ"), output=str(typst_pdf), font_paths=[str(HERE / "fonts")])
    print(typst_pdf)

    pandoc_pdf = out_dir / "pandoc.pdf"
    markdown_to_pdf(render(program, "markdown"), str(pandoc_pdf), title=TITLE)
    print(pandoc_pdf)


if __name__ == "__main__":
    main()
