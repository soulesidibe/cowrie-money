import argparse
from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class CliArgs:
    keyword: str | None
    start: date | None
    end: date | None


def _parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as e:
        raise argparse.ArgumentTypeError(f"invalid date {value!r}, expected YYYY-MM-DD") from e


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m transactions")
    p.add_argument("--keyword", type=str, default=None)
    p.add_argument("--start", type=_parse_date, default=None)
    p.add_argument("--end", type=_parse_date, default=None)
    return p


def parse_args(argv: list[str], *, today: date) -> CliArgs:
    parser = _build_parser()
    ns = parser.parse_args(argv)

    start: date | None = ns.start
    end: date | None = ns.end

    if start is not None and end is None:
        end = today

    if start is not None and end is not None and end < start:
        parser.error(f"--end ({end.isoformat()}) is before --start ({start.isoformat()})")

    return CliArgs(keyword=ns.keyword, start=start, end=end)
