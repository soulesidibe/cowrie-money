# PRD: Transaction aggregation and analysis across mobile money and banking apps

## Problem statement

I have transactions spread across multiple mobile money and banking apps on my Pixel 8 (Wave, Djamo, mySunu, Orange Money). There is no single place where I can see them together, filter them by keyword or date range, or run analysis ("how much did I spend on transport last week", "what are my top counterparties this month"). Each app shows its own slice in its own format, in either French or English, with different conventions for amounts, dates, and direction. I want one command that pulls a unified view and lets an LLM analyze it.

## Solution

A Python CLI tool that, in a single invocation, drives the four target apps via Maestro, extracts transactions from each app's view hierarchy, aggregates them into a unified schema, applies optional keyword and date filters, and uses Claude to produce either a default summary report or an answer to a free-form question. Each run is persisted to disk for audit and replay.

Authentication stays human-in-the-loop in v1 (I unlock each app with my fingerprint when prompted). Apps that fail to load are skipped with a warning rather than aborting the whole run. The script defaults to the 10 most recent transactions across all apps when no date range is provided.

## User stories

1. As a personal finance owner, I want to see all my transactions across Wave, Djamo, mySunu, and Orange Money in one list, so that I can reason about my spending without switching apps.
2. As a personal finance owner, I want to pass a date range to the script, so that I can pull transactions for a specific period (a week, a month, a trip).
3. As a personal finance owner, I want to pass only a start date and have the end default to today, so that I can answer "what's happened since X" in one command.
4. As a personal finance owner, I want to get the last 10 transactions across all apps when I provide no date range, so that I can do a quick glance without typing dates.
5. As a personal finance owner, I want to filter results by a case-insensitive keyword, so that I can find all transactions matching a merchant or counterparty.
6. As a personal finance owner, I want a default summary that tells me totals (in, out, net), top counterparties, and LLM-derived spend categories, so that I can understand a window of activity in one read.
7. As a personal finance owner, I want to ask the LLM a free-form question about my filtered transactions, so that I can answer ad-hoc questions without writing more code.
8. As a personal finance owner, I want a flag that dumps raw transaction JSON instead of running the LLM, so that I can pipe results to other tools or save them.
9. As a personal finance owner, I want a flag that skips the LLM entirely, so that I can run the tool without burning Anthropic API credits when I just want the data.
10. As a personal finance owner, I want each run persisted to disk as a JSON file, so that I can audit what was extracted and re-run analysis without re-scraping the device.
11. As a personal finance owner, I want to choose a subset of the four apps for a single run, so that I can skip an app that's misbehaving or only pull the ones relevant to the question.
12. As a personal finance owner, I want each app to require my fingerprint when launched, so that my financial data stays protected at the device level.
13. As a personal finance owner, I want the script to detect when I'm done authenticating, so that I don't have to babysit each step.
14. As a personal finance owner, I want the script to fall back to a "press Enter to continue" prompt when auto-detection of post-auth state fails, so that an unexpected app state doesn't lock up the run.
15. As a personal finance owner, I want a per-app failure to skip that app and continue with the others, so that one broken app doesn't waste a whole run.
16. As a personal finance owner, I want failed apps surfaced in the summary as warnings, so that I know my analysis was over a partial dataset.
17. As a personal finance owner, I want each transaction to carry the source app, an explicit direction (in/out), a signed XOF amount, an ISO timestamp, the original raw text, and the counterparty when the app exposes it, so that downstream analysis is unambiguous.
18. As a personal finance owner, I want missing-year dates resolved to the current year (and explicit years honored when shown), so that timestamps are sortable across the unified list.
19. As a personal finance owner, I want each app's transaction-type label preserved verbatim ("Sent to", "Transfert effectué", "Paiement Woyofal effectué"), so that I don't lose the signal that comes from the app's own taxonomy.
20. As a personal finance owner, I want the default summary in markdown on stdout, so that I can read it directly in the terminal or paste it into notes.
21. As a personal finance owner, I want the LLM call to include only the filtered transactions (not the entire scraped pool), so that the analysis stays focused and the prompt is efficient.
22. As a personal finance owner, I want the script to keep scrolling each app's transaction list until either the lower date bound is met or the list ends or a safety cap is reached, so that pagination is automatic and bounded.
23. As a personal finance owner, I want the script to gracefully return what it has when it cannot scroll far enough, so that a partial result is better than no result.
24. As a personal finance owner, I want the LLM analyzer to use Claude Sonnet (4.6 or 4.7), so that I get good analysis without paying Opus prices for what is mostly aggregation.
25. As a personal finance owner, I want my Anthropic API key read from an environment variable (with `.env` support), so that secrets stay out of the repo.
26. As a future-me, I want the project structured so I can later add PIN-based auth and run the tool unattended on a schedule, so that I can graduate from "manual fingerprint" to "fully automated".
27. As a future-me, I want the project structured so I can later add cross-run deduplication and a persistent transaction store, so that I can build a longitudinal view without re-scraping every time.
28. As a developer of this tool, I want each per-app parser tested against a frozen view-hierarchy fixture, so that UI changes are caught early and parsers don't silently drift.
29. As a developer of this tool, I want the filter logic tested as a pure function, so that bounds, last-N semantics, and keyword matching are correct without device dependencies.
30. As a developer of this tool, I want a clean separation between "drive the device" and "parse a hierarchy", so that I can iterate on parsers without owning a device.

