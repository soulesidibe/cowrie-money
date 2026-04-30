from datetime import date

from transactions.schema import Transaction
from transactions.scroll_loop import collect_paginated


def _tx(timestamp: str, raw: str) -> Transaction:
    return Transaction(
        source_app="wave",
        amount=-100,
        currency="XOF",
        direction="out",
        timestamp=timestamp,
        timestamp_precision="minute",
        transaction_type=None,
        counterparty=None,
        description=raw,
        raw_text=raw,
    )


class _FakeDevice:
    def __init__(self, captures: list[list[Transaction]]):
        self._captures = list(captures)
        self.scrolls = 0

    def capture(self) -> list[Transaction]:
        if not self._captures:
            return []
        return list(self._captures[0])

    def scroll(self) -> None:
        self.scrolls += 1
        if self._captures:
            self._captures.pop(0)


def test_dedup_across_two_captures_with_overlap():
    a = _tx("2026-04-30T10:00:00+00:00", "row-a")
    b = _tx("2026-04-29T10:00:00+00:00", "row-b")
    c = _tx("2026-04-28T10:00:00+00:00", "row-c")
    d = _tx("2026-04-27T10:00:00+00:00", "row-d")

    device = _FakeDevice([
        [a, b, c],
        [b, c, d],
    ])

    out = collect_paginated(
        capture=device.capture,
        scroll=device.scroll,
        source_app="wave",
        max_iterations=10,
        stop_at_date=None,
        min_buffer_rows=4,
    )

    assert [t.raw_text for t in out] == ["row-a", "row-b", "row-c", "row-d"]


def test_stops_when_oldest_row_meets_lower_bound():
    a = _tx("2026-04-30T10:00:00+00:00", "row-a")
    b = _tx("2026-04-15T10:00:00+00:00", "row-b")
    c = _tx("2025-12-31T10:00:00+00:00", "row-c")
    d = _tx("2025-12-01T10:00:00+00:00", "row-d")

    device = _FakeDevice([
        [a, b],
        [b, c],
        [c, d],
    ])

    out = collect_paginated(
        capture=device.capture,
        scroll=device.scroll,
        source_app="wave",
        max_iterations=10,
        stop_at_date=date(2026, 1, 1),
        min_buffer_rows=None,
    )

    assert [t.raw_text for t in out] == ["row-a", "row-b", "row-c"]
    assert device.scrolls == 1


def test_stops_when_scroll_yields_no_new_rows():
    a = _tx("2026-04-30T10:00:00+00:00", "row-a")
    b = _tx("2026-04-29T10:00:00+00:00", "row-b")

    device = _FakeDevice([
        [a, b],
        [a, b],
        [a, b],
    ])

    out = collect_paginated(
        capture=device.capture,
        scroll=device.scroll,
        source_app="wave",
        max_iterations=10,
        stop_at_date=date(2020, 1, 1),
        min_buffer_rows=None,
    )

    assert [t.raw_text for t in out] == ["row-a", "row-b"]
    assert device.scrolls == 1


def test_stops_when_safety_cap_reached():
    captures: list[list[Transaction]] = []
    for i in range(20):
        captures.append([_tx(f"2026-04-{(30 - i):02d}T10:00:00+00:00", f"row-{i}")])

    device = _FakeDevice(captures)

    out = collect_paginated(
        capture=device.capture,
        scroll=device.scroll,
        source_app="wave",
        max_iterations=3,
        stop_at_date=date(2020, 1, 1),
        min_buffer_rows=None,
    )

    assert device.scrolls == 3
    assert len(out) == 4


def test_no_start_stops_when_min_buffer_reached():
    captures = [
        [_tx(f"2026-04-{(30 - i):02d}T10:00:00+00:00", f"row-{i}") for i in range(0, 12)],
        [_tx(f"2026-04-{(30 - i):02d}T10:00:00+00:00", f"row-{i}") for i in range(12, 24)],
        [_tx(f"2026-04-{(30 - i):02d}T10:00:00+00:00", f"row-{i}") for i in range(24, 36)],
    ]

    device = _FakeDevice(captures)

    out = collect_paginated(
        capture=device.capture,
        scroll=device.scroll,
        source_app="wave",
        max_iterations=10,
        stop_at_date=None,
        min_buffer_rows=20,
    )

    assert len(out) >= 20
    assert device.scrolls == 1


def test_no_start_returns_initial_capture_when_buffer_full_already():
    captures = [
        [_tx(f"2026-04-{(30 - i):02d}T10:00:00+00:00", f"row-{i}") for i in range(20)],
    ]

    device = _FakeDevice(captures)

    out = collect_paginated(
        capture=device.capture,
        scroll=device.scroll,
        source_app="wave",
        max_iterations=10,
        stop_at_date=None,
        min_buffer_rows=20,
    )

    assert len(out) == 20
    assert device.scrolls == 0


def test_dedup_keys_on_source_app_and_raw_text():
    wave_a = Transaction(
        source_app="wave", amount=-100, currency="XOF", direction="out",
        timestamp="2026-04-30T10:00:00+00:00", timestamp_precision="minute",
        transaction_type=None, counterparty=None, description="x", raw_text="shared",
    )
    djamo_a = Transaction(
        source_app="djamo", amount=-100, currency="XOF", direction="out",
        timestamp="2026-04-30T10:00:00+00:00", timestamp_precision="minute",
        transaction_type=None, counterparty=None, description="x", raw_text="shared",
    )

    device = _FakeDevice([[wave_a, djamo_a]])

    out = collect_paginated(
        capture=device.capture,
        scroll=device.scroll,
        source_app="wave",
        max_iterations=0,
        stop_at_date=None,
        min_buffer_rows=10,
    )

    assert [t.source_app for t in out] == ["wave", "djamo"]
