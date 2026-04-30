from datetime import date

from parsers.wave import parse as parse_wave_hierarchy
from transactions.auth_detector import AuthDetector
from transactions.maestro_driver import MaestroDriver
from transactions.schema import Transaction
from transactions.scroll_loop import collect_paginated

WAVE_APP_ID = "com.wave.personal"
WAVE_AUTH_LANDMARK = "Send"
WAVE_TRANSACTIONS_PILL = "Search"
WAVE_MAX_SCROLL_ITERATIONS = 30
WAVE_MIN_BUFFER_ROWS = 20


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

    def extract(self, *, stop_at_date: date | None = None) -> list[Transaction]:
        self.driver.launch_app(WAVE_APP_ID)
        self.auth_detector.wait_for_landmark(WAVE_AUTH_LANDMARK, app_label="Wave")
        self.driver.scroll()
        self.driver.scroll()
        self.driver.tap(WAVE_TRANSACTIONS_PILL)
        return collect_paginated(
            capture=self._capture,
            scroll=self.driver.scroll,
            source_app="wave",
            max_iterations=WAVE_MAX_SCROLL_ITERATIONS,
            stop_at_date=stop_at_date,
            min_buffer_rows=WAVE_MIN_BUFFER_ROWS,
        )

    def _capture(self) -> list[Transaction]:
        hierarchy = self.driver.inspect_hierarchy()
        return parse_wave_hierarchy(hierarchy, today=self.today)