## Implementation decisions

### Apps in scope (v1)

- Wave (`com.wave.personal`)
- Djamo (`com.djamo.app`)
- mySunu / Sunu Bank (`com.mysunu.bank`) — navigation TBD; failed to load during design session, parked
- Orange Money / My Orange Senegal (`com.orange.myorange.osn`)

### Architecture

A single Python driver script orchestrates: input parsing, per-app device automation, parsing, aggregation, filtering, persistence, and LLM analysis. Maestro is used as a UI driver via its CLI; flows are stored as YAML artifacts per app. The LLM call is the final stage, not the orchestrator. No standalone Maestro-only solution; no Claude-as-orchestrator pattern.

### Modules

The codebase is organized around eight modules. Per-app variants share interfaces so the orchestrator stays dumb.

- **Per-app `Extractor`** (one per app). Common interface: given a `MaestroDriver`, returns `(list[Transaction], error_or_none)`. Encapsulates: launch, post-auth wait, navigation to the full transaction list, scroll-and-collect, dedup within run, year resolution, and delegating raw parsing to its `HierarchyParser`. Continues silently on partial failure (returns what it has plus an error tag).
- **Per-app `HierarchyParser`** (one per app). Pure function. Input: a Maestro view-hierarchy CSV dump. Output: `list[Transaction]`. No device or filesystem access. This is the deepest and most-tested module: per-app text patterns, locale-aware date parsing, currency/sign conventions, and section-header year inheritance all live here.
- **`MaestroDriver`**. Thin wrapper over Maestro CLI subprocess invocations. Methods: `launch_app(app_id)`, `inspect_hierarchy() -> str`, `tap(text)`, `swipe(direction, duration)`, `back()`. Single seam between our code and Maestro; swappable in tests.
- **`AuthDetector`**. Generic across apps. Polls the view hierarchy on a 1s interval looking for a per-app landmark element (config, not code), with a 30s timeout. On timeout, falls back to a stdin "press Enter to continue" prompt. Per-app landmarks: Wave = `Send` text; Djamo = `Déposer de l'argent`; OM = `Voir plus`; mySunu = TBD.
- **`Filter`**. Pure function. Applies, in order: case-insensitive keyword match against description and counterparty, inclusive date range, then "last 10 globally" trimming when no date range was provided. To make "last 10" robust, the orchestrator fetches an initial buffer of ~20 most recent per app before calling the filter.
- **`RunPersistor`**. Writes each run to `runs/{ISO-timestamp-Z}.json` containing `{ run: { started_at, ended_at, command, inputs, apps_used, errors }, transactions: [...] }`. No reads in v1; replay is a v2 feature.
- **`LlmAnalyzer`**. Two methods: `summarize(transactions, range, keyword, warnings) -> markdown` and `ask(transactions, question) -> markdown`. Builds prompts, calls the Anthropic SDK with Claude Sonnet (4.6 or 4.7), and returns markdown. Uses prompt caching on the transaction-context block since both summary and ask paths share that context.
- **CLI entry point**. Parses argv, instantiates modules, orchestrates the run. Necessarily shallow.

### Schema

```
Transaction:
  source_app:           "wave" | "djamo" | "mysunu" | "orange_money"
  amount:               int                # signed XOF whole units; negative = outgoing
  currency:             str                # "XOF" for v1
  direction:            "in" | "out"       # explicit, derived from amount sign
  timestamp:            str                # ISO-8601 with offset; Africa/Dakar = +00:00
  timestamp_precision:  "minute" | "day"
  transaction_type:     str | null         # raw label as shown by the app
  counterparty:         str | null         # extracted where the app exposes it cleanly
  description:          str                # readable description for humans
  raw_text:             str                # original text content for audit/debug
```

`amount` is a signed integer because XOF has no fractional unit; this avoids float precision bugs. `direction` is kept alongside the sign because LLMs read enums more reliably than sign characters. `raw_text` exists so a future parser misclassification can be debugged without re-scraping.

