# Golden fixtures

The golden fixtures freeze the program output of the current code. The test
`tests/test_golden_fixtures.py` renders every recorded case again and fails on
any difference: a weight, a plate breakdown, a heading, a blank line.

They exist to protect the refactor and the API work (spec #2). Code that
reorganizes the program logic must keep every fixture green.

## What is recorded

`scripts/generate_golden_fixtures.py` defines the case matrix. The docstring
of each `*_cases()` function there says what its file covers. Each fixture
file holds a `source` block (package version) and a list of cases. Each case
stores its own `input` and the exact `output`.

In short: every barbell lift, all weeks and each week alone, plain text and
the PDF Markdown, on 45, 35, 25 lb and named bars; weighted pull-ups; the
lift presets; the formatting config variants; and end-to-end runs of
`tbcalc` with flags (`cli.json`) and through the interactive prompts
(`interactive.json`). The interactive cases record the program text, not the
menu and prompt text.

`tests/golden/harness.py` turns a case input into output. The generator and the
test share it. The clipboard and PDF engine are stubbed. The user's own
config, sessions and saved bars are never read.

`test_fixtures_match_the_generator_matrix` fails if a fixture file or case was
added, dropped or edited by hand. Change the matrix in the generator instead.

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
