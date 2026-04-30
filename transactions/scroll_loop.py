from datetime import date, datetime
from typing import Callable

from transactions.schema import Transaction


def collect_paginated(
    *,
    capture: Callable[[], list[Transaction]],
    scroll: Callable[[], None],
    source_app: str,
    max_iterations: int,
    stop_at_date: date | None,
    min_buffer_rows: int | None,
) -> list[Transaction]:
    seen: set[tuple[str, str]] = set()
    accumulator: list[Transaction] = []

    def _merge(rows: list[Transaction]) -> int:
        added = 0
        for t in rows:
            key = (t.source_app, t.raw_text)
            if key in seen:
                continue
            seen.add(key)
            accumulator.append(t)
            added += 1
        return added

    _merge(capture())

    if _should_stop(accumulator, stop_at_date, min_buffer_rows, source_app):
        return accumulator

    for _ in range(max_iterations):
        scroll()
        added = _merge(capture())
        if stop_at_date is not None and _lower_bound_met(accumulator, stop_at_date, source_app):
            break
        if added == 0:
            break
        if stop_at_date is None and min_buffer_rows is not None and _own_app_count(accumulator, source_app) >= min_buffer_rows:
            break
    return accumulator


def _should_stop(
    accumulator: list[Transaction],
    stop_at_date: date | None,
    min_buffer_rows: int | None,
    source_app: str,
) -> bool:
    if stop_at_date is not None:
        return _lower_bound_met(accumulator, stop_at_date, source_app)
    if min_buffer_rows is not None:
        return _own_app_count(accumulator, source_app) >= min_buffer_rows
    return False


def _lower_bound_met(
    accumulator: list[Transaction],
    stop_at_date: date,
    source_app: str,
) -> bool:
    own = [t for t in accumulator if t.source_app == source_app]
    if not own:
        return False
    oldest = min(datetime.fromisoformat(t.timestamp).date() for t in own)
    return oldest <= stop_at_date


def _own_app_count(accumulator: list[Transaction], source_app: str) -> int:
    return sum(1 for t in accumulator if t.source_app == source_app)
