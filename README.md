# TBWeightCalc
### Tactical Barbell Max Strength Calculator + PDF Generator  
**Command:** `tbcalc`

> Unofficial. Not affiliated with or endorsed by Tactical Barbell or K. Black.

TBWeightCalc is a command-line tool for generating *Tactical Barbell Max Strength* programming sheets from your 1RM values. It outputs:

- Clean, readable **Markdown**
- Auto-copied **clipboard output** (macOS)
- A fully formatted **PDF** with:
  - Centered title  
  - JetBrains Mono (bundled, so the PDF looks the same on every machine)  
  - Page numbers  
  - Date footer  
  - Automatic page breaks  
  - Clean layout optimized for printing  

It is designed for speed, clarity, and usability — perfect for Tactical Barbell strength cycles.

Sample output

```
# Tactical Barbell Max Strength: 2025-12-09

## WEEK 1 - 70%

### SQUAT

1RM: 455#

- 2 x 5 - 45 lbs - Bar
- 1 x 5 - 135 lbs - 45
- 1 x 3 - 190 lbs - 45 25 2.5
- 1 x 2 - 255 lbs - (45 x 2) 15
- **(3-5) x 5 - 320 lbs - (45 x 3) 2.5**


### BENCH PRESS

1RM: 250#

- 2 x 5 - 45 lbs - Bar
- 1 x 5 - 95 lbs - 25
- 1 x 3 - 120 lbs - 35 2.5
- 1 x 2 - 165 lbs - 45 15
- **(3-5) x 5 - 175 lbs - 45 15 5**


### DEADLIFT

1RM: 300#

- 2 x 5 - 85 lbs - 15 5
- 1 x 3 - 125 lbs - 35 5
- 1 x 2 - 185 lbs - 45 25
- **(1-3) x 5 - 210 lbs - 45 35 2.5**


### WEIGHTED PULLUP

1RM: 67# @ BW of 200#

- **(3-5) x 5 - Bodyweight**
```


### Sample PDF output
![TBCalc PDF Output](docs/sample-pdf-output.png)
---

# 🚀 Features

- Computes weekly training sets for:
  - **Squat**
  - **Bench Press**
  - **Deadlift**
  - **Weighted Pull-Up** (1RM + bodyweight)
