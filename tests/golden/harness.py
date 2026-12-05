"""Turn a golden-fixture case input into the program output of the current code.

Both the fixture generator (scripts/generate_golden_fixtures.py) and the golden
test use this module, so a case is always rendered the same way.

Case input shapes:

- ``{"kind": "program", "lifts": [...], "week": "all" | "1".."6",
  "format": "plain" | "markdown", "formatting": {...}}``
  calls ``build_program_markdown`` the way ``main()`` does (plain = screen
  output, markdown = the PDF source). ``formatting`` holds config overrides.
- ``{"kind": "cli", "argv": [...]}`` runs ``main()`` and records stdout plus
  the Markdown handed to the PDF step. The clipboard and PDF engine are
  stubbed, and a missing ``--config`` path keeps the user's config out.
"""

from __future__ import annotations

import argparse
import io
import os
import tempfile
from contextlib import redirect_stdout
from typing import Any
from unittest import mock

from tbweightcalc import cli
from tbweightcalc.config import Config
from tbweightcalc.formatting import MarkdownFormatter, PlainFormatter

PDF_MARKER = "\n=== PDF MARKDOWN ===\n"
TMP_PLACEHOLDER = "<TMP>"
MISSING_CONFIG = "/nonexistent/tbcalc-golden-config.yaml"


def render_case(case_input: dict[str, Any]) -> str:
    kind = case_input["kind"]
    if kind == "program":
        return _render_program(case_input)
    if kind == "cli":
        return _render_cli(case_input["argv"])
    raise ValueError(f"Unknown golden case kind: {kind!r}")


def _render_program(case_input: dict[str, Any]) -> str:
    config = Config.from_dict({"formatting": case_input.get("formatting", {})})
    for_pdf = case_input["format"] == "markdown"
    formatter_cls = MarkdownFormatter if for_pdf else PlainFormatter
    args = argparse.Namespace(lifts=[dict(lift) for lift in case_input["lifts"]], week=case_input["week"])
    return cli.build_program_markdown(
        args,
        for_pdf=for_pdf,
        formatter=formatter_cls(formatting_config=config.formatting),
        config=config,
    )


def _render_cli(argv: list[str]) -> str:
    pdf_sources: list[str] = []

    def fake_markdown_to_pdf(markdown: str, output_path: str, title: str | None = None) -> None:
        pdf_sources.append(markdown)

    with tempfile.TemporaryDirectory() as tmp:
        full_argv = ["tbcalc", *argv, "--config", MISSING_CONFIG, "--pdf", os.path.join(tmp, "out.pdf")]
        stdout = io.StringIO()
        with (
            mock.patch("sys.argv", full_argv),
            mock.patch.dict(os.environ, {"HOME": tmp, "XDG_CONFIG_HOME": tmp}),
            mock.patch.object(cli, "copy_to_clipboard", lambda text: None),
            mock.patch.object(cli, "markdown_to_pdf", fake_markdown_to_pdf),
            redirect_stdout(stdout),
        ):
            cli.main()
        output = stdout.getvalue() + PDF_MARKER + "".join(pdf_sources)
        return output.replace(os.path.realpath(tmp), TMP_PLACEHOLDER).replace(tmp, TMP_PLACEHOLDER)
