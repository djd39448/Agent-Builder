import json
import os
import re
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
import yaml
from click.testing import CliRunner

from srek import cli
from srek.core import alerts, capacity, durations, iac, incident, prom, runbook, slo

FX = os.path.join(os.path.dirname(__file__), "fixtures")


def fx(*p):
    return os.path.join(FX, *p)


# ------------------------------------------------------------------ fake Prometheus
class _Prom(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        expr = q.get("query", [""])[0]
        self.server.seen.append((u.path, expr))
        if "syntax_error" in expr:
            body, code = {"status": "error", "errorType": "bad_data", "error": "parse error"}, 400
        elif u.path == "/api/v1/query":
            if "nodata" in expr:
                result = []
            elif not re.search(r"\) \* \d+$", expr):  # 1h error-ratio query
                result = [{"metric": {}, "value": [0, "0.002"]}]
            elif 'code!~"5.."' in expr:  # good
                result = [{"metric": {}, "value": [0, "9995000"]}]
            elif "le=" in expr:  # bad (latency)
                result = [{"metric": {}, "value": [0, "5000"]}]
            else:  # total
                result = [{"metric": {}, "value": [0, "10000000"]}]
            body, code = {"status": "success", "data": {"resultType": "vector", "result": result}}, 200
        elif u.path == "/api/v1/query_range":
            start, step = float(q["start"][0]), durations.parse(q["step"][0])
            values = [[start + i * step, str(100 + 10 * i)] for i in range(30)]
            body, code = {"status": "success", "data": {"resultType": "matrix", "result": [{"metric": {}, "values": values}]}}, 200
        else:
            body, code = {"status": "error", "error": "not found"}, 404
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)


@pytest.fixture
def prom_url():
    srv = HTTPServer(("127.0.0.1", 0), _Prom)
    srv.seen = []
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


# ------------------------------------------------------------------ durations
def test_durations_roundtrip():
    assert durations.parse("30d") == 30 * 86400
    assert durations.parse("1h30m") == 5400
    assert durations.fmt(43.2 * 60) == "43m12s"
    with pytest.raises(ValueError):
        durations.parse("5 minutes")


# ------------------------------------------------------------------ SLO maths
def test_budget_whole_window():
    r = slo.budget(99.9, good=9_995_000, total=10_000_000)
    assert r["burn_rate"] == pytest.approx(0.5)
    assert r["budget_consumed"] == pytest.approx(0.5)
    assert r["status"] == "ok"
    assert r["allowed_downtime"] == "43m12s"


def test_budget_partial_window_projects():
    # 10 days into a 30d window with burn 2: a third of the window gone at 2x -> 2/3 consumed, exhausted in 5 days
    r = slo.budget(99.9, bad=2_000, total=1_000_000, window="30d", elapsed="10d")
    assert r["burn_rate"] == pytest.approx(2.0)
    assert r["budget_consumed"] == pytest.approx(2 / 3, rel=1e-4)
    assert r["time_to_exhaustion"] == "5d"
    assert r["status"] == "at_risk"


def test_budget_exhausted_and_validation():
    assert slo.budget(99.0, bad=200, total=10_000)["status"] == "exhausted"
    with pytest.raises(ValueError):
        slo.budget(99.9, good=1, bad=1, total=2)
    with pytest.raises(ValueError):
        slo.budget(100, good=1, total=1)
    with pytest.raises(ValueError):
        slo.budget(99.9, good=11, total=10)


def test_burn_thresholds_match_workbook():
    assert slo.burn_threshold("30d", "1h", 0.02) == 14.4
    assert slo.burn_threshold("30d", "6h", 0.05) == 6
    assert slo.burn_threshold("30d", "3d", 0.10) == 1
    assert slo.burn_threshold("28d", "1h", 0.02) == 13.44


def test_load_specs_validation():
    specs = slo.load_specs(fx("slos.yaml"))
    assert [s.name for s in specs] == ["tracking-api-availability", "tracking-api-latency"]
    with pytest.raises(ValueError, match="exactly one"):
        slo.load_specs("slos:\n  - {name: a, objective: 99, total: x, good: y, bad: z}", is_text=True)
    with pytest.raises(ValueError, match="missing"):
        slo.load_specs("slos:\n  - {name: a, total: x, good: y}", is_text=True)
    with pytest.raises(ValueError, match="between 0 and 100"):
        slo.load_specs("slos:\n  - {name: a, objective: 100, total: x, good: y}", is_text=True)


