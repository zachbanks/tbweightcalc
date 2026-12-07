"""Render a Program as plain text (screen, Apple Notes), Markdown or PDF."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal, overload

from ..formatting import Formatter, MarkdownFormatter, PlainFormatter
from .program import STANDARD_BAR_WEIGHT, LiftWeek, Program, SetLine, bar_groups

if TYPE_CHECKING:
    from ..config import FormattingConfig

FORMATS = ("plain", "markdown", "pdf")
PDF_PAGE_BREAK = r"\pagebreak"


@overload
def render(
    program: Program,
    format: Literal["pdf"],
    formatting: FormattingConfig | None = None,
    title: str | None = None,
) -> bytes: ...
@overload
def render(
    program: Program,
    format: Literal["plain", "markdown"],
    formatting: FormattingConfig | None = None,
    title: str | None = None,
) -> str: ...
@overload
def render(
    program: Program,
    format: str,
    formatting: FormattingConfig | None = None,
    title: str | None = None,
) -> str | bytes: ...
def render(
    program: Program,
    format: str,
    formatting: FormattingConfig | None = None,
    title: str | None = None,
) -> str | bytes:
    """Return the program as text, or as PDF bytes for ``pdf``.

    ``plain`` separates weeks with a rule; ``markdown`` separates weeks with
    page breaks. ``title`` adds a top-level heading (the PDF title page
    heading for ``pdf``). ``pdf`` is rendered by Typst, see ``core.pdf``.
    """
    if format == "pdf":
        from .pdf import render_pdf  # Imported here: core.pdf imports this module.

        return render_pdf(program, formatting=formatting, title=title)
    fmt = _formatter(format, formatting)
    lines: list[str] = []
    for index, week in enumerate(program.weeks):
        lines.append(fmt.heading(f"WEEK {week.number} - {week.percent}%", level=2))
        lines.append("")
        for lift in week.lifts:
            lines.append(_render_lift(lift, fmt))
            lines.append("")
        if index < len(program.weeks) - 1:
            lines.extend(_week_separator(format, fmt))

    body = "\n".join(lines).rstrip()
    return f"{fmt.heading(title, level=1)}\n\n{body}" if title else body


def _formatter(format: str, formatting: FormattingConfig | None) -> Formatter:
    if format == "plain":
        return PlainFormatter(formatting_config=formatting)
    if format == "markdown":
        return MarkdownFormatter(formatting_config=formatting)
    raise ValueError(f"Unknown render format {format!r}; expected one of {FORMATS}")


def _week_separator(format: str, fmt: Formatter) -> list[str]:
    if format == "markdown":
        return [PDF_PAGE_BREAK]
    return ["", fmt.horizontal_rule(), ""]


def _render_lift(lift: LiftWeek, fmt: Formatter) -> str:
    lines = [lift_heading(lift, fmt), "", one_rm_line(lift, fmt), ""]
    if not lift.alternates:
        lines.append("\n".join(set_item(s, fmt) for s in lift.sets))
        return "\n".join(lines)
    groups = [
        "\n".join([bar_option_label(g.bar_weight, g.bar_label, fmt), *(set_item(s, fmt) for s in g.sets)])
        for g in bar_groups(lift)
    ]
    lines.append("\n\n".join(groups))
    return "\n".join(lines)


def lift_heading(lift: LiftWeek, fmt: Formatter) -> str:
    """The lift name; with one bar, the bar too when it is not the standard bar."""
    name = lift.exercise.upper()
    if lift.alternates:
        return fmt.heading(name, level=3)  # each bar is named above its sets
    bar = fmt.format_weight(lift.bar_weight)
    custom_weight = lift.bar_weight != STANDARD_BAR_WEIGHT
    if lift.bar_label and custom_weight:
        text = f"{name} ({lift.bar_label} - {bar})"
    elif lift.bar_label:
        text = f"{name} ({lift.bar_label})"
    elif custom_weight:
        text = f"{name} ({bar} {_bar_indicator(fmt)})"
    else:
        text = name
    return fmt.heading(text, level=3)


def bar_option_label(bar_weight: float, bar_label: str | None, fmt: Formatter) -> str:
    """The line above one bar's sets: "Axle Bar - 25 lbs", "Standard bar - 45 lbs" or "35 lbs bar"."""
    weight = fmt.format_weight(bar_weight)
    if bar_label:
        return f"{bar_label} - {weight}"
    if bar_weight == STANDARD_BAR_WEIGHT:
        return f"Standard bar - {weight}"
    return f"{weight} {_bar_indicator(fmt)}"


def _bar_indicator(fmt: Formatter) -> str:
    config = getattr(fmt, "formatting_config", None)
    return config.bar_indicator if config is not None else "bar"


def one_rm_line(lift: LiftWeek, fmt: Formatter) -> str:
    if lift.body_weight is None:
        return f"1RM: {fmt.format_weight(lift.one_rm)}"
    added = fmt.format_weight(lift.one_rm - lift.body_weight)
    return f"1RM: {added} @ BW of {fmt.format_weight(lift.body_weight)}"


def set_item(s: SetLine, fmt: Formatter) -> str:
    if s.is_bodyweight:
        line = f"{s.set_rep} - {s.plate_breakdown}"
    else:
        line = f"{s.set_rep} - {fmt.format_weight(s.weight)}"
        if s.plate_breakdown:
            line += f" - {s.plate_breakdown}"
    return fmt.list_item(fmt.bold(line) if s.is_top_set else line)
