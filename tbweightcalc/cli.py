from __future__ import annotations

import argparse
import datetime
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional, cast

from tbweightcalc.config import Config, FormattingConfig, load_config
from tbweightcalc.core import (
    LIFT_PRESETS,
    MAX_STRENGTH,
    LiftInput,
    Program,
    build_program,
    parse_one_rm_string,
    parse_weighted_pullup_string,
    render,
)
from tbweightcalc.core.program import STANDARD_BAR_WEIGHT
from tbweightcalc.formatting import Formatter, PlainFormatter
from tbweightcalc.onerm import calculate_one_rm
from tbweightcalc.remote import ApiClient, ApiError, ApiUnreachable, resolve_api_url
from tbweightcalc.sessions import SessionStore
from tbweightcalc.sync import ServerLink, sync


# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------
# Which exercises are available for interactive mode, grouped into logical “slots”

def format_exercise_name(exercise_name: str) -> str:
    """
    Format exercise name for display with proper capitalization.

    Special cases:
    - "rdl" -> "RDL"
    - others -> Title Case
    """
    if exercise_name.lower() == "rdl":
        return "RDL"
    return exercise_name.title()


INTERACTIVE_LIFT_SLOTS = [
    {
        "name": "Lower-body main lift",
        "options": [
            {
                "key": "squat",
                "exercise_name": "squat",
                "prompt": "Squat 1RM or set (e.g. '455' or '240 5' or '240x5', blank to skip): ",
            },
            {
                "key": "front_squat",
                "exercise_name": "front squat",
                "prompt": "Front squat 1RM or set (e.g. '355' or '185 5' or '185x5', blank to skip): ",
            },
            {
                "key": "zercher_squat",
                "exercise_name": "zercher squat",
                "prompt": "Zercher squat 1RM or set (e.g. '315' or '225 5' or '225x5', blank to skip): ",
            },
        ],
    },
    {
        "name": "Upper-body main press",
        "options": [
            {
                "key": "bench",
                "exercise_name": "bench press",
                "prompt": "Bench press 1RM or set (e.g. '315' or '225 5' or '225x5', blank to skip): ",
            },
            {
                "key": "overhead_press",
                "exercise_name": "overhead press",
                "prompt": "Overhead press 1RM or set (e.g. '185' or '135 5' or '135x5', blank to skip): ",
            },
        ],
    },
    {
        "name": "Hinge",
        "options": [
            {
                "key": "deadlift",
                "exercise_name": "deadlift",
                "prompt": "Deadlift 1RM or set (e.g. '455' or '315 5' or '315x5', blank to skip): ",
            },
            {
                "key": "zercher_deadlift",
                "exercise_name": "zercher deadlift",
                "prompt": "Zercher deadlift 1RM or set (e.g. '405' or '275 5' or '275x5', blank to skip): ",
            },
            {
                "key": "trap_bar_deadlift",
                "exercise_name": "trap bar deadlift",
                "prompt": "Trap bar deadlift 1RM or set (e.g. '500' or '365 5' or '365x5', blank to skip): ",
            },
            {
                "key": "rdl",
                "exercise_name": "rdl",
                "prompt": "RDL 1RM or set (e.g. '365' or '275 5' or '275x5', blank to skip): ",
            },
        ],
    },
    # Weighted pull-up is handled separately because of bodyweight.
]


def _prompt_for_exercise_1rm(exercise_name: str, store: SessionStore | None = None, link: ServerLink | None = None) -> tuple[int | None, float, str | None]:
    """
    Look up the interactive prompt text for the given exercise_name
    from INTERACTIVE_LIFT_SLOTS and run prompt_lift_one_rm on it.

    Returns (1RM, bar_weight, bar_label) where 1RM can be None if skipped.
    """
    for slot in INTERACTIVE_LIFT_SLOTS:
        for opt in slot["options"]:
            if opt["exercise_name"] == exercise_name:
                one_rm = prompt_lift_one_rm(opt["prompt"])
                if one_rm is None:
                    return (None, 45.0, None)
                bar_weight, bar_label = prompt_bar_weight(exercise_name, store=store, link=link)
                return (one_rm, bar_weight, bar_label)
    # If not found in config, just fall back to a generic prompt.
    generic = f"{format_exercise_name(exercise_name)} 1RM or set (e.g. '225', '200 5', '200x5', blank to skip): "
    one_rm = prompt_lift_one_rm(generic)
    if one_rm is None:
        return (None, 45.0, None)
    bar_weight, bar_label = prompt_bar_weight(exercise_name, store=store, link=link)
    return (one_rm, bar_weight, bar_label)


def copy_to_clipboard(text: str) -> None:
    """
    Copy text to system clipboard if a clipboard tool is available.

    On macOS, this uses pbcopy. If pbcopy is not available (e.g. in Docker),
    this silently does nothing.
    """
    pbcopy = shutil.which("pbcopy")
    if not pbcopy:
        return

    try:
        subprocess.run(
            [pbcopy],
            input=text.encode("utf-8"),
            check=True,
        )
    except Exception:
        # Don't crash if clipboard fails
        pass


def default_pdf_path(title: Optional[str]) -> Path:
    """
    Default PDF location: ~/Downloads/<title>.pdf

    If title is None, use a dated default.
    """
    if not title:
        title = f"Tactical Barbell Max Strength: {datetime.date.today():%Y-%m-%d}"

    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", title).strip("_")
    if not safe.lower().endswith(".pdf"):
        safe = safe + ".pdf"

    downloads = Path.home() / "Downloads"
    return downloads / safe


