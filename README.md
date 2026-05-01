# Cowrie

Aggregate and analyze transactions from mobile money and banking apps installed on an Android phone. The tool runs on your computer, drives a connected Android device through `adb` and Maestro, scrapes the visible transaction history from each app, normalizes it into a unified schema, and (optionally) sends the result to Claude for a markdown summary or to answer a free-form question.

Apps supported in v1: Wave, Djamo, Orange Money, mySunu.

## How a run works

A typical invocation looks like this from your shell:

```
cowrie --start 2026-04-01 --keyword sent
```

The script then, for each selected app:

1. Launches the app on the phone via `adb shell monkey`.
2. Waits up to 30 seconds for a per-app landmark to appear in the view hierarchy. This is the signal that you have unlocked the app with your fingerprint and are on the home screen. If the landmark is not detected within 30 seconds, the script falls back to a stdin prompt asking you to press Enter once you are ready (or send EOF to skip the app).
3. Navigates to the app's full transaction list (taps on a "Search", "Tout afficher", "Voir plus", or "Voir +" element depending on the app).
4. Captures the view hierarchy, parses it into transactions, scrolls, captures again, and continues until the lower date bound is met, the screen stops yielding new rows, or a safety cap of 30 scrolls is reached.
5. Returns the transactions plus an optional per-app error tag. If one app fails, the others continue.

After all selected apps have been processed, the orchestrator filters the combined list by keyword and date range, persists the full run as JSON under `runs/`, and either prints raw data or hands the filtered list to Claude for analysis.

The default analyzer model is `claude-sonnet-4-6`.

## Prerequisites at a glance

- A computer running macOS or Linux.
- Python 3.11 or newer.
- An Android phone (the project was developed against a Pixel 8) with USB debugging enabled and a USB cable.
- The four target apps installed on the phone and already logged in:
  - Wave (`com.wave.personal`)
  - Djamo (`com.djamo.app`)
  - Orange Money (`com.orange.myorange.osn`)
  - mySunu (`com.mysunu.bank`)
- The `claude` CLI installed and signed in (Claude Max, Pro, or an Anthropic API key). The analyzer uses `claude-agent-sdk`, which shells out to the local `claude` CLI and inherits whatever auth it has.

You will run all four prerequisite tools by name from your shell: `python`, `adb`, `maestro`, `claude`.

## Install the host tools

### 1. Python 3.11+

macOS (Homebrew):

```
brew install python@3.12
```

Linux (Debian/Ubuntu):

```
sudo apt update && sudo apt install -y python3.12 python3.12-venv
```

Verify:

```
python3 --version
```

### 2. Android platform-tools (`adb`)

The script uses `adb` to launch apps on the phone. You only need the platform-tools bundle, not the full Android SDK.

macOS (Homebrew):

```
brew install --cask android-platform-tools
```

Linux (Debian/Ubuntu):

```
sudo apt install -y android-tools-adb
```

Or grab the official zip from https://developer.android.com/tools/releases/platform-tools and put the extracted directory on your `PATH`.

Verify:

```
adb --version
```

### 3. Maestro CLI

The script drives the phone's UI through Maestro (taps, scrolls, view-hierarchy dumps).

Install via the official one-liner:

```
curl -Ls "https://get.maestro.mobile.dev" | bash
```

Or, on macOS, via Homebrew:

```
brew install maestro
```

Verify:

```
maestro --version
```

### 4. Claude Code CLI

The analyzer talks to Claude through `claude-agent-sdk`, which itself runs the `claude` CLI locally.

Install per the instructions at https://claude.com/claude-code, then run `claude` once interactively to log in (Claude Max, Pro, or an API key are all fine).

Verify:

```
claude --version
```

You can also force API-key auth by setting `ANTHROPIC_API_KEY` (see the env section below).

## Set up the Android device

1. **Enable Developer Options.** On the phone, go to Settings > About phone and tap "Build number" seven times until you see "You are now a developer".
2. **Enable USB debugging.** Settings > System > Developer options > USB debugging.
3. **Plug the phone into the computer with a USB cable.** When the phone shows the "Allow USB debugging?" prompt, tick "Always allow from this computer" and accept.
4. **Verify the device is visible:**
   ```
   adb devices
   ```
   You should see one device listed with status `device`. If it shows `unauthorized`, repeat step 3.