- Generates:
  - **All 6 weeks** or a **single week**
  - **Markdown output**
  - **PDF output (via [Typst](https://typst.app), no system install needed)**
- Uses the bundled JetBrains Mono font for a highly readable layout
- Automatically copies Markdown to clipboard (macOS)
- One simple CLI command: `tbcalc`
- A web app for phone and desktop: saved Blocks, 1RM history, a plate calculator and a 1RM estimator
- **Bar options**: one lift on more than one bar (see below)

## Screenshots

The web app on a desktop: lift inputs on the left, the program on the right.

![New Block on a desktop](docs/screenshots/new-block-desktop.png)

On a phone, in light and dark mode:

<p>
  <img src="docs/screenshots/new-block-phone.png" alt="New Block on a phone" width="260">
  <img src="docs/screenshots/week-phone-dark.png" alt="Week 1 on a phone in dark mode" width="260">
</p>

Saved Blocks, 1RM history, and the tools:

![Saved Blocks](docs/screenshots/blocks-desktop.png)
![1RM history with a chart](docs/screenshots/history-desktop.png)
![Plate calculator and 1RM estimator](docs/screenshots/tools-desktop.png)

## The Current view: your Block at the gym

The app opens on the **Current** tab. It shows the Current Block at the week
you are on.

- Saving a Block makes it the Current Block. To go back to an older Block, open
  it and tap **Make current**.
- Step through the weeks with the arrows, the week numbers, or a swipe. The app
  keeps the last week you viewed, per Block. It does not follow the calendar.
- Tap **Focus** on a lift to see its sets in large type. A lift with bar
  options shows a bar switch there.
- A week change made offline is kept on the phone and sent when you are back
  online.
- The screen stays on while the Current view is open. Turn this off in
  **Settings > This Device**.
- On the last week, tap **Finish Block** to set the Block's end date to today.

<p>
  <img src="docs/screenshots/current-phone.png" alt="Week 2 of the Current Block on a phone" width="260">
  <img src="docs/screenshots/focus-phone.png" alt="Squat in the focus view" width="260">
</p>

## Block dates

A Block has a start date and an end date. Both are optional. When you save a
Block, check **Not Started** if you plan to start it later. To change either
date, open the Block and tap **Edit Dates**. A Block with no start date is
named and sorted by the day you saved it.

## The Log: your Sessions

The **Log** tab lists your Sessions, newest first, grouped by week. Each week
shows a count by kind, for example "3 Strength · 1 LSS". Use the kind filter
to show one kind. To record a Strength Session you did earlier, tap **+**,
then **Log Past Session**. The form starts at your Current Block and Week.
Check one box for each Working set you did. A Lift shows **Met** when you
reach the minimum. Tap a Session to edit or delete it. Logging a Session does
not move your Current Week, and a changed weight does not change your 1RM
history. On the phone, Log takes the place of the Tools tab. Open Tools from
Settings or from the foot of the Current view.

## Block names

New Blocks get their name from the title template in Settings. Use
`{year}` for the start year and `{n}` for the Block number:

| Template | Your Blocks | Next name |
| --- | --- | --- |
| `TB{year}-{n}` | TB2026-03, TB2026-04 | TB2026-05 |
| `TB{year}-{n}` | (none in 2027) | TB2027-01 |
| `Block {n}` | Block 07 | Block 08 |

`{n}` is 1 + the highest number already used. With `{year}` it restarts each
year; text after the number is ignored, so TB2026-02 Home and TB2026-02 D2
both count as 02. `{date}` still works. To name one Block yourself, check
**Custom name** in New Block.

To start from an older Block, pick it in **Load from a Block** at the top of
New Block. That fills in its lifts, 1RMs, bars and weeks.

## Bar options: one lift, more than one bar

Some lifts change bar with the gym you train at: a Zercher squat on a standard
bar at one gym and on an axle at another. Give the lift bar options instead of
entering it twice. The lift keeps one 1RM and one line in 1RM history, and the
program shows the sets for each bar.

1. Enter the lift's 1RM and pick its main bar.
2. Tap **Add a bar** and pick the other bar (up to 3 more). Tap **×** to remove one.

<p>
  <img src="docs/screenshots/bar-options-input-phone.png" alt="Squat with a second bar, the Axle Bar" width="300">
  <img src="docs/screenshots/bar-options-sets-phone.png" alt="Squat sets on the standard bar and on the Axle Bar" width="300">
</p>

The Blocks list shows the lift once, with its bars: `Zercher Squat 307 lb · Standard / Axle Bar`.
The text, Markdown and PDF output show one heading and one 1RM line, then the sets under each bar:

```
ZERCHER SQUAT

1RM: 307 lbs

Standard bar - 45 lbs
• 2 x 5 - 45 lbs - Bar
...
• (3-5) x 5 - 215 lbs - 45 35 5

Axle Bar - 25 lbs
• 2 x 5 - 25 lbs - Bar
...
• (3-5) x 5 - 215 lbs - (45 x 2) 5
```

In the API, a lift takes `extra_bars`: a list of `{"bar_weight": 25, "bar_label": "Axle Bar"}`.
A bodyweight lift (the weighted pull-up) can't have bar options.

Blocks saved before bar options keep their saved sets. On upgrade, a lift
entered twice with the same 1RM on different bars becomes one lift with bar
options. The same lift with a different 1RM stays as two lifts.

---

# 📦 Installation Guide (macOS)

TBWeightCalc requires:

### **Required**
- Python **3.10+**
- **pipx**

PDFs are made with the `typst` Python package, installed with tbcalc. The font
(JetBrains Mono) ships with the package; no TeX, pandoc or font install is needed.

Below are the macOS install steps.

---

## 1️⃣ Manual Developer Installation (macOS)

```bash
brew install pipx
pipx ensurepath

pipx install tbweightcalc
```

## Development

The project uses [uv](https://docs.astral.sh/uv/).

```bash
make venv       # uv sync: .venv with dev tools
make check      # ruff lint + format check, basedpyright (strict), pytest — what CI runs
make format     # ruff format
make build      # wheel + sdist in dist/
```

Lint and type-check findings that existed when the tools were adopted are
recorded (ruff `per-file-ignores` in `pyproject.toml`, `.basedpyright/baseline.json`).
New code must be clean. When you fix old findings, run
`uv run basedpyright --writebaseline` to shrink the baseline.

The PDF layout is `tbweightcalc/core/pdf/program.typ`. `tests/test_pdf.py`
compares rendered pages to the approved images in `tests/pdf_baselines/`. After
an approved layout change, regenerate them with
`UPDATE_PDF_BASELINES=1 uv run pytest tests/test_pdf.py` and commit the PNGs.

## Web app (in development)

Needs [uv](https://docs.astral.sh/uv/), Node 22+ and pnpm.

```bash
make web        # API on :8000 + web app with live reload on http://localhost:5173
make serve      # production-style: built web app served by the API on http://localhost:8000
make web-check  # lint, type check, unit and Playwright tests
make openapi    # regenerate web/openapi.json and the typed client after API changes
```

### Run the installed app: `tbcalc serve`

An installed wheel (built with `make build`, which bundles the web app) runs the
web app and the API in one process:

```bash
tbcalc serve                       # http://127.0.0.1:8000, this computer only
tbcalc serve --host 0.0.0.0        # open to your network (prints a warning: no password yet)
tbcalc serve --port 8080 --data-dir ~/tbcalc-data
```

Startup prints the URL, the data folder (back it up) and the auth mode.

The web dev server listens on all interfaces, so a phone on the same network
or tailnet can open `http://<this-mac>:5173`. API docs: `/api/v1/docs`.

### API settings (environment)

| Variable | Default | Meaning |
| --- | --- | --- |
| `TBCALC_DATA_DIR` | unset | Folder for the SQLite database (`tbweightcalc.db`). Wins over `DATA_DIR` |
| `DATA_DIR` | the OS data folder | Same as `TBCALC_DATA_DIR` (the Docker image sets `/data`). Unset: `~/Library/Application Support/tbweightcalc` on macOS, `$XDG_DATA_HOME/tbweightcalc` (else `~/.local/share/tbweightcalc`) on Linux, `%LOCALAPPDATA%\tbweightcalc` on Windows. A database already in `~/.local/share/tbweightcalc` keeps being used |
| `WEB_DIST` | the bundled web app | Built web app to serve at `/`. An installed wheel includes one |
| `AUTH_MODE` | `single` | `single`: one local user, no sign-in. `tailscale`: the user comes from the `Tailscale-User-Login` and `Tailscale-User-Name` headers that `tailscale serve` adds |
| `TRUSTED_PROXIES` | `127.0.0.1,::1` | `tailscale` mode only: comma-separated IPs or CIDRs of the proxy (the Tailscale sidecar) allowed to send identity headers |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL` |
| `LOG_FORMAT` | `text` | `text` (key=value lines) or `json` (one JSON object per line). The Docker image uses `json` |

Logs go to stdout. Each line has an event name and a request ID; the
`X-Request-ID` response header holds the same ID, and a client can send its own
(letters, digits, `.`, `_`, `-`; up to 64). The web app sends its warnings and
errors to `/api/v1/client-logs`, so they show in the same log. Logs hold IDs
and event names only: never weights, bodyweight, titles, logins or secrets.

In `tailscale` mode the identity headers count only when the direct peer
address is in `TRUSTED_PROXIES` (`X-Forwarded-For` is ignored). Any other
request, or one without `Tailscale-User-Login`, gets 401. Users are created on
first sign-in and see only their own Blocks. `/api/v1/health` needs no sign-in;
`/api/v1/me` returns the signed-in user. A bad `AUTH_MODE` or
`TRUSTED_PROXIES` stops the app at startup. See
[ADR 0004](docs/adr/0004-auth-mode.md).

## Run with Docker

One image (`ghcr.io/zachbanks/tbweightcalc`, amd64 and arm64) serves the API
and the web app. Data (SQLite) lives in the `data` volume; back it up.

```bash
cp .env.example .env            # optional; every variable is documented there
docker compose up -d            # http://localhost:8000 (TBCALC_PORT to change)
```

Private HTTPS on your tailnet (`https://tbcalc.<tailnet>.ts.net`): set
`TS_AUTHKEY` (and optionally `TS_HOSTNAME`) in `.env`, then add the overlay.
It adds a Tailscale sidecar running `tailscale serve`
(`deploy/tailscale/serve.json`), publishes no host port, and runs the app with
`AUTH_MODE=tailscale`, `TRUSTED_PROXIES=127.0.0.0/8` and `UVICORN_HOST=127.0.0.2`.
The app listens on 127.0.0.2 only, where `tailscale serve` proxies to: in
userspace mode tailscaled forwards other tailnet connections (such as
`http://tbcalc:8000`) to 127.0.0.1, and a listener there would let a tailnet
peer skip `serve` and forge the identity headers. To run the overlay on every
`docker compose up`, set `COMPOSE_FILE=compose.yaml:compose.tailscale.yaml`
in `.env`.

```bash
docker compose -f compose.yaml -f compose.tailscale.yaml up -d
```

| Variable | Default | Meaning |
| --- | --- | --- |
| `TBCALC_TAG` | `latest` | Image tag: a version such as `1.0.0-beta.2`, `latest` (official releases only; betas never move it), or `edge` (develop) |
| `TBCALC_PORT` | `8000` | Host port (not used with the Tailscale overlay) |
| `AUTH_MODE` | `single` | `single` (one user, no login) or `tailscale` (user from Tailscale headers) |
| `TRUSTED_PROXIES` | `127.0.0.1,::1` | IPs/CIDRs allowed to send Tailscale identity headers |
| `LOG_LEVEL` | `INFO` | Log level; `DEBUG` for more detail |
| `LOG_FORMAT` | `json` | `json` or `text` log lines (`docker compose logs`) |
| `TS_AUTHKEY` | — | Tailscale auth key (overlay only; never commit it) |
| `TS_HOSTNAME` | `tbcalc` | Machine name on the tailnet (overlay only) |

The image reads `UVICORN_HOST` for the listen address (default `0.0.0.0`; the
overlay sets it). The app container runs read-only, with no capabilities and
`no-new-privileges`; it writes only to the `data` volume and a `/tmp` tmpfs.

`make docker-build` builds the image locally; `make docker-smoke` builds it,
runs it (with the same hardening as `compose.yaml`) and checks the health,
calculate and web endpoints (`scripts/smoke_test.sh <base-url>` works against
any running instance). To run the stack from a local build instead of the
published image, add the dev overlay:
`docker compose -f compose.yaml -f compose.build.yaml up -d --build`.

## Install script
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/zachbanks/tbweightcalc/main/install_tbcalc.sh)"
```


## Upgrade
To upgrade to the latest version, run
```bash
pipx upgrade tbweightcalc
```

---

# 🧮 Math Expressions for 1RM Input

TBWeightCalc supports math expressions when entering 1RM values, allowing you to easily calculate adjustments without doing mental math.

## Expression Syntax

When prompted for a 1RM, you can use the following formats:

### Percentage-Based Calculations

Add or subtract a percentage of the base weight:

```bash
240 + 10%    # 240 + (240 × 0.10) = 264
240 - 5%     # 240 - (240 × 0.05) = 228
300 + 15%    # 300 + (300 × 0.15) = 345
```

### Absolute Value Calculations

Add or subtract a fixed amount (in lbs):

```bash
240 + 20        # 240 + 20 = 260
240 + 20 lbs    # Same as above (lbs is optional)
240 - 10        # 240 - 10 = 230
240 - 10 lbs    # Same as above
```

**Note:** If no unit is specified, the number is assumed to be in lbs.

## Use Cases

### Progressive Overload
Easily calculate your next training cycle's weights:

```bash
# Current 1RM is 315, want to increase by 2.5%
315 + 2.5%   # = 323
```

### Deload Weeks
Quickly calculate reduced weights for recovery:

```bash
# Deload to 85% of your current max
405 - 15%    # = 344
```

### Testing Day Adjustments
Calculate attempts based on your opener:

```bash
# Opener at 240, second attempt +10 lbs
240 + 10     # = 250
```

## Examples in Interactive Mode

```bash
$ tbcalc
[Interactive mode prompts...]

Squat 1RM or set (e.g. '225', '200 5', '200x5', blank to skip): 315 + 5%
# Calculates: 331

Bench Press 1RM or set: 225 - 10 lbs
# Calculates: 215

Deadlift 1RM or set: 405 + 2.5%
# Calculates: 415
```

## Traditional Input Methods Still Supported

All existing input methods continue to work:

```bash
455           # Direct 1RM
240 5         # Calculate from weight × reps
240x5         # Same as above with 'x' separator
```

---

# 🔄 Save to the server (CLI)

The CLI can save sessions (Blocks) and custom bars to your tbweightcalc
server, so they show in the web app. Set the server URL in one of these
places. The first one found is used:

1. The `--api-url` option, for example `tbcalc --api-url https://tbcalc.<tailnet>.ts.net ...`
2. The `TBCALC_API_URL` environment variable
3. `api_url` in `~/.config/tbcalc/config.yaml`

```yaml
api_url: "https://tbcalc.<tailnet>.ts.net"
```

An empty value (for example `TBCALC_API_URL=`) turns the server off.

When you save a session or a custom bar, the CLI checks `/api/v1/health`
(2 second limit):

- The server answers: the CLI saves on this computer and on the server. It
  shows one line, for example `[Also saved to the server as Block 12]`.
- The server does not answer: the CLI saves on this computer only. It shows
  `[Server not reachable. Saved on this computer only. Run 'tbcalc sync' later.]`
- No URL is set: the CLI saves on this computer only, as before.

The TUI (`tbcalc` with no options) does the same when it saves a session.

## tbcalc sync

`tbcalc sync` uploads the sessions and bars that are not on the server yet:

```bash
tbcalc sync                                   # uses TBCALC_API_URL or api_url
tbcalc sync --api-url http://localhost:8000   # or a URL for this run only
```

```
Syncing with https://tbcalc.<tailnet>.ts.net
Uploaded 2 Blocks and 1 bar.
Skipped 3 already on the server.
Failed 1:
  Block 'Old Test': Value error, Unknown lift 'curl'
```

Sync does not make duplicates:

- A bar is on the server when the server has a bar with the same name (case
  is ignored). Sync does not change the weight of a server bar.
- A session is on the server when a server Block has the same title (case is
  ignored), the same start date (the day the session was made), and the same
  lifts and 1RMs in the same order. After you edit a session, sync uploads it
  as a new Block.

After an upload, the server id goes into `~/.config/tbcalc/sessions.json`
(`remote_id`). Sync does not delete or change anything on the server.

Exit codes: `0` all done, `1` the server is not reachable or an upload
failed, `2` no server URL is set.

With `AUTH_MODE=tailscale`, use the tailnet hostname. `tailscale serve` adds
your identity, so the CLI needs no token.

---

# ⚙️ Configuration

TBWeightCalc supports customization through YAML configuration files. This allows you to personalize weight formatting, default values, and output preferences without modifying code.

## Configuration File Locations

TBWeightCalc looks for configuration in the following order:

1. **Custom config** (if specified with `--config` flag)
2. **User config**: `~/.config/tbcalc/config.yaml`
3. **Default config**: Built-in defaults

## Creating Your Config File

Create a config file at `~/.config/tbcalc/config.yaml`:

```bash
mkdir -p ~/.config/tbcalc
nano ~/.config/tbcalc/config.yaml
```

## Configuration Options

### Weight Formatting

Control how weights are displayed throughout the program:

```yaml
formatting:
  # Weight unit format - choose how weights appear in output
  # Options: "lbs", "pounds_sign" (#), "pounds"
  weight_unit: "lbs"          # Default: "lbs"

  # Examples:
  # "lbs"          → "135 lbs"
  # "pounds_sign"  → "135#"
  # "pounds"       → "135 pounds"

  # Show decimal places for whole number weights
  show_weight_decimals: false  # Default: false

  # Text used in custom bar weight indicators
  # Example: "SQUAT (35# bar)" or "SQUAT (35 lbs barbell)"
  bar_indicator: "bar"         # Default: "bar"
```

### Default Values

Set default values for common parameters:

```yaml
defaults:
  # Standard barbell weight in pounds
  standard_bar_weight: 45.0    # Default: 45.0

  # Default body weight for weighted pull-ups (optional)
  body_weight: null            # Default: null (prompt user)
```

### Output Preferences

Customize output behavior and locations:

```yaml
output:
  # Directory where PDFs are saved
  pdf_output_dir: "~/Downloads"  # Default: "~/Downloads"

  # Default title template ({date} is replaced with current date)
  default_title: "Tactical Barbell Max Strength: {date}"

  # Date format for titles (Python strftime format)
  date_format: "%Y-%m-%d"      # Default: "%Y-%m-%d"

  # Automatically copy output to clipboard (macOS only, requires pbcopy)
  copy_to_clipboard: true      # Default: true
```

### Week Percentages

Customize the 6-week progression percentages:

```yaml
week_percentages:
  1: 70  # Week 1: 70% of 1RM
  2: 80  # Week 2: 80% of 1RM
  3: 90  # Week 3: 90% of 1RM
  4: 75  # Week 4: 75% of 1RM (deload week)
  5: 85  # Week 5: 85% of 1RM
  6: 95  # Week 6: 95% of 1RM
```

### Available Plates

Define which plates are available for breakdown calculations:

```yaml
available_plates:
  - 45    # Standard 45lb plates
  - 35    # 35lb plates
  - 25    # 25lb plates
  - 15    # 15lb plates
  - 10    # 10lb plates
  - 5     # 5lb plates
  - 2.5   # 2.5lb plates (fractional plates)
```

## Example Configurations

### Minimal Config (Pound Sign Format)

```yaml
# ~/.config/tbcalc/config.yaml
formatting:
  weight_unit: "pounds_sign"  # Use # instead of lbs
```

### Powerlifting Gym Config

```yaml
# ~/.config/tbcalc/config.yaml
formatting:
  weight_unit: "pounds_sign"
  bar_indicator: "barbell"

defaults:
  standard_bar_weight: 45.0

# Only standard plates available
available_plates: [45, 25, 10, 5, 2.5]
```

### Home Gym Config

```yaml
# ~/.config/tbcalc/config.yaml
formatting:
  weight_unit: "lbs"

defaults:
  standard_bar_weight: 45.0

output:
  pdf_output_dir: "~/Dropbox/Training"
  copy_to_clipboard: false

# Limited plate selection for home gym
available_plates: [45, 25, 10, 5]
```

## Using Custom Config Files

You can specify a custom config file location using the `--config` flag:

```bash
# Use a specific config file
tbcalc -sq 455 --config ~/my-training/custom-config.yaml

# Use config from different location
tbcalc -sq 455 --config /tmp/test-config.yaml
```

## Config Priority

Settings are applied in this order (later overrides earlier):

1. Built-in defaults (from `default_config.yaml`)
2. User config (`~/.config/tbcalc/config.yaml`)
3. Custom config (specified with `--config`)
4. Command-line arguments (e.g., `--title`, `--pdf`)

---
