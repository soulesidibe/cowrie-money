import asyncio
import json
import sys
from pathlib import Path

import pytest

from transactions import __main__ as orch
from transactions.schema import ExtractionError, Transaction


def _tx(app: str, raw: str = "row", ts: str = "2026-04-22T15:19:00+00:00") -> Transaction:
    return Transaction(
        source_app=app,
        amount=-500,
        currency="XOF",
        direction="out",
        timestamp=ts,
        timestamp_precision="minute",
        transaction_type="X",
        counterparty=None,
        description=raw,
        raw_text=raw,
    )


class FakeExtractor:
    def __init__(self, *, app: str, txs=None, error=None, raise_exc=None):
        self.app = app
        self.txs = txs or []
        self.error = error
        self.raise_exc = raise_exc

    def extract(self, *, stop_at_date=None):
        if self.raise_exc is not None:
            raise self.raise_exc
        return list(self.txs), self.error


class FakeAnalyzer:
    def __init__(self):
        self.summary_calls: list[dict] = []
        self.ask_calls: list[dict] = []

    async def summarize(self, transactions, *, run_inputs, warnings):
        self.summary_calls.append({"warnings": warnings, "n": len(transactions)})
        return "SUMMARY_OK"

    async def ask(self, transactions, *, question, run_inputs, warnings):
        self.ask_calls.append({"warnings": warnings, "question": question})
        return "ASK_OK"


def _wire(monkeypatch, extractors_factory, analyzer):
    monkeypatch.setattr(orch, "_build_extractors", lambda apps, driver, auth, today: extractors_factory(apps))
    monkeypatch.setattr(orch, "MaestroDriver", lambda: object())
    monkeypatch.setattr(orch, "AuthDetector", lambda driver: object())
    monkeypatch.setattr(orch, "LlmAnalyzer", lambda: analyzer)


def _run(monkeypatch, tmp_path: Path, argv, extractors_factory, analyzer=None):
    analyzer = analyzer or FakeAnalyzer()
    _wire(monkeypatch, extractors_factory, analyzer)
    monkeypatch.setattr(orch, "RUNS_DIR", tmp_path)
    code = asyncio.run(orch._run(argv))
    return code, analyzer


def _latest_run_json(runs_dir: Path) -> dict:
    runs = sorted(runs_dir.glob("*.json"))
    assert runs, "no run json was written"
    return json.loads(runs[-1].read_text())


def test_one_app_fails_other_succeeds_exits_zero_and_persists_error(monkeypatch, tmp_path):
    def factory(apps):
        return [
            FakeExtractor(app="wave", txs=[_tx("wave", "wave-row")]),
            FakeExtractor(
                app="djamo",
                error=ExtractionError(app="djamo", stage="auth_wait", message="user declined"),
            ),
        ]

    code, analyzer = _run(monkeypatch, tmp_path, ["--apps", "wave,djamo"], factory)

    assert code == 0
    payload = _latest_run_json(tmp_path)
    assert payload["run"]["errors"] == [
        {"app": "djamo", "stage": "auth_wait", "message": "user declined"},
    ]
    assert analyzer.summary_calls and analyzer.summary_calls[0]["warnings"] == [
        {"app": "djamo", "stage": "auth_wait", "message": "user declined"},
    ]


def test_all_apps_fail_exits_non_zero_and_skips_llm(monkeypatch, tmp_path):
    def factory(apps):
        return [
            FakeExtractor(app="wave", error=ExtractionError(app="wave", stage="launch", message="x")),
            FakeExtractor(app="djamo", error=ExtractionError(app="djamo", stage="launch", message="y")),
        ]

    code, analyzer = _run(monkeypatch, tmp_path, ["--apps", "wave,djamo"], factory)

    assert code != 0
    assert analyzer.summary_calls == []
    assert analyzer.ask_calls == []
    payload = _latest_run_json(tmp_path)
    assert len(payload["run"]["errors"]) == 2


def test_extractor_raising_is_caught_and_recorded_as_unknown_stage(monkeypatch, tmp_path):
    def factory(apps):
        return [
            FakeExtractor(app="wave", txs=[_tx("wave")]),
            FakeExtractor(app="djamo", raise_exc=RuntimeError("boom")),
        ]

    code, analyzer = _run(monkeypatch, tmp_path, ["--apps", "wave,djamo"], factory)

    assert code == 0
    payload = _latest_run_json(tmp_path)
    errs = payload["run"]["errors"]
    assert len(errs) == 1
    assert errs[0]["app"] == "djamo"
    assert errs[0]["stage"] == "unknown"
    assert "boom" in errs[0]["message"]


def test_no_warnings_means_empty_list_to_analyzer(monkeypatch, tmp_path):
    def factory(apps):
        return [FakeExtractor(app="wave", txs=[_tx("wave")])]

    code, analyzer = _run(monkeypatch, tmp_path, ["--apps", "wave"], factory)

    assert code == 0
    assert analyzer.summary_calls == [{"warnings": [], "n": 1}]


def test_no_llm_path_still_exits_non_zero_when_all_apps_fail(monkeypatch, tmp_path):
    def factory(apps):
        return [
            FakeExtractor(app="wave", error=ExtractionError(app="wave", stage="launch", message="x")),
        ]

    code, _ = _run(monkeypatch, tmp_path, ["--apps", "wave", "--no-llm"], factory)

    assert code != 0


