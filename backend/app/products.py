"""Products live in folders on this computer. The folder is the source; the database holds a working copy.

    products/<slug>/context.md        what the product is, its goals, definitions and dated findings
    products/<slug>/data/<kind>.csv   the data layer: events, users, revenue, feedback, roadmap, competitors
    products/<slug>/sync/<kind>.sql   optional queries that refresh those files (see sync.py)

Everything in products/ except its README is ignored by git.
"""
import hashlib
import json
import re
import shutil
import threading
from datetime import datetime
from pathlib import Path

from sqlalchemy import select, text, update

from . import datasets
from .config import get_settings
from .db import Dataset, Workspace, session

SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,59}")
FINDING = re.compile(r"^- (\d{4}-\d{2}-\d{2}): (.+)$", re.M)
MAX_CONTEXT, MAX_FINDINGS, KEEP_OLD = 30_000, 60, 3
_lock = threading.RLock()

TEMPLATE = """# {name}

One or two sentences: what it is, who it is for, and how it makes money.

## Goals

## Definitions

What counts as an active, activated or paying user, and which accounts to leave out.

## Current priorities

## Findings

One dated line per finding. Agents can cite these. For example, a line starting "- 2026-01-31: Activation was 41%."
"""


def root() -> Path:
    return get_settings().products_dir


def folder(slug: str) -> Path:
    if not SLUG.fullmatch(slug):
        raise ValueError("Not a product folder name")
    return root() / slug


def context(slug: str | None) -> str:
    path = folder(slug) / "context.md" if slug else None
    return path.read_text(encoding="utf-8", errors="replace")[:MAX_CONTEXT] if path and path.is_file() else ""


def findings(md: str) -> list[tuple[str, str]]:
    """Dated lines, newest first. They are earlier conclusions, not something this app computed."""
    return sorted(FINDING.findall(md), key=lambda f: f[0], reverse=True)[:MAX_FINDINGS]


def heading(md: str) -> tuple[str | None, str]:
    name = re.search(r"^# (.+)$", md, re.M)
    about = re.search(r"^(?![#\-\s]).+$", md[name.end():] if name else md, re.M)
    return (name[1].strip()[:120] if name else None), (about[0].strip() if about else "")


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(content, encoding="utf-8", newline="")
    tmp.replace(path)


def create(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:50] or "product"
    with _lock:
        slug, n = base, 2
        while folder(slug).exists():
            slug, n = f"{base}-{n}", n + 1
        _write(folder(slug) / "context.md", TEMPLATE.format(name=name))
        (folder(slug) / "data").mkdir(exist_ok=True)
    return slug


def save_context(slug: str, md: str) -> None:
    _write(folder(slug) / "context.md", md)


def save_file(slug: str, kind: str, content: str, mapping: dict) -> None:
    """Write the active file for a kind. Columns matched by hand are kept beside it."""
    path = folder(slug) / "data" / f"{kind}.csv"
    _write(path, content)
    side = path.with_suffix(".columns.json")
    if mapping != datasets.map_columns(datasets.read(content)[0], kind):
        _write(side, json.dumps(mapping, indent=2))
    else:
        side.unlink(missing_ok=True)


def remove_file(slug: str, kind: str) -> None:
    for name in (f"{kind}.csv", f"{kind}.columns.json"):
        (folder(slug) / "data" / name).unlink(missing_ok=True)


def archive(slug: str) -> None:
    """Deleting a product in the app moves its folder aside; the files are never destroyed."""
    if folder(slug).is_dir():
        target = root() / ".removed" / f"{slug}-{datetime.now():%Y%m%d-%H%M%S-%f}"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(folder(slug), target)


def add_dataset(s, workspace_id: str, filename: str, content: str, kind: str, mapping: dict) -> Dataset:
    parsed = datasets.parse(content, kind, mapping)
    s.execute(update(Dataset).where(Dataset.workspace_id == workspace_id, Dataset.kind == kind).values(active=False))
    sha = hashlib.sha256((content + json.dumps(mapping, sort_keys=True)).encode()).hexdigest()
    d = Dataset(workspace_id=workspace_id, kind=kind, filename=filename, content=content, mapping=mapping, profile=datasets.profile(parsed) | {"sha": sha})
    s.add(d)
    s.flush()
    old = s.scalars(select(Dataset).where(Dataset.workspace_id == workspace_id, Dataset.kind == kind, ~Dataset.active)
                    .order_by(Dataset.created_at.desc()).offset(KEEP_OLD)).all()
    for x in old:
        s.delete(x)
    return d


def load(slug: str) -> list[str]:
    """Bring the working copy in line with one folder. Returns problems in plain words."""
    problems, path = [], folder(slug)
    with _lock, session() as s:
        s.execute(text("select pg_advisory_xact_lock(7262)"))
        name, about = heading(context(slug))
        w = s.scalar(select(Workspace).where(Workspace.slug == slug))
        if w is None:
            w = Workspace(slug=slug, origin="uploaded", name=name or slug)
            s.add(w)
        w.name, w.description = name or slug, about[:2000]
        s.flush()
        active = {d.kind: d for d in s.scalars(select(Dataset).where(Dataset.workspace_id == w.id, Dataset.active))}
        present = set()
        for f in sorted((path / "data").glob("*.csv")):
            kind = f.stem
            if kind not in datasets.KINDS:
                problems.append(f"{f.name}: not a known type. Use one of {', '.join(k + '.csv' for k in datasets.KINDS)}")
                continue
            present.add(kind)
            try:
                content = datasets.decode(f.read_bytes())
                side = f.with_suffix(".columns.json")
                mapping = json.loads(side.read_text()) if side.is_file() else datasets.map_columns(datasets.read(content)[0], kind)
                sha = hashlib.sha256((content + json.dumps(mapping, sort_keys=True)).encode()).hexdigest()
                if kind not in active or active[kind].profile.get("sha") != sha:
                    add_dataset(s, w.id, f.name, content, kind, mapping)
            except (datasets.DatasetError, OSError, ValueError) as e:
                problems.append(f"{f.name}: {e}" + (". The last good version is still in use" if kind in active else ""))
        for kind in active.keys() - present:
            active[kind].active = False
    return problems


def load_all() -> dict[str, list[str]]:
    if not root().is_dir():
        return {}
    return {p.name: load(p.name) for p in sorted(root().iterdir()) if p.is_dir() and SLUG.fullmatch(p.name)}
