import json
from pathlib import Path

from cowrie.parsers.orange_money import parse

FIXTURES = Path(__file__).parent / "fixtures"


def test_parses_orange_money_historique_against_golden_fixture():
    csv_text = (FIXTURES / "orange_money.csv").read_text(encoding="utf-8")
    expected = json.loads(
        (FIXTURES / "orange_money_expected.json").read_text(encoding="utf-8")
    )

    transactions = parse(csv_text)

    actual = [t.to_dict() for t in transactions]
    assert actual == expected


def _row(elem: str, parent: str, access_text: str) -> str:
    escaped = access_text.replace('"', '""')
    return (
        f'{elem},5,"[0,0][100,100]","accessibilityText={escaped}; '
        f'class=android.view.View; important-for-accessibility=true",{parent}\n'
    )


def _csv(*rows: str) -> str:
    return "element_num,depth,bounds,attributes,parent_num\n" + "".join(rows)


def test_space_thousands_amount_parses_to_signed_integer():
    csv_text = _csv(
        _row("10", "1", "29 avril 2026"),
        _row("11", "1", "Paiement\n- 52 800 F\nSONATELFIXE\n16:07"),
    )

    transactions = parse(csv_text)

    assert len(transactions) == 1
    assert transactions[0].amount == -52800


def test_counterparty_is_separate_field_not_embedded_in_description():
    csv_text = _csv(
        _row("10", "1", "29 avril 2026"),
        _row("11", "1", "Transfert effectué\n- 808 F\n777161322\n18:38"),
    )

    transactions = parse(csv_text)

    t = transactions[0]
    assert t.counterparty == "777161322"
    assert t.transaction_type == "Transfert effectué"


def test_plus_amount_yields_in_direction_and_positive_signed_amount():
    csv_text = _csv(
        _row("10", "1", "29 avril 2026"),
        _row("11", "1", "Virement vers OM effectué\n+ 99 500 F\nMon numéro\n13:18"),
    )

    transactions = parse(csv_text)

    t = transactions[0]
    assert t.direction == "in"
    assert t.amount == 99500


def test_year_propagates_from_section_header_across_year_boundary():
    csv_text = _csv(
        _row("10", "1", "1 janvier 2027"),
        _row("11", "1", "Transfert effectué\n+ 5 000 F\nAlice\n09:00"),
        _row("20", "1", "31 décembre 2026"),
        _row("21", "1", "Transfert effectué\n- 2 000 F\nBob\n18:00"),
    )

    transactions = parse(csv_text)

    timestamps = [t.timestamp for t in transactions]
    assert timestamps == [
        "2027-01-01T09:00:00+00:00",
        "2026-12-31T18:00:00+00:00",
    ]


def test_row_without_section_header_above_is_skipped():
    csv_text = _csv(
        _row("11", "1", "Transfert effectué\n- 1 000 F\nAlice\n10:00"),
    )

    transactions = parse(csv_text)

    assert transactions == []
