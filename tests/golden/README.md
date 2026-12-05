# Golden fixtures

The golden fixtures freeze the program output of the current code. The test
`tests/test_golden_fixtures.py` renders every recorded case again and fails on
any difference: a weight, a plate breakdown, a heading, a blank line.

They exist to protect the refactor and the API work (spec #2). Code that
reorganizes the program logic must keep every fixture green.

## What is recorded

`scripts/generate_golden_fixtures.py` defines the case matrix. Each fixture
file holds a `source` block (package version and git commit) and a list of
cases. Each case stores its own `input` and the exact `output`.

| File | Cases |
|---|---|
| `barbell-<lift>.json` | One file per barbell lift. All weeks, plain text. 1RM 45-700 lb in 5 lb steps with 45, 35 and 25 lb bars, plus 1RMs that are not multiples of 5 (rounding). |
| `single-weeks.json` | Every barbell lift, each week 1-6 on its own, 1RM 50-700 lb in 50 lb steps. |
| `markdown.json` | Every barbell lift in the PDF Markdown format (page breaks, bold top set). |
| `weighted-pullup.json` | Bodyweights 150-250 lb, added weight 0-200 lb; single weeks and Markdown for a sample. |
| `bar-labels.json` | Named bars (Axle Bar 25, Texas Power Bar 45, Safety Squat Bar 65), both formats. |
| `lift-presets.json` | Classic, Front-Squat Block and Zercher Block with a weighted pull-up, all weeks and week 3, both formats. |
| `formatting.json` | Config variants: `pounds_sign`, `pounds`, decimals, `barbell` bar indicator. |
| `cli.json` | `tbcalc` runs end to end through `main()`: screen output plus the Markdown sent to the PDF step. The clipboard and the PDF engine are stubbed. |

`tests/golden/harness.py` turns a case input into output. The generator and the
test share it. The user's own `~/.config/tbcalc/config.yaml` is never read.

## When a fixture fails

A failing fixture means the output changed. The test prints how many cases
changed and a diff for the first few.

- If the change was not intended, fix the code.
- If the change is intended (a reviewed bug fix or a new rule), regenerate the
  fixtures in the same PR and explain the change in the PR description.

## Regenerating

The generator refuses to overwrite existing fixtures unless forced:

```sh
.venv/bin/python scripts/generate_golden_fixtures.py --force
```

Only do this for a reviewed, intended output change. Review the fixture diff
before committing it. Adding cases to the matrix also needs `--force`; check
that the existing cases do not change.