# CLI flag dest -> exercise name, in output order.
_FLAG_LIFTS = (
    ("squat", "squat"),
    ("front_squat", "front squat"),
    ("zercher_squat", "zercher squat"),
    ("bench", "bench press"),
    ("overhead_press", "overhead press"),
    ("deadlift", "deadlift"),
    ("zercher_deadlift", "zercher deadlift"),
    ("trap_bar_deadlift", "trap bar deadlift"),
)


def build_program_markdown(
    args: argparse.Namespace,
    for_pdf: bool = False,
    formatter: Formatter | None = None,
    config: Config | None = None,
) -> str:
    """
    Build the program text for the screen (plain) or the PDF (Markdown).

    - args.lifts, when present, is either:
        - a list: [{"exercise": "squat", "one_rm": 455, "body_weight": None, ...}, ...]
        - a dict: {"squat": {"one_rm": 455, "body_weight": None}, ...}
    - otherwise the CLI flags are used (args.squat, args.bench, args.weighted_pullup, ...).
    - args.week is 1-6 or "all" (default).

    Formatting comes from ``formatter`` when given, else from ``config``.
    """
    if config is None:
        config = load_config()
    formatting = formatter.formatting_config if formatter is not None else config.formatting

    program = program_from_args(args)
    return render(program, "markdown" if for_pdf else "plain", formatting=formatting)


def program_from_args(args: argparse.Namespace) -> Program:
    """Build the program for args.lifts (or the CLI lift flags) and args.week."""
    return build_program([_lift_input(lift) for lift in _lifts_from_args(args)], weeks=_weeks_from_args(args))


def save_program_pdf(program: Program, pdf_path: Path, title: str | None, formatting: FormattingConfig) -> None:
    """Render the program with Typst and write the PDF, creating its folder."""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    pdf_path.write_bytes(render(program, "pdf", formatting=formatting, title=title))


def _weeks_from_args(args: argparse.Namespace) -> list[int] | None:
    week = getattr(args, "week", None)
    if week and week != "all":
        return [int(week)]
    return None


def _lifts_from_args(args: argparse.Namespace) -> list[dict[str, Any]]:
    lifts = getattr(args, "lifts", None)
    if lifts:
        if isinstance(lifts, list):
            return lifts
        # Legacy dict form: never carried a bar label.
        return [
            {
                "exercise": name,
                "one_rm": cfg["one_rm"],
                "body_weight": cfg.get("body_weight"),
                "bar_weight": cfg.get("bar_weight", STANDARD_BAR_WEIGHT),
            }
            for name, cfg in lifts.items()
        ]

    from_flags = [
        {"exercise": exercise, "one_rm": round(getattr(args, dest))}
        for dest, exercise in _FLAG_LIFTS
        if getattr(args, dest, None) is not None
    ]
    wpu = getattr(args, "weighted_pullup", None)
    if wpu is not None:
        one_rm, body_weight = wpu
        from_flags.append({"exercise": "weighted pullup", "one_rm": one_rm, "body_weight": body_weight})
    return from_flags


def _lift_input(lift: dict[str, Any]) -> LiftInput:
    return LiftInput(
        exercise=lift["exercise"],
        one_rm=lift["one_rm"],
        body_weight=lift.get("body_weight"),
        bar_weight=lift.get("bar_weight", STANDARD_BAR_WEIGHT),
        bar_label=lift.get("bar_label"),
    )


# -------------------------------------------------------------------
# Interactive helpers
# -------------------------------------------------------------------


def _lift_summary_line(lift: dict) -> str:
    """
    Return a concise one-line summary for a single lift entry, e.g.:
      'Squat: 455#'
      'Deadlift (Trap Bar - 60#): 380#'
      'Weighted Pull-Up: 85# added @ BW 212#'
    """
    name = format_exercise_name(lift["exercise"])
    one_rm = lift["one_rm"]
    bw = lift.get("body_weight")
    bar_lbl = lift.get("bar_label")
    bar_wt = lift.get("bar_weight", 45.0)

    if bw is not None:
        added = one_rm - bw
        return f"{name}: {added}# added @ BW {bw}#"

    bar_suffix = ""
    if bar_lbl and bar_wt != 45.0:
        w = int(bar_wt) if bar_wt == int(bar_wt) else bar_wt
        bar_suffix = f" ({bar_lbl} - {w}#)"
    elif bar_lbl:
        bar_suffix = f" ({bar_lbl})"
    elif bar_wt != 45.0:
        w = int(bar_wt) if bar_wt == int(bar_wt) else bar_wt
        bar_suffix = f" ({w}# bar)"

    return f"{name}{bar_suffix}: {one_rm}#"


