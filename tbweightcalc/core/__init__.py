"""The tbweightcalc core: lift inputs in, structured program and text out.

Every client (CLI, TUI, API) uses this package. It has no I/O; PDF output
returns bytes for the caller to write.
"""

# template must load before program: exercise_cluster imports core.template.
from .template import EXERCISE_KINDS, MAX_STRENGTH, LiftRule, SetScheme, Template  # isort: skip
from .parsing import (
    evaluate_weight_expression,
    parse_one_rm_string,
    parse_weighted_pullup_string,
)
from .pdf import render_pdf
from .presets import LIFT_PRESETS, LiftPreset
from .program import Bar, LiftInput, LiftWeek, Program, SetLine, Week, build_program
from .render import FORMATS, render
from .snapshot import program_from_dict, program_to_dict

__all__ = [
    "EXERCISE_KINDS",
    "FORMATS",
    "LIFT_PRESETS",
    "MAX_STRENGTH",
    "Bar",
    "LiftInput",
    "LiftPreset",
    "LiftRule",
    "LiftWeek",
    "Program",
    "SetLine",
    "SetScheme",
    "Template",
    "Week",
    "build_program",
    "evaluate_weight_expression",
    "parse_one_rm_string",
    "parse_weighted_pullup_string",
    "program_from_dict",
    "program_to_dict",
    "render",
    "render_pdf",
]
