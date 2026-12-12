"""MCP server over the same core functions as the srek CLI.

Run: srek-mcp   (stdio). Works with the MCP Python SDK 2.x (MCPServer) and 1.x (FastMCP).
All tools are read-only: they read local files or query Prometheus. None is billed or outward-facing,
so none needs a confirm flag.
"""
from __future__ import annotations

try:  # MCP Python SDK 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # SDK 1.x
    from mcp.server.fastmcp import FastMCP as _Server

from .core import alerts, capacity, iac, incident, runbook, slo

server = _Server(
    "sre-kit",
    instructions=(
        "SRE tooling: error budget maths, multiwindow burn-rate Prometheus rules from an SLO spec, live SLO reports "
        "from Prometheus, alert-rule hygiene lint, incident timelines and postmortem drafts from PagerDuty log entries, "
        "capacity forecasts, Terraform plan risk scoring and runbook lint. All tools are read-only. Pair with "
        "mcp-grafana (queries/dashboards), pagerduty-mcp (incidents) and kubernetes-mcp-server (cluster state)."
    ),
)


@server.tool()
def slo_budget(objective: float, total: float, good: float | None = None, bad: float | None = None,
               window: str = "30d", elapsed: str | None = None) -> dict:
    """Error budget status. objective is a percent (99.9). Give total and one of good/bad event counts.
    elapsed (e.g. "12d") says how much of the window the counts cover; default is the whole window."""
    return slo.budget(objective, good=good, total=total, bad=bad, window=window, elapsed=elapsed)


@server.tool()
def slo_rules(spec_path: str | None = None, spec_yaml: str | None = None) -> dict:
    """Generate Prometheus recording rules and multiwindow multi-burn-rate alerts (1h/5m x14.4 page,
    6h/30m x6 page, 3d/6h x1 ticket for a 30d SLO) from an SLO spec file or inline YAML.
    Returns {"yaml": rules file text, "groups": n}."""
    if not (spec_path or spec_yaml):
        raise ValueError("give spec_path or spec_yaml")
    specs = slo.load_specs(spec_yaml, is_text=True) if spec_yaml else slo.load_specs(spec_path)
    return {"yaml": slo.rules_yaml(specs), "groups": len(specs) * 2, "slos": [s.name for s in specs]}


@server.tool()
def slo_report(prom_url: str, spec_path: str | None = None, spec_yaml: str | None = None) -> dict:
    """Live error budget status per SLO from Prometheus (read-only queries)."""
    specs = slo.load_specs(spec_yaml, is_text=True) if spec_yaml else slo.load_specs(spec_path)
    return slo.report(specs, prom_url)


@server.tool()
def alerts_lint(paths: list[str], runbook_dir: str | None = None) -> dict:
    """Lint Prometheus rule files or PrometheusRule CRDs (files, directories or globs) for paging hygiene:
    severity, summary, runbook_url (and that it exists in runbook_dir), for:, cause-based pages, duplicates."""
    return alerts.lint(paths, runbook_dir)


@server.tool()
def incident_timeline(events_path: str | None = None, events_json: str | None = None, format: str = "auto",
                      impact_start: str | None = None, mitigated: str | None = None) -> dict:
    """Timeline and TTD/TTA/TTM/TTR from PagerDuty log entries (GET /incidents/{id}/log_entries output)
    or generic events {"events":[{"time","kind","text"}]}. Times are ISO 8601."""
    src = events_json if events_json else events_path
    if not src:
        raise ValueError("give events_path or events_json")
    return incident.timeline(incident.load_events(src, format), impact_start, mitigated)


@server.tool()
def postmortem_draft(title: str, events_path: str | None = None, events_json: str | None = None,
                     format: str = "auto", severity: str = "SEV?", impact_start: str | None = None,
                     mitigated: str | None = None, services: list[str] | None = None,
                     budget_spent: str | None = None) -> dict:
    """Blameless postmortem draft in Markdown with key times and timeline filled in; TODOs mark what
    a person must write. Returns {"markdown": ...}. Does not write files."""
    src = events_json if events_json else events_path
    if not src:
        raise ValueError("give events_path or events_json")
    md = incident.postmortem(incident.load_events(src, format), title, severity, impact_start, mitigated,
                             services, budget_spent)
    return {"markdown": md}


@server.tool()
def capacity_forecast(threshold: float | None = None, csv_path: str | None = None,
                      points: list[list[float]] | None = None, prom_url: str | None = None,
                      query: str | None = None, days: float = 60, step: str = "1d", horizon_days: float = 90) -> dict:
    """Linear trend and days until threshold. Data from csv_path (timestamp,value), points [[unix_ts, value], ...],
    or a Prometheus range query (prom_url + query over the last `days` at `step`)."""
    if csv_path:
        pts = capacity.load_csv(csv_path)
    elif points:
        pts = [(p[0], p[1]) for p in points]
    elif prom_url and query:
        pts = capacity.from_prometheus(prom_url, query, days, capacity.parse_step(step))
    else:
        raise ValueError("give csv_path, points, or prom_url + query")
    return capacity.forecast(pts, threshold, horizon_days)


@server.tool()
def iac_plan_risk(plan_path: str) -> dict:
    """Risk review of a Terraform plan JSON (terraform show -json tfplan): deletes/replaces of stateful or
    shared resources, IAM wildcards and public principals, open security groups, public S3, DB settings, drift."""
    return iac.plan_risk(plan_path)


@server.tool()
def runbook_lint(paths: list[str]) -> dict:
    """Check runbooks (Markdown files/dirs/globs) for meaning/diagnose/mitigate/escalate sections, real commands,
    placeholders and vague steps."""
    return runbook.lint(paths)


def main():
    server.run()


if __name__ == "__main__":
    main()