5. **Install and log into the four target apps** from the Google Play Store: Wave, Djamo, Orange Money, mySunu. Make sure each one opens to its normal home screen (not a "create account" or "set up your PIN" screen) so that the post-auth landmark detection works.
6. **Keep the phone unlocked and within reach during a run.** Each app launch typically presents a fingerprint or PIN challenge that you have to clear by hand. The script auto-detects when you are past it and continues from there.

A note on language: the parsers expect the apps to be in their native interface language (Wave in English, Djamo / Orange Money / mySunu in French). If your phone is set to a different language and the apps follow the system locale, the landmark texts will not match and the script will fall back to the stdin prompt.

## Install the project

```
git clone https://github.com/soulesidibe/cowrie-money.git
cd cowrie-money
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

To also install dev tools (pytest):

```
pip install -e ".[dev]"
```

The install step registers a `cowrie` console script on your `PATH` (inside the venv). All examples in this README use `cowrie`. If for some reason that command is not on your `PATH` (for example, the venv is not active), you can always invoke the package module directly with `python -m cowrie` instead. The two forms are equivalent.

The dist name on PyPI (and what setuptools records in the metadata) is `cowrie-money`. The import name and the console script are both `cowrie`.

The default Claude auth comes from your local `claude` CLI. If you would rather force API-key auth, copy the example env file and set the key:

```
cp .env.example .env
# then edit .env and uncomment ANTHROPIC_API_KEY=sk-ant-...
```

`.env` is gitignored.

## First run (smoke test)

With the venv activated and the phone connected:

```
cowrie --no-llm --apps wave
```

What to expect:

1. Wave launches on the phone.
2. The script polls the view hierarchy for the "Send" landmark for up to 30 seconds. Unlock Wave with your fingerprint while it polls.
3. Once detected, the script scrolls down twice on the home screen, taps the "Search" pill, and lands on the full transactions list.
4. It captures one or more hierarchy dumps (with scroll-and-collect), parses them, and prints the resulting transactions in pretty text on stdout. No LLM call is made because of `--no-llm`.
5. A run JSON file is written to `runs/<UTC-timestamp>.json`.

If that works, drop `--no-llm` to get the markdown summary, then drop `--apps wave` to run all four apps.

## CLI reference

Invocation:

```
cowrie [flags]
```

| Flag | Type | Description |
|---|---|---|
| `--keyword TEXT` | optional | Case-insensitive substring filter applied to each transaction's description and counterparty fields. |
| `--start YYYY-MM-DD` | optional | Lower date bound (inclusive). When set without `--end`, the end defaults to today. |
| `--end YYYY-MM-DD` | optional | Upper date bound (inclusive). Must be greater than or equal to `--start`. |
| `--ask TEXT` | optional | Send the filtered transactions to Claude with this free-form question. Mutually exclusive with `--json`. |
| `--json` | flag | Print the raw filtered transactions as JSON. Skips the LLM. |
| `--no-llm` | flag | Print the filtered transactions in pretty text. Skips the LLM. |
| `--apps a,b,c` | optional | Comma-separated subset of `wave`, `djamo`, `orange_money`, `mysunu`. Defaults to all four. |

Default behavior when no `--start`/`--end` is given: keep only the 10 most recent transactions across all selected apps.

Examples:

```
# Default summary (markdown) for the last 10 transactions across all apps
cowrie

# Last week, only Wave and Djamo
cowrie --start 2026-04-23 --apps wave,djamo

# Free-form question against this month's data
cowrie --start 2026-04-01 --ask "How much did I spend on transport this month?"

# Raw JSON for piping into another tool
cowrie --start 2026-04-01 --json > april.json

