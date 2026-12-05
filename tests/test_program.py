"""Lift headings and bar lines, through the core seam (build_program + render)."""

from tbweightcalc.core import LiftInput, build_program, render


def _render(exercise: str, one_rm: int, bar_weight: float = 45.0, bar_label: str | None = None,
            week: int | None = 1) -> str:
    lift = LiftInput(exercise, one_rm, bar_weight=bar_weight, bar_label=bar_label)
    weeks = [week] if week is not None else None
    return render(build_program([lift], weeks=weeks), "plain")


def _heading(output: str) -> str:
    """The lift heading follows the week heading and a blank line."""
    return output.split("\n")[2]


class TestLiftHeadingBarWeight:
    def test_standard_bar_weight_not_shown(self):
        assert _heading(_render("squat", 455)) == "SQUAT"

    def test_custom_bar_weight_no_label_shown_in_title(self):
        output = _render("squat", 455, bar_weight=35.0)

        assert _heading(output) == "SQUAT (35 lbs bar)"
        assert "35.0" not in output

    def test_custom_bar_weight_with_multiple_exercises(self):
        assert _heading(_render("deadlift", 500)) == "DEADLIFT"
        assert _heading(_render("overhead press", 185, bar_weight=15.0)) == "OVERHEAD PRESS (15 lbs bar)"

    def test_custom_bar_weight_all_weeks(self):
        output = _render("bench press", 315, bar_weight=55.0, week=None)

        assert output.count("BENCH PRESS (55 lbs bar)") == 6


class TestLiftHeadingBarLabel:
    def test_bar_label_with_custom_weight_in_title(self):
        assert _heading(_render("zercher squat", 300, 25.0, "Axle Bar")) == "ZERCHER SQUAT (Axle Bar - 25 lbs)"

    def test_bar_label_with_standard_weight_in_title(self):
        assert _heading(_render("squat", 455, 45.0, "Safety Squat Bar")) == "SQUAT (Safety Squat Bar)"

    def test_bar_label_trap_bar_deadlift(self):
        assert _heading(_render("deadlift", 380, 60.0, "Trap Bar")) == "DEADLIFT (Trap Bar - 60 lbs)"

    def test_bar_label_and_custom_weight_both_shown(self):
        assert _heading(_render("squat", 315, 55.0, "Safety Squat Bar")) == "SQUAT (Safety Squat Bar - 55 lbs)"

    def test_bar_label_overrides_weight_only_display(self):
        with_label = _render("squat", 455, 35.0, "Buffalo Bar")
        without_label = _render("squat", 455, 35.0)

        assert _heading(with_label) == "SQUAT (Buffalo Bar - 35 lbs)"
        assert _heading(without_label) == "SQUAT (35 lbs bar)"
        assert "35 lbs bar" not in with_label

    def test_bar_only_sets_say_bar_not_the_label(self):
        output = _render("zercher squat", 300, 25.0, "Axle Bar")

        bar_only = [line for line in output.split("\n") if "2 x 5" in line]
        assert bar_only == ["• 2 x 5 - 25 lbs - Bar"]
