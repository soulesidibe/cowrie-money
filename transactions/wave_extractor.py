from datetime import date

from parsers.wave import parse as parse_wave_hierarchy
from transactions.auth_detector import AuthDeclined, AuthDetector
from transactions.maestro_driver import MaestroDriver
from transactions.schema import ExtractionError, Transaction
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

    def extract(
        self, *, stop_at_date: date | None = None,
    ) -> tuple[list[Transaction], ExtractionError | None]:
        try:
            self.driver.launch_app(WAVE_APP_ID)
        except Exception as e:
            return [], ExtractionError(app="wave", stage="launch", message=str(e))

        try:
            self.auth_detector.wait_for_landmark(
                WAVE_AUTH_LANDMARK, app_label="Wave",
            )
        except AuthDeclined as e:
            return [], ExtractionError(app="wave", stage="auth_wait", message=str(e))
        except Exception as e:
            return [], ExtractionError(app="wave", stage="auth_wait", message=str(e))

        try:
            self.driver.scroll()
            self.driver.scroll()
            self.driver.tap(WAVE_TRANSACTIONS_PILL)
        except Exception as e:
            return [], ExtractionError(app="wave", stage="navigation", message=str(e))

        try:
            rows = collect_paginated(
                capture=self._capture,
                scroll=self.driver.scroll,
                source_app="wave",
                max_iterations=WAVE_MAX_SCROLL_ITERATIONS,
                stop_at_date=stop_at_date,
                min_buffer_rows=WAVE_MIN_BUFFER_ROWS,
            )
        except Exception as e:
            return [], ExtractionError(app="wave", stage="scroll", message=str(e))

        return rows, None

    def _capture(self) -> list[Transaction]:
        hierarchy = self.driver.inspect_hierarchy()
        return parse_wave_hierarchy(hierarchy, today=self.today)
