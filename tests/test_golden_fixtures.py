"""Golden fixtures: today's program output must not change.

Each fixture file under tests/golden/fixtures/ holds cases recorded from the
code as it was when the fixtures were generated. Every case stores its own
input, so replaying a case does not depend on the generator. A separate test
checks that the stored inputs still match the generator's case matrix. See
tests/golden/README.md for how and when to regenerate.
"""

from __future__ import annotations

import difflib
import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from golden.harness import render_case

FIXTURE_DIR = Path(__file__).parent / "golden" / "fixtures"
FIXTURE_FILES = sorted(FIXTURE_DIR.glob("*.json"))
GENERATOR = Path(__file__).parent.parent / "scripts" / "generate_golden_fixtures.py"
MAX_REPORTED_DIFFS = 5


def _load_generator() -> ModuleType:
    spec = importlib.util.spec_from_file_location("generate_golden_fixtures", GENERATOR)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _stored_inputs(fixture_file: Path) -> list[tuple[str, dict[str, Any]]]:
    data = json.loads(fixture_file.read_text(encoding="utf-8"))
    return [(case["id"], case["input"]) for case in data["cases"]]


def test_golden_fixtures_exist():
    """The fixture directory holds at least one fixture file."""
    assert FIXTURE_FILES, f"No golden fixtures found in {FIXTURE_DIR}"


def test_fixtures_match_the_generator_matrix():
    """No fixture file or case was added, dropped or edited by hand."""
    groups = _load_generator().fixture_groups()

    assert sorted(groups) == [path.stem for path in FIXTURE_FILES]
    for name, cases in groups.items():
        expected = list(cases)
        stored = _stored_inputs(FIXTURE_DIR / f"{name}.json")
        assert stored == expected, f"{name}.json no longer matches the generator; regenerate with --force"


@pytest.mark.parametrize("fixture_file", FIXTURE_FILES, ids=lambda p: p.stem)
def test_current_code_reproduces_golden_fixture(fixture_file: Path):
    """Every recorded case renders byte for byte the same with the current code."""
    data = json.loads(fixture_file.read_text(encoding="utf-8"))
    cases = data["cases"]
    assert cases, f"{fixture_file.name} has no cases"

    mismatches: list[tuple[str, str, str]] = []
    for case in cases:
        actual = render_case(case["input"])
        if actual != case["output"]:
            mismatches.append((case["id"], case["output"], actual))

    if mismatches:
        report = [f"{len(mismatches)} of {len(cases)} cases changed in {fixture_file.name}"]
        for case_id, expected, actual in mismatches[:MAX_REPORTED_DIFFS]:
            diff = difflib.unified_diff(
                expected.splitlines(),
                actual.splitlines(),
                fromfile=f"{case_id} (golden)",
                tofile=f"{case_id} (current)",
                lineterm="",
            )
            report.append("\n".join(diff))
        pytest.fail("\n\n".join(report), pytrace=False)
