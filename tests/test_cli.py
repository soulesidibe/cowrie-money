from datetime import date

import pytest

from transactions.cli import parse_args

TODAY = date(2026, 4, 30)


def test_no_args_returns_no_filters():
    args = parse_args([], today=TODAY)
    assert args.keyword is None
    assert args.start is None
    assert args.end is None


def test_keyword_is_passed_through():
    args = parse_args(["--keyword", "foo"], today=TODAY)
    assert args.keyword == "foo"


def test_start_only_defaults_end_to_today():
    args = parse_args(["--start", "2026-04-01"], today=TODAY)
    assert args.start == date(2026, 4, 1)
    assert args.end == TODAY


def test_invalid_date_exits_non_zero():
    with pytest.raises(SystemExit) as e:
        parse_args(["--start", "2025-13-01"], today=TODAY)
    assert e.value.code != 0


def test_end_before_start_exits_non_zero():
    with pytest.raises(SystemExit) as e:
        parse_args(["--start", "2026-04-30", "--end", "2026-04-01"], today=TODAY)
    assert e.value.code != 0


def test_end_equal_to_start_is_allowed():
    args = parse_args(["--start", "2026-04-15", "--end", "2026-04-15"], today=TODAY)
    assert args.start == args.end == date(2026, 4, 15)


def test_no_args_defaults_output_flags_to_off():
    args = parse_args([], today=TODAY)
    assert args.json is False
    assert args.no_llm is False
    assert args.ask is None


def test_json_flag_sets_json_true():
    args = parse_args(["--json"], today=TODAY)
    assert args.json is True


def test_no_llm_flag_sets_no_llm_true():
    args = parse_args(["--no-llm"], today=TODAY)
    assert args.no_llm is True


def test_ask_flag_captures_text():
    args = parse_args(["--ask", "what did I spend on transport"], today=TODAY)
    assert args.ask == "what did I spend on transport"


def test_ask_and_json_together_exits_non_zero():
    with pytest.raises(SystemExit) as e:
        parse_args(["--ask", "foo", "--json"], today=TODAY)
    assert e.value.code != 0


def test_ask_composes_with_keyword_and_dates():
    args = parse_args(
        ["--ask", "summarize", "--keyword", "djamo", "--start", "2026-04-01"],
        today=TODAY,
    )
    assert args.ask == "summarize"
    assert args.keyword == "djamo"
    assert args.start == date(2026, 4, 1)
    assert args.end == TODAY


def test_no_apps_flag_defaults_to_all_known_apps_in_order():
    args = parse_args([], today=TODAY)
    assert args.apps == ["wave", "djamo", "orange_money", "mysunu"]


def test_apps_single_value_returns_one_app():
    args = parse_args(["--apps", "djamo"], today=TODAY)
    assert args.apps == ["djamo"]


def test_apps_accepts_orange_money_value():
    args = parse_args(["--apps", "orange_money"], today=TODAY)
    assert args.apps == ["orange_money"]


def test_apps_accepts_mysunu_value():
    args = parse_args(["--apps", "mysunu"], today=TODAY)
    assert args.apps == ["mysunu"]


def test_apps_comma_list_preserves_user_order():
    args = parse_args(["--apps", "djamo,wave"], today=TODAY)
    assert args.apps == ["djamo", "wave"]


def test_apps_strips_whitespace_around_names():
    args = parse_args(["--apps", "wave, djamo"], today=TODAY)
    assert args.apps == ["wave", "djamo"]


def test_apps_bogus_value_exits_non_zero():
    with pytest.raises(SystemExit) as e:
        parse_args(["--apps", "bogus"], today=TODAY)
    assert e.value.code != 0


def test_apps_partial_bogus_in_list_exits_non_zero():
    with pytest.raises(SystemExit) as e:
        parse_args(["--apps", "wave,bogus"], today=TODAY)
    assert e.value.code != 0


def test_apps_empty_string_exits_non_zero():
    with pytest.raises(SystemExit) as e:
        parse_args(["--apps", ""], today=TODAY)
    assert e.value.code != 0


def test_help_text_documents_exit_codes(capsys):
    with pytest.raises(SystemExit):
        parse_args(["--help"], today=TODAY)
    out = capsys.readouterr().out
    assert "Exit codes" in out
    assert "0" in out
    assert "non-zero" in out or "1" in out
