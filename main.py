#! python3

import argparse
import datetime
from dataclasses import asdict

import pyperclip
import reportlab

from exercise_cluster import ExerciseCluster
from exercise_set import ExerciseSet

TEMPLATE_FILE = "output.html"
FILENAME = "test.pdf"

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, XPreformatted)
from reportlab.platypus.flowables import BalancedColumns
from reportlab.platypus.frames import ShowBoundaryValue
from reportlab.rl_config import defaultPageSize

################
# PDF SETTINGS #
################


def print_exercise(exercise, oneRepMax, week="all", body_weight=None) -> str:

    c = []
    s = ""
    output = []

    if week == None:
        week = "all"

    if week == "all":
        for i in range(6):
            c.append(
                ExerciseCluster(
                    week=(i + 1),
                    exercise=exercise,
                    oneRepMax=oneRepMax,
                    body_weight=body_weight,
                )
            )
    elif int(week) > 0 and int(week) <= 6:
        c.append(
            ExerciseCluster(
                week=int(week),
                exercise=exercise,
                oneRepMax=oneRepMax,
                body_weight=body_weight,
            )
        )

    output.append("###  " + exercise.upper() + " ###")

    output.append("")
    output.append("")

    if body_weight:
        s += "1RM: %d# @ BW of %d#" % ((oneRepMax - body_weight), body_weight)
    else:
        s += "1RM: %s#" % oneRepMax

    output.append("")
    output.append("")

    # Print clusters array.
    l = []
    for x in c:
        l.append(str(x))

    output += l
    output.append("")

    return "\n".join(output)


#################
# PROGRAM LOGIC #
#################

# Interface: weights.py --squat 400 --bench 200 --deadlift 300 --wpu 245 --bodyweight 190

parser = argparse.ArgumentParser(
    description="Calculates Tactical Barbell weight progression for getting swole."
)

# Define program flags.
parser.add_argument(
    "-t",
    "--title",
    help="Enter title for document. Ex: Tactical Barbell: 2022-01",
    type=str,
)

parser.add_argument(
    "-w",
    "--week",
    help='Enter week to print out for each exercise selected: 1-6 or "all"',
    type=str,
    nargs="?",
    const="all",
)

parser.add_argument("-sq", "--squat", help="Enter 1RM for Squat", type=int)

parser.add_argument("-bp", "--benchpress", help="Enter 1RM for Bench Press", type=int)

parser.add_argument("-dl", "--deadlift", help="Enter 1RM for Deadlift", type=int)

parser.add_argument(
    "-wpu",
    "--weighted-pullup",
    help='Enter 1RM for Weighted Pull Up followed by bodyweight: "-wpu 245 200"',
    type=int,
    nargs=2,
)

parser.add_argument("-pdf", "--pdf", help="Generates a PDF", action="store_true")


def generate_text_output(args, pdf: bool = False) -> tuple[str, dict]:
    output = []
    data = {}

    # If no arguments are supplied to command line, print help screen.
    if not any(vars(args).values()):
        parser.print_help()

    # Print exercise if flag is provided.
    if args.title:
        title = f"{args.title}"

        data["title"] = title
        output.append(title)
        output.append("")
        output.append("")

    if args.squat:
        out = print_exercise(exercise="squat", oneRepMax=args.squat, week=args.week)
        output.append(out)
        data["sq"] = out
    if args.benchpress:
        out = print_exercise(
            exercise="bench press", oneRepMax=args.benchpress, week=args.week
        )
        output.append(out)
        data["bp"] = out
    if args.deadlift:
        out = print_exercise(
            exercise="deadlift", oneRepMax=args.deadlift, week=args.week
        )
        data["dl"] = out
        output.append(out)
    if args.weighted_pullup:
        out = print_exercise(
            exercise="weighted pullup",
            oneRepMax=args.weighted_pullup[0],
            body_weight=args.weighted_pullup[1],
            week=args.week,
        )
        data["wpu"] = out
        output.append(out)

    # Print current date at bottom.
    output.append("")
    output.append("")

    d = datetime.datetime.now().strftime("%x")
    output.append(d)

    return ("\n".join(output), data)


def calculate_cycle(cycle_number: int, oneRepMax: dict, week: int = None) -> dict:
    """
    Returns all data as dict of values.
    """
    output = {}

    weeks = [week] if (week and 1 <= week <= 6) else list(range(1, 7))
    exercises = [
        ExerciseCluster.SQUAT,
        ExerciseCluster.BENCHPRESS,
        ExerciseCluster.DEADLIFT,
        ExerciseCluster.WPU,
    ]

    WPU_MAX = 0
    WPU_BW = 1

    cycle_num = f"{cycle_number:02}"
    year = datetime.datetime.today().year
    output["title"] = f"Tactical Barbell - {year}-{cycle_num}"
    output["cycle"] = cycle_num
    output["oneRepMaxes"] = oneRepMax
    output["year"] = year
    output["date_created"] = datetime.datetime.today().strftime("%m/%d/%Y")

    for week in weeks:
        week_output = []
        for exercise in exercises:
            if exercise == ExerciseCluster.WPU:
                ec = ExerciseCluster(
                    week=week,
                    exercise=exercise,
                    body_weight=oneRepMax[exercise][WPU_MAX],
                    oneRepMax=oneRepMax[exercise][WPU_BW],
                )
            else:
                ec = ExerciseCluster(
                    week=week, exercise=exercise, oneRepMax=oneRepMax[exercise]
                )
            week_output.append(ec.asdict())

        output[week] = week_output

    return output


def generate_pdf(values: dict) -> None:
    margin = 0.5 * inch
    title = data["title"] or "Tactical Barbell"
    author = "Zach Banks"
    doc = SimpleDocTemplate(
        f"{title}.pdf",
        pagesize=letter,
        topMargin=margin,
        bottomMargin=margin,
        leftMargin=margin,
        rightMargin=margin,
        showBoundary=0,
        allowSplitting=0,  # Don't split flowables across frames.
        title=title,
        author=author,
    )
    styles = getSampleStyleSheet()
    PAGE_WIDTH, PAGE_HEIGHT = defaultPageSize

    flowables = []
    spacer = Spacer(0, 20)

    flowables.append(Paragraph(values["title"], style=styles["Title"]))

    for k, v in values.items():
        flowables.append(XPreformatted(v, style=styles["Code"]))
        flowables.append(spacer)

    # 8 Hour Schedules
    flowables.append(PageBreak())

    doc.build(flowables)


if __name__ == "__main__":
    args = parser.parse_args()

    # if args.pdf:
    #     pdf = True
    # else:
    #     pdf = False

    # output, data = generate_text_output(args, pdf=pdf)

    # if pdf:
    #     generate_pdf(output, data)

    from pprint import pprint as pp

    # pp(data)
    # pyperclip.copy(output)

    orm = {
        ExerciseCluster.SQUAT: 300,
        ExerciseCluster.BENCHPRESS: 205,
        ExerciseCluster.DEADLIFT: 300,
        ExerciseCluster.WPU: (245, 190),
    }
    pp(calculate_cycle(1, orm, week=2))
