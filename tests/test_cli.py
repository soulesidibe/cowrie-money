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