Year resolution rule: if the displayed date string lacks a year, use today's year; if the date string contains a year, honor it. Djamo and Orange Money display year on day-section headers; the parser propagates the most recent header's year to subsequent rows. Wave's transaction list shows no year on rows in the current-year case, so the rule applies directly.

### Inputs and CLI

```
python -m transactions [OPTIONS]

  --keyword TEXT           Case-insensitive filter against description and counterparty
  --start YYYY-MM-DD       Lower date bound (inclusive)
  --end YYYY-MM-DD         Upper date bound (inclusive); defaults to today (local)
  --apps wave,djamo,...    Subset of apps; defaults to all four
  --ask TEXT               Free-form question for the LLM
  --json                   Dump raw transaction JSON; skip LLM
  --no-llm                 Skip LLM entirely (synonym semantics differ from --json: pretty
                           transactions instead of raw JSON)
  --verbose                Debug logging
```

Defaults and edge cases:

- "Last 10" default semantics: 10 most recent globally across the selected apps, sorted by timestamp descending. The orchestrator fetches a per-app buffer of ~20 most recent before merging and trimming.
- All date bounds inclusive on both ends.
- Africa/Dakar is UTC+0; all stored timestamps use `+00:00`.
- `--ask` and `--json` together is an error.
- `--ask` without `--json` runs the question; no `--ask` means the default summary.

### Auth and failure handling

- Auth: human-in-the-loop fingerprint. On each app launch, the driver waits up to 30s for the per-app landmark element to appear in the hierarchy, polling every 1s. If detected, proceed silently. If not, prompt on stdin "authenticate {app} now, then press Enter".
- Per-app failure model: each `Extractor` returns `(transactions, error)`. On error, `transactions` is `[]` and an entry `{app, stage, message}` is appended to `run.errors`. Orchestrator never aborts on a single-app failure. LLM summary always includes a warnings section listing failed apps.

### Storage

Hybrid: scrape fresh on every run, persist each run to `runs/{ISO}.json` (gitignored). No cross-run dedup or merge in v1 — apps don't all expose stable transaction IDs, and personal use doesn't yet require it.

### Repo layout

- `flows/` — Maestro YAML flows per app (one navigation flow each)
- `parsers/` — per-app hierarchy parsers (pure)
- `transactions/` — driver package (extractors, filter, persistor, analyzer, CLI)
- `tests/` — parser fixtures and pure-function tests
- `runs/` — gitignored run output

### Secrets

`ANTHROPIC_API_KEY` from environment. `.env` file supported via `python-dotenv` for local convenience; `.env` is gitignored.

### Pagination and stop conditions

For each app's transaction list, scroll until any of:

1. The oldest visible row's date is older than the requested lower date bound.
2. A scroll yields no new rows (end of list).
3. A per-app safety cap on scroll iterations is reached.

If the lower bound was not reached, return what we have without erroring. The "last 10" default uses conditions 2 and 3 only.

## Testing decisions

A good test in this codebase exercises external behavior, not implementation details: it pins down "given input X, the public interface returns Y" without asserting anything about how the function got there. We test the seams that change rarely (parser output schema, filter result, year resolution) and skip the seams that are awkward to set up (real device, live LLM).

Modules with tests in v1:

- **Per-app parsers** — Golden fixtures: a captured `inspect_view_hierarchy` CSV dump per app, committed under `tests/fixtures/{app}.csv`. Each test calls the parser on the fixture and asserts the resulting `Transaction[]` matches a committed expected JSON. UI changes that break a parser produce an obvious diff. New apps are tested by capturing a fresh fixture and writing the expected JSON.
- **Filter** — Pure-function tests: keyword case-insensitivity, date-bound inclusivity at both ends, "last 10 globally" trimming with mismatched per-app counts, empty input, no-match.
- **Year resolution** — Pure-function tests for the "missing year = current year" and "use displayed year when present" rules; specifically tests around section-header propagation (Djamo, OM) and the all-rows-no-year case (Wave).

Modules without tests in v1:

- **MaestroDriver** — Would require a connected device; manual integration testing only.
- **LlmAnalyzer** — Live LLM responses are non-deterministic; manual smoke test only. Prompt construction can be unit-tested if it grows complex.
- **RunPersistor** — Trivial JSON write; covered by manual end-to-end runs.
- **CLI** — Covered by manual end-to-end runs.

No prior art in the repo (greenfield). Test framework: `pytest`, since it's the standard Python choice for fixture-driven testing.

## Out of scope

