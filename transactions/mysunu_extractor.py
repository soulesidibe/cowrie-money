from datetime import date

from parsers.mysunu import parse as parse_mysunu_hierarchy
from transactions.auth_detector import AuthDeclined, AuthDetector
from transactions.maestro_driver import MaestroDriver
from transactions.schema import ExtractionError, Transaction
from transactions.scroll_loop import collect_paginated

MYSUNU_APP_ID = "com.mysunu.bank"
MYSUNU_AUTH_LANDMARK = "Voir +"
MYSUNU_MAX_SCROLL_ITERATIONS = 30
MYSUNU_MIN_BUFFER_ROWS = 20


class MySunuExtractor:
    def __init__(
        self,
        driver: MaestroDriver,
        auth_detector: AuthDetector,
    ):
        self.driver = driver
        self.auth_detector = auth_detector

    def extract(
        self, *, stop_at_date: date | None = None,
    ) -> tuple[list[Transaction], ExtractionError | None]:
        try:
            self.driver.launch_app(MYSUNU_APP_ID)
        except Exception as e:
            return [], ExtractionError(app="mysunu", stage="launch", message=str(e))

        try:
            self.auth_detector.wait_for_landmark(
                MYSUNU_AUTH_LANDMARK, app_label="mySunu",
            )
        except AuthDeclined as e:
            return [], ExtractionError(app="mysunu", stage="auth_wait", message=str(e))
        except Exception as e:
            return [], ExtractionError(app="mysunu", stage="auth_wait", message=str(e))

        try:
            self.driver.tap(MYSUNU_AUTH_LANDMARK)
        except Exception as e:
            return [], ExtractionError(app="mysunu", stage="navigation", message=str(e))

        try:
            rows = collect_paginated(
                capture=self._capture,
                scroll=self.driver.scroll,
                source_app="mysunu",
                max_iterations=MYSUNU_MAX_SCROLL_ITERATIONS,
                stop_at_date=stop_at_date,
                min_buffer_rows=MYSUNU_MIN_BUFFER_ROWS,
            )
        except Exception as e:
            return [], ExtractionError(app="mysunu", stage="scroll", message=str(e))

        return rows, None

    def _capture(self) -> list[Transaction]:
        hierarchy = self.driver.inspect_hierarchy()
        return parse_mysunu_hierarchy(hierarchy)
