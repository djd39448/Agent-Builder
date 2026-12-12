"""Lint Prometheus alerting rules for paging hygiene.

Accepts plain rule files ({groups: [...]}) and PrometheusRule CRDs ({kind: PrometheusRule, spec: {groups}}),
including multi-document YAML. Complements `promtool check rules` (syntax) and `promtool test rules` (behaviour).
"""
from __future__ import annotations

import glob
import os
import re

import yaml

from . import durations

PAGE_SEVERITIES = {"page", "critical", "p1", "sev1", "high"}
# metric names that usually indicate a cause, not a user-facing symptom
CAUSE_PATTERNS = [
    r"node_cpu", r"container_cpu", r"cpu_usage", r"process_cpu", r"node_load\d*",
    r"container_memory", r"node_memory", r"memory_usage",
    r"kube_pod_container_status_restarts_total", r"kube_pod_container_status_waiting",
    r"node_filesystem", r"disk_", r"kube_deployment_status_replicas_unavailable",
]
_CAUSE_RE = re.compile("|".join(CAUSE_PATTERNS))
_SYMPTOM_HINT = re.compile(r"slo:|burn|error|5\.\.|latency|duration|availability|probe_success|success", re.I)


def _files(paths: list[str]) -> list[str]:
    out = []
    for p in paths:
        if os.path.isdir(p):
            for ext in ("*.yaml", "*.yml"):
                out.extend(glob.glob(os.path.join(p, "**", ext), recursive=True))
        elif any(ch in p for ch in "*?["):
            out.extend(glob.glob(p, recursive=True))
        else:
            out.append(p)
    return sorted(set(out))


def _groups_from_doc(doc) -> list[dict] | None:
    if not isinstance(doc, dict):
        return None
    if doc.get("kind") == "PrometheusRule":
        return (doc.get("spec") or {}).get("groups") or []
    if "groups" in doc:
        return doc.get("groups") or []
    return None


def _runbook_exists(url: str, runbook_dir: str) -> bool:
    stem = url.split("#")[0].split("?")[0].rstrip("/").rsplit("/", 1)[-1]
    stem = re.sub(r"\.(md|markdown|html)$", "", stem)
    if not stem:
        return False
    for path in glob.glob(os.path.join(runbook_dir, "**", "*"), recursive=True):
        base = os.path.basename(path)
        if re.sub(r"\.(md|markdown|html)$", "", base) == stem:
            return True
    return False


def lint(paths: list[str], runbook_dir: str | None = None) -> dict:
    findings: list[dict] = []
    seen: dict[str, str] = {}
    n_alerts = n_pages = n_files = 0

    def add(level, file, alert, code, msg):
        findings.append({"level": level, "file": file, "alert": alert, "code": code, "message": msg})

    files = _files(paths)
    if not files:
        add("error", None, None, "no-files", f"no rule files found in {paths}")
    for f in files:
        try:
            with open(f, encoding="utf-8") as fh:
                docs = list(yaml.safe_load_all(fh))
        except (OSError, yaml.YAMLError) as exc:
            add("error", f, None, "parse", f"cannot parse: {exc}")
            continue
        groups_found = False
        for doc in docs:
            groups = _groups_from_doc(doc)
            if groups is None:
                continue
            groups_found = True
            for g in groups:
                for r in (g or {}).get("rules") or []:
                    if "alert" not in r:
                        continue
                    n_alerts += 1
                    name = str(r["alert"])
                    labels = r.get("labels") or {}
                    ann = r.get("annotations") or {}
                    expr = str(r.get("expr", ""))
                    sev = str(labels.get("severity", "")).lower()
                    key = f"{name}|{sorted(labels.items())}"
                    if key in seen:
                        add("warning", f, name, "duplicate", f"same alert name and labels also in {seen[key]}")
                    seen.setdefault(key, f)
                    if not sev:
                        add("error", f, name, "no-severity", "missing labels.severity; routing cannot tell page from ticket")
                    if not (ann.get("summary") or ann.get("description")):
                        add("warning", f, name, "no-summary", "missing annotations.summary; the page will be hard to read at 3 a.m.")
                    if sev in PAGE_SEVERITIES:
                        n_pages += 1
                        rb = ann.get("runbook_url") or ann.get("runbook")
                        if not rb:
                            add("error", f, name, "no-runbook", "paging alert without annotations.runbook_url")
                        elif runbook_dir and not _runbook_exists(str(rb), runbook_dir):
                            add("warning", f, name, "runbook-missing", f"runbook {rb} not found in {runbook_dir}")
                        multiwindow = re.search(r"\band\b", expr) is not None
                        if "for" not in r and not multiwindow:
                            add("warning", f, name, "no-for", "paging alert fires on a single evaluation; add for: (>= 1m) or a two-window guard")
                        if "for" in r:
                            try:
                                if durations.parse(str(r["for"])) > 3600:
                                    add("warning", f, name, "slow-page", f"for: {r['for']} delays the page by over an hour; should this be a ticket?")
                            except ValueError:
                                add("error", f, name, "bad-for", f"invalid for: {r['for']}")
                        if _CAUSE_RE.search(expr) and not _SYMPTOM_HINT.search(expr):
                            add("warning", f, name, "cause-page", "pages on a cause metric (CPU/memory/restarts/disk); page on user-facing symptoms, send causes to tickets or dashboards")
                    if "team" not in labels and "owner" not in labels:
                        add("info", f, name, "no-owner", "no team/owner label; routing by team will not work")
        if not groups_found:
            add("warning", f, None, "no-groups", "file has no rule groups")
        n_files += 1
    counts = {lvl: sum(1 for x in findings if x["level"] == lvl) for lvl in ("error", "warning", "info")}
    return {"files": n_files, "alerts": n_alerts, "paging_alerts": n_pages, "counts": counts,
            "ok": counts["error"] == 0, "findings": findings}
