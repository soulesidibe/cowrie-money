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