def _review_and_edit_lifts(lifts: list[dict], store: SessionStore | None = None, link: ServerLink | None = None) -> list[dict[str, Any]]:
    """
    Show a numbered summary of all entered lifts and let the user
    re-enter any entry before continuing.

    Typing a lift number re-prompts that lift.
    Typing 'c' (or pressing Enter) accepts the list and returns it.
    """
    if not lifts:
        return lifts

    while True:
        print("\n--- Review Your Lifts ---")
        for i, lift in enumerate(lifts, start=1):
            print(f"  [{i}] {_lift_summary_line(lift)}")
        print("  [c] Continue / done")

        choice = input("Edit # or [c] to continue: ").strip().lower()

        if choice in ("c", ""):
            break

        try:
            idx = int(choice)
        except ValueError:
            print("Enter a lift number to edit, or 'c' to continue.")
            continue

        if not (1 <= idx <= len(lifts)):
            print(f"Please enter a number between 1 and {len(lifts)}.")
            continue

        lift = lifts[idx - 1]
        ex_name = lift["exercise"]

        if ex_name == "weighted pullup":
            bw = lift.get("body_weight")
            total_1rm = lift["one_rm"]
            added = total_1rm - bw if bw else total_1rm
            print(f"\nRe-entering Weighted Pull-Up (current: {added}# added @ BW {bw}#)")

            bw_raw = input(f"Bodyweight in lbs (current {bw}#, blank to keep): ").strip()
            new_bw = bw
            if bw_raw:
                try:
                    new_bw = int(bw_raw)
                except ValueError:
                    print("Invalid bodyweight; keeping current.")

            wpu_raw = input(
                "WPU set (e.g. '35 4', '35x4', blank to keep current): "
            ).strip()
            if wpu_raw:
                est = parse_weighted_pullup_string(new_bw, wpu_raw)
                if est is not None:
                    lifts[idx - 1]["one_rm"] = est
                    lifts[idx - 1]["body_weight"] = new_bw
                    print(f"Updated: {_lift_summary_line(lifts[idx - 1])}")
                else:
                    print("Could not parse WPU input; keeping current values.")
            elif new_bw != bw:
                # BW changed, no new set entered — preserve the added weight
                lifts[idx - 1]["one_rm"] = new_bw + added
                lifts[idx - 1]["body_weight"] = new_bw
                print(f"Updated: {_lift_summary_line(lifts[idx - 1])}")
        else:
            print(f"\nRe-entering {format_exercise_name(ex_name)} (current: {lift['one_rm']}#)")
            one_rm, bar_weight, bar_label = _prompt_for_exercise_1rm(ex_name, store=store, link=link)
            if one_rm is not None:
                lifts[idx - 1]["one_rm"] = one_rm
                lifts[idx - 1]["bar_weight"] = bar_weight
                lifts[idx - 1]["bar_label"] = bar_label
                print(f"Updated: {_lift_summary_line(lifts[idx - 1])}")
            else:
                print("No valid 1RM entered; keeping current value.")

    return lifts


def prompt_bar_weight(exercise_name: str, store: SessionStore | None = None, link: ServerLink | None = None) -> tuple[float, str | None]:
    """
    Prompt for bar weight with default of 45 pounds and optional label.
    If a SessionStore is provided, saved custom bars are shown for quick recall.
    After entering a non-default weight with a label, offers to save it.

    Returns:
      - tuple of (bar_weight, bar_label) where bar_label can be None
    """
    bars = store.list_bars() if store is not None else []

    while True:
        if bars:
            print(f"  Saved bars:")
            for i, b in enumerate(bars, start=1):
                w = int(b["weight"]) if b["weight"] == int(b["weight"]) else b["weight"]
                print(f"    [{i}] {b['name']} ({w}#)")

        hint = f"1-{len(bars)} for saved bar, or " if bars else ""
        raw = input(f"Bar weight for {exercise_name} ({hint}default 45): ").strip()

        if not raw:
            return (45.0, None)

        # Check if it's a saved bar index
        if bars:
            try:
                idx = int(raw)
                if 1 <= idx <= len(bars):
                    b = bars[idx - 1]
                    return (b["weight"], b["name"])
            except ValueError:
                pass

        # Parse as a weight
        try:
            bar_weight = float(raw)
            if bar_weight <= 0:
                print("Bar weight must be greater than 0. Try again or press Enter for default (45).")
                continue
        except ValueError:
            print("Invalid input. Enter a number or press Enter for default (45).")
            continue

        label = input("Optional label for bar (e.g. 'C-70', blank to skip): ").strip()

        # Offer to save as a custom bar if it has a label and a non-standard weight
        if store is not None and label and bar_weight != 45.0:
            save_raw = input(f"Save '{label}' ({int(bar_weight) if bar_weight == int(bar_weight) else bar_weight}#) as a custom bar for future use? (y/n): ").strip().lower()
            if save_raw in ("y", "yes"):
                bar = store.save_bar(label, bar_weight)
                print(f"[Saved bar '{label}']")
                _print_note(link.push_bar(store, bar) if link is not None else "")

        return (bar_weight, label if label else None)


def prompt_lift_one_rm(label: str) -> int | None:
    """
    Prompt for a lift 1RM or set using parse_one_rm_string.

    Loops until:
      - user enters a valid 1RM/set string -> returns int
      - user enters blank                  -> returns None
    """
    while True:
        raw = input(
            f"{label} 1RM or set (e.g. '455' or '240 5' or '240x5', blank to skip): "
        )
        stripped = raw.strip()

        # User decided to skip this lift
        if not stripped:
            return None

        value = parse_one_rm_string(stripped)
        if value is not None:
            return value

        print(
            f"Could not parse input for {label!r}. "
            "Please try again, or leave blank to skip."
        )


