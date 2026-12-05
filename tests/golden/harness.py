"""Turn a golden-fixture case input into the program output of the current code.

Both the fixture generator (scripts/generate_golden_fixtures.py) and the golden
test use this module, so a case is always rendered the same way.

Case input shapes:

- ``{"kind": "program", "lifts": [...], "week": "all" | "1".."6",
  "format": "plain" | "markdown", "formatting": {...}}``
  calls ``build_program_markdown`` the way ``main()`` does (plain = screen
  output, markdown = the PDF source). ``formatting`` holds config overrides.
- ``{"kind": "cli", "argv": [...]}`` runs ``main()`` with flags and records
  stdout plus the program handed to the PDF step, rendered as Markdown.
- ``{"kind": "interactive", "answers": [...]}`` runs the interactive prompt
  flow with these answers. It records the screen text (as copied to the
  clipboard) plus the PDF Markdown. Menu and prompt text is not recorded:
  it is UI copy, not program output.

For ``cli`` and ``interactive`` cases the clipboard and PDF engine are stubbed,
and the user's config, sessions and saved bars are never read.
"""

from __future__ import annotations

import argparse
import io
import os
import tempfile
from collections.abc import Generator
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

from tbweightcalc import cli
from tbweightcalc.config import Config, FormattingConfig
from tbweightcalc.core import Program, render
from tbweightcalc.formatting import MarkdownFormatter, PlainFormatter
from tbweightcalc.sessions import SessionStore

PDF_MARKER = "\n=== PDF MARKDOWN ===\n"
TMP_PLACEHOLDER = "<TMP>"
MISSING_CONFIG = "/nonexistent/tbcalc-golden-config.yaml"


def render_case(case_input: dict[str, Any]) -> str:
    """Return the output the current code gives for one fixture case input."""
    kind = case_input["kind"]
    if kind == "program":
        return _render_program(case_input)
    if kind == "cli":
        return _render_cli(case_input["argv"])
    if kind == "interactive":
        return _render_interactive(case_input["answers"])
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
    with _isolated_run() as (tmp, pdf_sources, _copied):
        full_argv = ["tbcalc", *argv, "--config", MISSING_CONFIG, "--pdf", os.path.join(tmp, "out.pdf")]
        stdout = io.StringIO()
        with mock.patch("sys.argv", full_argv), redirect_stdout(stdout):
            cli.main()
        return _scrub(stdout.getvalue() + PDF_MARKER + "".join(pdf_sources), tmp)


def _render_interactive(answers: list[str]) -> str:
    remaining = iter(answers)

    def fake_input(prompt: str = "") -> str:
        try:
            return next(remaining)
        except StopIteration:
            raise AssertionError(f"Interactive case ran out of answers at prompt: {prompt!r}") from None

    def empty_config(*_args: object, **_kwargs: object) -> Config:
        return Config.from_dict({})

    with _isolated_run() as (tmp, pdf_sources, copied):

        def pdf_path(_title: str) -> Path:
            return Path(tmp) / "out.pdf"

        with (
            mock.patch("builtins.input", fake_input),
            mock.patch.object(cli, "load_config", empty_config),
            mock.patch.object(cli, "default_pdf_path", pdf_path),
            redirect_stdout(io.StringIO()),
        ):
            cli.run_interactive()
        leftover = list(remaining)
        if leftover:
            raise AssertionError(f"Interactive case has unused answers: {leftover}")
        return _scrub("".join(copied) + PDF_MARKER + "".join(pdf_sources), tmp)


@contextmanager
def _isolated_run() -> Generator[tuple[str, list[str], list[str]]]:
    """Stub the clipboard, the PDF engine and the session store.

    Yields the temp dir, the list of PDF Markdown sources and the list of
    clipboard texts.
    """
    pdf_sources: list[str] = []
    copied: list[str] = []

    def fake_save_program_pdf(
        program: Program, pdf_path: Path, title: str | None, formatting: FormattingConfig
    ) -> None:
        # Record the program as Markdown: the fixtures predate Typst (#8) and
        # pin the PDF content in that form.
        pdf_sources.append(render(program, "markdown", formatting=formatting))

    with tempfile.TemporaryDirectory() as tmp:
        store = SessionStore(path=Path(tmp) / "sessions.json")
        with (
            mock.patch.dict(os.environ, {"HOME": tmp, "XDG_CONFIG_HOME": tmp}),
            mock.patch.object(cli, "copy_to_clipboard", copied.append),
            mock.patch.object(cli, "save_program_pdf", fake_save_program_pdf),
            mock.patch.object(cli, "SessionStore", lambda: store),
        ):
            yield tmp, pdf_sources, copied


def _scrub(output: str, tmp: str) -> str:
    return output.replace(os.path.realpath(tmp), TMP_PLACEHOLDER).replace(tmp, TMP_PLACEHOLDER)
