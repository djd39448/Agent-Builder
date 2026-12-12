"""Incident timelines and blameless postmortem drafts.

Inputs:
- PagerDuty log entries: the JSON body of GET /incidents/{id}/log_entries ({"log_entries": [...]}) or a bare list,
  as returned by the PagerDuty REST API or the pagerduty-mcp server.
- Generic events: {"events": [{"time": ISO8601, "kind": "...", "text": "..."}]} where kind is one of
  impact_start, detected, acknowledged, mitigated, resolved, deploy, action, note.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from . import durations

PD_KIND = {
    "trigger_log_entry": "detected",
    "acknowledge_log_entry": "acknowledged",
    "resolve_log_entry": "resolved",
    "annotate_log_entry": "note",
    "escalate_log_entry": "action",
    "assign_log_entry": "action",
    "reach_trigger_limit_log_entry": "action",
    "notify_log_entry": "notify",
    "snooze_log_entry": "action",
    "unacknowledge_log_entry": "action",
    "priority_change_log_entry": "action",
    "urgency_change_log_entry": "action",
    "responder_request_log_entry": "action",
    "status_update_log_entry": "note",
}
KINDS = {"impact_start", "detected", "acknowledged", "mitigated", "resolved", "deploy", "action", "note", "notify"}


def parse_time(text: str) -> datetime:
    t = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_events(source, fmt: str = "auto") -> list[dict]:
    """source: path, JSON string, or already-parsed object."""
    if isinstance(source, (dict, list)):
        doc = source
    elif isinstance(source, str) and source.lstrip().startswith(("{", "[")):
        doc = json.loads(source)
    else:
        with open(source, encoding="utf-8") as fh:
            doc = json.load(fh)
    if fmt == "auto":
        entries = doc.get("log_entries") if isinstance(doc, dict) else doc
        fmt = "pagerduty" if isinstance(entries, list) and entries and isinstance(entries[0], dict) and \
            str(entries[0].get("type", "")).endswith("log_entry") else "generic"
    events = []
    if fmt == "pagerduty":
        entries = doc.get("log_entries", []) if isinstance(doc, dict) else doc
        for e in entries:
            kind = PD_KIND.get(e.get("type", ""), "action")
            who = (e.get("agent") or {}).get("summary") or ""
            text = e.get("summary") or e.get("type", "")
            if e.get("type") == "annotate_log_entry" and (e.get("channel") or {}).get("summary"):
                text = f"Note: {e['channel']['summary']}"
            events.append({"time": parse_time(e["created_at"]), "kind": kind, "text": text, "who": who})
    elif fmt == "generic":
        for e in (doc.get("events", []) if isinstance(doc, dict) else doc):
            kind = e.get("kind", "note")
            if kind not in KINDS:
                raise ValueError(f"unknown event kind {kind!r}; use one of {sorted(KINDS)}")
            events.append({"time": parse_time(e["time"]), "kind": kind, "text": e.get("text", ""), "who": e.get("who", "")})
    else:
        raise ValueError("format must be auto, pagerduty or generic")
    return sorted(events, key=lambda x: x["time"])


def timeline(events: list[dict], impact_start: str | None = None, mitigated: str | None = None,
             include_notifications: bool = False) -> dict:
    if not events and not impact_start:
        raise ValueError("no events")

    def first(kind):
        return next((e["time"] for e in events if e["kind"] == kind), None)

    def last(kind):
        hits = [e["time"] for e in events if e["kind"] == kind]
        return hits[-1] if hits else None

    t_detect = first("detected")
    t_ack = first("acknowledged")
    t_mit = parse_time(mitigated) if mitigated else first("mitigated")
    t_res = last("resolved")
    t_start = parse_time(impact_start) if impact_start else (first("impact_start") or t_detect)

    def span(a, b):
        return durations.fmt((b - a).total_seconds()) if a and b and b >= a else None

    def secs(a, b):
        return int((b - a).total_seconds()) if a and b and b >= a else None

    rows = [{"time": _iso(e["time"]), "kind": e["kind"], "text": e["text"], "who": e["who"]}
            for e in events if include_notifications or e["kind"] != "notify"]
    marks = {"impact_start": t_start, "detected": t_detect, "acknowledged": t_ack, "mitigated": t_mit, "resolved": t_res}
    warnings = []
    if not t_mit:
        warnings.append("no mitigation time: pass --mitigated or add a 'mitigated' event; TTM falls back to unknown")
    if not t_res:
        warnings.append("incident not resolved in the log")
    if t_start and t_detect and t_detect < t_start:
        warnings.append("detected before impact start; check --impact-start")
    return {
        "marks": {k: (_iso(v) if v else None) for k, v in marks.items()},
        "metrics": {
            "time_to_detect": span(t_start, t_detect), "time_to_acknowledge": span(t_detect, t_ack),
            "time_to_mitigate": span(t_start, t_mit), "time_to_resolve": span(t_start, t_res),
            "impact_duration": span(t_start, t_mit or t_res),
        },
        "metrics_seconds": {
            "ttd": secs(t_start, t_detect), "tta": secs(t_detect, t_ack), "ttm": secs(t_start, t_mit),
            "ttr": secs(t_start, t_res),
        },
        "events": rows,
        "warnings": warnings,
    }


def postmortem(events: list[dict], title: str, severity: str = "SEV?", impact_start: str | None = None,
               mitigated: str | None = None, services: list[str] | None = None, slo_budget_spent: str | None = None) -> str:
    tl = timeline(events, impact_start, mitigated)
    m, k = tl["metrics"], tl["marks"]
    date = (k["impact_start"] or k["detected"] or "")[:10]
    lines = [
        f"# Postmortem: {title}",
        "",
        f"**Date:** {date} · **Severity:** {severity} · **Status:** Draft · **Services:** {', '.join(services or []) or 'TODO'}",
        "**Authors:** TODO · **Incident commander:** TODO",
        "",
        "> Blameless: describe what the system and process allowed, not who made a mistake.",
        "",
        "## Summary",
        "TODO: three lines. What users saw, for how long, and how it was fixed.",
        "",
        "## Impact",
        f"- Impact window: {k['impact_start'] or 'TODO'} to {k['mitigated'] or k['resolved'] or 'TODO'} ({m['impact_duration'] or 'TODO'})",
        "- Users / requests affected: TODO",
        f"- SLO error budget spent: {slo_budget_spent or 'TODO (srek slo budget / slo report)'}",
        "",
        "## Key times (UTC)",
        "| Mark | Time | Interval |",
        "|---|---|---|",
        f"| Impact start | {k['impact_start'] or 'TODO'} | |",
        f"| Detected | {k['detected'] or 'TODO'} | TTD {m['time_to_detect'] or '?'} |",
        f"| Acknowledged | {k['acknowledged'] or 'TODO'} | TTA {m['time_to_acknowledge'] or '?'} |",
        f"| Mitigated | {k['mitigated'] or 'TODO'} | TTM {m['time_to_mitigate'] or '?'} |",
        f"| Resolved | {k['resolved'] or 'TODO'} | TTR {m['time_to_resolve'] or '?'} |",
        "",
        "## Timeline (UTC)",
        "| Time | Event | Who |",
        "|---|---|---|",
    ]
    for e in tl["events"]:
        text = str(e["text"]).replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {e['time'][11:19]} | {e['kind']}: {text} | {e['who']} |")
    lines += [
        "",
        "## Detection",
        "TODO: How did we find out? Did an SLO alert fire? Could we have detected earlier?",
        "",
        "## Response and mitigation",
        "TODO: What did responders try, in order? What worked? Was rollback available?",
        "",
        "## Contributing factors",
        "TODO: Several factors, not one root cause. For each: why did it make sense at the time?",
        "",
        "## What went well",
        "- TODO",
        "",
        "## Where we got lucky",
        "- TODO",
        "",
        "## Action items",
        "| ID | Type (prevent/detect/mitigate/process) | Action | Owner | Ticket | Due |",
        "|---|---|---|---|---|---|",
        "| 1 | detect | TODO | TODO | TODO | TODO |",
        "",
        "## Lessons",
        "TODO",
    ]
    if tl["warnings"]:
        lines += ["", "<!-- srek warnings: " + "; ".join(tl["warnings"]) + " -->"]
    return "\n".join(lines) + "\n"