def prompt_weighted_pullup_interactive() -> tuple[int | None, int | None]:
    """
    Interactive prompt for weighted pull-ups.

    - Asks for bodyweight (loops until valid int or blank)
    - If bodyweight given:
        Asks for WPU set using parse_weighted_pullup_string(), loops
        until valid, blank, or skip.

    Returns:
      (one_rep_max_total, bodyweight)

    Where:
      - one_rep_max_total can be None if user skips WPU
      - bodyweight can be None if user skips entirely
    """

    # --- Bodyweight prompt (loop until valid or blank) ---
    bodyweight: int | None = None
    while True:
        bw_raw = input(
            "Bodyweight for weighted pull-ups (lb, blank to skip WPU): "
        ).strip()

        if not bw_raw:
            # User skipped WPU entirely
            return None, None

        try:
            bodyweight = int(bw_raw)
            break
        except ValueError:
            print(
                "Invalid bodyweight. Please enter a whole number or leave blank to skip."
            )

    # --- WPU set prompt (loop until valid or blank) ---
    while True:
        wpu_raw = input(
            "Weighted pull-up set (additional weight and reps). Examples:\n"
            "  '35 4'   -> +35 lb for 4 reps\n"
            "  '35x4'   -> +35 lb for 4 reps\n"
            "  '45'     -> +45 lb for 1 rep\n"
            "  '0 4'    -> bodyweight-only for 4 reps\n"
            "  'bw 4'   -> bodyweight-only for 4 reps\n"
            "  'bwx4'   -> bodyweight-only for 4 reps\n"
            "Blank to skip WPU: "
        )

        stripped = wpu_raw.strip()
        if not stripped:
            # No WPU performance entered, but we know bodyweight
            return None, bodyweight

        one_rm = parse_weighted_pullup_string(bodyweight, stripped)
        if one_rm is not None:
            return one_rm, bodyweight

        print(
            "Could not parse weighted pull-up input. "
            "Please try again, or leave blank to skip."
        )


def prompt_one_rm() -> None:
    """
    Simple interactive 1RM prompt:

    - Asks for weight (lbs)
    - Asks for reps
    - Prints estimated 1RM (rounded to nearest lb)
    - Copies *number only* to clipboard
    """
    print("=== 1RM Estimator (Epley) ===")
    try:
        raw_weight = input("Enter weight lifted (in pounds): ").strip()
        raw_reps = input("Enter number of reps: ").strip()

        weight = float(raw_weight)
        reps = int(raw_reps)

        est = calculate_one_rm(weight, reps)
        print(f"\nEstimated 1RM: {est} lb")
        copy_to_clipboard(str(est))
    except ValueError as e:
        print(f"\nInvalid input: {e}")
    except KeyboardInterrupt:
        print("\n[Aborted by user]")


def _prompt_save_session(lifts: list[dict], store: SessionStore, default_name: str | None = None, link: ServerLink | None = None) -> None:
    """After generating a program, offer to save the lifts as a named session.

    If default_name is provided (e.g. the program title), it is pre-filled so
    the user can just press Enter to accept it.
    """
    if default_name:
        prompt = f"\nSave this session? Press Enter for '{default_name}', type a new name, or 'n' to skip: "
    else:
        prompt = "\nSave this session? Enter a name (or press Enter to skip): "

    raw = input(prompt).strip()
    if raw.lower() == "n":
        return
    name = raw or default_name
    if not name:
        return
    session = store.save_session(name, cast("list[dict[str, Any]]", lifts))
    action = "Updated" if "updated" in session else "Saved"
    print(f"[{action} session '{session['name']}' ({session['id']})]")
    _print_note(link.push_session(store, session) if link is not None else "")


def _print_note(note: str) -> None:
    if note:
        print(note)


def server_link(api_url_option: str | None, config: Config) -> ServerLink:
    """Link to the server from --api-url, TBCALC_API_URL or the config. No URL: local only."""
    url = resolve_api_url(api_url_option, config.api_url)
    return ServerLink(ApiClient(url) if url else None)


def run_sync(argv: list[str]) -> int:
    """tbcalc sync: upload local sessions and bars that are not on the server yet."""
    parser = argparse.ArgumentParser(
        prog="tbcalc sync",
        description="Upload saved sessions (Blocks) and custom bars that are not on the server yet.",
    )
    parser.add_argument("--api-url", help="Server URL (default: TBCALC_API_URL or api_url in the config)")
    parser.add_argument("--config", type=Path, help="Path to custom config YAML file")
    args = parser.parse_args(argv)

    config = load_config(args.config)
    url = resolve_api_url(args.api_url, config.api_url)
    if not url:
        print("No server URL. Set api_url in the config, TBCALC_API_URL, or --api-url.")
        return 2
    print(f"Syncing with {url}")
    try:
        report = sync(SessionStore(), ApiClient(url))
    except ApiUnreachable:
        print(f"Server not reachable at {url}. Nothing uploaded.")
        return 1
    except ApiError as err:  # sync() reports server errors itself; this is a backstop against a traceback
        print(f"Server error from {url}: {err.reason}")
        return 1
    for line in report.lines():
        print(line)
    return 0 if report.ok else 1


_ADJUSTMENT_PRESETS = [
    ("+2.5%",  2.5),
    ("+5%",    5.0),
    ("+10%",  10.0),
    ("-2.5%", -2.5),
    ("-5%",   -5.0),
    ("-10%", -10.0),
]


