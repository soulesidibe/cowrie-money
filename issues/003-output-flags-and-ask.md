## Parent PRD

`issues/prd.md`

## What to build

Round out the CLI's output surface. After this slice, a user can dump raw transaction JSON for piping (`--json`), skip the LLM entirely while still getting a pretty output (`--no-llm`), or ask Claude a free-form question against the filtered data (`--ask "..."`). The mutual-exclusion rule between `--ask` and `--json` is enforced.

Scope of this slice:

- CLI flag `--json`: bypasses the LLM and prints the filtered transactions as raw JSON on stdout.
- CLI flag `--no-llm`: bypasses the LLM and prints the filtered transactions as a human-readable list (one transaction per block, with all schema fields).
- CLI flag `--ask TEXT`: routes through `LlmAnalyzer.ask` instead of `LlmAnalyzer.summarize`.
- `LlmAnalyzer.ask` implementation: builds a prompt that takes the filtered transactions plus the user's question, returns markdown grounded in the data. Reuses the same prompt-cache block as `summarize` so iterating on `--ask` queries hits cache.
- Mutual exclusion: passing both `--ask` and `--json` exits non-zero with a clear error.
- `--ask` with no other args runs the question against the default (last 10) dataset.
- `--ask` composes correctly with `--keyword`, `--start`, `--end`, `--apps`.

## Acceptance criteria

- [ ] `python -m transactions --json` prints valid JSON to stdout, contains the filtered transactions, and makes no LLM call.
- [ ] `python -m transactions --no-llm` prints a human-readable list of transactions and makes no LLM call.
- [ ] `python -m transactions --ask "what did I spend on transport"` prints a markdown answer grounded in the transactions; the prompt structure includes the transactions context.
- [ ] `python -m transactions --ask foo --json` exits non-zero with a message naming both flags.
- [ ] `python -m transactions --keyword djamo --ask "summarize"` filters by keyword first, then asks; the LLM only sees filtered transactions.
- [ ] No new failing tests introduced; existing tests still pass.

## Blocked by

- Blocked by `issues/001-tracer-wave-end-to-end.md`

## User stories addressed

Reference by number from the parent PRD:

- User story 7
- User story 8
- User story 9
