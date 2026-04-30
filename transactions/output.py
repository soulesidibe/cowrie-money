import json

from transactions.schema import Transaction


def format_json(transactions: list[Transaction]) -> str:
    return json.dumps([t.to_dict() for t in transactions], ensure_ascii=False, indent=2)


def format_pretty(transactions: list[Transaction]) -> str:
    blocks: list[str] = []
    for t in transactions:
        d = t.to_dict()
        lines = [f"{key}: {d[key]}" for key in (
            "source_app",
            "amount",
            "currency",
            "direction",
            "timestamp",
            "timestamp_precision",
            "transaction_type",
            "counterparty",
            "description",
            "raw_text",
        )]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)