def _apply_lift_adjustment(lifts: list[dict], pct: float, exercise: str | None = None) -> list[dict]:
    """Return a new lifts list with one_rm values scaled by pct%.

    For WPU lifts (body_weight is set), the % is applied to the added-weight
    portion only (one_rm - body_weight), so the displayed working weights scale
    proportionally rather than being amplified by the bodyweight offset.

    For all other lifts the % is applied to the full one_rm.
    body_weight is never modified.
    """
    result = []
    for lift in lifts:
        l = dict(lift)
        if exercise is None or l["exercise"].lower() == exercise.lower():
            if l.get("one_rm") is not None:
                bw = l.get("body_weight")
                if bw is not None:
                    # WPU: scale only the added-weight portion
                    added = l["one_rm"] - bw
                    l["one_rm"] = bw + round(added * (1 + pct / 100))
                else:
                    l["one_rm"] = round(l["one_rm"] * (1 + pct / 100))
        result.append(l)
    return result


def _prompt_adjustment(lifts: list[dict]) -> list[dict]:
    """Offer preset or custom % adjustment to 1RM values, globally or per-exercise."""
    print("\nAdjust 1RMs:")
    labels = "  ".join(f"[{i}] {label}" for i, (label, _) in enumerate(_ADJUSTMENT_PRESETS, 1))
    print(f"  {labels}  [7] Custom")
    raw = input("Choice (Enter to skip): ").strip()
    if not raw:
        return lifts

    pct: float | None = None
    if raw.isdigit() and 1 <= int(raw) <= 6:
        pct = _ADJUSTMENT_PRESETS[int(raw) - 1][1]
    elif raw == "7":
        custom = input("Enter % (e.g. 7.5 or -3): ").strip()
        try:
            pct = float(custom)
        except ValueError:
            print("Invalid percentage; skipping adjustment.")
            return lifts
    else:
        try:
            pct = float(raw)
        except ValueError:
            print("Invalid choice; skipping adjustment.")
            return lifts

    # --- Scope ---
    exercises = [l["exercise"] for l in lifts]
    print("\nApply to:")
    print("  [Enter] All lifts")
    for i, ex in enumerate(exercises, 1):
        orm = lifts[i - 1].get("one_rm")
        print(f"  [{i}] {format_exercise_name(ex)} (1RM: {orm})")
    scope = input("Choice (Enter for all): ").strip()

    exercise: str | None = None
    if scope:
        try:
            idx = int(scope)
            if 1 <= idx <= len(exercises):
                exercise = exercises[idx - 1]
        except ValueError:
            for ex in exercises:
                if scope.lower() in ex.lower():
                    exercise = ex
                    break

    adjusted = _apply_lift_adjustment(lifts, pct, exercise)
    target = f"'{exercise}'" if exercise else "all lifts"
    print(f"[Applied {pct:+.4g}% to {target}]")
    return adjusted


def _print_sessions(sessions: list[dict]) -> None:
    if not sessions:
        print("  (no saved sessions)")
        return
    for i, s in enumerate(sessions, start=1):
        date = s.get("updated") or s["created"]
        print(f"  [{i}] {s['name']}  ({date})  id:{s['id']}")


