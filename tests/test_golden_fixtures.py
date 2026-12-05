"""Golden fixtures: today's program output must not change.

Each fixture file under tests/golden/fixtures/ holds cases recorded from the
code as it was when the fixtures were generated. Every case stores its own
input, so this test does not depend on the case matrix. See
tests/golden/README.md for how and when to regenerate.
"""

from __future__ import annotations

import difflib
import json
from pathlib import Path

import pytest
from golden.harness import render_case

FIXTURE_DIR = Path(__file__).parent / "golden" / "fixtures"
FIXTURE_FILES = sorted(FIXTURE_DIR.glob("*.json"))
MAX_REPORTED_DIFFS = 5


def test_golden_fixtures_exist():
    assert FIXTURE_FILES, f"No golden fixtures found in {FIXTURE_DIR}"


@pytest.mark.parametrize("fixture_file", FIXTURE_FILES, ids=lambda p: p.stem)
def test_current_code_reproduces_golden_fixture(fixture_file: Path):
    data = json.loads(fixture_file.read_text(encoding="utf-8"))
    cases = data["cases"]
    assert cases, f"{fixture_file.name} has no cases"

    mismatches = []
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
