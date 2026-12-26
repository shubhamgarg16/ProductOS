"""Refreshes a product's local files from a read-only Metabase connection.

Each products/<slug>/sync/<kind>.sql starts with `-- database: <id>` and may use {since}, the date 180 days ago
(or `-- days: <n>`). A new file replaces the old one only after it has been read successfully.
"""
import json
import re
import threading
import time
from datetime import date, datetime, timedelta, timezone

import httpx

from . import datasets, products
from .config import get_settings

PAUSE = 10  # seconds between queries, to stay gentle on the server
PRIVATE = re.compile(r"e_?mail|phone|password|token|secret|whatsapp|first_name|last_name|full_name|ip_address", re.I)
_running: set[str] = set()
_guard = threading.Lock()


class SyncError(RuntimeError):
    pass


def queries(slug: str) -> list:
    return sorted((products.folder(slug) / "sync").glob("*.sql"))


def ready() -> bool:
    c = get_settings()
    return bool(c.metabase_url and c.metabase_key_file and c.metabase_key_file.expanduser().is_file())


def prepare(raw: str) -> tuple[int, str]:
    db = re.search(r"^--\s*database:\s*(\d+)", raw, re.M)
    days = re.search(r"^--\s*days:\s*(\d+)", raw, re.M)
    sql = re.sub(r"^\s*--.*$", "", raw, flags=re.M).strip().rstrip(";")
    if not db:
        raise SyncError("The query needs a line such as: -- database: 3")
    if not re.match(r"(select|with)\b", sql, re.I) or ";" in sql:
        raise SyncError("Only a single SELECT query is allowed")
    return int(db[1]), sql.replace("{since}", (date.today() - timedelta(days=int(days[1]) if days else 180)).isoformat())


def fetch(database: int, sql: str) -> str:
    c = get_settings()
    body = {"database": database, "type": "native", "native": {"query": sql}}
    try:
        r = httpx.post(f"{c.metabase_url.rstrip('/')}/api/dataset/csv", data={"query": json.dumps(body)}, timeout=180,
                       headers={"x-api-key": c.metabase_key_file.expanduser().read_text().strip(), "User-Agent": "ProductOS"})
    except httpx.HTTPError as e:
        raise SyncError("Metabase could not be reached") from e
    if r.status_code == 403:
        raise SyncError("Metabase refused the request (403). Its firewall or permissions blocked this computer, so the update stopped. The existing files were kept")
    if r.status_code >= 400:
        raise SyncError(f"Metabase answered with an error ({r.status_code})")
    if r.text.lstrip().startswith("{"):
        raise SyncError(f"The query failed: {str(r.json().get('error', 'unknown error'))[:300]}")
    return r.text


def status(slug: str) -> dict:
    path = products.folder(slug) / "sync" / "status.json"
    saved = json.loads(path.read_text()) if path.is_file() else {}
    return {"available": bool(queries(slug)) and ready(), "queries": [q.stem for q in queries(slug)], "running": slug in _running, "results": saved}


def run(slug: str) -> dict:
    results = status(slug)["results"]
    for n, q in enumerate(queries(slug)):
        if n:
            time.sleep(PAUSE)
        at, stop = datetime.now(timezone.utc).isoformat(timespec="seconds"), False
        try:
            if q.stem not in datasets.KINDS:
                raise SyncError(f"The file name must be one of: {', '.join(datasets.KINDS)}")
            content = fetch(*prepare(q.read_text()))
            headers, _ = datasets.read(content)
            if bad := [h for h in headers if PRIVATE.search(h)]:
                raise SyncError(f"Remove personal columns from the query: {', '.join(bad)}")
            mapping = datasets.map_columns(headers, q.stem)
            rows = len(datasets.parse(content, q.stem, mapping).rows)
            products.save_file(slug, q.stem, content, mapping)
            results[q.stem] = {"ok": True, "at": at, "message": f"{rows:,} rows"}
        except (SyncError, datasets.DatasetError) as e:
            results[q.stem] = {"ok": False, "at": at, "message": str(e)}
            stop = "(403)" in str(e)
        products._write(products.folder(slug) / "sync" / "status.json", json.dumps(results, indent=2))
        if stop:
            break
    for p in products.load(slug):
        results[p.split(":")[0]] = {"ok": False, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "message": p}
    return results


def start(slug: str) -> bool:
    """Run in the background. False if this product is already updating."""
    with _guard:
        if slug in _running:
            return False
        _running.add(slug)

    def go():
        try:
            run(slug)
        finally:
            _running.discard(slug)
    threading.Thread(target=go, daemon=True, name=f"sync-{slug}").start()
    return True