def run_interactive() -> None:
    """
    Interactive mode when tbcalc is run with no CLI options.

    - Lets you pick a lift preset (Classic, Front-Squat Block, Zercher Block)
      or Custom (choose lifts per slot)

    - Asks for 1RMs/sets using the parse_one_rm_string logic
    - Handles WPU with bodyweight + set syntax
    - Builds args.lifts for build_program_markdown
    """
    print("Tactical Barbell Max Strength - Interactive Mode\n")

    store = SessionStore()
    link = server_link(None, load_config())

    # --- Offer to load a saved session ---
    lifts: list[dict] = []
    loaded_from_session = False
    loaded_session_name: str | None = None

    while True:
        sessions = store.list_sessions()
        if not sessions:
            break
        print("Saved sessions:")
        _print_sessions(sessions)
        load_raw = input("\nLoad a session (number/name), 'del <number/name>' to delete, or Enter to start fresh: ").strip()
        if not load_raw:
            break
        if load_raw.lower().startswith("del "):
            target = load_raw[4:].strip()
            victim = store.load_session(target)
            if victim:
                store.delete_session(victim["id"])
                print(f"[Deleted '{victim['name']}']")
            else:
                print(f"No session found for '{target}'.")
            # loop back to show updated list
        else:
            session = store.load_session(load_raw)
            if session:
                lifts = [dict(lift) for lift in session["lifts"]]
                loaded_from_session = True
                loaded_session_name = session["name"]
                print(f"[Loaded '{session['name']}']")
            else:
                print(f"No session found for '{load_raw}'; starting fresh.")
            break

    skip_save = False
    if loaded_from_session:
        mode = input("\nEdit, duplicate, or output? [e/d/o, default o]: ").strip().lower()
        if mode == "e":
            # --- Title (edit mode only) ---
            raw_title = input(f"\nProgram title (Enter for '{loaded_session_name}'): ").strip()
            title = raw_title if raw_title else loaded_session_name
            lifts = _review_and_edit_lifts(lifts, store=store, link=link)
        elif mode == "d":
            # --- Duplicate: adjust, edit flow, save as a new session ---
            default_dup_title = f"Copy of {loaded_session_name}"
            raw_title = input(f"\nProgram title (Enter for '{default_dup_title}'): ").strip()
            title = raw_title if raw_title else default_dup_title
            lifts = _prompt_adjustment(lifts)
            lifts = _review_and_edit_lifts(lifts, store=store, link=link)
        else:
            title = loaded_session_name
            skip_save = True
    else:
        # --- Title ---
        raw_title = input("\nProgram title (leave blank for default): ").strip()
        if raw_title:
            title = raw_title
        else:
            title = f"Tactical Barbell Max Strength: {datetime.date.today():%Y-%m-%d}"
        lifts = []

        # --- Lift preset selection ---
        custom_choice = str(len(LIFT_PRESETS) + 1)
        choices = [str(i) for i in range(1, len(LIFT_PRESETS) + 2)]
        print("\nSelect lift preset:")
        for i, preset in enumerate(LIFT_PRESETS, start=1):
            names = " / ".join(format_exercise_name(ex) for ex in preset.exercises)
            print(f"  [{i}] {preset.name}: {names} / Weighted Pull-Up")
        print(f"  [{custom_choice}] Custom: choose lifts manually")
        preset_choice = input(f"Lift preset [{'/'.join(choices)}, default 1]: ").strip()
        if preset_choice not in choices:
            preset_choice = "1"

        # ---------- Lift presets: quick combos ----------
        if preset_choice != custom_choice:
            for ex_name in LIFT_PRESETS[int(preset_choice) - 1].exercises:
                one_rm, bar_weight, bar_label = _prompt_for_exercise_1rm(ex_name, store=store, link=link)
                if one_rm is not None:
                    lifts.append({"exercise": ex_name, "one_rm": one_rm, "body_weight": None, "bar_weight": bar_weight, "bar_label": bar_label})

        # ---------- Custom: choose a lift per slot ----------
        else:
            for slot in INTERACTIVE_LIFT_SLOTS:
                slot_name = slot["name"]
                options = slot["options"]

                print(f"\n{slot_name}:")
                for idx, opt in enumerate(options, start=1):
                    print(f"  [{idx}] {format_exercise_name(opt['exercise_name'])}")
                print("  [s] Skip this slot")

                while True:
                    choice = input("Select option: ").strip().lower()
                    if choice in ("s", ""):
                        break
                    try:
                        idx = int(choice)
                    except ValueError:
                        print("Invalid choice. Enter a number or 's' to skip.")
                        continue

                    if not (1 <= idx <= len(options)):
                        print("Invalid option number. Try again.")
                        continue

                    selected = options[idx - 1]
                    ex_name = selected["exercise_name"]
                    prompt_text = selected["prompt"]
                    one_rm = prompt_lift_one_rm(prompt_text)
                    if one_rm is None:
                        print("No valid 1RM entered; skipping this lift.")
                        break

                    bar_weight, bar_label = prompt_bar_weight(ex_name, store=store, link=link)
                    lifts.append({"exercise": ex_name, "one_rm": one_rm, "body_weight": None, "bar_weight": bar_weight, "bar_label": bar_label})
                    break  # only one selection per slot

        # ---------- Weighted pull-up (common to every lift preset) ----------
        weighted_pullup_entry: dict | None = None

        bw_raw = input(
            "\nBodyweight for weighted pull-ups (lb, blank to skip WPU): "
        ).strip()
        if bw_raw:
            try:
                bodyweight = int(bw_raw)
            except ValueError:
                print("Could not parse bodyweight; skipping weighted pull-ups.")
                bodyweight = None
            if bodyweight is not None:
                while True:
                    wpu_raw = input(
                        "Weighted pull-up set (e.g. '35 4', '35x4', 'bw 4', 'bw x 4', blank to skip): "
                    ).strip()
                    if not wpu_raw:
                        break
                    est = parse_weighted_pullup_string(bodyweight, wpu_raw)
                    if est is None:
                        print(
                            "Could not parse that set. Try again (or press Enter to skip)."
                        )
                        continue
                    weighted_pullup_entry = {
                        "one_rm": est,
                        "body_weight": bodyweight,
                    }
                    break

        if weighted_pullup_entry is not None:
            lifts.append({
                "exercise": "weighted pullup",
                "one_rm": weighted_pullup_entry["one_rm"],
                "body_weight": weighted_pullup_entry["body_weight"],
                "bar_weight": 45.0,
            })

        # ---------- Extra exercises (custom only) ----------
        if preset_choice == custom_choice:
            add_extra = input("\nWould you like to add extra exercises? (y/n, default n): ").strip().lower()

            if add_extra in ("y", "yes"):
                available = list(MAX_STRENGTH.lifts)

                while True:
                    print("\nAvailable exercises:")
                    for idx, ex_name in enumerate(available, start=1):
                        print(f"  [{idx}] {format_exercise_name(ex_name)}")

                    while True:
                        choice = input("Select exercise number: ").strip()
                        try:
                            idx = int(choice)
                        except ValueError:
                            print("Invalid choice. Enter a number.")
                            continue

                        if not (1 <= idx <= len(available)):
                            print("Invalid option number. Try again.")
                            continue

                        ex_name = available[idx - 1]

                        if ex_name == "weighted pullup":
                            wpu_1rm, bodyweight = prompt_weighted_pullup_interactive()
                            if wpu_1rm is None:
                                print("No valid weighted pull-up data entered; skipping this exercise.")
                                break
                            lifts.append({"exercise": ex_name, "one_rm": wpu_1rm, "body_weight": bodyweight, "bar_weight": 45.0})
                            print(f"Added {format_exercise_name(ex_name)} to your program.")
                            break

                        one_rm, bar_weight, bar_label = _prompt_for_exercise_1rm(ex_name, store=store, link=link)
                        if one_rm is None:
                            print("No valid 1RM entered; skipping this exercise.")
                            break

                        lifts.append({"exercise": ex_name, "one_rm": one_rm, "body_weight": None, "bar_weight": bar_weight, "bar_label": bar_label})
                        print(f"Added {format_exercise_name(ex_name)} to your program.")
                        break

                    add_another = input("\nAdd another exercise? (y/n, default n): ").strip().lower()
                    if add_another not in ("y", "yes"):
                        break

        # ---------- Review & edit all lifts before generating output ----------
        lifts = _review_and_edit_lifts(lifts, store=store, link=link)

    # ---------- Week selection ----------
    week_input = input("\nWeek (1–6 or 'all', default 'all'): ").strip().lower()
    if not week_input:
        week = "all"
    else:
        week = week_input

    # ---------- Output mode ----------
    out_mode = input("Output: [t]ext, [p]df, [b]oth (default b): ").strip().lower()
    if out_mode not in ("t", "p", "b"):
        out_mode = "b"

    # Build an argparse-like Namespace so we can reuse existing functions
    args = argparse.Namespace(
        week=week,
        lifts=lifts,
        onerm=None,
        title=title,
        pdf=None,
    )

    # ---------- Text output ----------
    screen_body = build_program_markdown(args, for_pdf=False)
    screen_output = f"# {title}\n\n{screen_body}"

    if out_mode in ("t", "b"):
        print(screen_output)
        print()
        print()
        copy_to_clipboard(screen_output)

    # ---------- PDF output ----------
    if out_mode in ("p", "b"):
        pdf_path = default_pdf_path(title)
        save_program_pdf(program_from_args(args), pdf_path, args.title, load_config().formatting)
        print(f"\n[PDF saved to: {pdf_path}]")

    # ---------- Save session ----------
    if not skip_save:
        _prompt_save_session(lifts, store, default_name=title, link=link)


