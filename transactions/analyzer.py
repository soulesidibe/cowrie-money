import json

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    TextBlock,
    query,
)

from transactions.schema import Transaction

DEFAULT_MODEL = "claude-sonnet-4-6"

_SYSTEM_PROMPT = (
    "You analyze a list of personal mobile-money and banking transactions in XOF. "
    "Always ground your output in the data provided. Output is markdown printed in a terminal."
)

_SUMMARY_INSTRUCTIONS = (
    "Produce a default summary with these sections in order:\n"
    "1. Date range covered (start = oldest tx, end = newest tx).\n"
    "2. Counts: total and per source_app.\n"
    "3. Totals in XOF: incoming, outgoing, net (round amounts already in whole units).\n"
    "4. Top counterparties by absolute volume (extract from the description when "
    "the counterparty field is null).\n"
    "5. Categories you derive (transport, food, bills, transfer, etc.) with totals.\n"
    "6. A 2-3 sentence commentary on what stands out.\n"
    "7. If a Warnings list is non-empty, add a final 'Warnings' section listing failed apps."
)

_ASK_INSTRUCTIONS = (
    "Answer the user's question grounded in the transactions context above. "
    "Cite specific transactions when relevant. Output markdown."
)


def _build_context_block(
    transactions: list[Transaction],
    run_inputs: dict,
    warnings: list[dict],
) -> str:
    payload = json.dumps(
        {
            "transactions": [t.to_dict() for t in transactions],
            "run_inputs": run_inputs,
            "warnings": warnings,
        },
        ensure_ascii=False,
    )
    return f"<transactions_context>\n{payload}\n</transactions_context>"


def build_summary_prompt(
    transactions: list[Transaction],
    *,
    run_inputs: dict,
    warnings: list[dict],
) -> str:
    context = _build_context_block(transactions, run_inputs, warnings)
    return f"{context}\n\n{_SUMMARY_INSTRUCTIONS}"


def build_ask_prompt(
    transactions: list[Transaction],
    *,
    run_inputs: dict,
    warnings: list[dict],
    question: str,
) -> str:
    context = _build_context_block(transactions, run_inputs, warnings)
    return f"{context}\n\n{_ASK_INSTRUCTIONS}\n\nQuestion: {question}"


class LlmAnalyzer:
    def __init__(self, *, model: str = DEFAULT_MODEL):
        self.model = model

    async def summarize(
        self,
        transactions: list[Transaction],
        *,
        run_inputs: dict,
        warnings: list[dict],
    ) -> str:
        prompt = build_summary_prompt(
            transactions, run_inputs=run_inputs, warnings=warnings,
        )
        return await self._run(prompt)

    async def ask(
        self,
        transactions: list[Transaction],
        *,
        question: str,
        run_inputs: dict,
        warnings: list[dict],
    ) -> str:
        prompt = build_ask_prompt(
            transactions,
            run_inputs=run_inputs,
            warnings=warnings,
            question=question,
        )
        return await self._run(prompt)

    async def _run(self, prompt: str) -> str:
        options = ClaudeAgentOptions(
            model=self.model,
            system_prompt=_SYSTEM_PROMPT,
            allowed_tools=[],
            setting_sources=[],
        )
        chunks: list[str] = []
        async for message in query(prompt=prompt, options=options):
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        chunks.append(block.text)
        return "".join(chunks)
