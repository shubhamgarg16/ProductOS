"""CSV parsing, column detection and row cleaning. Bad rows are counted and reported, never hidden."""
import csv
import io
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime
from functools import lru_cache

# kind -> field -> accepted header names (the first match wins). Required fields are listed in REQUIRED.
ALIASES: dict[str, dict[str, list[str]]] = {
    "events": {
        "user": ["user_id", "user", "userid", "distinct_id", "customer_id", "account_id"],
        "date": ["event_date", "date", "timestamp", "event_time", "time", "created_at", "occurred_at"],
        "event": ["event_name", "event", "action", "event_type"],
        "feature": ["feature", "tool", "module"],
    },
    "users": {
        "user": ["user_id", "user", "userid", "distinct_id", "customer_id", "account_id"],
        "date": ["signup_date", "signed_up_at", "registered_at", "created_at", "date"],
        "segment": ["segment", "plan", "tier", "country"],
    },
    "revenue": {
        "user": ["user_id", "user", "userid", "customer_id", "account_id"],
        "date": ["payment_date", "paid_at", "date", "created_at", "timestamp"],
        "amount": ["amount", "revenue", "amount_usd", "value", "total"],
        "first": ["is_first", "first_payment", "is_first_payment"],
    },
    "feedback": {
        "text": ["text", "feedback", "comment", "message", "review", "body"],
        "user": ["user_id", "user", "customer_id", "customer", "author"],
        "date": ["date", "created_at", "submitted_at", "timestamp"],
        "rating": ["rating", "score", "stars", "nps"],
        "source": ["source", "channel"],
    },
    "roadmap": {
        "item": ["item", "initiative", "feature", "title", "name"],
        "reach": ["reach", "users_reached"],
        "impact": ["impact"],
        "confidence": ["confidence"],
        "effort": ["effort", "effort_weeks", "effort_person_weeks"],
        "theme": ["theme", "area", "category"],
        "description": ["description", "notes"],
    },
    "competitors": {
        "competitor": ["competitor", "company", "vendor"],
        "feature": ["feature", "capability"],
        "support": ["support", "status", "availability"],
        "source": ["source", "source_url", "url"],
        "date": ["observed_on", "observed_date", "date", "checked_on"],
        "theme": ["theme", "area", "category"],
        "is_us": ["is_us", "own_product", "us"],
    },
}
REQUIRED = {
    "events": ["user", "date"],
    "users": ["user", "date"],
    "revenue": ["user", "date", "amount"],
    "feedback": ["text"],
    "roadmap": ["item", "reach", "impact", "confidence", "effort"],
    "competitors": ["competitor", "feature", "support", "is_us"],
}
KINDS = list(ALIASES)
NUMERIC = {"amount", "reach", "impact", "confidence", "effort", "rating"}
MAX_ROWS = 500_000


class DatasetError(ValueError):
    pass


@dataclass
class Parsed:
    rows: list[dict]
    rejected: Counter = field(default_factory=Counter)


def _norm(h: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", h.strip().lower()).strip("_")


def decode(raw: bytes) -> str:
    if b"\x00" in raw[:4096] and not raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise DatasetError("This is not a text CSV file")
    for enc in ("utf-16", "utf-8-sig", "cp1252") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc).replace("\x00", "")
        except UnicodeDecodeError:
            continue
    raise DatasetError("Could not read the file's text encoding. Save it as UTF-8 CSV")


