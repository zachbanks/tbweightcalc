"""Generate the golden fixtures from the current program output.

The fixtures freeze today's output. The golden test then fails on any change
to the weights, plate breakdowns or text, so every change must be a deliberate,
reviewed decision. See tests/golden/README.md.

Usage:
    python scripts/generate_golden_fixtures.py          # first run only
    python scripts/generate_golden_fixtures.py --force  # overwrite (reviewed change)
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterator
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURE_DIR = REPO_ROOT / "tests" / "golden" / "fixtures"

CaseInput = dict[str, Any]
Cases = Iterator[tuple[str, CaseInput]]

BARBELL_LIFTS = [
    "squat",
    "front squat",
    "zercher squat",
    "bench press",
    "overhead press",
    "deadlift",
    "zercher deadlift",
    "trap bar deadlift",
    "rdl",
]
WEEKS = ["1", "2", "3", "4", "5", "6"]
FORMATS = ["plain", "markdown"]
ONE_RMS_STEP_5 = list(range(45, 701, 5))
ONE_RMS_NOT_MULTIPLE_OF_5 = [one_rm for one_rm in range(47, 701, 7) if one_rm % 5]  # exercises rounding
ONE_RMS_STEP_25 = list(range(50, 701, 25))
ONE_RMS_STEP_50 = list(range(50, 701, 50))
PLAIN_BARS = [45.0, 35.0, 25.0]
LABELED_BARS = [("Axle Bar", 25.0), ("Texas Power Bar", 45.0), ("Safety Squat Bar", 65.0)]
LABELED_BAR_ONE_RMS = [95, 135, 185, 225, 275, 315, 365, 405, 455, 505]
BODYWEIGHTS = [150, 175, 200, 225, 250]
WPU_ADDED = list(range(0, 201, 5))

LIFT_PRESETS = {
    "classic": ["squat", "bench press", "deadlift"],
    "front-squat-block": ["front squat", "overhead press", "deadlift"],
    "zercher-block": ["zercher squat", "bench press", "deadlift"],
}
PRESET_ONE_RMS = [(315, 225, 405), (455, 250, 300), (185, 135, 225)]
FORMATTING_VARIANTS = {
    "pounds-sign": {"weight_unit": "pounds_sign"},
    "pounds": {"weight_unit": "pounds"},
    "decimals": {"show_weight_decimals": True},
    "barbell-indicator": {"bar_indicator": "barbell"},
}
CLI_TITLE = ["--title", "Golden"]
CLI_CASES = {
    "readme-example": ["-sq", "455", "-bp", "250", "-dl", "300", "-wpu", "267", "200"],
    "single-week": ["-sq", "315", "-dl", "405", "-w", "3"],
    "all-flag-lifts": [
        "-sq",
        "405",
        "-fsq",
        "315",
        "-zsq",
        "275",
        "-bp",
        "275",
        "-ohp",
        "165",
        "-dl",
        "495",
        "-zdl",
        "385",
        "-tbdl",
        "545",
    ],
    "decimal-1rm": ["-sq", "332.5", "-bp", "227.5"],
    "wpu-only": ["-wpu", "250", "210", "-w", "6"],
}
# Answers to the interactive prompts, in order. Each comment names the prompt.
INTERACTIVE_CASES = {
    "classic-labeled-bar-both-outputs": [
        "Golden Classic",  # program title
        "1",  # lift preset: Classic
        "455",
        "35",
        "Buffalo Bar",
        "n",  # squat 1RM, bar weight, bar label, don't save bar
        "240 5",
        "",  # bench from a 5-rep set, default bar
        "500",
        "",  # deadlift, default bar
        "200",
        "35 4",  # bodyweight, weighted pull-up set
        "c",  # review: continue
        "",  # week: all
        "b",  # output: text and PDF
        "",  # don't save the session
    ],
    "zercher-block-week3-text": [
        "Golden Zercher",
        "3",  # lift preset: Zercher Block
        "300",
        "25",
        "",  # zercher squat, 25 lb bar, no label
        "225",
        "",
        "405",
        "",
        "",  # no weighted pull-up
        "c",
        "3",  # week 3
        "t",  # text only
        "",
    ],
    "custom-week6-pdf": [
        "Golden Custom",
        "4",  # custom
        "2",
        "315",
        "",  # lower body: front squat
        "s",  # upper body: skip
        "4",
        "365",
        "",  # hinge: option 4
        "200",
        "bw 6",  # bodyweight-only pull-up set
        "n",  # no extra exercises
        "c",
        "6",
        "p",  # PDF only
        "",
    ],
}


def lift(
    exercise: str, one_rm: int, bar_weight: float = 45.0, bar_label: str | None = None, body_weight: int | None = None
) -> dict[str, Any]:
    """Return one lift entry in the ``args.lifts`` shape the CLI builds."""
    return {
        "exercise": exercise,
        "one_rm": one_rm,
        "body_weight": body_weight,
        "bar_weight": bar_weight,
        "bar_label": bar_label,
    }


def program(
    lifts: list[dict[str, Any]],
    week: str = "all",
    output_format: str = "plain",
    formatting: dict[str, Any] | None = None,
) -> CaseInput:
    """Return a ``program`` case input (see tests/golden/harness.py)."""
    return {"kind": "program", "lifts": lifts, "week": week, "format": output_format, "formatting": formatting or {}}


def slug(text: str) -> str:
    """Return ``text`` with spaces as hyphens, for case ids and file names."""
    return text.replace(" ", "-")


def barbell_cases(exercise: str) -> Cases:
    """All weeks, plain text: every 5 lb 1RM on 45/35/25 lb bars, plus rounding cases."""
    for bar in PLAIN_BARS:
        for one_rm in ONE_RMS_STEP_5:
            yield f"{slug(exercise)}-{one_rm}-bar{bar:g}", program([lift(exercise, one_rm, bar)])
    for one_rm in ONE_RMS_NOT_MULTIPLE_OF_5:
        yield f"{slug(exercise)}-{one_rm}-bar45", program([lift(exercise, one_rm)])


def single_week_cases() -> Cases:
    """Each week on its own, both formats, every barbell lift and plain bar."""
    for exercise in BARBELL_LIFTS:
        for week in WEEKS:
            for bar in PLAIN_BARS:
                for one_rm in ONE_RMS_STEP_50:
                    for output_format in FORMATS:
                        case_id = f"{slug(exercise)}-{one_rm}-bar{bar:g}-week{week}-{output_format}"
                        yield case_id, program([lift(exercise, one_rm, bar)], week=week, output_format=output_format)


def markdown_cases() -> Cases:
    """All weeks in the PDF Markdown format: every barbell lift and plain bar."""
    for exercise in BARBELL_LIFTS:
        for bar in PLAIN_BARS:
            for one_rm in ONE_RMS_STEP_25:
                case_id = f"{slug(exercise)}-{one_rm}-bar{bar:g}"
                yield case_id, program([lift(exercise, one_rm, bar)], output_format="markdown")


def weighted_pullup_cases() -> Cases:
    """Bodyweights x added weight; single weeks and Markdown for every 50 lb added."""
    for body_weight in BODYWEIGHTS:
        for added in WPU_ADDED:
            pullup = lift("weighted pullup", body_weight + added, body_weight=body_weight)
            yield f"bw{body_weight}-added{added}", program([pullup])
            if added % 50 == 0:
                yield f"bw{body_weight}-added{added}-markdown", program([pullup], output_format="markdown")
                for week in WEEKS:
                    yield f"bw{body_weight}-added{added}-week{week}", program([pullup], week=week)


def bar_label_cases() -> Cases:
    """Named bars, both formats: all weeks, plus week 1 on its own."""
    for exercise in BARBELL_LIFTS:
        for label, weight in LABELED_BARS:
            for one_rm in LABELED_BAR_ONE_RMS:
                for week in ("all", "1"):
                    for output_format in FORMATS:
                        case_id = f"{slug(exercise)}-{one_rm}-{slug(label)}-week{week}-{output_format}"
                        lifts = [lift(exercise, one_rm, weight, label)]
                        yield case_id, program(lifts, week=week, output_format=output_format)


def preset_lifts(preset: str, one_rms: tuple[int, int, int]) -> list[dict[str, Any]]:
    """Return the lifts of a lift preset plus a weighted pull-up."""
    lifts = [lift(exercise, one_rm) for exercise, one_rm in zip(LIFT_PRESETS[preset], one_rms, strict=True)]
    lifts.append(lift("weighted pullup", 250, body_weight=200))
    return lifts


def lift_preset_cases() -> Cases:
    """Each lift preset with three sets of 1RMs, all weeks and week 3, both formats."""
    for preset in LIFT_PRESETS:
        for one_rms in PRESET_ONE_RMS:
            for week in ("all", "3"):
                for output_format in FORMATS:
                    case_id = f"{preset}-{'-'.join(map(str, one_rms))}-week{week}-{output_format}"
                    yield case_id, program(preset_lifts(preset, one_rms), week=week, output_format=output_format)


def formatting_cases() -> Cases:
    """Each formatting config variant, both formats."""
    lifts = preset_lifts("classic", (455, 250, 300))
    lifts[0] = lift("squat", 455, 35.0)  # exercises the bar indicator text
    for name, overrides in FORMATTING_VARIANTS.items():
        for output_format in FORMATS:
            yield f"{name}-{output_format}", program(lifts, output_format=output_format, formatting=overrides)


def cli_cases() -> Cases:
    """End-to-end ``tbcalc`` runs with flags."""
    for name, argv in CLI_CASES.items():
        yield name, {"kind": "cli", "argv": [*argv, *CLI_TITLE]}


def interactive_cases() -> Cases:
    """End-to-end interactive runs with scripted answers."""
    for name, answers in INTERACTIVE_CASES.items():
        yield name, {"kind": "interactive", "answers": answers}


def fixture_groups() -> dict[str, Cases]:
    """Return every fixture file name with its case inputs, in a fixed order."""
    groups: dict[str, Cases] = {f"barbell-{slug(exercise)}": barbell_cases(exercise) for exercise in BARBELL_LIFTS}
    groups.update(
        {
            "single-weeks": single_week_cases(),
            "markdown": markdown_cases(),
            "weighted-pullup": weighted_pullup_cases(),
            "bar-labels": bar_label_cases(),
            "lift-presets": lift_preset_cases(),
            "formatting": formatting_cases(),
            "cli": cli_cases(),
            "interactive": interactive_cases(),
        }
    )
    return groups


def package_version() -> str:
    """Return the installed tbweightcalc version, or "unknown"."""
    try:
        return version("tbweightcalc")
    except PackageNotFoundError:
        return "unknown"


def render_fixtures() -> dict[str, dict[str, Any]]:
    """Render every case. Raises ValueError if a file has duplicate case ids."""
    from golden.harness import render_case

    source = {"tbweightcalc_version": package_version()}
    fixtures = {}
    for name, cases in fixture_groups().items():
        records = [
            {"id": case_id, "input": case_input, "output": render_case(case_input)} for case_id, case_input in cases
        ]
        ids = [record["id"] for record in records]
        duplicates = sorted({case_id for case_id in ids if ids.count(case_id) > 1})
        if duplicates:
            raise ValueError(f"Duplicate case ids in {name}: {duplicates[:10]}")
        fixtures[name] = {"source": source, "cases": records}
    return fixtures


def main() -> int:
    """Write the fixture files. Returns the process exit code."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force", action="store_true", help="overwrite existing fixtures (reviewed change only)")
    args = parser.parse_args()

    existing = sorted(FIXTURE_DIR.glob("*.json"))
    if existing and not args.force:
        print(f"Refusing to overwrite {len(existing)} existing fixture files in {FIXTURE_DIR}.")
        print("Fixtures freeze approved output. Re-run with --force only for a reviewed change.")
        return 1

    # Render everything first: a failure must leave the approved fixtures in place.
    fixtures = render_fixtures()

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    for path in existing:
        path.unlink()
    for name, data in fixtures.items():
        path = FIXTURE_DIR / f"{name}.json"
        path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
        print(f"{path.relative_to(REPO_ROOT)}: {len(data['cases'])} cases")
    print(f"Total: {sum(len(data['cases']) for data in fixtures.values())} cases")
    return 0


if __name__ == "__main__":
    sys.path[:0] = [str(REPO_ROOT), str(REPO_ROOT / "tests")]
    raise SystemExit(main())
