"""Lint runbooks (Markdown) for what an on-call engineer needs at 3 a.m."""
from __future__ import annotations

import glob
import os
import re

REQUIRED = {
    "meaning": re.compile(r"what (it|this) means|overview|summary|description|impact", re.I),
    "diagnose": re.compile(r"diagnos|investigat|triage|check", re.I),
    "mitigate": re.compile(r"mitigat|remediat|fix|resolution|recover|rollback", re.I),
    "escalate": re.compile(r"escalat|contact|owner", re.I),
}
PLACEHOLDER = re.compile(r"\bTODO\b|\bTBD\b|\bFIXME\b|\bXXX\b|<[a-z][a-z _-]{2,}>", re.I)
VAGUE = re.compile(r"^\s*(?:[-*]|\d+\.)\s+(investigate|look into|check (the )?(logs|things)|debug)\b\.?\s*$", re.I | re.M)


def _files(paths: list[str]) -> list[str]:
    out = []
    for p in paths:
        if os.path.isdir(p):
            out += glob.glob(os.path.join(p, "**", "*.md"), recursive=True)
        else:
            out += glob.glob(p) if any(c in p for c in "*?[") else [p]
    return sorted(set(out))


def lint_text(text: str, name: str = "<text>") -> dict:
    headings = [h.strip() for h in re.findall(r"^#{1,6}\s+(.+)$", text, re.M)]
    findings = []
    for key, rx in REQUIRED.items():
        if not any(rx.search(h) for h in headings):
            findings.append({"level": "error" if key in ("diagnose", "mitigate") else "warning",
                             "code": f"missing-{key}", "message": f"no '{key}' section heading"})
    code_blocks = len(re.findall(r"^```", text, re.M)) // 2
    inline_cmds = len(re.findall(r"`[^`\n]*\b(kubectl|aws|helm|argocd|psql|curl|terraform|srek|gh|vault|istioctl|linkerd)\b[^`\n]*`", text))
    if code_blocks == 0 and inline_cmds == 0:
        findings.append({"level": "error", "code": "no-commands", "message": "no commands; give exact commands with expected output"})
    for m in PLACEHOLDER.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        findings.append({"level": "warning", "code": "placeholder", "message": f"line {line}: placeholder {m.group(0)!r}"})
    for m in VAGUE.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        findings.append({"level": "warning", "code": "vague-step", "message": f"line {line}: vague step {m.group(0).strip()!r}; replace with a command and expected result"})
    if not re.search(r"https?://|\]\(", text):
        findings.append({"level": "info", "code": "no-links", "message": "no dashboard or doc links"})
    return {"file": name, "headings": headings, "code_blocks": code_blocks, "findings": findings,
            "ok": not any(f["level"] == "error" for f in findings)}


def lint(paths: list[str]) -> dict:
    files = _files(paths)
    results = []
    for f in files:
        try:
            with open(f, encoding="utf-8") as fh:
                results.append(lint_text(fh.read(), f))
        except OSError as exc:
            results.append({"file": f, "headings": [], "code_blocks": 0, "ok": False,
                            "findings": [{"level": "error", "code": "unreadable", "message": str(exc)}]})
    errors = sum(1 for r in results for x in r["findings"] if x["level"] == "error")
    warnings = sum(1 for r in results for x in r["findings"] if x["level"] == "warning")
    return {"files": len(results), "ok": errors == 0 and bool(results), "errors": errors, "warnings": warnings,
            "results": results, **({"error": f"no Markdown files in {paths}"} if not results else {})}
