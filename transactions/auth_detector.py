import sys
import time

from transactions.maestro_driver import MaestroDriver


class AuthDeclined(Exception):
    pass


class AuthDetector:
    def __init__(
        self,
        driver: MaestroDriver,
        *,
        poll_interval_seconds: float = 1.0,
        timeout_seconds: float = 30.0,
        sleep=time.sleep,
        now=time.monotonic,
        stdin=sys.stdin,
        stdout=sys.stdout,
    ):
        self.driver = driver
        self.poll_interval = poll_interval_seconds
        self.timeout = timeout_seconds
        self._sleep = sleep
        self._now = now
        self._stdin = stdin
        self._stdout = stdout

    def wait_for_landmark(self, landmark_text: str, *, app_label: str) -> None:
        deadline = self._now() + self.timeout
        while self._now() < deadline:
            try:
                hierarchy = self.driver.inspect_hierarchy()
            except Exception:
                hierarchy = ""
            if _hierarchy_contains_landmark(hierarchy, landmark_text):
                return
            self._sleep(self.poll_interval)
        self._stdout.write(
            f"Could not auto-detect post-auth state for {app_label}. "
            f"Authenticate the app, then press Enter to continue. "
            f"Send EOF (Ctrl+D) to skip this app. "
        )
        self._stdout.flush()
        line = self._stdin.readline()
        if line == "":
            raise AuthDeclined(
                f"user declined auth fallback for {app_label}"
            )


def _hierarchy_contains_landmark(hierarchy: str, landmark: str) -> bool:
    for prefix in ("text=", "accessibilityText="):
        for terminator in (";", '"'):
            if f"{prefix}{landmark}{terminator}" in hierarchy:
                return True
    return False
