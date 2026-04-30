## Parent PRD

`issues/prd.md`

## What to build

Make the orchestrator tolerant to per-app failures. After this slice, if any selected app fails to launch, fails to navigate, fails to authenticate, or returns no parseable rows, the run continues with the remaining apps and the LLM summary surfaces a `Warnings` section listing what failed. With Djamo and Wave both present (post-slice-5), this is the first slice where the behavior is meaningfully demoable: deliberately break one app and verify the other still completes.

Scope of this slice:

- Each `Extractor.extract` returns `(transactions, error_or_none)` rather than raising. Errors caught from any stage (launch, auth wait, navigation, scroll, parse) are wrapped in a structured error object: `{app, stage, message}`.
- The orchestrator calls each selected app's extractor inside a try/except boundary as a defense-in-depth measure (an extractor should not raise, but if it does, the orchestrator catches it and records `{app, stage: "unknown", message: str(exc)}`).
- All errors collected into `run.errors[]` in the persisted run JSON.
- `LlmAnalyzer.summarize` prompt receives the warnings list as part of run metadata. The summary template includes a `Warnings` section that lists failed apps and the reason, when any are present. When there are no warnings, the section is omitted.
- The orchestrator never aborts the whole run because of a single-app failure. The CLI exits zero as long as the LLM call (if any) completed and the run was persisted, even when some apps failed.
- A new exit-code convention: zero for "ran successfully (possibly with warnings)", non-zero for "fatal error before reaching the LLM" (e.g., bad CLI args, missing API key on a path that needs it, all selected apps failed and there's nothing to analyze).

## Acceptance criteria

- [ ] When Djamo deliberately fails (e.g., the app is force-stopped between auth and navigation, or the landmark never appears and the user declines the fallback), the run still completes for Wave and the LLM summary includes a `Warnings` section naming Djamo and a stage.
- [ ] The persisted `runs/{ISO}.json` for that run contains a non-empty `errors` array with at least one entry of the form `{app: "djamo", stage: ..., message: ...}`.
- [ ] When all selected apps fail, the CLI exits non-zero and does not call the LLM.
- [ ] When at least one app succeeds and the LLM call returns, the CLI exits zero regardless of how many other apps failed.
- [ ] When there are no warnings, the LLM summary does not include a `Warnings` section.
- [ ] Exit codes documented in `--help` or a top-level docstring.

## Blocked by

- Blocked by `issues/005-add-djamo.md`

## User stories addressed

Reference by number from the parent PRD:

- User story 15
- User story 16
