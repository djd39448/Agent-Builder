"""srek: SRE kit CLI. Human output by default, --json for agents. Non-zero exit on failure or failed checks.

Every command is read-only: it reads files or queries Prometheus; nothing is changed or sent anywhere.
"""
from __future__ import annotations

import json
import sys

import click

from . import __version__
from .core import alerts, capacity, iac, incident, prom, runbook, slo


def _out(ctx_json: bool, data, human: str | None = None):
    if ctx_json:
        click.echo(json.dumps(data, indent=2, default=str))
    else:
        click.echo(human if human is not None else json.dumps(data, indent=2, default=str))


def _fail(msg: str, as_json: bool, code: int = 1):
    if as_json:
        click.echo(json.dumps({"error": msg}))
    else:
        click.echo(f"error: {msg}", err=True)
    sys.exit(code)


@click.group()
@click.version_option(__version__, prog_name="srek")
def main():
    """SRE kit: SLOs, alerts, incidents, capacity, Terraform plan risk, runbooks."""


# ---------------------------------------------------------------- slo
@main.group("slo")
def slo_group():
    """Error budgets, burn-rate rules and live SLO reports."""


@slo_group.command("budget")
@click.option("--slo", "objective", type=float, required=True, help="Objective in percent, e.g. 99.9")
@click.option("--total", type=float, required=True, help="Valid events in the period")
@click.option("--good", type=float, help="Good events")
@click.option("--bad", type=float, help="Bad events")
@click.option("--window", default="30d", show_default=True, help="SLO window")
@click.option("--elapsed", help="How much of the window the counts cover (default: whole window)")
@click.option("--json", "as_json", is_flag=True)
def slo_budget(objective, total, good, bad, window, elapsed, as_json):
    """Error budget status from good/bad/total counts."""
    try:
        r = slo.budget(objective, good=good, total=total, bad=bad, window=window, elapsed=elapsed)
    except ValueError as exc:
        _fail(str(exc), as_json, 2)
    human = (f"SLI {r['sli_percent']}% vs SLO {objective}% over {window} (elapsed {r['elapsed']})\n"
             f"budget consumed {r['budget_consumed']:.1%}, remaining {r['budget_remaining']:.1%}, burn rate {r['burn_rate']}\n"
             f"status: {r['status']}" + (f", exhausted in {r['time_to_exhaustion']} at this rate" if r.get("time_to_exhaustion") else ""))
    _out(as_json, r, human)


@slo_group.command("rules")
@click.argument("spec", type=click.Path(exists=True, dir_okay=False))
@click.option("-o", "--output", type=click.Path(dir_okay=False), help="Write rules YAML here")
@click.option("--json", "as_json", is_flag=True, help="Emit rule groups as JSON")
def slo_rules(spec, output, as_json):
    """Generate Prometheus recording rules and multiwindow burn-rate alerts from an SLO spec."""
    try:
        specs = slo.load_specs(spec)
    except (ValueError, OSError) as exc:
        _fail(str(exc), as_json, 2)
    if as_json:
        _out(True, slo.rules(specs))
        return
    text = slo.rules_yaml(specs)
    if output:
        with open(output, "w", encoding="utf-8") as fh:
            fh.write(text)
        click.echo(f"wrote {output}: {len(specs)} SLO(s); validate with: promtool check rules {output}")
    else:
        click.echo(text, nl=False)


@slo_group.command("report")
@click.argument("spec", type=click.Path(exists=True, dir_okay=False))
@click.option("--prom-url", envvar="PROM_URL", required=True, help="Prometheus base URL (env PROM_URL)")
@click.option("--json", "as_json", is_flag=True)
def slo_report(spec, prom_url, as_json):
    """Live budget status per SLO from Prometheus."""
    try:
        r = slo.report(slo.load_specs(spec), prom_url)
    except (ValueError, OSError) as exc:
        _fail(str(exc), as_json, 2)
    lines = []
    for i in r["slos"]:
        if "error" in i:
            lines.append(f"{i['slo']}: ERROR {i['error']}")
        else:
            lines.append(f"{i['slo']}: SLI {i['sli_percent']}% (SLO {i['objective_percent']}%), remaining "
                         f"{i['budget_remaining']:.1%}, burn {i['burn_rate']}, 1h burn {i['burn_rate_1h']}, {i['status']}")
    if r["attention"]:
        lines.append("needs attention: " + ", ".join(r["attention"]))
    _out(as_json, r, "\n".join(lines))
    if any("error" in i for i in r["slos"]):
        sys.exit(1)


