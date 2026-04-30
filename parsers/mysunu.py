import csv
import io
import re
from datetime import datetime, timezone

from transactions.schema import Transaction

_DATE_RE = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")
_AMOUNT_RE = re.compile(r"^(-?)\s*(\d[\d\s]*?)\s*XOF$")
_ACCESS_TEXT_RE = re.compile(
    r"accessibilityText=(.*?)(?=; [a-zA-Z][\w-]*=|$)", re.DOTALL
)
_WHITESPACE_RE = re.compile(r"\s")
_STATUS_LINES = {"En cours"}


def _strip_preamble(csv_text: str) -> str:
    lines = csv_text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.lstrip().startswith("element_num,"):
            return "".join(lines[i:])
    return csv_text


def _extract_access_text(attributes: str) -> str | None:
    m = _ACCESS_TEXT_RE.search(attributes)
    return m.group(1) if m else None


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


def _parse_date(text: str) -> str | None:
    m = _DATE_RE.match(text)
    if not m:
        return None
    day, month, year = m.groups()
    dt = datetime(int(year), int(month), int(day), tzinfo=timezone.utc)
    return dt.isoformat()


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

    transactions: list[Transaction] = []
    for _elem_num, text in elements:
        if "\n" not in text:
            continue
        lines = text.split("\n")
        if len(lines) < 3:
            continue

        amount_idx = next(
            (i for i, l in enumerate(lines) if _AMOUNT_RE.match(l)), None
        )
        date_idx = next(
            (i for i, l in enumerate(lines) if _DATE_RE.match(l)), None
        )
        if amount_idx is None or date_idx is None:
            continue

        amount = _parse_amount(lines[amount_idx])
        timestamp = _parse_date(lines[date_idx])
        if amount is None or timestamp is None:
            continue

        desc_lines = [
            l
            for i, l in enumerate(lines)
            if i != amount_idx and i != date_idx and l not in _STATUS_LINES
        ]
        if not desc_lines:
            continue
        description = "\n".join(desc_lines)

        transactions.append(
            Transaction(
                source_app="mysunu",
                amount=amount,
                currency="XOF",
                direction="out" if amount < 0 else "in",
                timestamp=timestamp,
                timestamp_precision="day",
                transaction_type=None,
                counterparty=None,
                description=description,
                raw_text=text,
            )
        )
    return transactions
