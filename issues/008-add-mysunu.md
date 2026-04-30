## Parent PRD

`issues/prd.md`

## What to build

Add mySunu (Sunu Bank) as the fourth and final supported app for v1. mySunu's structure is unknown — the app failed to load during the design session, so navigation, accessibility-tree shape, locale, amount format, and date format all still need to be discovered live. This slice is **HITL**: it requires an interactive session at the device with the user authenticating, navigating, and confirming the captured fixture before the parser is built.

Scope of this slice:

1. **Live exploration session.** Launch mySunu, work through any onboarding or load issues that prevented inspection during the design pass, navigate to the transaction list with the user driving. Capture screenshots and hierarchy dumps along the way. Document the navigation path in the same form as the other three apps in the PRD's "Per-app navigation paths" note.
2. **Fixture capture.** Once the transaction list is reachable, save a hierarchy dump to `tests/fixtures/mysunu.csv` and a screenshot to `tests/fixtures/mysunu.png`.
3. **Hierarchy shape decision.** Determine whether mySunu's rows look like Wave (sibling TextViews), Djamo/OM (multi-line `accessibilityText`), or something else entirely. If something else, surface that as a design check with the user before writing the parser. If accessibility is blocked or the tree is empty, escalate: vision fallback was held in reserve in the PRD for exactly this case, but enabling it requires its own design pass.
4. **Parser implementation.** `MySunuHierarchyParser` (pure), structured per the captured fixture. Locale, amount format, date format, direction encoding, counterparty handling all derived from the fixture.
5. **Extractor implementation.** `MySunuExtractor` with the navigation flow, auth wait landmark, scroll loop, dedup.
6. **Auth landmark.** Identify a stable post-auth element to wire into `AuthDetector`.
7. **Tests.** `tests/test_mysunu_parser.py` running against the captured fixture, asserting an expected JSON committed alongside.
8. **Default app set.** Add `mysunu` to the default `--apps` list so a no-flag run includes it.

## Acceptance criteria

- [ ] mySunu's navigation path documented in code (in the same shape as the other apps).
- [ ] `tests/fixtures/mysunu.csv` and `tests/fixtures/mysunu.png` committed.
- [ ] `MySunuHierarchyParser` implemented and tested via `tests/test_mysunu_parser.py`; test passes against the fixture.
- [ ] `python -m transactions --apps mysunu` runs end-to-end and returns transactions.
- [ ] `python -m transactions` (no `--apps`) now runs all four apps.
- [ ] If accessibility is blocked or the tree turns out unparseable, this slice escalates to a design pass on the vision fallback rather than ship a half-broken parser.
- [ ] Per-app failure handling from slice 6 covers any remaining mySunu instability — a flaky launch should not break runs that include other apps.

## Blocked by

- Blocked by `issues/007-add-orange-money.md`

## User stories addressed

Reference by number from the parent PRD:

- User story 1 (full coverage — all four apps)
