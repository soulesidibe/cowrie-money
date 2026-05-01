import json
from datetime import date
from pathlib import Path

from cowrie.parsers.wave import parse

FIXTURES = Path(__file__).parent / "fixtures"


def test_parses_wave_transactions_screen_against_golden_fixture():
    csv_text = (FIXTURES / "wave.csv").read_text(encoding="utf-8")
    expected = json.loads((FIXTURES / "wave_expected.json").read_text(encoding="utf-8"))

    transactions = parse(csv_text, today=date(2026, 4, 30))

    actual = [t.to_dict() for t in transactions]
    assert actual == expected
