import io

import pytest

from transactions.auth_detector import AuthDeclined, AuthDetector


class FakeDriver:
    def __init__(self, responses: list[str]):
        self._responses = list(responses)
        self.calls = 0

    def inspect_hierarchy(self) -> str:
        self.calls += 1
        if self._responses:
            return self._responses.pop(0)
        return self._responses[-1] if self._responses else ""


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += seconds


def _detector(
    driver: FakeDriver,
    *,
    stdin: io.StringIO | None = None,
    stdout: io.StringIO | None = None,
    timeout: float = 5.0,
) -> AuthDetector:
    clock = FakeClock()
    return AuthDetector(
        driver,
        poll_interval_seconds=1.0,
        timeout_seconds=timeout,
        sleep=clock.sleep,
        now=clock.now,
        stdin=stdin or io.StringIO("\n"),
        stdout=stdout or io.StringIO(),
    )


def test_returns_when_landmark_appears_via_text_attribute():
    driver = FakeDriver([
        '"text=Send; class=android.view.View"',
    ])
    out = io.StringIO()
    detector = _detector(driver, stdout=out)

    detector.wait_for_landmark("Send", app_label="Wave")

    assert out.getvalue() == ""


def test_returns_when_landmark_appears_via_accessibility_text_attribute():
    driver = FakeDriver([
        "\"accessibilityText=Déposer de l'argent; class=android.view.View\"",
    ])
    out = io.StringIO()
    detector = _detector(driver, stdout=out)

    detector.wait_for_landmark("Déposer de l'argent", app_label="Djamo")

    assert out.getvalue() == ""


def test_returns_when_landmark_is_last_attribute_terminated_by_quote():
    driver = FakeDriver([
        '"class=android.widget.Button; accessibilityText=Send"',
    ])
    out = io.StringIO()
    detector = _detector(driver, stdout=out)

    detector.wait_for_landmark("Send", app_label="Wave")

    assert out.getvalue() == ""


def test_does_not_match_substring_of_a_longer_value():
    driver = FakeDriver([
        '"accessibilityText=Sending email; class=X"',
        '"accessibilityText=Sending email; class=X"',
        '"accessibilityText=Sending email; class=X"',
    ])
    stdin = io.StringIO("\n")
    out = io.StringIO()
    detector = _detector(driver, stdin=stdin, stdout=out, timeout=2.0)

    detector.wait_for_landmark("Send", app_label="Wave")

    assert "Could not auto-detect" in out.getvalue()


def test_falls_back_to_stdin_prompt_after_timeout():
    driver = FakeDriver(["", "", ""])
    stdin = io.StringIO("\n")
    out = io.StringIO()
    detector = _detector(driver, stdin=stdin, stdout=out, timeout=2.0)

    detector.wait_for_landmark("Send", app_label="Wave")

    assert "Could not auto-detect" in out.getvalue()
    assert "Wave" in out.getvalue()


def test_raises_auth_declined_when_stdin_returns_eof():
    driver = FakeDriver(["", "", ""])
    stdin = io.StringIO("")
    out = io.StringIO()
    detector = _detector(driver, stdin=stdin, stdout=out, timeout=2.0)

    with pytest.raises(AuthDeclined):
        detector.wait_for_landmark("Send", app_label="Wave")
