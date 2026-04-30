## Parent PRD

`issues/prd.md`

## What to build

Upgrade the per-app extractor from "single screen" to a real scroll loop bounded by the requested date range. After this slice, providing `--start 2026-01-01` causes Wave's extractor to scroll down through the `Transactions` screen until either the lower bound is reached, the list ends, or a per-app safety cap is hit — and either way the run completes successfully with whatever was collected.

Scope of this slice:

- Generic scroll loop available to extractors. After each scroll, the extractor re-captures the hierarchy and feeds new rows to the parser.
- Within-run dedup keyed on `(source_app, raw_text)` so repeating rows that appear in two consecutive captures are not double-counted.
- Three stop conditions, evaluated in order each iteration:
  1. The oldest visible row's timestamp is older than the requested `--start` (lower bound met).
  2. A scroll yields no new rows (end of list reached).
  3. A per-app safety cap on scroll iterations is reached.
- "Return what we have" graceful path: when condition 3 fires before condition 1, the extractor returns the collected transactions without raising. The run completes; the LLM summary surfaces it implicitly because the transactions list is what it is.
- The "last 10 globally" path (no `--start`) uses conditions 2 and 3 only — it does not need to scroll past the buffer of ~20 per app.
- Wave's per-app safety cap is configured (e.g., 30 scroll iterations as a sane default; tunable per app).

## Acceptance criteria

- [ ] `python -m transactions --start 2026-01-01` against Wave scrolls the `Transactions` screen until the oldest visible date is on or before 2026-01-01, then stops.
- [ ] `python -m transactions --start 2020-01-01` against Wave eventually hits either end-of-list or the per-app cap and returns successfully with the transactions collected so far. No exception.
- [ ] `python -m transactions` (no `--start`) collects a buffer of around 20 most recent Wave transactions and stops without exhausting the list.
- [ ] When the same hierarchy capture is processed twice, no duplicate transactions appear in the run output.
- [ ] An automated test exercises within-run dedup with a synthetic two-capture scenario where most rows overlap.
- [ ] An automated test exercises the three stop conditions in the scroll loop using a faked driver.

## Blocked by

- Blocked by `issues/002-filters-and-date-semantics.md`

## User stories addressed

Reference by number from the parent PRD:

- User story 22
- User story 23
