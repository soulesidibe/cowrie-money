from transactions.auth_detector import AuthDeclined
from transactions.maestro_driver import MaestroDriverError
from transactions.orange_money_extractor import OrangeMoneyExtractor
from transactions.schema import ExtractionError


class FakeDriver:
    def __init__(
        self,
        *,
        launch_error: Exception | None = None,
        scroll_error: Exception | None = None,
        tap_error: Exception | None = None,
    ):
        self.launch_error = launch_error
        self.scroll_error = scroll_error
        self.tap_error = tap_error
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
        return ""


class FakeAuthDetector:
    def __init__(self, *, raise_exc: Exception | None = None):
        self.raise_exc = raise_exc

    def wait_for_landmark(self, landmark: str, *, app_label: str) -> None:
        if self.raise_exc:
            raise self.raise_exc


def test_extract_returns_error_when_launch_fails():
    driver = FakeDriver(launch_error=MaestroDriverError("monkey failed"))
    auth = FakeAuthDetector()

    txs, err = OrangeMoneyExtractor(driver, auth).extract()

    assert txs == []
    assert err == ExtractionError(
        app="orange_money", stage="launch", message="monkey failed"
    )


def test_extract_returns_error_when_auth_declined():
    driver = FakeDriver()
    auth = FakeAuthDetector(raise_exc=AuthDeclined("declined for Orange Money"))

    txs, err = OrangeMoneyExtractor(driver, auth).extract()

    assert txs == []
    assert err is not None
    assert err.app == "orange_money"
    assert err.stage == "auth_wait"


def test_extract_returns_error_when_tap_fails():
    driver = FakeDriver(tap_error=MaestroDriverError("Voir plus not visible"))
    auth = FakeAuthDetector()

    txs, err = OrangeMoneyExtractor(driver, auth).extract()

    assert txs == []
    assert err is not None
    assert err.app == "orange_money"
    assert err.stage == "navigation"
