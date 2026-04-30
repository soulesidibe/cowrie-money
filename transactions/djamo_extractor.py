from datetime import date

from parsers.djamo import parse as parse_djamo_hierarchy
from transactions.auth_detector import AuthDeclined, AuthDetector
from transactions.maestro_driver import MaestroDriver
from transactions.schema import ExtractionError, Transaction
from transactions.scroll_loop import collect_paginated

DJAMO_APP_ID = "com.djamo.app"
DJAMO_AUTH_LANDMARK = "Déposer de l'argent"
DJAMO_TOUT_AFFICHER = "Tout afficher"
DJAMO_MAX_SCROLL_ITERATIONS = 30
DJAMO_MIN_BUFFER_ROWS = 20


class DjamoExtractor:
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
            self.driver.launch_app(DJAMO_APP_ID)
        except Exception as e:
            return [], ExtractionError(app="djamo", stage="launch", message=str(e))

        try:
            self.auth_detector.wait_for_landmark(
                DJAMO_AUTH_LANDMARK, app_label="Djamo",
            )
        except AuthDeclined as e:
            return [], ExtractionError(app="djamo", stage="auth_wait", message=str(e))
        except Exception as e:
            return [], ExtractionError(app="djamo", stage="auth_wait", message=str(e))

        try:
            self.driver.scroll()
            self.driver.tap(DJAMO_TOUT_AFFICHER)
        except Exception as e:
            return [], ExtractionError(app="djamo", stage="navigation", message=str(e))

        try:
            rows = collect_paginated(
                capture=self._capture,
                scroll=self.driver.scroll,
                source_app="djamo",
                max_iterations=DJAMO_MAX_SCROLL_ITERATIONS,
                stop_at_date=stop_at_date,
                min_buffer_rows=DJAMO_MIN_BUFFER_ROWS,
            )
        except Exception as e:
            return [], ExtractionError(app="djamo", stage="scroll", message=str(e))

        return rows, None

    def _capture(self) -> list[Transaction]:
        hierarchy = self.driver.inspect_hierarchy()
        return parse_djamo_hierarchy(hierarchy)
