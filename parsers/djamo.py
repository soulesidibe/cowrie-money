import csv
import io
import re
from datetime import datetime, timezone

from transactions.schema import Transaction

_FRENCH_MONTH_ABBREVS = {
    "janv.": 1,
    "févr.": 2,
    "mars": 3,
    "avr.": 4,
    "mai": 5,
    "juin": 6,
    "juil.": 7,
    "août": 8,
    "sept.": 9,
    "oct.": 10,
    "nov.": 11,
    "déc.": 12,
}

_HEADER_RE = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")
_AMOUNT_RE = re.compile(r"^([+-])([\d.]+)\s*F$")
_DATE_RE = re.compile(r"^(\d{1,2})\s+([a-zéû.]+)\s+-\s+(\d{2}):(\d{2})$")
_ACCESS_TEXT_RE = re.compile(r"accessibilityText=(.*?)(?=; [a-zA-Z][\w-]*=|$)", re.DOTALL)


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
    digits = digits.replace(".", "")
    if not digits.isdigit():
        return None
    value = int(digits)
    return -value if sign == "-" else value


def _parse_date(text: str, year: int) -> str | None:
    m = _DATE_RE.match(text)
    if not m:
        return None
    day, mon_token, hour, minute = m.groups()
    month = _FRENCH_MONTH_ABBREVS.get(mon_token)
    if month is None:
        return None
    dt = datetime(year, month, int(day), int(hour), int(minute), tzinfo=timezone.utc)
    return dt.isoformat()


def _find_header_year(
    elem: str, parent: dict[str, str], access_text: dict[str, str]
) -> int | None:
    cur = parent.get(elem, "")
    while cur:
        text = access_text.get(cur, "")
        m = _HEADER_RE.match(text)
        if m:
            return int(m.group(3))
        cur = parent.get(cur, "")
    return None


def parse(csv_text: str) -> list[Transaction]:
    reader = csv.DictReader(io.StringIO(_strip_preamble(csv_text)))

    parent: dict[str, str] = {}
    access_text: dict[str, str] = {}
    for row in reader:
        elem = row.get("element_num") or ""
        if not elem:
            continue
        parent[elem] = row.get("parent_num") or ""
        text = _extract_access_text(row.get("attributes") or "")
        if text is not None:
            access_text[elem] = text

    transactions: list[Transaction] = []
    for elem in sorted(access_text.keys(), key=int):
        text = access_text[elem]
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

        year = _find_header_year(elem, parent, access_text)
        if year is None:
            continue

        amount = _parse_amount(lines[amount_idx])
        timestamp = _parse_date(lines[date_idx], year)
        if amount is None or timestamp is None:
            continue

        desc_lines = [
            l for i, l in enumerate(lines)
            if i != amount_idx and i != date_idx and not _HEADER_RE.match(l)
        ]
        description = "\n".join(desc_lines)

        transactions.append(
            Transaction(
                source_app="djamo",
                amount=amount,
                currency="XOF",
                direction="out" if amount < 0 else "in",
                timestamp=timestamp,
                timestamp_precision="minute",
                transaction_type=None,
                counterparty=None,
                description=description,
                raw_text=text,
            )
        )
    return transactions
