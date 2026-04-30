import json

from transactions.analyzer import build_ask_prompt, build_summary_prompt
from transactions.schema import Transaction


def _tx(description: str) -> Transaction:
    return Transaction(
        source_app="wave",
        amount=-500,
        currency="XOF",
        direction="out",
        timestamp="2026-04-22T15:19:00+00:00",
        timestamp_precision="minute",
        transaction_type="Sent to",
        counterparty=None,
        description=description,
        raw_text=description,
    )


def _extract_context_block(prompt: str) -> str:
    start = prompt.index("<transactions_context>") + len("<transactions_context>\n")
    end = prompt.index("</transactions_context>")
    return prompt[start:end].strip()


def test_summary_prompt_starts_with_context_block():
    txs = [_tx("Sent to Djamo")]
    inputs = {"keyword": None, "start": None, "end": None}

    prompt = build_summary_prompt(txs, run_inputs=inputs, warnings=[])

    assert prompt.startswith("<transactions_context>")
    parsed = json.loads(_extract_context_block(prompt))
    assert parsed["transactions"][0]["description"] == "Sent to Djamo"
    assert parsed["run_inputs"] == inputs
    assert parsed["warnings"] == []


def test_ask_prompt_starts_with_same_context_block_as_summary():
    txs = [_tx("Sent to Djamo")]
    inputs = {"keyword": "djamo", "start": None, "end": None}

    summary = build_summary_prompt(txs, run_inputs=inputs, warnings=[])
    ask = build_ask_prompt(
        txs, run_inputs=inputs, warnings=[], question="how much to djamo?",
    )

    assert _extract_context_block(summary) == _extract_context_block(ask)


def test_ask_prompt_places_question_after_context():
    txs = [_tx("Sent to Djamo")]
    inputs = {"keyword": None, "start": None, "end": None}

    prompt = build_ask_prompt(
        txs,
        run_inputs=inputs,
        warnings=[],
        question="what did I spend on transport",
    )

    context_end = prompt.index("</transactions_context>")
    question_pos = prompt.index("what did I spend on transport")
    assert question_pos > context_end


def test_ask_prompt_includes_question_verbatim():
    prompt = build_ask_prompt(
        [],
        run_inputs={},
        warnings=[],
        question="totals by counterparty",
    )

    assert "totals by counterparty" in prompt


def test_summary_prompt_carries_warnings_into_context_block():
    warnings = [{"app": "djamo", "stage": "auth_wait", "message": "user declined"}]

    prompt = build_summary_prompt([], run_inputs={}, warnings=warnings)

    parsed = json.loads(_extract_context_block(prompt))
    assert parsed["warnings"] == warnings
