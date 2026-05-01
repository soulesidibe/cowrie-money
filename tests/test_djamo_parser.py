import json
from pathlib import Path

from cowrie.parsers.djamo import parse

FIXTURES = Path(__file__).parent / "fixtures"


def test_parses_djamo_transactions_screen_against_golden_fixture():
    csv_text = (FIXTURES / "djamo.csv").read_text(encoding="utf-8")
    expected = json.loads((FIXTURES / "djamo_expected.json").read_text(encoding="utf-8"))

    transactions = parse(csv_text)

    actual = [t.to_dict() for t in transactions]
    assert actual == expected


def _row(elem: str, parent: str, access_text: str) -> str:
    escaped = access_text.replace('"', '""')
    return (
        f'{elem},5,"[0,0][100,100]","accessibilityText={escaped}; '
        f'class=android.view.View; important-for-accessibility=true",{parent}\n'
    )


def _header(elem: str, parent: str, date_str: str) -> str:
    return _row(elem, parent, date_str)


def _csv(*rows: str) -> str:
    return "element_num,depth,bounds,attributes,parent_num\n" + "".join(rows)


def test_year_propagates_from_section_header_when_concatenated_into_first_row():
    csv_text = _csv(
        _header("10", "1", "31/12/2025"),
        _row("11", "10", "31/12/2025\nÀ My\n-1.000 F\n31 déc. - 23:59"),
    )

    transactions = parse(csv_text)

    assert len(transactions) == 1
    assert transactions[0].timestamp == "2025-12-31T23:59:00+00:00"
    assert transactions[0].description == "À My"


def test_each_header_stamps_its_own_year_across_year_boundary():
    csv_text = _csv(
        _header("10", "1", "01/01/2027"),
        _row("11", "10", "Acme\n+5.000 F\n1 janv. - 09:00"),
        _header("20", "1", "31/12/2026"),
        _row("21", "20", "Beta\n-2.000 F\n31 déc. - 18:00"),
    )

    transactions = parse(csv_text)

    timestamps = [t.timestamp for t in transactions]
    assert timestamps == [
        "2027-01-01T09:00:00+00:00",
        "2026-12-31T18:00:00+00:00",
    ]


def test_plus_amount_yields_in_direction_and_signed_positive_amount():
    csv_text = _csv(
        _header("10", "1", "15/03/2026"),
        _row("11", "10", "De Alice\n+12.345 F\n15 mars - 12:34"),
    )

    transactions = parse(csv_text)

    assert len(transactions) == 1
    t = transactions[0]
    assert t.direction == "in"
    assert t.amount == 12345


def test_row_without_section_header_is_skipped():
    csv_text = _csv(
        _row("11", "1", "Orphan\n-1.000 F\n5 mai - 10:00"),
    )

    transactions = parse(csv_text)

    assert transactions == []
