#!/usr/bin/env python3
"""Fail if the repo is malformed or contains private data.

Company names and other private words go in a git-ignored `.private-terms`
file, one per line, so the block list itself is never published.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERNS = {
    "email address": r"[\w.+-]+@[\w-]+\.[a-z]{2,}",
    "credential": r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[\w-]{10,}|mb_[A-Za-z0-9+/=]{20,}|-{5}BEGIN)",
    "private document link": r"(docs\.google\.com/\w+/d/|claude\.ai/(artifact|code)/|\.slack\.com/archives)",
    "home folder path": r"/(Users|home)/[a-z]\w+",
}


def main():
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT,
                           capture_output=True, text=True, check=True).stdout.splitlines()
    terms_file = ROOT / ".private-terms"
    terms = [t.strip() for t in terms_file.read_text().splitlines() if t.strip()] if terms_file.exists() else []
    problems = []
    for f in files:
        if f.endswith(("uv.lock", "package-lock.json")):
            continue
        text = (ROOT / f).read_text(encoding="utf-8", errors="ignore")
        for i, line in enumerate(text.splitlines(), 1):
            for label, pat in PATTERNS.items():
                if re.search(pat, line) and "example.com" not in line and "me@x.com" not in line:
                    problems.append(f"{f}:{i}: {label}")
            for t in terms:
                if re.search(rf"(?<!\w){re.escape(t)}(?!\w)", line, re.I):
                    problems.append(f"{f}:{i}: private term")
    plugin = ROOT / "claude-plugin"
    names = {p.stem for p in (plugin / "agents").glob("*.md")}
    skills = {p.parent.name for p in (plugin / "skills").glob("*/SKILL.md")}
    for p in [*(plugin / "agents").glob("*.md"), *(plugin / "skills").glob("*/SKILL.md")]:
        text = p.read_text()
        want = p.parent.name if p.name == "SKILL.md" else p.stem
        head = re.match(r"---\n(.*?)\n---\n", text, re.S)
        if not head or f"name: {want}\n" not in head[1] + "\n" or "description: " not in head[1]:
            problems.append(f"{p.relative_to(ROOT)}: bad frontmatter")
        for ref in re.findall(r"product-head:([a-z-]+)", text):
            if ref not in names | skills:
                problems.append(f"{p.relative_to(ROOT)}: unknown reference {ref}")
        for ref in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text):
            if not (plugin / ref).exists():
                problems.append(f"{p.relative_to(ROOT)}: missing file {ref}")
    for j in ROOT.glob("**/.claude-plugin/*.json"):
        json.loads(j.read_text())
    print("\n".join(problems) or f"OK: {len(files)} files, {len(names)} agents, {len(skills)} skills, {len(terms)} private terms checked")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
