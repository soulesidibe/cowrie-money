from transactions.filter import filter_transactions
from transactions.schema import Transaction


def _tx(timestamp: str, amount: int = -100) -> Transaction:
    return Transaction(
        source_app="wave",
        amount=amount,
        currency="XOF",
        direction="out" if amount < 0 else "in",
        timestamp=timestamp,
        timestamp_precision="minute",
        transaction_type=None,
        counterparty=None,
        description="t",
        raw_text="t",
    )


def test_last_n_returns_n_most_recent_sorted_descending():
    txs = [
        _tx("2026-04-22T15:19:00+00:00"),
        _tx("2026-04-30T12:35:00+00:00"),
        _tx("2026-04-25T15:46:00+00:00"),
    ]

    out = filter_transactions(txs, last_n=2)

    assert [t.timestamp for t in out] == [
        "2026-04-30T12:35:00+00:00",
        "2026-04-25T15:46:00+00:00",
    ]


def test_last_n_returns_all_when_fewer_than_n():
    txs = [_tx("2026-04-22T15:19:00+00:00"), _tx("2026-04-25T15:46:00+00:00")]

    out = filter_transactions(txs, last_n=10)

    assert len(out) == 2
    assert out[0].timestamp == "2026-04-25T15:46:00+00:00"


def test_last_n_on_empty_input_returns_empty():
    assert filter_transactions([], last_n=10) == []
