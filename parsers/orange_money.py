import csv
import io
import re
from datetime import datetime, timezone

from transactions.schema import Transaction

_FRENCH_MONTHS = {
    "janvier": 1,
    "février": 2,
    "mars": 3,
    "avril": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "août": 8,
    "septembre": 9,
    "octobre": 10,
    "novembre": 11,
    "décembre": 12,
}

_HEADER_RE = re.compile(r"^(\d{1,2})\s+([A-Za-zéûÉÛ]+)\s+(\d{4})$")
# OM amounts use unicode whitespace: U+202F (narrow no-break) between digits
# and U+00A0 (no-break) before F. Python's \s matches both, so we tolerate
# either ASCII or unicode whitespace and strip all of it before int().
_AMOUNT_RE = re.compile(r"^([+-])\s+(\d[\d\s]*?)\s*F$")
_TIME_RE = re.compile(r"^(\d{2}):(\d{2})$")
_ACCESS_TEXT_RE = re.compile(r"accessibilityText=(.*?)(?=; [a-zA-Z][\w-]*=|$)", re.DOTALL)
_WHITESPACE_RE = re.compile(r"\s")


def _strip_preamble(csv_text: str) -> str:
    lines = csv_text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.lstrip().startswith("element_num,"):
            return "".join(lines[i:])
    return csv_text


def _extract_access_text(attributes: str) -> str | None:
    m = _ACCESS_TEXT_RE.search(attributes)
    return m.group(1) if m else None


def _parse_header(text: str) -> tuple[int, int, int] | None:
    m = _HEADER_RE.match(text)
    if not m:
        return None
    day_s, mon_s, year_s = m.groups()
    month = _FRENCH_MONTHS.get(mon_s.lower())
    if month is None:
        return None
    return int(day_s), month, int(year_s)


def _parse_amount(text: str) -> int | None:
    m = _AMOUNT_RE.match(text)
    if not m:
        return None
    sign, digits = m.groups()
    digits = _WHITESPACE_RE.sub("", digits)
    if not digits.isdigit():
        return None
    value = int(digits)
    return -value if sign == "-" else value


def _parse_time(text: str) -> tuple[int, int] | None:
    m = _TIME_RE.match(text)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))


def parse(csv_text: str) -> list[Transaction]:
    reader = csv.DictReader(io.StringIO(_strip_preamble(csv_text)))

    elements: list[tuple[int, str]] = []
    for row in reader:
        elem = row.get("element_num") or ""
        if not elem:
            continue
        text = _extract_access_text(row.get("attributes") or "")
        if text is not None:
            elements.append((int(elem), text))

    elements.sort(key=lambda e: e[0])

    current_header: tuple[int, int, int] | None = None
    transactions: list[Transaction] = []

    for _elem_num, text in elements:
        header = _parse_header(text)
        if header is not None:
            current_header = header
            continue

        if "\n" not in text or current_header is None:
            continue

        lines = text.split("\n")
        if len(lines) < 4:
            continue

        amount_idx = next(
            (i for i, l in enumerate(lines) if _AMOUNT_RE.match(l)), None
        )
        time_idx = next(
            (i for i, l in enumerate(lines) if _TIME_RE.match(l)), None
        )
        if amount_idx is None or time_idx is None:
            continue

        amount = _parse_amount(lines[amount_idx])
        time_parts = _parse_time(lines[time_idx])
        if amount is None or time_parts is None:
            continue
        hour, minute = time_parts

        remaining = [
            l for i, l in enumerate(lines) if i != amount_idx and i != time_idx
        ]
        if not remaining:
            continue
        transaction_type = remaining[0]
        counterparty_lines = remaining[1:]
        counterparty = (
            "\n".join(counterparty_lines) if counterparty_lines else None
        )

        day, month, year = current_header
        timestamp = datetime(
            year, month, day, hour, minute, tzinfo=timezone.utc
        ).isoformat()
        description = (
            f"{transaction_type} {counterparty}" if counterparty else transaction_type
        )

        transactions.append(
            Transaction(
                source_app="orange_money",
                amount=amount,
                currency="XOF",
                direction="out" if amount < 0 else "in",
                timestamp=timestamp,
                timestamp_precision="minute",
                transaction_type=transaction_type,
                counterparty=counterparty,
                description=description,
                raw_text=text,
            )
        )

    return transactions
