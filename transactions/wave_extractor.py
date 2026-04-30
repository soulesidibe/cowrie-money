from datetime import date

from parsers.wave import parse as parse_wave_hierarchy
from transactions.auth_detector import AuthDetector
from transactions.maestro_driver import MaestroDriver
from transactions.schema import Transaction

WAVE_APP_ID = "com.wave.personal"
WAVE_AUTH_LANDMARK = "Send"
WAVE_TRANSACTIONS_PILL = "Search"


class WaveExtractor:
    def __init__(
        self,
        driver: MaestroDriver,
        auth_detector: AuthDetector,
        *,
        today: date,
    ):
        self.driver = driver
        self.auth_detector = auth_detector
        self.today = today

    def extract(self) -> list[Transaction]:
        self.driver.launch_app(WAVE_APP_ID)
        self.auth_detector.wait_for_landmark(WAVE_AUTH_LANDMARK, app_label="Wave")
        self.driver.scroll()
        self.driver.scroll()
        self.driver.tap(WAVE_TRANSACTIONS_PILL)
        hierarchy = self.driver.inspect_hierarchy()
        return parse_wave_hierarchy(hierarchy, today=self.today)