def test_rules_structure_and_yaml_parses():
    specs = slo.load_specs(fx("slos.yaml"))
    doc = yaml.safe_load(slo.rules_yaml(specs))
    assert len(doc["groups"]) == 4
    rec = doc["groups"][0]["rules"]
    records = {r["record"] for r in rec}
    for w in ("5m", "30m", "1h", "6h", "3d"):
        assert f"slo:sli_error:ratio_rate{w}" in records
    assert '[1h]' in next(r["expr"] for r in rec if r["record"] == "slo:sli_error:ratio_rate1h")
    alerts_g = doc["groups"][1]["rules"]
    assert [a["labels"]["severity"] for a in alerts_g] == ["page", "page", "ticket"]
    fast = alerts_g[0]
    assert "(14.4 * 0.001)" in fast["expr"] and "ratio_rate5m" in fast["expr"]
    assert fast["annotations"]["runbook_url"].endswith("tracking-api-slo")
    assert fast["labels"]["team"] == "tracking"
    # latency SLO uses 28d window and bad-events form
    lat_alerts = doc["groups"][3]["rules"]
    assert "(13.44 * 0.01)" in lat_alerts[0]["expr"]
    lat_rec = doc["groups"][2]["rules"][0]["expr"]
    assert lat_rec.startswith("(sum(rate(http_request_duration_seconds_count")


def test_generated_rules_pass_our_lint(tmp_path):
    out = tmp_path / "slo.yaml"
    out.write_text(slo.rules_yaml(slo.load_specs(fx("slos.yaml"))))
    r = alerts.lint([str(out)])
    # latency SLO has no runbook_url in the spec -> errors only for those
    codes = {(f["alert"], f["code"]) for f in r["findings"] if f["level"] == "error"}
    assert codes and all(code == "no-runbook" for _, code in codes)
    assert not any(f["code"] in ("no-for", "cause-page", "no-severity") for f in r["findings"])


def test_report_against_fake_prometheus(prom_url):
    r = slo.report(slo.load_specs(fx("slos.yaml")), prom_url)
    avail = r["slos"][0]
    assert avail["budget_consumed"] == pytest.approx(0.5)
    assert avail["burn_rate_1h"] == pytest.approx(2.0)
    assert "tracking-api-availability" in r["attention"]  # 1h burn > 1
    lat = r["slos"][1]
    assert lat["burn_rate"] == pytest.approx(0.05)


def test_report_no_data_and_errors(prom_url):
    specs = slo.load_specs("slos:\n  - {name: a, objective: 99, total: nodata, good: nodata}\n"
                           "  - {name: b, objective: 99, total: syntax_error, good: y}", is_text=True)
    r = slo.report(specs, prom_url)
    assert r["slos"][0]["error"] == "no data for SLI queries"
    assert "parse error" in r["slos"][1]["error"]


def test_prom_unreachable():
    with pytest.raises(prom.PromError, match="cannot reach"):
        prom.query_scalar("http://127.0.0.1:9", "up")


# ------------------------------------------------------------------ alert lint
def test_alert_lint_good_and_crd():
    r = alerts.lint([fx("rules", "good.yaml"), fx("rules", "crd.yaml")], runbook_dir=fx("runbooks"))
    assert r["ok"] and r["alerts"] == 2 and r["paging_alerts"] == 2
    assert not [f for f in r["findings"] if f["level"] in ("error", "warning")]


def test_alert_lint_bad():
    r = alerts.lint([fx("rules", "bad.yaml")], runbook_dir=fx("runbooks"))
    codes = {(f["alert"], f["code"]) for f in r["findings"]}
    assert ("HighCPU", "no-runbook") in codes
    assert ("HighCPU", "no-for") in codes
    assert ("HighCPU", "cause-page") in codes
    assert ("NoSeverity", "no-severity") in codes
    assert ("SlowPage", "slow-page") in codes
    assert ("SlowPage", "runbook-missing") in codes
    assert not r["ok"]


def test_alert_lint_dir_and_parse_error(tmp_path):
    (tmp_path / "broken.yaml").write_text("groups: [\n")
    r = alerts.lint([str(tmp_path)])
    assert r["findings"][0]["code"] == "parse"
    missing = alerts.lint([str(tmp_path / "nothing.yaml")])
    assert missing["ok"] is False and missing["findings"][0]["code"] == "parse"


