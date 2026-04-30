from datetime import date, datetime

from transactions.schema import Transaction


def filter_transactions(
    transactions: list[Transaction],
    *,
    keyword: str | None = None,
    start: date | None = None,
    end: date | None = None,
    last_n: int | None = None,
) -> list[Transaction]:
    result = list(transactions)

    if keyword:
        needle = keyword.casefold()
        result = [t for t in result if _matches_keyword(t, needle)]

    if start is not None or end is not None:
        result = [t for t in result if _within_bounds(t, start, end)]

    sorted_desc = sorted(result, key=lambda t: t.timestamp, reverse=True)
    if last_n is not None:
        sorted_desc = sorted_desc[:last_n]
    return sorted_desc


def _matches_keyword(t: Transaction, needle: str) -> bool:
    haystacks = [t.description or ""]
    if t.counterparty:
        haystacks.append(t.counterparty)
    return any(needle in s.casefold() for s in haystacks)


def _within_bounds(t: Transaction, start: date | None, end: date | None) -> bool:
    d = datetime.fromisoformat(t.timestamp).date()
    if start is not None and d < start:
        return False
    if end is not None and d > end:
        return False
    return True