# ---------------------------------------------------------------- alerts
@main.group("alerts")
def alerts_group():
    """Alert rule hygiene."""


@alerts_group.command("lint")
@click.argument("paths", nargs=-1, required=True)
@click.option("--runbook-dir", type=click.Path(exists=True, file_okay=False), help="Check runbook_url targets exist here")
@click.option("--strict", is_flag=True, help="Fail on warnings too")
@click.option("--json", "as_json", is_flag=True)
def alerts_lint(paths, runbook_dir, strict, as_json):
    """Lint Prometheus rule files / PrometheusRule CRDs for paging hygiene."""
    r = alerts.lint(list(paths), runbook_dir)
    lines = [f"{f['level'].upper():7} {f['file']} {f['alert'] or ''} [{f['code']}] {f['message']}" for f in r["findings"]]
    lines.append(f"{r['files']} file(s), {r['alerts']} alert(s), {r['paging_alerts']} paging; "
                 f"{r['counts']['error']} error(s), {r['counts']['warning']} warning(s)")
    _out(as_json, r, "\n".join(lines))
    if not r["ok"] or (strict and r["counts"]["warning"]):
        sys.exit(1)


# ---------------------------------------------------------------- incident
@main.group("incident")
def incident_group():
    """Incident timelines and postmortem drafts."""


_fmt_opt = click.option("--format", "fmt", type=click.Choice(["auto", "pagerduty", "generic"]), default="auto", show_default=True)


@incident_group.command("timeline")
@click.argument("events_file", type=click.Path(exists=True, dir_okay=False))
@_fmt_opt
@click.option("--impact-start", help="ISO time user impact began (default: first trigger)")
@click.option("--mitigated", help="ISO time impact was mitigated")
@click.option("--json", "as_json", is_flag=True)
def incident_timeline(events_file, fmt, impact_start, mitigated, as_json):
    """Key times and TTD/TTA/TTM/TTR from PagerDuty log entries or generic events."""
    try:
        r = incident.timeline(incident.load_events(events_file, fmt), impact_start, mitigated)
    except (ValueError, KeyError) as exc:
        _fail(str(exc), as_json, 2)
    m = r["metrics"]
    lines = [f"{e['time']}  {e['kind']:12} {e['text']}" for e in r["events"]]
    lines.append(f"TTD {m['time_to_detect']}  TTA {m['time_to_acknowledge']}  TTM {m['time_to_mitigate']}  TTR {m['time_to_resolve']}")
    lines += [f"warning: {w}" for w in r["warnings"]]
    _out(as_json, r, "\n".join(lines))


@incident_group.command("postmortem")
@click.argument("events_file", type=click.Path(exists=True, dir_okay=False))
@_fmt_opt
@click.option("--title", required=True)
@click.option("--severity", default="SEV?", show_default=True)
@click.option("--impact-start")
@click.option("--mitigated")
@click.option("--service", "services", multiple=True)
@click.option("--budget-spent", help="e.g. '18% of 30d budget'")
@click.option("-o", "--output", type=click.Path(dir_okay=False))
def incident_postmortem(events_file, fmt, title, severity, impact_start, mitigated, services, budget_spent, output):
    """Blameless postmortem draft (Markdown) with the timeline filled in."""
    try:
        md = incident.postmortem(incident.load_events(events_file, fmt), title, severity, impact_start, mitigated,
                                 list(services), budget_spent)
    except (ValueError, KeyError) as exc:
        _fail(str(exc), False, 2)
    if output:
        with open(output, "w", encoding="utf-8") as fh:
            fh.write(md)
        click.echo(f"wrote {output}")
    else:
        click.echo(md, nl=False)


