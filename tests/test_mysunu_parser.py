import json
from pathlib import Path

from cowrie.parsers.mysunu import parse

FIXTURES = Path(__file__).parent / "fixtures"


def test_parses_mysunu_historiques_against_golden_fixture():
    csv_text = (FIXTURES / "mysunu.csv").read_text(encoding="utf-8")
    expected = json.loads(
        (FIXTURES / "mysunu_expected.json").read_text(encoding="utf-8")
    )

    transactions = parse(csv_text)

    actual = [t.to_dict() for t in transactions]
    assert actual == expected


def _row(elem: str, parent: str, access_text: str) -> str:
    escaped = access_text.replace('"', '""')
    return (
        f'{elem},5,"[0,0][100,100]","accessibilityText={escaped}; '
        f'class=android.widget.ImageView; important-for-accessibility=true",{parent}\n'
    )


def _csv(*rows: str) -> str:
    return "element_num,depth,bounds,attributes,parent_num\n" + "".join(rows)


def test_space_thousands_amount_parses_to_signed_integer():
    csv_text = _csv(
        _row("10", "1", "PAIEMENT QUELCONQUE\n29/04/2026\n-112 408 XOF"),
    )

    transactions = parse(csv_text)

    assert len(transactions) == 1
    assert transactions[0].amount == -112408


def test_unsigned_amount_yields_in_direction():
    csv_text = _csv(
        _row("10", "1", "VIREMENT RECU DE COMPTE\n28/04/2026\n100 000 XOF"),
    )

    transactions = parse(csv_text)

    t = transactions[0]
    assert t.direction == "in"
    assert t.amount == 100000


def test_en_cours_status_line_is_dropped_not_in_description():
    csv_text = _csv(
        _row("10", "1", "RBT ECHEANCE PRET REF. B255204\n29/04/2026\nEn cours\n-412 039 XOF"),
    )

    transactions = parse(csv_text)

    t = transactions[0]
    assert t.description == "RBT ECHEANCE PRET REF. B255204"
    assert "En cours" not in t.description


def test_leading_dash_in_description_does_not_flip_direction():
    csv_text = _csv(
        _row("10", "1", "-RBT ECHEANCE PRET REF. B255204\n29/04/2026\n412 039 XOF"),
    )

    transactions = parse(csv_text)

    t = transactions[0]
    assert t.direction == "in"
    assert t.amount == 412039
    assert t.description == "-RBT ECHEANCE PRET REF. B255204"


def test_explicit_year_in_date_is_honored_no_year_resolution():
    csv_text = _csv(
        _row("10", "1", "VIREMENT\n31/12/2024\n-1 000 XOF"),
    )

    transactions = parse(csv_text)

    t = transactions[0]
    assert t.timestamp == "2024-12-31T00:00:00+00:00"
    assert t.timestamp_precision == "day"


def test_row_without_amount_or_date_is_skipped():
    csv_text = _csv(
        _row("10", "1", "Some random text\nMore text"),
    )

    transactions = parse(csv_text)

    assert transactions == []