- **mySunu navigation and parsing** — App failed to load during the design session; the navigation path and hierarchy shape are unverified. Treated as a parked sub-task; the architecture supports it as soon as we capture a fixture.
- **Orange Money `Exporter` button** — May produce a structured CSV/PDF that bypasses scraping entirely. Worth investigating but not blocking v1; logged as a follow-up.
- **PIN-based auth** — All four apps accept PIN as an alternative to biometric, which would enable fully unattended runs (cron, headless). Deliberately deferred to v2 because v1 is already useful with manual auth and PIN storage adds a security surface.
- **Cross-run dedup and persistent transaction store** — v1 scrapes fresh each run. Without stable transaction IDs on Wave/Djamo, cross-run dedup needs heuristic keys; defer until we have real run history to validate against.
- **Multi-currency support** — All observed transactions on this device are XOF. Add when a non-XOF transaction appears.
- **Vision-based extraction** — Held in reserve as a fallback if a future app blocks accessibility or renders amounts as non-text glyphs. Not used in v1 since all three inspected apps expose transaction text in the accessibility tree.
- **Replay mode** — Re-running analysis against a saved run JSON without re-scraping is an obvious next feature but not in v1.
- **Categorization stored on each transaction** — v1 lets the LLM categorize at analysis time. Persisting category labels per transaction is a v2 concern that depends on whether we want stable categories or LLM-derived ones.
- **Phone-number extraction from descriptions** — Wave shows phone numbers embedded in descriptions ("Sent to Kabe D 78 457 92 79"). The LLM can extract them on demand; we don't need a structured field for v1.
- **Normalization of transaction-type labels across apps** — v1 preserves each app's vocabulary verbatim ("Sent to" vs "Transfert effectué" vs "À My"). Cross-app normalization is a v2 concern that depends on whether the LLM benefits from it.
- **Scheduled / cron execution** — Blocked on PIN-based auth.
- **Web UI / mobile UI** — CLI only.

## Further notes

### Per-app parsing notes captured during design

Each app exposes its transaction list slightly differently. The per-app parsers handle these without leaking format details to the rest of the system.

- **Wave**: each row is a clickable container with three sibling `TextView`s (description, signed amount with `F` suffix and period thousands separator, date as `Apr 29, 21:19` without year). English locale. Direction encoded as a leading `-` for outgoing or no sign for incoming. Counterparty embedded in description text.
- **Djamo**: each row is a single `View` with a multi-line `accessibilityText` joined by `\n` (description, signed amount with ` F` suffix and period thousands separator, date as `30 avr. - 10:15` without year). French locale. Direction encoded as a leading `+` or `-`. Day-section headers carry the year as `DD/MM/YYYY`. The first row under each header concatenates the header date into its own `accessibilityText`; subsequent rows do not.
- **Orange Money**: each row is a single `View` with a multi-line `accessibilityText` (transaction-type label, signed amount with ` F` suffix and space thousands separator, counterparty as its own line, time as `HH:MM`). French locale. Day-section headers carry the year as `29 avril 2026`. Counterparty is the cleanest of the three apps — exposed as a separate line rather than embedded.
- **mySunu**: TBD. Inspection was deferred during the design session due to a launch failure.

### Per-app navigation paths

- **Wave**: launch via `am`/`monkey`, scroll down on home, tap the `Search` pill at the bottom of the recent-transactions preview, lands on the `Transactions` screen.
- **Djamo**: launch, scroll down on home, tap `Tout afficher` link, lands on the `Transactions` screen.
- **Orange Money**: launch, tap `Voir plus` on home, lands on the `Historique` screen.
- **mySunu**: TBD.

`adb shell monkey -p {app_id} -c android.intent.category.LAUNCHER 1` is the reliable launch path; some apps refuse Maestro's `launchApp` directly.

### LLM prompt shape

The default summary prompt receives the filtered transactions plus run metadata (range covered, count per app, warnings) and asks for: totals (in/out/net XOF), top counterparties by absolute volume, LLM-derived categories with totals, and 2-3 sentences of "what stands out." The `--ask` prompt receives the same transaction context plus the user's question and asks for a direct answer grounded in the data. Both paths use prompt caching on the transaction-context block; even though we run one call per invocation, the cache is useful when iterating on `--ask` queries.

### Locale and timezone

All four apps render in either English (Wave) or French (Djamo, mySunu, Orange Money). The parsers map French month abbreviations (`janv.`, `févr.`, `mars`, `avr.`, `mai`, `juin`, `juil.`, `août`, `sept.`, `oct.`, `nov.`, `déc.`) and full names (`avril`, ...) to month integers. Africa/Dakar is UTC+0 year-round, which simplifies timestamp construction.
