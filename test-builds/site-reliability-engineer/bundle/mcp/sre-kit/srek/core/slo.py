"""SLO maths, multiwindow multi-burn-rate rule generation (SRE Workbook ch. 5) and live budget reports."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import yaml

from . import durations, prom

# (severity, long window, short window, share of budget spent when it fires)
ALERT_TIERS = [
    ("page", "1h", "5m", 0.02),
    ("page", "6h", "30m", 0.05),
    ("ticket", "3d", "6h", 0.10),
]
_NAME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.-]*$")


@dataclass
class SLO:
    name: str
    objective: float  # percent, e.g. 99.9
    total: str
    good: str | None = None
    bad: str | None = None
    window: str = "30d"
    service: str | None = None
    team: str | None = None
    runbook_url: str | None = None
    description: str | None = None
    labels: dict = field(default_factory=dict)

    @property
    def budget(self) -> float:
        return 1 - self.objective / 100.0

    def ratio_expr(self, window: str) -> str:
        total = self.total.replace("{{window}}", window)
        if self.bad:
            return f"({self.bad.replace('{{window}}', window)})\n/\n({total})"
        return f"1 - (\n  ({self.good.replace('{{window}}', window)})\n  /\n  ({total})\n)"


def load_specs(path_or_text: str, is_text: bool = False) -> list[SLO]:
    if is_text:
        doc = yaml.safe_load(path_or_text)
    else:
        with open(path_or_text, encoding="utf-8") as fh:
            doc = yaml.safe_load(fh)
    if not isinstance(doc, dict) or not isinstance(doc.get("slos"), list):
        raise ValueError("spec must be a mapping with a 'slos' list")
    out = []
    for i, raw in enumerate(doc["slos"]):
        if not isinstance(raw, dict):
            raise ValueError(f"slos[{i}] must be a mapping")
        missing = [k for k in ("name", "objective", "total") if k not in raw]
        if missing:
            raise ValueError(f"slos[{i}] missing {', '.join(missing)}")
        if bool(raw.get("good")) == bool(raw.get("bad")):
            raise ValueError(f"slos[{i}] ({raw['name']}) needs exactly one of 'good' or 'bad'")
        if not _NAME_RE.match(str(raw["name"])):
            raise ValueError(f"slos[{i}] name {raw['name']!r} has invalid characters")
        obj = float(raw["objective"])
        if not 0 < obj < 100:
            raise ValueError(f"slos[{i}] objective must be between 0 and 100 (percent), got {obj}")
        durations.parse(raw.get("window", "30d"))
        out.append(SLO(
            name=str(raw["name"]), objective=obj, total=str(raw["total"]),
            good=raw.get("good"), bad=raw.get("bad"), window=str(raw.get("window", "30d")),
            service=raw.get("service"), team=raw.get("team"), runbook_url=raw.get("runbook_url"),
            description=raw.get("description"), labels=dict(raw.get("labels") or {}),
        ))
    return out


def budget(objective: float, good: float | None = None, total: float | None = None,
           bad: float | None = None, window: str = "30d", elapsed: str | None = None) -> dict:
    """Error budget status from event counts. Give total and one of good/bad.
    elapsed: how much of the window the counts cover (default: the whole window)."""
    if total is None or total <= 0:
        raise ValueError("total must be > 0")
    if (good is None) == (bad is None):
        raise ValueError("give exactly one of good or bad")
    if bad is None:
        bad = total - good
    if bad < 0 or bad > total:
        raise ValueError("bad/good counts are inconsistent with total")
    if not 0 < objective < 100:
        raise ValueError("objective is a percent between 0 and 100")
    eb = 1 - objective / 100.0
    window_s = durations.parse(window)
    elapsed_s = min(durations.parse(elapsed), window_s) if elapsed else window_s
    error_ratio = bad / total
    burn = error_ratio / eb
    # Share of the whole window's budget spent so far, assuming steady traffic over the window.
    consumed = burn * elapsed_s / window_s
    res = {
        "objective_percent": objective,
        "window": window,
        "elapsed": durations.fmt(elapsed_s),
        "sli_percent": round(100 * (1 - error_ratio), 6),
        "error_ratio": round(error_ratio, 12),
        "error_budget_ratio": round(eb, 12),
        "bad_events": bad,
        "total_events": total,
        "budget_consumed": round(consumed, 6),
        "budget_remaining": round(1 - consumed, 6),
        "burn_rate": round(burn, 4),
        "projected_consumed_at_window_end": round(burn, 6),
        "allowed_downtime": durations.fmt(window_s * eb),
        "status": "exhausted" if consumed >= 1 else ("at_risk" if consumed >= 0.75 or burn > 1 else "ok"),
    }
    if burn > 0 and consumed < 1:
        res["time_to_exhaustion"] = durations.fmt((1 - consumed) * window_s / burn)
    return res


def burn_threshold(window: str, long_window: str, budget_share: float) -> float:
    return round(budget_share * durations.parse(window) / durations.parse(long_window), 4)


def _windows_needed() -> list[str]:
    ws = []
    for _, lw, sw, _ in ALERT_TIERS:
        for w in (sw, lw):
            if w not in ws:
                ws.append(w)
    return sorted(ws, key=durations.parse)


def rules(slos: list[SLO]) -> dict:
    """Prometheus rule groups: per-window error-ratio recording rules + burn-rate alerts."""
    groups = []
    for s in slos:
        base_labels = {"slo": s.name}
        if s.service:
            base_labels["service"] = s.service
        base_labels.update({str(k): str(v) for k, v in s.labels.items()})
        rec = []
        for w in _windows_needed():
            rec.append({"record": f"slo:sli_error:ratio_rate{w}", "expr": s.ratio_expr(w), "labels": dict(base_labels)})
        rec.append({"record": "slo:objective:ratio", "expr": f"vector({s.objective / 100.0})", "labels": dict(base_labels)})
        groups.append({"name": f"slo-{s.name}-recording", "interval": "30s", "rules": rec})

        alerts = []
        sel = ",".join(f'{k}="{v}"' for k, v in base_labels.items())
        for i, (sev, lw, sw, share) in enumerate(ALERT_TIERS):
            factor = burn_threshold(s.window, lw, share)
            thr = f"({factor} * {s.budget:.10g})"
            labels = {"severity": sev, **base_labels}
            if s.team:
                labels["team"] = s.team
            annotations = {
                "summary": f"{s.name}: error budget burning {factor}x too fast ({lw}/{sw} windows)",
                "description": (f"At this rate {int(share * 100)}% of the {s.window} error budget is spent in {lw}. "
                                f"Error ratio over {lw}: {{{{ $value | humanizePercentage }}}}. SLO {s.objective}%."),
            }
            if s.runbook_url:
                annotations["runbook_url"] = s.runbook_url
            alerts.append({
                "alert": f"SLOBurnRate{'Fast' if i == 0 else ('Slow' if sev == 'page' else 'Ticket')}",
                "expr": (f"slo:sli_error:ratio_rate{lw}{{{sel}}} > {thr}\n"
                         f"and\nslo:sli_error:ratio_rate{sw}{{{sel}}} > {thr}"),
                "for": "2m" if sev == "page" else "15m",
                "labels": labels,
                "annotations": annotations,
            })
        groups.append({"name": f"slo-{s.name}-alerts", "rules": alerts})
    return {"groups": groups}


def rules_yaml(slos: list[SLO]) -> str:
    class _Literal(str):
        pass

    def _repr(dumper, data):
        return dumper.represent_scalar("tag:yaml.org,2002:str", data, style="|" if "\n" in data else None)

    yaml.add_representer(_Literal, _repr, Dumper=yaml.SafeDumper)
    doc = rules(slos)
    for g in doc["groups"]:
        for r in g["rules"]:
            r["expr"] = _Literal(r["expr"])
    return yaml.safe_dump(doc, sort_keys=False, width=120)


def report(slos: list[SLO], prom_url: str, at: float | None = None) -> dict:
    """Live budget status per SLO from Prometheus over each SLO's full window."""
    out = []
    for s in slos:
        item = {"slo": s.name, "objective_percent": s.objective, "window": s.window}
        try:
            total = prom.query_scalar(prom_url, _increase(s.total, s.window), at)
            num_expr = _increase(s.bad if s.bad else s.good, s.window)
            num = prom.query_scalar(prom_url, num_expr, at)
            if total is None or num is None or total <= 0:
                item["error"] = "no data for SLI queries"
            else:
                kwargs = {"bad": num} if s.bad else {"good": num}
                b = budget(s.objective, total=total, window=s.window, **kwargs)
                fast = prom.query_scalar(prom_url, f"({s.ratio_expr('1h')})", at)
                item.update({k: b[k] for k in ("sli_percent", "budget_consumed", "budget_remaining", "burn_rate", "status")})
                item["burn_rate_1h"] = round(fast / s.budget, 4) if fast is not None else None
        except (prom.PromError, ValueError) as exc:
            item["error"] = str(exc)
        out.append(item)
    worst = sorted([i for i in out if "budget_remaining" in i], key=lambda i: i["budget_remaining"])
    return {"slos": out, "attention": [i["slo"] for i in worst if i["status"] != "ok" or (i.get("burn_rate_1h") or 0) > 1]}


def _increase(rate_expr: str, window: str) -> str:
    """The spec's good/bad/total are rate() expressions with a {{window}} placeholder.
    Over the SLO window, rate(x[W]) * W = increase; multiply back to event counts."""
    seconds = int(durations.parse(window))
    return f"({rate_expr.replace('{{window}}', window)}) * {seconds}"