# ---------------------------------------------------------------- capacity
@main.group("capacity")
def capacity_group():
    """Capacity forecasts."""


@capacity_group.command("forecast")
@click.option("--csv", "csv_path", type=click.Path(exists=True, dir_okay=False), help="timestamp,value CSV")
@click.option("--prom-url", envvar="PROM_URL", help="Prometheus base URL (env PROM_URL)")
@click.option("--query", help="PromQL for the demand/usage series")
@click.option("--days", type=float, default=60, show_default=True, help="History to fetch from Prometheus")
@click.option("--step", default="1d", show_default=True, help="Range-query step")
@click.option("--threshold", type=float, help="Capacity limit to forecast against")
@click.option("--horizon", type=float, default=90, show_default=True, help="Forecast horizon in days")
@click.option("--json", "as_json", is_flag=True)
def capacity_forecast(csv_path, prom_url, query, days, step, threshold, horizon, as_json):
    """Linear trend and days until a threshold is reached."""
    try:
        if csv_path:
            pts = capacity.load_csv(csv_path)
        elif prom_url and query:
            pts = capacity.from_prometheus(prom_url, query, days, capacity.parse_step(step))
        else:
            raise ValueError("give --csv, or --prom-url with --query")
        r = capacity.forecast(pts, threshold, horizon)
    except (ValueError, prom.PromError, OSError) as exc:
        _fail(str(exc), as_json, 2)
    human = (f"{r['points']} points over {r['span_days']} days; now {r['current_value']:.4g}, trend {r['trend_per_30d']:+.4g}/30d "
             f"(R² {r['r_squared']}, confidence {r['confidence']})")
    if threshold is not None:
        d = r.get("days_to_threshold")
        human += f"\nthreshold {threshold:g}: " + (f"{r['status']}" if d in (None, 0) else f"reached in ~{d} days ({r['threshold_date']}), {r['status']}")
    _out(as_json, r, human)


# ---------------------------------------------------------------- iac
@main.group("iac")
def iac_group():
    """Infrastructure-as-code review helpers."""


@iac_group.command("plan-risk")
@click.argument("plan_json", type=click.Path(exists=True, dir_okay=False))
@click.option("--fail-on", type=click.Choice(["high", "medium", "low", "never"]), default="never", show_default=True)
@click.option("--json", "as_json", is_flag=True)
def iac_plan_risk(plan_json, fail_on, as_json):
    """Score a Terraform plan JSON for deletes/replaces, IAM, network exposure and DB risk."""
    try:
        r = iac.plan_risk(plan_json)
    except (ValueError, OSError) as exc:
        _fail(str(exc), as_json, 2)
    lines = [f"{f['risk'].upper():6} {f['action']:8} {f['address']}: " + "; ".join(f["reasons"]) for f in r["findings"]]
    lines.append(r["summary"])
    _out(as_json, r, "\n".join(lines))
    if fail_on != "never" and iac.RANK[r["overall_risk"]] >= iac.RANK[fail_on]:
        sys.exit(1)


# ---------------------------------------------------------------- runbook
@main.group("runbook")
def runbook_group():
    """Runbook checks."""


@runbook_group.command("lint")
@click.argument("paths", nargs=-1, required=True)
@click.option("--json", "as_json", is_flag=True)
def runbook_lint(paths, as_json):
    """Check runbooks have meaning/diagnose/mitigate/escalate sections and real commands."""
    r = runbook.lint(list(paths))
    lines = []
    for res in r["results"]:
        for f in res["findings"]:
            lines.append(f"{f['level'].upper():7} {res['file']} [{f['code']}] {f['message']}")
    lines.append(r.get("error") or f"{r['files']} runbook(s): {r['errors']} error(s), {r['warnings']} warning(s)")
    _out(as_json, r, "\n".join(lines))
    if not r["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
