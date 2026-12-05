"""Parse 1RM input: plain values, weight x reps, math expressions, weighted pull-ups."""

from __future__ import annotations

import re

from ..onerm import calculate_one_rm


def evaluate_weight_expression(base_weight: float, expression: str) -> float:
    """
    Evaluate a simple math expression applied to a base weight.

    Supports:
      '+ 10%'       -> base_weight + (base_weight * 0.10)
      '- 5%'        -> base_weight - (base_weight * 0.05)
      '+ 20'        -> base_weight + 20
      '+ 20 lbs'    -> base_weight + 20
      '- 10 lb'     -> base_weight - 10

    Returns the calculated weight as a float.
    Raises ValueError if the expression cannot be parsed.
    """
    expr = expression.strip()

    # Match pattern: operator (+ or -), number, optional % or lbs
    match = re.match(r'^([+\-])\s*(\d+(?:\.\d+)?)\s*(%|lbs?)?$', expr, re.IGNORECASE)
    if not match:
        raise ValueError(f"Invalid expression: {expression}")

    operator = match.group(1)
    value = float(match.group(2))
    unit = match.group(3)

    if unit and unit.strip().lower().startswith('%'):
        # Percentage calculation
        adjustment = base_weight * (value / 100.0)
    else:
        # Absolute value (lbs or no unit means lbs)
        adjustment = value

    if operator == '+':
        return base_weight + adjustment
    else:  # operator == '-'
        return base_weight - adjustment


def parse_one_rm_string(raw: str) -> int | None:
    """
    Parse generic 1RM input string.

    Accepts:
      - '' or whitespace              -> None
      - '455' or '255.6'              -> 455 or 256 (rounded to nearest int)
      - '240 5' or '240.5 5'          -> estimate 1RM from weight x reps (rounded)
      - '240x5', '240 x5',
        '240x 5', '240 x 5'           -> same as above
      - '240 + 10%'                   -> 240 + 10% of 240 = 264
      - '240 - 5%'                    -> 240 - 5% of 240 = 228
      - '240 + 20' or '240 + 20 lbs'  -> 240 + 20 = 260
      - '240 - 10' or '240 - 10 lb'   -> 240 - 10 = 230
    """
    raw = raw.strip()
    if not raw:
        return None

    # Math expressions: '240 + 10%', '240-5%', '240 + 20', '240 - 10 lbs', etc.
    expr_match = re.match(
        r'^(\d+(?:\.\d+)?)\s*([+\-]\s*\d+(?:\.\d+)?\s*(?:%|lbs?)?)$',
        raw,
        re.IGNORECASE,
    )
    if expr_match:
        base = float(expr_match.group(1))
        expression = expr_match.group(2)
        try:
            result = evaluate_weight_expression(base, expression)
            return round(result)
        except ValueError:
            return None

    # '240x5' / '240.5x5' / '240 x5' / '240x 5' / '240 x 5'
    m = re.match(r"^(\d+(?:\.\d+)?)\s*[xX]\s*(\d+)$", raw)
    if m:
        weight = float(m.group(1))
        reps = int(m.group(2))
        return calculate_one_rm(weight, reps)

    parts = raw.split()

    # '240 5' or '240.5 5'
    if len(parts) == 2:
        try:
            weight = float(parts[0])
            reps = int(parts[1])
            return calculate_one_rm(weight, reps)
        except ValueError:
            return None

    # Single number '455' or '255.6' -> literal 1RM (rounded)
    if len(parts) == 1:
        try:
            return round(float(parts[0]))
        except ValueError:
            return None

    return None


def parse_weighted_pullup_string(bodyweight: int, raw: str) -> int | None:
    """
    Parse weighted pull-up input given a bodyweight.

    bodyweight: integer body weight in lb.

    raw: one of:
      - '' or whitespace                -> returns None
      - '35 4' or '35.5 4'              -> +35 or +35.5 lb for 4 reps
      - '35x4', '35 x4',
        '35x 4', '35 x 4'               -> +35 lb for 4 reps
      - '0 4'                           -> bodyweight-only for 4 reps
      - 'bw'                            -> bodyweight-only for 1 rep
      - 'bwx4', 'bw x4', 'bw x 4',
        'bw 4'                          -> bodyweight-only for 4 reps
      - '45' or '45.5'                  -> +45 or +45.5 lb for 1 rep

    Returns:
      - total 1RM (bodyweight + added) as an int (rounded)
      - None if input is blank or invalid
    """
    raw = raw.strip()
    if not raw:
        return None

    lower = raw.lower()

    added: float
    reps: int

    # --- BW-only shorthands ---
    if lower == "bw":
        added = 0
        reps = 1
    else:
        # "bwx4", "bw x4", "bw x 4", "bw 4"
        m_bw = re.match(r"^bw\s*[xX]?\s*(\d+)$", lower)
        if m_bw:
            added = 0
            reps = int(m_bw.group(1))
        else:
            # --- Numeric styles ---

            # '35x4', '35.5x4', '35 x4', '35x 4', '35 x 4'
            m = re.match(r"^(\d+(?:\.\d+)?)\s*[xX]\s*(\d+)$", raw)
            if m:
                added = float(m.group(1))
                reps = int(m.group(2))
            else:
                parts = raw.split()

                # '35 4' or '35.5 4' style
                if len(parts) == 2:
                    try:
                        added = float(parts[0])
                        reps = int(parts[1])
                    except ValueError:
                        return None

                # Single number '45' or '45.5' -> +45 lb for 1 rep
                elif len(parts) == 1:
                    try:
                        added = float(parts[0])
                        reps = 1
                    except ValueError:
                        return None
                else:
                    return None

    total_weight = bodyweight + added
    return calculate_one_rm(total_weight, reps)