# Pretty list, no LLM
cowrie --no-llm
```

Exit codes:

- `0`: run completed (with or without per-app warnings).
- `1`: every selected app failed to extract, so the LLM was not called.
- `2`: bad CLI arguments.

## Output

Every run is written to `runs/<UTC-timestamp>.json` with this shape:

```
{
  "run": {
    "started_at": "...",
    "ended_at": "...",
    "command": "cowrie --start 2026-04-01",
    "inputs": { "keyword": null, "start": "2026-04-01", "end": null, "apps": [...], ... },
    "apps_used": ["wave", "djamo", "orange_money", "mysunu"],
    "errors": [{ "app": "...", "stage": "...", "message": "..." }]
  },
  "transactions": [
    {
      "source_app": "wave",
      "amount": -9595,
      "currency": "XOF",
      "direction": "out",
      "timestamp": "2026-04-28T13:44:00+00:00",
      "timestamp_precision": "minute",
      "transaction_type": null,
      "counterparty": null,
      "description": "Sent to Kabe D 78 457 92 79",
      "raw_text": "..."
    }
  ]
}
```

The `runs/` directory is gitignored.

Stdout depends on the flags:

- Default: a markdown summary from Claude (date range, counts, totals in XOF, top counterparties, derived categories, brief commentary, optional warnings section if any apps failed).
- `--ask "..."`: a markdown answer from Claude grounded in the filtered transactions.
- `--json`: the filtered transactions as a pretty-printed JSON array (no `run` envelope).
- `--no-llm`: a human-readable plain-text dump of the filtered transactions.

## Troubleshooting

**`adb: no devices/emulators found`**
The phone is not connected, USB debugging is off, or the host has not been authorized. Re-plug the cable, accept the "Allow USB debugging" prompt on the phone, and run `adb devices` until you see one device with status `device`.

**Maestro hangs or the script falls back to "press Enter to continue"**
The post-auth landmark for that app was not found within 30 seconds. Possible causes: you have not finished unlocking with your fingerprint yet, the app opened on a non-home screen (for example a forced upgrade dialog or a "what's new" overlay), or the app's UI changed and the landmark text no longer appears. Resolve the dialog on the phone, then press Enter on the host. Send EOF (Ctrl+D) to skip that app and let the others run.

**`claude` is not authenticated**
The analyzer is calling the local `claude` CLI, which has no active session. Run `claude` once interactively, complete the login, then re-run. Alternatively, set `ANTHROPIC_API_KEY` in `.env` to bypass.

**An app launches but no transactions are extracted**
You are likely not logged in (the parser cannot find any transaction rows in the hierarchy), or the app is in the wrong language (landmarks for Djamo, Orange Money and mySunu are French). Open the app manually, confirm you can see your transaction list, and that the home screen contains the expected text ("Send" for Wave, "Déposer de l'argent" for Djamo, "Voir plus" for Orange Money, "Voir +" for mySunu).

**One app fails but the others succeed**
Expected. Per-app failures are captured under `run.errors` in the run JSON, surfaced as a warning section in the LLM summary, and do not abort the run. Only when every selected app fails does the script exit with code 1.

**Maestro warnings about "final field mutation"**
Harmless. Maestro 2.x prints these on JVMs newer than what it bundles for. They do not affect functionality.

## Project layout

```
.
├── cowrie/                      # Orchestrator and runtime (the package)
│   ├── __main__.py              # Entry point: `cowrie` and `python -m cowrie`
│   ├── cli.py                   # Argument parsing
│   ├── maestro_driver.py        # adb + maestro subprocess wrapper
│   ├── auth_detector.py         # Polls hierarchy for a landmark, falls back to stdin
│   ├── scroll_loop.py           # Generic scroll-and-collect with stop conditions
│   ├── wave_extractor.py        # Per-app extractors: launch, navigate, scroll
│   ├── djamo_extractor.py
│   ├── orange_money_extractor.py
│   ├── mysunu_extractor.py
│   ├── filter.py                # Pure: keyword, date range, last-N
│   ├── analyzer.py              # Claude prompts and SDK calls
│   ├── output.py                # JSON and pretty formatters
│   ├── persistor.py             # Writes runs/<timestamp>.json
│   ├── schema.py                # Transaction and ExtractionError dataclasses
│   └── parsers/                 # Pure hierarchy parsers (no device I/O)
│       ├── wave.py
│       ├── djamo.py
│       ├── orange_money.py
│       ├── mysunu.py
│       └── _dates.py
├── flows/                       # Reference Maestro flows. Not loaded by the
│                                # runtime (the driver builds flows inline);
│                                # kept here for manual debugging.
├── tests/                       # pytest suite, with frozen view-hierarchy
│                                # fixtures per app under tests/fixtures/
├── runs/                        # Per-run JSON output. Gitignored.
├── pyproject.toml
└── .env.example
```

## Running tests

With dev dependencies installed:

```
pytest
```

The parser tests run against committed view-hierarchy fixtures under `tests/fixtures/`, so they do not require a connected device.
