import asyncio
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from transactions.analyzer import LlmAnalyzer
from transactions.auth_detector import AuthDetector
from transactions.cli import CliArgs, parse_args
from transactions.filter import filter_transactions
from transactions.maestro_driver import MaestroDriver
from transactions.output import format_json, format_pretty
from transactions.persistor import RunPersistor
from transactions.schema import Transaction
from transactions.wave_extractor import WaveExtractor

DEFAULT_LAST_N = 10
RUNS_DIR = Path("runs")


async def _run(argv: list[str]) -> int:
    load_dotenv()

    today = date.today()
    args = parse_args(argv, today=today)

    started_at = datetime.now(timezone.utc)

    driver = MaestroDriver()
    auth = AuthDetector(driver)
    extractor = WaveExtractor(driver, auth, today=today)

    transactions = extractor.extract(stop_at_date=args.start)

    has_date_range = args.start is not None or args.end is not None
    transactions = filter_transactions(
        transactions,
        keyword=args.keyword,
        start=args.start,
        end=args.end,
        last_n=None if has_date_range else DEFAULT_LAST_N,
    )

    ended_at = datetime.now(timezone.utc)

    persistor = RunPersistor(RUNS_DIR)
    inputs = _inputs_dict(args)
    persistor.write(
        transactions=transactions,
        started_at=started_at,
        ended_at=ended_at,
        command="python -m transactions " + " ".join(argv),
        inputs=inputs,
        apps_used=["wave"],
        errors=[],
    )

    output = await _produce_output(transactions, args, inputs)
    print(output)
    return 0


def _inputs_dict(args: CliArgs) -> dict:
    return {
        "keyword": args.keyword,
        "start": args.start.isoformat() if args.start else None,
        "end": args.end.isoformat() if args.end else None,
        "apps": ["wave"],
        "ask": args.ask,
        "json": args.json,
        "no_llm": args.no_llm,
    }


async def _produce_output(
    transactions: list[Transaction], args: CliArgs, inputs: dict,
) -> str:
    if args.json:
        return format_json(transactions)
    if args.no_llm:
        return format_pretty(transactions)
    analyzer = LlmAnalyzer()
    if args.ask:
        return await analyzer.ask(
            transactions, question=args.ask, run_inputs=inputs, warnings=[],
        )
    return await analyzer.summarize(
        transactions, run_inputs=inputs, warnings=[],
    )


def main() -> int:
    return asyncio.run(_run(sys.argv[1:]))


if __name__ == "__main__":
    sys.exit(main())