# ------------------------------------------------------------------ incidents
def test_pagerduty_timeline():
    ev = incident.load_events(fx("pd_log_entries.json"))
    r = incident.timeline(ev, impact_start="2026-12-01T14:05:00Z", mitigated="2026-12-01T14:31:00Z")
    m = r["metrics"]
    assert m["time_to_detect"] == "4m"
    assert m["time_to_acknowledge"] == "3m30s"
    assert m["time_to_mitigate"] == "26m"
    assert m["time_to_resolve"] == "57m"
    assert all(e["kind"] != "notify" for e in r["events"])  # notifications hidden by default
    assert any("Rolling back" in e["text"] for e in r["events"])
    assert r["warnings"] == []


def test_generic_timeline_and_warnings():
    ev = incident.load_events(fx("generic_events.json"))
    r = incident.timeline(ev)
    assert r["marks"]["impact_start"] == "2026-12-03T09:02:00Z"
    assert r["metrics"]["time_to_mitigate"] == "18m"
    r2 = incident.timeline(incident.load_events(fx("pd_log_entries.json")))
    assert any("no mitigation" in w for w in r2["warnings"])
    with pytest.raises(ValueError):
        incident.load_events({"events": [{"time": "2026-01-01T00:00:00Z", "kind": "oops"}]}, "generic")


def test_postmortem_draft():
    md = incident.postmortem(incident.load_events(fx("pd_log_entries.json")), "Tracking updates delayed",
                             "SEV2", "2026-12-01T14:05:00Z", "2026-12-01T14:31:00Z", ["tracking-ingest"], "18% of 30d")
    for section in ("## Summary", "## Impact", "## Timeline (UTC)", "## Contributing factors", "## Action items", "## Where we got lucky"):
        assert section in md
    assert "TTD 4m" in md and "SEV2" in md and "18% of 30d" in md
    assert "| 14:20:00 | note: Note: Rolling back tracking-ingest 1.42.0 | Ana |" in md


# ------------------------------------------------------------------ capacity
def test_forecast_csv():
    r = capacity.forecast(capacity.load_csv(fx("usage.csv")), threshold=8000)
    assert r["trend_per_day"] == pytest.approx(40, rel=0.02)
    assert r["confidence"] == "high"
    # fitted now ~ 5000 + 40*59 = 7360 -> (8000-7360)/40 = 16 days
    assert r["days_to_threshold"] == pytest.approx(16, abs=1.0)
    assert r["status"] == "act_now"


def test_forecast_edge_cases():
    flat = [(i * 86400, 10.0) for i in range(5)]
    assert capacity.forecast(flat, threshold=20)["status"] == "not_growing"
    assert capacity.forecast(flat, threshold=5)["status"] == "over_threshold"
    with pytest.raises(ValueError):
        capacity.forecast([(0, 1), (1, 2)])


def test_forecast_from_prometheus(prom_url):
    pts = capacity.from_prometheus(prom_url, "sum(rate(x[5m]))", days=30, step="1d", end=30 * 86400)
    r = capacity.forecast(pts, threshold=500)
    assert r["trend_per_day"] == pytest.approx(10)
    assert r["days_to_threshold"] == pytest.approx(11, abs=0.1)


# ------------------------------------------------------------------ iac
def test_plan_risk():
    r = iac.plan_risk(fx("plan.json"))
    by = {f["address"]: f for f in r["findings"]}
    assert r["overall_risk"] == "high"
    assert by["aws_db_instance.main"]["risk"] == "high"
    assert any("db_subnet_group_name" in x for x in by["aws_db_instance.main"]["reasons"])
    assert any("destroy happens before create" in x for x in by["aws_db_instance.main"]["reasons"])
    assert by["aws_iam_policy.ci"]["risk"] == "high"
    assert by["aws_security_group.bastion"]["risk"] == "high"
    assert "aws_security_group.alb" not in by  # 443 open is expected for an ALB
    assert by["aws_s3_bucket.tmp"]["risk"] == "high"
    assert by["aws_instance.worker"]["risk"] == "medium"
    assert by["aws_eks_cluster.main"]["risk"] == "medium"
    assert r["counts"]["replace"] == 2 and r["counts"]["delete"] == 1 and r["counts"]["no-op"] == 1
    assert r["drift"] == ["aws_security_group.legacy"]
    with pytest.raises(ValueError):
        iac.plan_risk("{}")


