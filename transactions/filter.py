from transactions.schema import Transaction


def filter_transactions(
    transactions: list[Transaction],
    *,
    last_n: int | None = None,
) -> list[Transaction]:
    sorted_desc = sorted(transactions, key=lambda t: t.timestamp, reverse=True)
    if last_n is not None:
        sorted_desc = sorted_desc[:last_n]
    return sorted_desc
