import csv
import io
import re
from datetime import date, datetime, timezone

from cowrie.parsers._dates import resolve_year
from cowrie.schema import Transaction

_MONTHS = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}

_AMOUNT_RE = re.compile(r"^(-?)([\d.]+)F$")
_DATE_RE = re.compile(r"^([A-Z][a-z]{2}) (\d{1,2}), (\d{2}):(\d{2})$")


def _extract_text(attributes: str) -> str | None:
    for piece in attributes.split("; "):
        if piece.startswith("text="):
            return piece[len("text="):]
    return None


def _strip_preamble(csv_text: str) -> str:
    lines = csv_text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.lstrip().startswith("element_num,"):
            return "".join(lines[i:])
    return csv_text


def _parse_amount(text: str) -> int | None:
    m = _AMOUNT_RE.match(text)
    if not m:
        return None
    sign, digits = m.groups()
    digits = digits.replace(".", "")
    if not digits.isdigit():
        return None
    value = int(digits)
    return -value if sign == "-" else value


def _parse_date(text: str, today: date) -> str | None:
    m = _DATE_RE.match(text)
    if not m:
        return None
    mon_abbrev, day, hour, minute = m.groups()
    month = _MONTHS.get(mon_abbrev)
    if month is None:
        return None
    year = resolve_year(today_year=today.year, explicit_year=None)
    dt = datetime(year, month, int(day), int(hour), int(minute), tzinfo=timezone.utc)
    return dt.isoformat()


def parse(csv_text: str, *, today: date) -> list[Transaction]:
    reader = csv.DictReader(io.StringIO(_strip_preamble(csv_text)))

    children: dict[str, list[str]] = {}
    order: dict[str, int] = {}
    for row in reader:
        attributes = row.get("attributes") or ""
        parent_num = row.get("parent_num") or ""
        element_num = row.get("element_num") or ""
        text = _extract_text(attributes)
        if text is None or not parent_num:
            continue
        children.setdefault(parent_num, []).append(text)
        if parent_num not in order:
            order[parent_num] = int(element_num)

    transactions: list[Transaction] = []
    for parent_num, _ in sorted(order.items(), key=lambda kv: kv[1]):
        texts = children[parent_num]
        if len(texts) < 3:
            continue
        amount_text = next((t for t in texts if _AMOUNT_RE.match(t)), None)
        date_text = next((t for t in texts if _DATE_RE.match(t)), None)
        if amount_text is None or date_text is None:
            continue
        description = next(t for t in texts if t is not amount_text and t is not date_text)
        amount = _parse_amount(amount_text)
        timestamp = _parse_date(date_text, today)
        if amount is None or timestamp is None:
            continue
        transactions.append(
            Transaction(
                source_app="wave",
                amount=amount,
                currency="XOF",
                direction="out" if amount < 0 else "in",
                timestamp=timestamp,
                timestamp_precision="minute",
                transaction_type=None,
                counterparty=None,
                description=description,
                raw_text=f"{description}\n{amount_text}\n{date_text}",
            )
        )
    return transactions
