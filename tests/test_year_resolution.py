from cowrie.parsers._dates import resolve_year


def test_missing_year_resolves_to_todays_year():
    assert resolve_year(today_year=2026, explicit_year=None) == 2026


def test_explicit_year_is_honored_verbatim():
    assert resolve_year(today_year=2026, explicit_year=2024) == 2024
