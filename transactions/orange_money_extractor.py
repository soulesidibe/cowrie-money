from datetime import date

from parsers.orange_money import parse as parse_orange_money_hierarchy
from transactions.auth_detector import AuthDeclined, AuthDetector
from transactions.maestro_driver import MaestroDriver
from transactions.schema import ExtractionError, Transaction
from transactions.scroll_loop import collect_paginated

ORANGE_MONEY_APP_ID = "com.orange.myorange.osn"
ORANGE_MONEY_AUTH_LANDMARK = "Voir plus"
ORANGE_MONEY_HISTORIQUE_LANDMARK = "Historique"
ORANGE_MONEY_MAX_SCROLL_ITERATIONS = 30
ORANGE_MONEY_MIN_BUFFER_ROWS = 20


class OrangeMoneyExtractor:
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
            self.driver.launch_app(ORANGE_MONEY_APP_ID)
        except Exception as e:
            return [], ExtractionError(
                app="orange_money", stage="launch", message=str(e)
            )

        try:
            self.auth_detector.wait_for_landmark(
                ORANGE_MONEY_AUTH_LANDMARK, app_label="Orange Money",
            )
        except AuthDeclined as e:
            return [], ExtractionError(
                app="orange_money", stage="auth_wait", message=str(e)
            )
        except Exception as e:
            return [], ExtractionError(
                app="orange_money", stage="auth_wait", message=str(e)
            )

        try:
            self.driver.tap(ORANGE_MONEY_AUTH_LANDMARK)
        except Exception as e:
            return [], ExtractionError(
                app="orange_money", stage="navigation", message=str(e)
            )

        try:
            rows = collect_paginated(
                capture=self._capture,
                scroll=self.driver.scroll,
                source_app="orange_money",
                max_iterations=ORANGE_MONEY_MAX_SCROLL_ITERATIONS,
                stop_at_date=stop_at_date,
                min_buffer_rows=ORANGE_MONEY_MIN_BUFFER_ROWS,
            )
        except Exception as e:
            return [], ExtractionError(
                app="orange_money", stage="scroll", message=str(e)
            )

        return rows, None

    def _capture(self) -> list[Transaction]:
        hierarchy = self.driver.inspect_hierarchy()
        return parse_orange_money_hierarchy(hierarchy)
