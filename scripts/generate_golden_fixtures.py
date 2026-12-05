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
import subprocess
import sys
from collections.abc import Iterator
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tests"))
sys.path.insert(0, str(REPO_ROOT))

FIXTURE_DIR = REPO_ROOT / "tests" / "golden" / "fixtures"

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
ONE_RMS_ODD = [rm for rm in range(47, 701, 7) if rm % 5]  # not multiples of 5: exercises rounding
ONE_RMS_STEP_25 = list(range(50, 701, 25))
ONE_RMS_STEP_50 = list(range(50, 701, 50))
PLAIN_BARS = [45.0, 35.0, 25.0]
LABELED_BARS = [("Axle Bar", 25.0), ("Texas Power Bar", 45.0), ("Safety Squat Bar", 65.0)]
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
CLI_CASES = {
    "readme-example": ["-sq", "455", "-bp", "250", "-dl", "300", "-wpu", "267", "200", "--title", "Golden"],
    "single-week": ["-sq", "315", "-dl", "405", "-w", "3", "--title", "Golden"],
    "all-flag-lifts": [
        "-sq", "405", "-fsq", "315", "-zsq", "275", "-bp", "275", "-ohp", "165",
        "-dl", "495", "-zdl", "385", "-tbdl", "545", "--title", "Golden",
    ],
    "decimal-1rm": ["-sq", "332.5", "-bp", "227.5", "--title", "Golden"],
    "wpu-only": ["-wpu", "250", "210", "-w", "6", "--title", "Golden"],
}


def lift(exercise: str, one_rm: int, bar_weight: float = 45.0, bar_label: str | None = None,
         body_weight: int | None = None) -> dict[str, Any]:
    return {
        "exercise": exercise,
        "one_rm": one_rm,
        "body_weight": body_weight,
        "bar_weight": bar_weight,
        "bar_label": bar_label,
    }


def program(lifts: list[dict[str, Any]], week: str = "all", fmt: str = "plain",
            formatting: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"kind": "program", "lifts": lifts, "week": week, "format": fmt, "formatting": formatting or {}}


def slug(text: str) -> str:
    return text.replace(" ", "-")


def barbell_cases(exercise: str) -> Iterator[tuple[str, dict[str, Any]]]:
    for bar in PLAIN_BARS:
        for one_rm in ONE_RMS_STEP_5:
            yield f"{slug(exercise)}-{one_rm}-bar{bar:g}", program([lift(exercise, one_rm, bar)])
    for one_rm in ONE_RMS_ODD:
        yield f"{slug(exercise)}-{one_rm}-bar45", program([lift(exercise, one_rm)])


def single_week_cases() -> Iterator[tuple[str, dict[str, Any]]]:
    for exercise in BARBELL_LIFTS:
        for week in WEEKS:
            for one_rm in ONE_RMS_STEP_50:
                yield f"{slug(exercise)}-{one_rm}-week{week}", program([lift(exercise, one_rm)], week=week)


def markdown_cases() -> Iterator[tuple[str, dict[str, Any]]]:
    for exercise in BARBELL_LIFTS:
        for one_rm in ONE_RMS_STEP_25:
            yield f"{slug(exercise)}-{one_rm}", program([lift(exercise, one_rm)], fmt="markdown")
        yield f"{slug(exercise)}-315-week2", program([lift(exercise, 315)], week="2", fmt="markdown")


def weighted_pullup_cases() -> Iterator[tuple[str, dict[str, Any]]]:
    for bw in BODYWEIGHTS:
        for added in WPU_ADDED:
            wpu = lift("weighted pullup", bw + added, body_weight=bw)
            yield f"bw{bw}-added{added}", program([wpu])
            if added % 50 == 0:
                yield f"bw{bw}-added{added}-markdown", program([wpu], fmt="markdown")
                for week in WEEKS:
                    yield f"bw{bw}-added{added}-week{week}", program([wpu], week=week)


