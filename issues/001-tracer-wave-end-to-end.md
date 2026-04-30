## Parent PRD

`issues/prd.md`

## What to build

A tracer bullet that exercises every layer of the system end-to-end against a single app (Wave), with no scrolling and no filters. Running `python -m transactions` launches Wave, waits for the user to authenticate, captures one screen of the recent-transactions list, parses it into the unified schema, persists the run to disk, sends the transactions to Claude Sonnet, and prints a markdown summary on stdout.

This slice establishes all eight modules (per the "Modules" section of the parent PRD) in their thinnest viable form. Subsequent slices add capability without re-architecting.

Scope of this slice:

- Project skeleton: `pyproject.toml`, package layout under `transactions/`, `parsers/`, `flows/`, `tests/`, `runs/` (gitignored), `.env` support via `python-dotenv`.
- `MaestroDriver` wrapping `maestro` CLI subprocess (or `adb shell monkey` for launches that Maestro refuses, per the "Per-app navigation paths" note in the PRD). Methods: `launch_app`, `inspect_hierarchy`, `tap`, `swipe`, `back`.
- `AuthDetector` polling for Wave's `Send` landmark text every 1s with a 30s timeout, falling back to a stdin "press Enter to continue" prompt.
- `WaveHierarchyParser` (pure): consumes a Maestro view-hierarchy CSV dump and returns `list[Transaction]` per the schema in the PRD. Year resolution: missing year on a row resolves to the current year.
- `WaveExtractor`: orchestrates launch → auth wait → navigate to full transactions list (scroll down on home, tap `Search` pill, land on `Transactions` screen) → single hierarchy capture → delegate to parser. **No scrolling beyond what's required to reveal the `Search` pill.** No bound-based stop conditions.
- `Filter` (pure, last-N path only): given transactions and `last_n=10`, returns the 10 most recent globally. Keyword and date bounds are no-ops in this slice.
- `RunPersistor`: writes `runs/{ISO-timestamp-Z}.json` with the structure described in the PRD.
- `LlmAnalyzer.summarize`: builds the default-summary prompt (totals, top counterparties, LLM-derived categories, brief commentary) and calls Claude Sonnet (4.6 or 4.7) via the Anthropic SDK with prompt caching on the transactions block. Returns markdown.
- CLI entry point: `python -m transactions` runs Wave only. No flags in this slice; everything is defaulted.

## Acceptance criteria

- [ ] `python -m transactions` runs without crashing on a Pixel 8 with Wave installed and ANTHROPIC_API_KEY set.
- [ ] During the run, Wave is launched and the user is given the chance to authenticate; the script waits up to 30s for the post-auth landmark before falling back to a "press Enter" prompt.
- [ ] After auth, the script navigates to Wave's `Transactions` screen, captures one hierarchy dump, and parses it into `Transaction` objects matching the PRD schema.
- [ ] At least the visible transactions on the first screen of Wave's `Transactions` view are extracted; "last 10 globally" trims to 10 (or fewer if the screen shows fewer).
- [ ] A run file appears under `runs/` with the structure `{ run: { started_at, ended_at, command, inputs, apps_used, errors }, transactions: [...] }`.
- [ ] A markdown summary is printed on stdout containing: date range covered (start = oldest tx, end = newest tx), counts (total, per app), totals (in/out/net XOF), top counterparties, LLM-derived categories, and a 2-3 sentence commentary.
- [ ] `tests/test_wave_parser.py` parses `tests/fixtures/wave.csv` (a captured hierarchy dump committed in this slice) and asserts the resulting transactions match a committed expected JSON. Test passes with `pytest`.
- [ ] `ANTHROPIC_API_KEY` is read from environment; `.env` is supported but gitignored.
- [ ] `runs/` directory is gitignored.

## Blocked by

None - can start immediately

## User stories addressed

Reference by number from the parent PRD:

- User story 1 (partial — Wave only)
- User story 6
- User story 10
- User story 12
- User story 13
- User story 14
- User story 17
- User story 19
- User story 20
- User story 21
- User story 24
- User story 25
- User story 28
- User story 30