# -------------------------------------------------------------------
# Main CLI entry point
# -------------------------------------------------------------------


def main() -> None:
    # Subcommand: tbcalc sync
    if sys.argv[1:2] == ["sync"]:
        sys.exit(run_sync(sys.argv[2:]))
    # Subcommand: tbcalc serve (imported here, so the other commands start without loading FastAPI and uvicorn)
    if sys.argv[1:2] == ["serve"]:
        from tbweightcalc.serve import run_serve

        sys.exit(run_serve(sys.argv[2:]))

    parser = argparse.ArgumentParser(
        description="Calculates Tactical Barbell weight progression for getting swole."
    )

    parser.add_argument(
        "-w",
        "--week",
        help='Enter week to print out for each exercise selected: 1-6 or "all"',
        type=str,
        nargs="?",
        const="all",
    )

    parser.add_argument("-sq", "--squat", help="Enter 1RM for Squat (e.g. 455 or 455.5)", type=float)

    parser.add_argument("-fsq", "--front-squat", help="Enter 1RM for Front Squat (e.g. 355 or 355.5)", type=float, dest="front_squat")

    parser.add_argument("-zsq", "--zercher-squat", help="Enter 1RM for Zercher Squat (e.g. 315 or 315.5)", type=float, dest="zercher_squat")

    parser.add_argument("-bp", "--bench", help="Enter 1RM for Bench Press (e.g. 250 or 250.5)", type=float)

    parser.add_argument("-ohp", "--overhead-press", help="Enter 1RM for Overhead Press (e.g. 185 or 185.5)", type=float, dest="overhead_press")

    parser.add_argument("-dl", "--deadlift", help="Enter 1RM for Deadlift (e.g. 500 or 500.5)", type=float)

    parser.add_argument("-zdl", "--zercher-deadlift", help="Enter 1RM for Zercher Deadlift (e.g. 405 or 405.5)", type=float, dest="zercher_deadlift")

    parser.add_argument("-tbdl", "--trap-bar-deadlift", help="Enter 1RM for Trap Bar Deadlift (e.g. 550 or 550.5)", type=float, dest="trap_bar_deadlift")

    parser.add_argument(
        "-wpu",
        "--weighted-pullup",
        help='Enter 1RM for Weighted Pull Up followed by bodyweight: "-wpu 245 200"',
        type=int,
        nargs=2,
    )

    parser.add_argument(
        "-1rm",
        "--onerepmax",
        help="Estimate 1RM: with args 'weight reps' or interactively with no args",
        type=int,
        nargs="*",
        dest="onerm",
    )

    parser.add_argument(
        "--title",
        help="Optional title for the program/PDF; if omitted, a default is used",
    )

    parser.add_argument(
        "--pdf",
        help="Optional explicit path for the PDF output; defaults to ~/Downloads/<title>.pdf",
    )

    parser.add_argument(
        "--config",
        help="Path to custom config YAML file (defaults to ~/.config/tbcalc/config.yaml)",
        type=Path,
    )

    parser.add_argument(
        "--api-url",
        help="Server URL for saved sessions and bars (default: TBCALC_API_URL or api_url in the config). "
        "Run 'tbcalc sync' to upload what is saved on this computer only",
    )

    session_group = parser.add_argument_group("session management")
    session_group.add_argument(
        "--list-sessions",
        action="store_true",
        help="List all saved sessions and exit",
    )
    session_group.add_argument(
        "--load-session",
        metavar="NAME",
        help="Load a saved session by name, number, or id and generate the program",
    )
    session_group.add_argument(
        "--delete-session",
        metavar="NAME",
        help="Delete a saved session by name, number, or id and exit",
    )
    session_group.add_argument(
        "--save-session",
        metavar="NAME",
        help="Save the current lifts as a named session after generating",
    )

    bar_group = parser.add_argument_group("custom bar management")
    bar_group.add_argument(
        "--list-bars",
        action="store_true",
        help="List all saved custom bars and exit",
    )
    bar_group.add_argument(
        "--save-bar",
        nargs=2,
        metavar=("NAME", "WEIGHT"),
        help='Save a custom bar by name and weight, e.g. --save-bar "Trap Bar" 60',
    )
    bar_group.add_argument(
        "--delete-bar",
        metavar="NAME",
        help="Delete a saved custom bar by name and exit",
    )

    # No arguments at all -> full TUI mode
    if len(sys.argv) == 1:
        from tbweightcalc.tui import run_tui
        run_tui()
        return

    args = parser.parse_args()

    # Load config
    config = load_config(args.config if hasattr(args, 'config') and args.config else None)

    store = SessionStore()

    # --- Bar management commands (exit after) ---
    if args.list_bars:
        bars = store.list_bars()
        if not bars:
            print("No saved custom bars.")
        else:
            print("Saved custom bars:")
            for b in bars:
                w = int(b["weight"]) if b["weight"] == int(b["weight"]) else b["weight"]
                print(f"  {b['name']} ({w}#)")
        return

    if args.save_bar:
        name, weight_str = args.save_bar
        try:
            weight = float(weight_str)
        except ValueError:
            print(f"Invalid weight '{weight_str}'. Must be a number.")
            return
        bar = store.save_bar(name, weight)
        w = int(weight) if weight == int(weight) else weight
        print(f"[Saved bar '{name}' ({w}#)]")
        _print_note(server_link(args.api_url, config).push_bar(store, bar))
        return

    if args.delete_bar:
        if store.delete_bar(args.delete_bar):
            print(f"Deleted bar '{args.delete_bar}'.")
        else:
            print(f"No bar found named '{args.delete_bar}'.")
        return

    # --- Session management commands (exit after) ---
    if args.list_sessions:
        sessions = store.list_sessions()
        if not sessions:
            print("No saved sessions.")
        else:
            print("Saved sessions:")
            _print_sessions(sessions)
        return

    if args.delete_session:
        if store.delete_session(args.delete_session):
            print(f"Deleted session '{args.delete_session}'.")
        else:
            print(f"No session found for '{args.delete_session}'.")
        return

    # --- Load session lifts ---
    if args.load_session:
        session = store.load_session(args.load_session)
        if session is None:
            print(f"No session found for '{args.load_session}'.")
            return
        args.lifts = session["lifts"]
        print(f"[Loaded session '{session['name']}']")

    # If 1RM calculator flag is used, handle it first and exit
    if args.onerm is not None:
        if len(args.onerm) == 0:
            # No args -> interactive 1RM calculator
            prompt_one_rm()
            return
        elif len(args.onerm) == 2:
            weight, reps = args.onerm
            est = calculate_one_rm(weight, reps)
            print(f"Estimated 1RM: {est} lb")
            copy_to_clipboard(str(est))
            return
        else:
            print(
                "Error: --onerepmax expects either no arguments or exactly two (weight reps)."
            )
            return

    # Decide title
    if args.title:
        title = args.title
    else:
        title = f"Tactical Barbell Max Strength: {datetime.date.today():%Y-%m-%d}"

    screen_formatter = PlainFormatter(formatting_config=config.formatting)

    # 1) Build plain text for screen (with visible ---)
    screen_body = build_program_markdown(
        args, for_pdf=False, formatter=screen_formatter, config=config
    )
    screen_output = f"{screen_formatter.heading(title, level=1)}\n\n{screen_body}"

    # Print to stdout
    print(screen_output)

    # 2) Copy to clipboard (best-effort; works when run on macOS host)
    if config.output.copy_to_clipboard:
        copy_to_clipboard(screen_output)

    # 3) Determine PDF path:
    #   - If user passed --pdf, honor that
    #   - Otherwise, default to ~/Downloads/<title>.pdf
    if args.pdf:
        pdf_path = Path(os.path.expanduser(args.pdf))
    else:
        pdf_path = default_pdf_path(title)

    # Generate the PDF (Typst, bundled font)
    save_program_pdf(program_from_args(args), pdf_path, title, config.formatting)

    # Echo where the PDF went
    print(f"\n[PDF saved to: {pdf_path}]")

    # 4) Save session if requested
    if args.save_session:
        lifts_list = _lifts_from_args(args)
        if lifts_list:
            session = store.save_session(args.save_session, lifts_list)
            action = "Updated" if "updated" in session else "Saved"
            print(f"[{action} session '{session['name']}' ({session['id']})]")
            _print_note(server_link(args.api_url, config).push_session(store, session))


if __name__ == "__main__":
    main()
