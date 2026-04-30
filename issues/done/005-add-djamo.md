## Parent PRD

`issues/prd.md`

## What to build

Add Djamo as the second supported app. After this slice, `--apps wave,djamo` produces a merged transaction list across both apps with correct French-locale parsing, year resolution from day-section headers, and consistent behavior with all the filters, output flags, and pagination already shipped. The orchestrator becomes genuinely multi-app: it loops over selected apps in order, prompts the user to authenticate each in turn, and merges results.

Scope of this slice:

- `flows/djamo.yaml` Maestro flow (or equivalent in-driver code) for the navigation path captured in the PRD: launch via `adb shell monkey -p com.djamo.app -c android.intent.category.LAUNCHER 1`, scroll down on home, tap `Tout afficher`, land on `Transactions` screen.
- `DjamoHierarchyParser` (pure): consumes a Djamo hierarchy CSV dump and returns `list[Transaction]`. Handles:
  - Multi-line `accessibilityText` rows joined by `\n` (description, signed amount, date string).
  - French amount format: ` F` suffix with a space, period as thousands separator (`-500.000 F`).
  - French date format: `30 avr. - 10:15` (no year on row).
  - Day-section headers in `DD/MM/YYYY` form. The parser tracks the most recent header and stamps subsequent rows with its year.
  - First row under each header concatenates the header date into its own `accessibilityText` (per the captured Djamo hierarchy notes in the PRD); the parser handles this case without misattributing the date.
  - Direction encoded as a leading `+` (in) or `-` (out) on the amount.
- `DjamoExtractor`: orchestrates launch → auth wait (landmark = `Déposer de l'argent`) → navigation → scroll-and-collect → delegate to parser. Reuses the generic scroll loop and within-run dedup from slice 4.
- `AuthDetector` configured with Djamo's landmark.
- CLI flag `--apps wave,djamo,...` is wired up: defaults to all apps, accepts a comma-separated subset, validates app names.
- Orchestrator iterates the selected apps in order, prompts the user per app, merges results, applies global filters (Filter is unchanged — already operates on the merged list).
- `tests/fixtures/djamo.csv` captured from the device and committed.
- `tests/test_djamo_parser.py` runs the parser against the fixture and asserts expected transactions including correct year propagation from section headers.

## Acceptance criteria

- [ ] `python -m transactions --apps djamo` runs Djamo end-to-end: launches it, prompts for fingerprint, navigates to the `Transactions` screen, scrolls if needed, returns a merged result.
- [ ] `python -m transactions --apps wave,djamo` runs both apps in sequence and returns a merged transaction list sorted by timestamp descending.
- [ ] `python -m transactions` (no `--apps`) runs all currently-supported apps (Wave + Djamo) with the same behavior as explicitly listing them.
- [ ] `python -m transactions --apps bogus` exits non-zero with a clear error.
- [ ] Djamo transactions in the output have correct year resolution: rows under the `30/04/2026` header are stamped with year 2026, rows under `27/04/2026` are stamped with year 2026, and so on. No rows have an "inferred" year flag — the rule is deterministic.
- [ ] `tests/test_djamo_parser.py` parses `tests/fixtures/djamo.csv` and asserts the resulting transactions match a committed expected JSON.
- [ ] All previously-passing tests still pass.

## Blocked by

- Blocked by `issues/004-pagination-and-within-run-dedup.md`

## User stories addressed

Reference by number from the parent PRD:

- User story 1 (broader — now multi-app)
- User story 11
