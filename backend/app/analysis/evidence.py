"""Evidence: facts computed from data. Agents may only cite what is in here."""
from typing import Any, Literal

from pydantic import BaseModel


class Evidence(BaseModel):
    id: str
    label: str
    value: Any = None
    display: str
    method: str
    source: str
    origin: Literal["demo", "uploaded", "web"]


class EvidenceBook:
    def __init__(self, prefix: str, origin: str):
        self.prefix, self.origin = prefix, origin
        self.items: dict[str, Evidence] = {}

    def add(self, key: str, label: str, value, display: str, method: str, source: str, origin: str | None = None) -> str:
        eid = f"{self.prefix}.{key}"
        self.items[eid] = Evidence(id=eid, label=label, value=value, display=display, method=method,
                                   source=source, origin=origin or self.origin)
        return eid

    def get(self, key: str) -> Evidence | None:
        return self.items.get(f"{self.prefix}.{key}")


def pct(x: float | None, digits: int = 1) -> str:
    return "not available" if x is None else f"{100 * x:.{digits}f}%"


def num(x: float | None, digits: int = 0) -> str:
    return "not available" if x is None else f"{x:,.{digits}f}"
