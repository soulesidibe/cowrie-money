## Parent PRD

`issues/prd.md`

## What to build

Add Orange Money as the third supported app. After this slice, `--apps wave,djamo,orange_money` (or the default of all apps) produces a merged transaction list with correct French long-form date parsing, year propagation from day-section headers, and counterparty extracted as a separate field rather than embedded in the description. The per-app failure handling from the previous slice is automatically inherited.

Scope of this slice:

- `flows/orange_money.yaml` Maestro flow (or equivalent in-driver code) for the navigation path captured in the PRD: launch via `adb shell monkey -p com.orange.myorange.osn -c android.intent.category.LAUNCHER 1`, tap `Voir plus` on home, land on `Historique` screen.
- `OrangeMoneyHierarchyParser` (pure): consumes an OM hierarchy CSV dump and returns `list[Transaction]`. Handles:
  - Multi-line `accessibilityText` rows joined by `\n`: transaction-type label, signed amount, counterparty (separate line), `HH:MM` time.
  - French amount format: ` F` suffix, **space as thousands separator** (`- 52 800 F`). Note this differs from Djamo (period) and Wave (period without space).
  - Day-section headers in long French form, e.g. `29 avril 2026`. The parser maps the French month names (`janvier`, `février`, `mars`, `avril`, `mai`, `juin`, `juillet`, `août`, `septembre`, `octobre`, `novembre`, `décembre`) to month integers and stamps subsequent rows with the header's date.
  - Counterparty is the cleanest of the three apps: parser surfaces it as the `counterparty` schema field directly rather than embedding it in `description`.
  - Direction encoded as a leading `+` or `-` (with an optional space) on the amount.
- `OrangeMoneyExtractor`: orchestrates launch → auth wait (landmark = `Voir plus` on home, then `Historique` after the tap) → navigation → scroll-and-collect → delegate to parser. Reuses the generic scroll loop and within-run dedup.
- `AuthDetector` configured with OM's landmark.
- CLI `--apps` accepts `orange_money` as a value.
- `tests/fixtures/orange_money.csv` captured from the device and committed.
- `tests/test_orange_money_parser.py` runs the parser against the fixture and asserts expected transactions including the counterparty field, year propagation, and the space-thousands amount format.

## Acceptance criteria

- [ ] `python -m transactions --apps orange_money` runs OM end-to-end and returns transactions.
- [ ] `python -m transactions` (no `--apps`) runs Wave + Djamo + Orange Money and merges the results.
- [ ] OM transactions in the output have `counterparty` populated as a separate field for rows where the app exposes one (e.g. `SONATELFIXE`, `Mon numéro`, a phone number, a Woyofal code line).
- [ ] OM transactions are parsed correctly across the space-thousands format: `- 52 800 F` parses to `amount = -52800`.
- [ ] Year resolution from OM section headers works across a year boundary (if the captured fixture spans one).
- [ ] `tests/test_orange_money_parser.py` parses `tests/fixtures/orange_money.csv` and asserts the resulting transactions match a committed expected JSON.
- [ ] All previously-passing tests still pass.

## Blocked by

- Blocked by `issues/006-per-app-failure-handling.md`

## User stories addressed

Reference by number from the parent PRD:

- User story 1 (broader — now three apps)