# ------------------------------------------------------------------ runbooks
def test_runbook_lint():
    good = runbook.lint([fx("runbooks", "tracking-api-slo.md")])
    assert good["ok"] and good["errors"] == 0 and good["warnings"] == 0
    bad = runbook.lint([fx("runbooks", "ingest-freshness.md")])
    codes = {f["code"] for f in bad["results"][0]["findings"]}
    assert {"missing-diagnose", "missing-mitigate", "no-commands", "placeholder", "vague-step"} <= codes
    assert not bad["ok"]
    missing = runbook.lint([fx("nope.md")])
    assert missing["ok"] is False and missing["errors"] == 1


# ------------------------------------------------------------------ CLI
def test_cli_budget_json_and_exit_codes():
    rn = CliRunner()
    r = rn.invoke(cli.main, ["slo", "budget", "--slo", "99.9", "--good", "9995000", "--total", "10000000", "--json"])
    assert r.exit_code == 0 and json.loads(r.output)["burn_rate"] == 0.5
    r = rn.invoke(cli.main, ["slo", "budget", "--slo", "99.9", "--total", "10", "--json"])
    assert r.exit_code == 2 and "error" in json.loads(r.output)


def test_cli_rules_to_file(tmp_path):
    out = tmp_path / "r.yaml"
    r = CliRunner().invoke(cli.main, ["slo", "rules", fx("slos.yaml"), "-o", str(out)])
    assert r.exit_code == 0 and "promtool check rules" in r.output
    assert yaml.safe_load(out.read_text())["groups"]


def test_cli_report(prom_url):
    r = CliRunner().invoke(cli.main, ["slo", "report", fx("slos.yaml"), "--prom-url", prom_url])
    assert r.exit_code == 0 and "needs attention: tracking-api-availability" in r.output


def test_cli_alerts_lint_exit():
    rn = CliRunner()
    assert rn.invoke(cli.main, ["alerts", "lint", fx("rules", "good.yaml")]).exit_code == 0
    r = rn.invoke(cli.main, ["alerts", "lint", fx("rules", "bad.yaml"), "--json"])
    assert r.exit_code == 1 and json.loads(r.output)["counts"]["error"] >= 2


def test_cli_incident_and_postmortem(tmp_path):
    rn = CliRunner()
    r = rn.invoke(cli.main, ["incident", "timeline", fx("pd_log_entries.json"), "--impact-start", "2026-12-01T14:05:00Z"])
    assert r.exit_code == 0 and "TTD 4m" in r.output
    out = tmp_path / "pm.md"
    r = rn.invoke(cli.main, ["incident", "postmortem", fx("generic_events.json"), "--title", "x", "-o", str(out)])
    assert r.exit_code == 0 and out.read_text().startswith("# Postmortem: x")


def test_cli_capacity_iac_runbook():
    rn = CliRunner()
    r = rn.invoke(cli.main, ["capacity", "forecast", "--csv", fx("usage.csv"), "--threshold", "8000", "--json"])
    assert r.exit_code == 0 and json.loads(r.output)["status"] == "act_now"
    assert rn.invoke(cli.main, ["capacity", "forecast"]).exit_code == 2
    assert rn.invoke(cli.main, ["iac", "plan-risk", fx("plan.json")]).exit_code == 0
    assert rn.invoke(cli.main, ["iac", "plan-risk", fx("plan.json"), "--fail-on", "high"]).exit_code == 1
    assert rn.invoke(cli.main, ["runbook", "lint", fx("runbooks", "tracking-api-slo.md")]).exit_code == 0
    assert rn.invoke(cli.main, ["runbook", "lint", fx("runbooks")]).exit_code == 1


# ------------------------------------------------------------------ MCP server
def test_mcp_server_registers_tools():
    import asyncio
    from srek import mcp_server

    tools = asyncio.run(mcp_server.server.list_tools())
    names = {t.name for t in tools}
    assert names == {"slo_budget", "slo_rules", "slo_report", "alerts_lint", "incident_timeline",
                     "postmortem_draft", "capacity_forecast", "iac_plan_risk", "runbook_lint"}
    assert mcp_server.slo_rules(spec_path=fx("slos.yaml"))["groups"] == 4
    assert mcp_server.capacity_forecast(threshold=100, points=[[0, 1], [86400, 2], [172800, 3]])["days_to_threshold"] == pytest.approx(97)
