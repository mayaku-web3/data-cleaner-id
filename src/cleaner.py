"""Data Cleaner ID — core logic (stdlib only).

Cleans messy CSV/TSV text exported from Indonesian UMKM tools:
- trims whitespace, drops fully-empty rows, optional de-duplication
- normalizes headers to snake_case
- normalizes Indonesian phone numbers to +62..., IDR amounts to numbers,
  and common Indonesian date formats to ISO dates
No scraping, no external calls: input is data the user already owns.
"""
import csv
import io
import re
from datetime import datetime

MAX_ROWS = 20000
MAX_CHARS = 2_000_000


def _detect_delimiter(text):
    sample = text[:8192]
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        first = sample.splitlines()[0] if sample.splitlines() else ""
        return max(",;\t|", key=first.count)


def normalize_header(h):
    h = re.sub(r"[^0-9a-zA-Z]+", "_", (h or "").strip().lower()).strip("_")
    return h or "column"


def normalize_phone_id(value):
    """0812-3456-7890 / 62812... / +62 812... -> +6281234567890 (or original)."""
    if value is None:
        return value
    digits = re.sub(r"\D", "", str(value))
    if digits.startswith("62") and len(digits) >= 10:
        return "+" + digits
    if digits.startswith("0") and len(digits) >= 9:
        return "+62" + digits[1:]
    return str(value).strip()


def parse_idr(value):
    """'Rp 1.250.000' / '1.250.000,50' / '1250000' -> float/int (or original)."""
    if value is None:
        return value
    s = str(value).strip()
    m = re.fullmatch(r"(?i)(rp\.?\s*)?(-?[\d.]+(?:,\d+)?)", s)
    if not m:
        return s
    num = m.group(2).replace(".", "").replace(",", ".")
    try:
        f = float(num)
    except ValueError:
        return s
    return int(f) if f == int(f) else f


_DATE_FORMATS = ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d",
                 "%d/%m/%y", "%d %b %Y", "%d %B %Y")


def normalize_date(value):
    if value is None:
        return value
    s = str(value).strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return s


_PHONE_HINT = re.compile(r"(?i)(telp|telepon|phone|hp|whatsapp|wa$|no_hp|nomor)")
_MONEY_HINT = re.compile(r"(?i)(harga|total|jumlah|nominal|bayar|amount|price|rupiah|idr|omzet|biaya)")
_DATE_HINT = re.compile(r"(?i)(tanggal|date|tgl)")


def clean_csv(text, dedupe=True, normalize_headers=True):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("csv_text is required and must be non-empty text")
    if len(text) > MAX_CHARS:
        raise ValueError(f"csv_text exceeds {MAX_CHARS} characters")
    delimiter = _detect_delimiter(text)
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    raw = [row for row in reader if any(c.strip() for c in row)]
    if not raw:
        raise ValueError("no data rows found")
    if len(raw) - 1 > MAX_ROWS:
        raise ValueError(f"too many rows (max {MAX_ROWS})")
    headers = [normalize_header(h) if normalize_headers else h.strip()
               for h in raw[0]]
    # de-duplicate header names
    seen = {}
    for i, h in enumerate(headers):
        seen[h] = seen.get(h, 0) + 1
        if seen[h] > 1:
            headers[i] = f"{h}_{seen[h]}"
    rows, seen_rows, dropped_dupes = [], set(), 0
    for raw_row in raw[1:]:
        cells = [(c.strip() if isinstance(c, str) else c) for c in raw_row]
        cells += [""] * (len(headers) - len(cells))
        record = {}
        for header, cell in zip(headers, cells):
            if cell == "":
                record[header] = None
            elif _PHONE_HINT.search(header):
                record[header] = normalize_phone_id(cell)
            elif _MONEY_HINT.search(header):
                record[header] = parse_idr(cell)
            elif _DATE_HINT.search(header):
                record[header] = normalize_date(cell)
            else:
                record[header] = cell
        key = tuple(str(record[h]) for h in headers)
        if dedupe and key in seen_rows:
            dropped_dupes += 1
            continue
        seen_rows.add(key)
        rows.append(record)
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=headers)
    writer.writeheader()
    for r in rows:
        writer.writerow({h: ("" if r[h] is None else r[h]) for h in headers})
    return {
        "headers": headers,
        "rows": rows,
        "cleaned_csv": out.getvalue(),
        "stats": {
            "input_rows": len(raw) - 1,
            "output_rows": len(rows),
            "duplicates_removed": dropped_dupes,
            "delimiter": delimiter,
        },
    }


def profile_csv(text):
    result = clean_csv(text, dedupe=False)
    headers, rows = result["headers"], result["rows"]
    columns = {}
    for h in headers:
        values = [r[h] for r in rows]
        non_null = [v for v in values if v is not None]
        numeric = [v for v in non_null if isinstance(v, (int, float))]
        col = {
            "nulls": len(values) - len(non_null),
            "unique": len({str(v) for v in non_null}),
            "examples": [str(v) for v in non_null[:3]],
        }
        if numeric and len(numeric) == len(non_null):
            col.update({"type": "number", "min": min(numeric),
                        "max": max(numeric), "sum": sum(numeric)})
        else:
            col["type"] = "text"
        columns[h] = col
    return {"rows": len(rows), "columns": columns}
