import asyncio
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from transactions.analyzer import LlmAnalyzer
from transactions.auth_detector import AuthDetector
from transactions.filter import filter_transactions
from transactions.maestro_driver import MaestroDriver
from transactions.persistor import RunPersistor
from transactions.wave_extractor import WaveExtractor

DEFAULT_LAST_N = 10
RUNS_DIR = Path("runs")


async def _run() -> int:
    load_dotenv()

    started_at = datetime.now(timezone.utc)

    driver = MaestroDriver()
    auth = AuthDetector(driver)
    extractor = WaveExtractor(driver, auth, today=date.today())

    transactions = extractor.extract()
    transactions = filter_transactions(transactions, last_n=DEFAULT_LAST_N)

    ended_at = datetime.now(timezone.utc)

    persistor = RunPersistor(RUNS_DIR)
    inputs = {
        "keyword": None,
        "start": None,
        "end": None,
        "apps": ["wave"],
        "ask": None,
        "json": False,
        "no_llm": False,
    }
    persistor.write(
        transactions=transactions,
        started_at=started_at,
        ended_at=ended_at,
        command="python -m transactions",
        inputs=inputs,
        apps_used=["wave"],
        errors=[],
    )

    analyzer = LlmAnalyzer()
    markdown = await analyzer.summarize(
        transactions, run_inputs=inputs, warnings=[],
    )
    print(markdown)
    return 0


def main() -> int:
    return asyncio.run(_run())


if __name__ == "__main__":
    sys.exit(main())
