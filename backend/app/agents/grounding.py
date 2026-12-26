"""Checks that output is supported by evidence. Runs on every agent, in demo and Claude mode."""
import re

from pydantic import BaseModel

from ..analysis.evidence import Evidence

NUMBER = re.compile(r"(?<![\w.])[-+]?\$?\d[\d,]*(?:\.\d+)?%?")
WINDOWS = {7, 14, 28, 30, 56, 60, 90, 100, 365}  # common periods, not claims


def _numbers(text: str) -> list[tuple[str, float]]:
    out = []
    for m in NUMBER.finditer(text):
        raw = m.group()
        try:
            out.append((raw, abs(float(re.sub(r"[^\d.]", "", raw)))))
        except ValueError:
            pass
    return out


def _known(evidence: list[Evidence], extra: str) -> set[float]:
    vals = {v for _, v in _numbers(extra)}
    for e in evidence:
        vals |= {v for _, v in _numbers(f"{e.label} {e.display} {e.method}")}
        if isinstance(e.value, (int, float)):
            vals |= {abs(float(e.value)), abs(float(e.value)) * 100}
    return vals


def _supported(v: float, raw: str, known: set[float]) -> bool:
    if v <= 12 and v == int(v) and "%" not in raw and "$" not in raw:
        return True
    if v in WINDOWS or (2000 <= v <= 2100 and "," not in raw):
        return True
    digits = len(raw.split(".")[1].rstrip("%")) if "." in raw else 0
    return any(abs(v - round(k, digits)) < 10 ** -digits * .51 for k in known)


def _nodes(value):
    if isinstance(value, BaseModel):
        yield value
        for f in type(value).model_fields:
            yield from _nodes(getattr(value, f))
    elif isinstance(value, list):
        for v in value:
            yield from _nodes(v)


def check(output: BaseModel, evidence: list[Evidence], question: str = "") -> tuple[list[str], list[str]]:
    """Returns (errors, warnings). Errors are claims without valid support."""
    ids, errors, warnings = {e.id for e in evidence}, [], []
    known = _known(evidence, question)
    for node in _nodes(output):
        cited = getattr(node, "evidence_ids", None)
        texts = [v for f in ("summary", "text", "why", "reason", "problem", "baseline") if isinstance(v := getattr(node, f, None), str)]
        label = (texts or [getattr(node, "metric", type(node).__name__)])[0][:80]
        if cited is not None:
            for i in [i for i in cited if i not in ids]:
                errors.append(f"'{label}' cites evidence that does not exist: {i}")
            if node.basis != "assumption" and not cited:
                errors.append(f"'{label}' is marked {node.basis} but cites no evidence")
        if cited is None and "summary" not in type(node).model_fields:
            continue
        if cited is not None and node.basis == "assumption":
            continue
        for t in texts:
            for raw, v in _numbers(t):
                if not _supported(v, raw, known):
                    warnings.append(f"Number {raw} in '{label}' does not match any evidence")
    return errors, list(dict.fromkeys(warnings))


def repair(output: BaseModel, evidence: list[Evidence]) -> int:
    """Remove invalid citations. A claim left without support is relabelled as an assumption."""
    ids, changed = {e.id for e in evidence}, 0
    for node in _nodes(output):
        cited = getattr(node, "evidence_ids", None)
        if cited is None:
            continue
        good = [i for i in cited if i in ids]
        if good != cited or (not good and node.basis != "assumption"):
            changed += 1
            node.evidence_ids = good
            if not good:
                node.basis = "assumption"
    return changed
