from datetime import date

import pytest

from transactions.auth_detector import AuthDeclined
from transactions.maestro_driver import MaestroDriverError
from transactions.schema import ExtractionError, Transaction
from transactions.wave_extractor import WaveExtractor

TODAY = date(2026, 4, 30)


def _tx(raw: str) -> Transaction:
    return Transaction(
        source_app="wave",
        amount=-500,
        currency="XOF",
        direction="out",
        timestamp="2026-04-22T15:19:00+00:00",
        timestamp_precision="minute",
        transaction_type="Sent to",
        counterparty=None,
        description=raw,
        raw_text=raw,
    )


class FakeDriver:
    def __init__(
        self,
        *,
        launch_error: Exception | None = None,
        scroll_error: Exception | None = None,
        tap_error: Exception | None = None,
        hierarchy: str = "",
    ):
        self.launch_error = launch_error
        self.scroll_error = scroll_error
        self.tap_error = tap_error
        self.hierarchy = hierarchy
        self.calls: list[str] = []

    def launch_app(self, app_id: str) -> None:
        self.calls.append(f"launch:{app_id}")
        if self.launch_error:
            raise self.launch_error

    def scroll(self) -> None:
        self.calls.append("scroll")
        if self.scroll_error:
            raise self.scroll_error

    def tap(self, text: str) -> None:
        self.calls.append(f"tap:{text}")
        if self.tap_error:
            raise self.tap_error

    def inspect_hierarchy(self) -> str:
        return self.hierarchy


class FakeAuthDetector:
    def __init__(self, *, raise_exc: Exception | None = None):
        self.raise_exc = raise_exc
        self.calls: list[tuple[str, str]] = []

    def wait_for_landmark(self, landmark: str, *, app_label: str) -> None:
        self.calls.append((landmark, app_label))
        if self.raise_exc:
            raise self.raise_exc


def _extractor(driver, auth) -> WaveExtractor:
    return WaveExtractor(driver, auth, today=TODAY)


def test_extract_returns_error_when_launch_fails():
    driver = FakeDriver(launch_error=MaestroDriverError("adb monkey failed"))
    auth = FakeAuthDetector()

    txs, err = _extractor(driver, auth).extract()

    assert txs == []
    assert err == ExtractionError(app="wave", stage="launch", message="adb monkey failed")
    assert auth.calls == []


def test_extract_returns_error_when_auth_declined():
    driver = FakeDriver()
    auth = FakeAuthDetector(raise_exc=AuthDeclined("user declined Wave"))

    txs, err = _extractor(driver, auth).extract()

    assert txs == []
    assert err is not None
    assert err.app == "wave"
    assert err.stage == "auth_wait"
    assert "Wave" in err.message
    assert "scroll" not in driver.calls
    assert "tap:Search" not in driver.calls


def test_extract_returns_error_when_navigation_scroll_fails():
    driver = FakeDriver(scroll_error=MaestroDriverError("scroll boom"))
    auth = FakeAuthDetector()

    txs, err = _extractor(driver, auth).extract()

    assert txs == []
    assert err is not None
    assert err.app == "wave"
    assert err.stage == "navigation"


def test_extract_returns_error_when_navigation_tap_fails():
    driver = FakeDriver(tap_error=MaestroDriverError("tap not found"))
    auth = FakeAuthDetector()

    txs, err = _extractor(driver, auth).extract()

    assert txs == []
    assert err is not None
    assert err.app == "wave"
    assert err.stage == "navigation"


def test_extract_returns_no_error_on_success_path(monkeypatch):
    driver = FakeDriver()
    auth = FakeAuthDetector()

    captured = [_tx("row-a"), _tx("row-b")]

    def fake_collect(**kwargs):
        return list(captured)

    import transactions.wave_extractor as mod
    monkeypatch.setattr(mod, "collect_paginated", fake_collect)

    txs, err = _extractor(driver, auth).extract()

    assert err is None
    assert [t.raw_text for t in txs] == ["row-a", "row-b"]
