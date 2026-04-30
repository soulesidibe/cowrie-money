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
        context = json.dumps(
            {
                "transactions": [t.to_dict() for t in transactions],
                "run_inputs": run_inputs,
                "warnings": warnings,
            },
            ensure_ascii=False,
        )
        prompt = (
            f"<transactions_context>\n{context}\n</transactions_context>\n\n"
            f"{_SUMMARY_INSTRUCTIONS}"
        )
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