def read(text: str) -> tuple[list[str], list[dict]]:
    try:
        dialect = csv.Sniffer().sniff(text[:8192], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    try:
        reader = csv.DictReader(io.StringIO(text), dialect=dialect)
        headers = [h for h in (reader.fieldnames or []) if h and h.strip()]
        if not headers:
            raise DatasetError("The file has no header row")
        dupes = [h for h, n in Counter(headers).items() if n > 1]
        if dupes:
            raise DatasetError(f"Duplicate column names: {', '.join(dupes)}")
        rows = []
        for r in reader:
            if any((v or "").strip() for k, v in r.items() if isinstance(v, str)):
                rows.append(r)
            if len(rows) > MAX_ROWS:
                raise DatasetError(f"More than {MAX_ROWS:,} rows")
    except csv.Error as e:
        raise DatasetError(f"Could not parse the CSV: {e}") from e
    if not rows:
        raise DatasetError("The file has a header but no rows")
    return headers, rows


def map_columns(headers: list[str], kind: str) -> dict[str, str]:
    by_norm = {_norm(h): h for h in headers}
    out: dict[str, str] = {}
    for fld, names in ALIASES[kind].items():
        for n in names:
            if n in by_norm and by_norm[n] not in out.values():
                out[fld] = by_norm[n]
                break
    return out


def detect_kind(headers: list[str]) -> str | None:
    """The kind whose required fields are all present, preferring the most specific match."""
    order = ["competitors", "roadmap", "revenue", "feedback", "events", "users"]
    names = {_norm(h) for h in headers}
    if names & {"signup_date", "signed_up_at", "registered_at"} and not names & {"event_name", "event"}:
        order = ["users", *order]
    for k in order:
        if all(f in map_columns(headers, k) for f in REQUIRED[k]):
            return k
    return None


DATE_FORMATS = ("%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d %b %Y", "%b %d, %Y")


def parse_date(v: str, formats=DATE_FORMATS) -> date | None:
    v = v.strip()
    try:
        return datetime.fromisoformat(v.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    for f in formats:
        try:
            return datetime.strptime(v, f).date()
        except ValueError:
            continue
    return None


def _slash_formats(values: list[str]) -> tuple[tuple[str, ...], bool]:
    """Choose day-first or month-first for the whole column. Returns (formats, ambiguous)."""
    pairs = [(int(m[1]), int(m[2])) for v in values if (m := re.match(r"\s*(\d{1,2})[/-](\d{1,2})[/-]\d{4}", v))]
    if not pairs:
        return DATE_FORMATS, False
    if any(b > 12 for _, b in pairs):
        return ("%m/%d/%Y", "%m-%d-%Y"), False
    return ("%d/%m/%Y", "%d-%m-%Y"), not any(a > 12 for a, _ in pairs)


def parse_number(v: str) -> float | None:
    s = v.strip()
    neg = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[^\d.\-]", "", s)
    try:
        n = float(s)
    except ValueError:
        return None
    return -abs(n) if neg else n


def parse(text: str, kind: str, mapping: dict[str, str]) -> Parsed:
    if kind not in ALIASES:
        raise DatasetError(f"Unknown dataset type: {kind}")
    headers, raw = read(text)
    bad = [c for c in mapping.values() if c not in headers]
    if bad:
        raise DatasetError(f"Columns not in the file: {', '.join(bad)}")
    missing = [f for f in REQUIRED[kind] if f not in mapping]
    if missing:
        raise DatasetError(f"A {kind} file needs a column for: {', '.join(missing)}")
    out = Parsed([])
    formats, ambiguous = DATE_FORMATS, False
    if "date" in mapping:
        formats, ambiguous = _slash_formats([r.get(mapping["date"]) or "" for r in raw])
    seen: set[tuple] = set()
    for r in raw:
        row, reason = {}, None
        for fld, col in mapping.items():
            v = (r.get(col) or "").strip()
            need = fld in REQUIRED[kind]
            if fld == "date":
                val = parse_date(v, formats) if v else None
            elif fld in NUMERIC:
                val = parse_number(v) if v else None
            else:
                val = v or None
            if val is None and need:
                reason = f"missing or unreadable {fld}"
                break
            row[fld] = val
        if reason is None and kind == "roadmap" and row["effort"] <= 0:
            reason = "effort must be above zero"
        # Exact duplicates are safe to drop only when the row carries its own id.
        idcol = next((h for h in headers if _norm(h) in ("event_id", "payment_id", "feedback_id", "id")), None)
        if reason is None and idcol:
            key = (r.get(idcol),)
            if key[0] and key in seen:
                reason = f"repeated {idcol}"
            seen.add(key)
        if reason:
            out.rejected[reason] += 1
        else:
            out.rows.append(row)
    if ambiguous:
        out.rejected["note: dates read as day/month/year"] = 0
    if not out.rows:
        raise DatasetError(f"No usable rows. Reasons: {dict(out.rejected)}")
    return out


@lru_cache(maxsize=32)
def parse_cached(dataset_id: str, content: str, kind: str, mapping: tuple) -> Parsed:
    return parse(content, kind, dict(mapping))


def profile(p: Parsed) -> dict:
    dates = [r["date"] for r in p.rows if r.get("date")]
    return {
        "rows": len(p.rows),
        "rejected": {k: v for k, v in p.rejected.items()},
        "first_date": min(dates).isoformat() if dates else None,
        "last_date": max(dates).isoformat() if dates else None,
        "users": len({r["user"] for r in p.rows if r.get("user")}) or None,
    }
