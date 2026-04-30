import json

from transactions.output import format_json, format_pretty
from transactions.schema import Transaction


def _tx(**overrides) -> Transaction:
    base = dict(
        source_app="wave",
        amount=-500,
        currency="XOF",
        direction="out",
        timestamp="2026-04-22T15:19:00+00:00",
        timestamp_precision="minute",
        transaction_type="Sent to",
        counterparty=None,
        description="Sent to Kabe D 78 457 92 79",
        raw_text="Sent to Kabe D 78 457 92 79\n-500 F\nApr 22, 15:19",
    )
    base.update(overrides)
    return Transaction(**base)


def test_format_json_returns_valid_json_with_all_fields():
    txs = [_tx(), _tx(amount=1000, direction="in", description="Received from Mom")]

    out = format_json(txs)

    parsed = json.loads(out)
    assert isinstance(parsed, list)
    assert len(parsed) == 2
    assert parsed[0]["source_app"] == "wave"
    assert parsed[0]["amount"] == -500
    assert parsed[0]["direction"] == "out"
    assert parsed[0]["timestamp"] == "2026-04-22T15:19:00+00:00"
    assert parsed[1]["amount"] == 1000
    assert parsed[1]["description"] == "Received from Mom"


def test_format_json_empty_list_is_empty_array():
    assert json.loads(format_json([])) == []


def test_format_pretty_includes_all_schema_fields_per_transaction():
    txs = [_tx(counterparty="SONATEL")]

    out = format_pretty(txs)

    for field_label in [
        "source_app",
        "amount",
        "currency",
        "direction",
        "timestamp",
        "transaction_type",
        "counterparty",
        "description",
    ]:
        assert field_label in out, f"missing field {field_label!r} in pretty output"
    assert "wave" in out
    assert "-500" in out
    assert "SONATEL" in out


def test_format_pretty_separates_transactions_into_blocks():
    txs = [_tx(), _tx(amount=1000, direction="in", description="Received from Mom")]

    out = format_pretty(txs)

    assert "Sent to Kabe D" in out
    assert "Received from Mom" in out
    assert out.count("source_app") == 2


def test_format_pretty_empty_list_is_empty_string():
    assert format_pretty([]) == ""
