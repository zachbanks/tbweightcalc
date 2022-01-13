#! python3

from exercise_set import ExerciseSet
from exercise_cluster import ExerciseCluster


import argparse
import datetime
import pyperclip

from xhtml2pdf import pisa  

TEMPLATE_FILE = "output.html"
FILENAME = "test.pdf"

################
# PDF SETTINGS #
################

def generate_pdf(file, output):
  # Reading our template
    source_html = open(file, "r")
    content = source_html.read() # the HTML to convert
    source_html.close() # close template file

    html_to_pdf(content, output)

def html_to_pdf(content, output):
    """
    Generate a pdf using a string content

    Parameters
    ----------
    content : str
        content to write in the pdf file
    output  : str
        name of the file to create
    """
    # Open file to write
    result_file = open(output, "w+b") # w+b to write in binary mode.

    # convert HTML to PDF
    pisa_status = pisa.CreatePDF(
            content,                   # the HTML to convert
            dest=result_file           # file handle to recieve result
    )           

    # close output file
    result_file.close()

    result = pisa_status.err

    if not result:
        print("Successfully created PDF")
    else:
        print("Error: unable to create the PDF")    

    # return False on success and True on errors
    return result



def print_exercise(exercise, oneRepMax, week='all', body_weight=None):

    c = []
    s = ''

    if week == None:
        week = 'all'

    if week == 'all':
        for i in range(6):
            c.append(ExerciseCluster(week = (i+1), exercise = exercise, oneRepMax = oneRepMax, body_weight = body_weight))
    elif int(week) > 0 and int(week) <= 6:
        c.append(ExerciseCluster(week = int(week), exercise = exercise, oneRepMax = oneRepMax, body_weight = body_weight))

    

    # TODO: Figure out why it won't copy to clipboard but it will print.
    s += str(f"=== {exercise.upper()} ===")
    print(s)
    s += '\n'

    if body_weight:
        s += '1RM: %d# @ BW of %d#' % ((oneRepMax - body_weight), body_weight)
    else:
        s = '1RM: %s#' % oneRepMax
    print(s)
    print()

    s += '\n\n'

    # Print clusters array.
    l = []
    for x in c:
        l.append(str(x))
        print(x)

    s += '\n'.join(l)
    
    return s



#################
# PROGRAM LOGIC #
#################

# Interface: weights.py --squat 400 --bench 200 --deadlift 300 --wpu 245 --bodyweight 190

parser = argparse.ArgumentParser(description = 'Calculates Tactical Barbell weight progression for getting swole.')

# Define program flags.
parser.add_argument('-t', '--title', help='Enter title for document. Ex: Tactical Barbell: 2022-01', type=str)

parser.add_argument('-w', '--week',
    help='Enter week to print out for each exercise selected: 1-6 or "all"',
    type=str,
    nargs='?',
    const='all')

parser.add_argument('-sq', '--squat',
    help='Enter 1RM for Squat',
    type=int)

parser.add_argument('-bp', '--bench',
    help='Enter 1RM for Bench Press',
    type=int)

parser.add_argument('-dl', '--deadlift',
    help='Enter 1RM for Deadlift',
    type=int)

parser.add_argument('-wpu', '--weighted-pullup',
    help='Enter 1RM for Weighted Pull Up followed by bodyweight: "-wpu 245 200"',
    type=int,
    nargs=2)

parser.add_argument('-pdf', '--pdf', help='Generates a PDF', action = 'store_true')


args = parser.parse_args()
output = ''

# If no arguments are supplied to command line, print help screen.
if not any(vars(args).values()):
    parser.print_help()

# Print exercise if flag is provided.
if args.title:
    output += ' %s ***' % args.title
    print(output)
    print()
    print()
    output += '\n' * 2
if args.squat:
    output += print_exercise(exercise = "squat", oneRepMax = args.squat, week = args.week)
if args.bench:
    output += print_exercise(exercise = "bench press", oneRepMax = args.bench, week = args.week)
if args.deadlift:
    output += print_exercise(exercise = "deadlift", oneRepMax = args.deadlift, week = args.week)
if args.weighted_pullup:
    output += print_exercise(exercise = "weighted pullup", oneRepMax = args.weighted_pullup[0], body_weight = args.weighted_pullup[1], week = args.week)
if args.pdf:
    generate_pdf(TEMPLATE_FILE,FILENAME)

# Print current date at bottom.
print()
print()
output += '\n' * 2

d = datetime.datetime.now().strftime('%x')
output += d
print(d)

pyperclip.copy(output)
