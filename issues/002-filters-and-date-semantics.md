## Parent PRD

`issues/prd.md`

## What to build

Add the input filtering surface to the CLI and lock down the "last 10 globally" semantics. After this slice, a user can run `python -m transactions --keyword djamo --start 2026-04-01 --end 2026-04-30` and get only matching transactions in the requested window. The default end-date-when-only-start-given rule, the inclusive-bounds rule, the case-insensitive keyword match, and the year resolution rule are all in place.

Scope of this slice:

- CLI flags `--keyword TEXT`, `--start YYYY-MM-DD`, `--end YYYY-MM-DD` parsed and validated. End defaults to today in local time (Africa/Dakar = UTC+0).
- `Filter` upgraded from last-N-only to the full pipeline described in the PRD: case-insensitive keyword match against `description` and `counterparty`, inclusive date bounds on both ends, and "last 10 globally" trimming when no date range is provided.
- "Last 10 globally" robustness: the orchestrator fetches a per-app buffer of the most recent ~20 rows (still single-screen for Wave in this slice, capped at whatever Wave's first screen yields — the buffer-of-20 contract becomes meaningful when pagination lands in the next slice, but the trimming code path works correctly today on smaller buffers too).
- Year resolution rule applied in the parser path (per PRD): missing year resolves to today's year; explicit year (e.g., from a section header in apps that provide one — irrelevant for Wave but the rule is general) is honored verbatim.
- CLI surfaces an error and non-zero exit when `--start` or `--end` cannot be parsed as `YYYY-MM-DD`.
- CLI surfaces an error and non-zero exit when `--end < --start`.
- Filter is unit-tested as a pure function: keyword case-insensitivity, bound inclusivity at both ends, last-10 trimming with a buffer larger than 10, last-10 with a buffer smaller than 10, no-match returns an empty list.
- Year resolution rule is unit-tested: missing-year row resolves to current year; explicit-year row honored as-is.

## Acceptance criteria

- [ ] `python -m transactions --keyword foo` returns only transactions whose `description` or `counterparty` contains `foo` (case-insensitive).
- [ ] `python -m transactions --start 2026-04-01 --end 2026-04-30` returns only transactions whose timestamp falls inside that window inclusive of both endpoints.
- [ ] `python -m transactions --start 2026-04-01` (no end) treats end as today in local time.
- [ ] `python -m transactions` (no filters) returns the 10 most recent transactions globally.
- [ ] `python -m transactions --start 2025-13-01` exits non-zero with a clear error.
- [ ] `python -m transactions --end 2026-04-01 --start 2026-04-30` exits non-zero with a clear error.
- [ ] `tests/test_filter.py` covers: keyword case-insensitivity, both-bounds inclusive, last-10 trim with buffer of 25, last-10 trim with buffer of 5, empty-input returns empty, no-match returns empty.
- [ ] `tests/test_year_resolution.py` covers the missing-year-uses-today and explicit-year-honored cases.
- [ ] All tests pass with `pytest`.

## Blocked by

- Blocked by `issues/001-tracer-wave-end-to-end.md`

## User stories addressed

Reference by number from the parent PRD:

- User story 2
- User story 3
- User story 4
- User story 5
- User story 18
- User story 29
