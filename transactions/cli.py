import argparse
from dataclasses import dataclass
from datetime import date, datetime

KNOWN_APPS = ["wave", "djamo", "orange_money", "mysunu"]


@dataclass(frozen=True)
class CliArgs:
    keyword: str | None
    start: date | None
    end: date | None
    ask: str | None
    json: bool
    no_llm: bool
    apps: list[str]


def _parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as e:
        raise argparse.ArgumentTypeError(f"invalid date {value!r}, expected YYYY-MM-DD") from e


_EPILOG = (
    "Exit codes:\n"
    "  0  Run completed (with or without per-app warnings).\n"
    "  1  Fatal: every selected app failed; the LLM was not called.\n"
    "  2  Bad CLI arguments.\n"
)


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m transactions",
        description="Aggregate and analyze transactions across mobile money and banking apps.",
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--keyword", type=str, default=None)
    p.add_argument("--start", type=_parse_date, default=None)
    p.add_argument("--end", type=_parse_date, default=None)
    p.add_argument("--ask", type=str, default=None)
    p.add_argument("--json", action="store_true")
    p.add_argument("--no-llm", dest="no_llm", action="store_true")
    p.add_argument("--apps", type=str, default=None)
    return p


def _resolve_apps(value: str | None, parser: argparse.ArgumentParser) -> list[str]:
    if value is None:
        return list(KNOWN_APPS)
    apps = [name.strip() for name in value.split(",")]
    if not apps or any(not name for name in apps):
        parser.error("--apps must be a non-empty comma-separated list of app names")
    bogus = [name for name in apps if name not in KNOWN_APPS]
    if bogus:
        parser.error(
            f"unknown app(s): {', '.join(bogus)}. "
            f"known apps: {', '.join(KNOWN_APPS)}"
        )
    return apps


def parse_args(argv: list[str], *, today: date) -> CliArgs:
    parser = _build_parser()
    ns = parser.parse_args(argv)

    start: date | None = ns.start
    end: date | None = ns.end

    if start is not None and end is None:
        end = today

    if start is not None and end is not None and end < start:
        parser.error(f"--end ({end.isoformat()}) is before --start ({start.isoformat()})")

    if ns.ask is not None and ns.json:
        parser.error("--ask and --json cannot be used together")

    apps = _resolve_apps(ns.apps, parser)

    return CliArgs(
        keyword=ns.keyword,
        start=start,
        end=end,
        ask=ns.ask,
        json=ns.json,
        no_llm=ns.no_llm,
        apps=apps,
    )
