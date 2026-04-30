from datetime import date

from transactions.filter import filter_transactions
from transactions.schema import Transaction


def _tx(
    timestamp: str,
    *,
    amount: int = -100,
    description: str = "t",
    counterparty: str | None = None,
) -> Transaction:
    return Transaction(
        source_app="wave",
        amount=amount,
        currency="XOF",
        direction="out" if amount < 0 else "in",
        timestamp=timestamp,
        timestamp_precision="minute",
        transaction_type=None,
        counterparty=counterparty,
        description=description,
        raw_text="t",
    )


def test_keyword_match_is_case_insensitive_against_description():
    txs = [
        _tx("2026-04-22T15:19:00+00:00", description="Sent to Djamo"),
        _tx("2026-04-25T15:46:00+00:00", description="Sent to Wave Friend"),
    ]

    out = filter_transactions(txs, keyword="djamo")

    assert [t.description for t in out] == ["Sent to Djamo"]


def test_keyword_match_falls_back_to_counterparty():
    txs = [
        _tx("2026-04-22T15:19:00+00:00", description="Transfer", counterparty="SONATEL"),
        _tx("2026-04-25T15:46:00+00:00", description="Transfer", counterparty="Other"),
    ]

    out = filter_transactions(txs, keyword="sonatel")

    assert [t.counterparty for t in out] == ["SONATEL"]


def test_date_bounds_are_inclusive_at_both_ends():
    txs = [
        _tx("2026-03-31T23:59:00+00:00"),
        _tx("2026-04-01T00:00:00+00:00"),
        _tx("2026-04-15T12:00:00+00:00"),
        _tx("2026-04-30T23:59:00+00:00"),
        _tx("2026-05-01T00:00:00+00:00"),
    ]

    out = filter_transactions(txs, start=date(2026, 4, 1), end=date(2026, 4, 30))

    assert [t.timestamp for t in out] == [
        "2026-04-30T23:59:00+00:00",
        "2026-04-15T12:00:00+00:00",
        "2026-04-01T00:00:00+00:00",
    ]


def test_last_n_trims_to_n_when_buffer_is_larger():
    txs = [_tx(f"2026-04-{day:02d}T12:00:00+00:00") for day in range(1, 26)]

    out = filter_transactions(txs, last_n=10)

    assert len(out) == 10
    assert out[0].timestamp == "2026-04-25T12:00:00+00:00"
    assert out[-1].timestamp == "2026-04-16T12:00:00+00:00"


def test_last_n_returns_all_when_buffer_is_smaller():
    txs = [_tx(f"2026-04-{day:02d}T12:00:00+00:00") for day in range(1, 6)]

    out = filter_transactions(txs, last_n=10)

    assert len(out) == 5
    assert out[0].timestamp == "2026-04-05T12:00:00+00:00"


def test_empty_input_returns_empty():
    assert filter_transactions([], last_n=10) == []
    assert filter_transactions([], keyword="anything") == []
    assert filter_transactions([], start=date(2026, 4, 1), end=date(2026, 4, 30)) == []


def test_keyword_no_match_returns_empty():
    txs = [
        _tx("2026-04-22T15:19:00+00:00", description="Sent to Djamo"),
        _tx("2026-04-25T15:46:00+00:00", description="Sent to Wave Friend"),
    ]

    out = filter_transactions(txs, keyword="orange")

    assert out == []