def bar_label_cases() -> Iterator[tuple[str, dict[str, Any]]]:
    for exercise in BARBELL_LIFTS:
        for label, weight in LABELED_BARS:
            for one_rm in (135, 225, 315, 405, 505):
                for fmt in FORMATS:
                    case_id = f"{slug(exercise)}-{one_rm}-{slug(label)}-{fmt}"
                    yield case_id, program([lift(exercise, one_rm, weight, label)], fmt=fmt)


def preset_lifts(preset: str, one_rms: tuple[int, int, int]) -> list[dict[str, Any]]:
    lifts = [lift(ex, rm) for ex, rm in zip(LIFT_PRESETS[preset], one_rms)]
    lifts.append(lift("weighted pullup", 250, body_weight=200))
    return lifts


def lift_preset_cases() -> Iterator[tuple[str, dict[str, Any]]]:
    for preset in LIFT_PRESETS:
        for one_rms in PRESET_ONE_RMS:
            for week in ("all", "3"):
                for fmt in FORMATS:
                    case_id = f"{preset}-{'-'.join(map(str, one_rms))}-week{week}-{fmt}"
                    yield case_id, program(preset_lifts(preset, one_rms), week=week, fmt=fmt)


def formatting_cases() -> Iterator[tuple[str, dict[str, Any]]]:
    lifts = preset_lifts("classic", (455, 250, 300))
    lifts[0] = lift("squat", 455, 35.0)  # exercises the bar indicator text
    for name, overrides in FORMATTING_VARIANTS.items():
        for fmt in FORMATS:
            yield f"{name}-{fmt}", program(lifts, fmt=fmt, formatting=overrides)


def cli_cases() -> Iterator[tuple[str, dict[str, Any]]]:
    for name, argv in CLI_CASES.items():
        yield name, {"kind": "cli", "argv": argv}


def fixture_groups() -> dict[str, Iterator[tuple[str, dict[str, Any]]]]:
    groups: dict[str, Iterator[tuple[str, dict[str, Any]]]] = {
        f"barbell-{slug(ex)}": barbell_cases(ex) for ex in BARBELL_LIFTS
    }
    groups.update({
        "single-weeks": single_week_cases(),
        "markdown": markdown_cases(),
        "weighted-pullup": weighted_pullup_cases(),
        "bar-labels": bar_label_cases(),
        "lift-presets": lift_preset_cases(),
        "formatting": formatting_cases(),
        "cli": cli_cases(),
    })
    return groups


def package_version() -> str:
    try:
        return version("tbweightcalc")
    except PackageNotFoundError:
        return "unknown"


def git_commit() -> str:
    result = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT,
                            capture_output=True, text=True, check=False)
    return result.stdout.strip() or "unknown"


def main() -> int:
    from golden.harness import render_case  # needs the sys.path entries above

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force", action="store_true", help="overwrite existing fixtures (reviewed change only)")
    args = parser.parse_args()

    existing = sorted(FIXTURE_DIR.glob("*.json"))
    if existing and not args.force:
        print(f"Refusing to overwrite {len(existing)} existing fixture files in {FIXTURE_DIR}.")
        print("Fixtures freeze approved output. Re-run with --force only for a reviewed change.")
        return 1

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    for path in existing:
        path.unlink()

    source = {"tbweightcalc_version": package_version(), "git_commit": git_commit()}
    total = 0
    for name, cases in fixture_groups().items():
        records = [{"id": case_id, "input": case_input, "output": render_case(case_input)}
                   for case_id, case_input in cases]
        ids = [r["id"] for r in records]
        assert len(ids) == len(set(ids)), f"duplicate case ids in {name}"
        path = FIXTURE_DIR / f"{name}.json"
        path.write_text(json.dumps({"source": source, "cases": records}, indent=1) + "\n", encoding="utf-8")
        total += len(records)
        print(f"{path.relative_to(REPO_ROOT)}: {len(records)} cases")
    print(f"Total: {total} cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
