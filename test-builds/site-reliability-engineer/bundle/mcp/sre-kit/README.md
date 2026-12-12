# sre-kit (`srek` CLI, `srek-mcp` server)

Fills the gaps no existing MCP server covered for the SRE role (checked 2026-12-11): error budget maths,
multiwindow multi-burn-rate rule generation, live SLO budget reports, alert-rule paging hygiene, incident
timelines and postmortem drafts from PagerDuty log entries, capacity forecasts, Terraform plan risk scoring and
runbook linting. Querying Prometheus/Loki, PagerDuty, Kubernetes and Argo CD is left to their official servers
(`mcp-grafana`, `pagerduty-mcp`, `kubernetes-mcp-server`, `argocd-mcp`); this kit works on their output.

**Everything here is read-only.** It reads local files and runs read-only Prometheus queries
(`/api/v1/query`, `/api/v1/query_range`). It never changes infrastructure or sends anything outward, so no tool
needs a `confirm` flag.

## Install
```bash
pipx install ./mcp/sre-kit            # or: python3 -m pip install --user ./mcp/sre-kit
srek --help
```
Python ≥ 3.10; dependencies: click, PyYAML, mcp (SDK 1.x `FastMCP` or 2.x `MCPServer`, both supported).
Prometheus auth: set `PROM_URL`, and `PROM_BEARER_TOKEN` if your Prometheus needs a bearer token.

## Commands and MCP tools
| CLI | MCP tool | What it does |
|---|---|---|
| `srek slo budget --slo 99.9 --good N --total N [--elapsed 12d]` | `slo_budget` | budget consumed/remaining, burn rate, time to exhaustion |
| `srek slo rules slos.yaml -o rules.yaml` | `slo_rules` | recording rules per window + page (1h/5m, 6h/30m) and ticket (3d/6h) burn-rate alerts; thresholds scale with the SLO window |
| `srek slo report slos.yaml --prom-url $PROM_URL` | `slo_report` | live budget per SLO over its window, plus 1h burn; lists SLOs needing attention |
| `srek alerts lint rules/ [--runbook-dir runbooks/] [--strict]` | `alerts_lint` | severity, summary, runbook_url (and that it exists), `for:`, cause-based pages, slow pages, duplicates; plain rule files and PrometheusRule CRDs |
| `srek incident timeline log.json [--impact-start T] [--mitigated T]` | `incident_timeline` | ordered timeline, TTD/TTA/TTM/TTR |
| `srek incident postmortem log.json --title … -o pm.md` | `postmortem_draft` | blameless postmortem Markdown with times and timeline filled in |
| `srek capacity forecast --csv f.csv \| --prom-url … --query … --threshold X` | `capacity_forecast` | linear trend, R², days to threshold, status (act_now ≤ 30d, plan ≤ horizon) |
| `srek iac plan-risk plan.json [--fail-on high]` | `iac_plan_risk` | deletes/replaces of stateful/shared resources and why, IAM wildcards, open SGs, public S3, DB flags, EKS upgrades, drift |
| `srek runbook lint runbooks/` | `runbook_lint` | required sections, real commands, placeholders, vague steps |

All CLI commands take `--json`. Exit codes: 0 ok; 1 check failed (lint errors, `--fail-on` met, report errors);
2 bad input.

## SLO spec (`slos.yaml`)
```yaml
slos:
  - name: tracking-api-availability   # [a-zA-Z0-9_.-]
    service: tracking-api             # optional label
    team: tracking                    # optional, added to alert labels
    objective: 99.9                   # percent
    window: 30d                       # default 30d
    good: sum(rate(http_requests_total{job="tracking-api",code!~"5.."}[{{window}}]))   # or `bad:`
    total: sum(rate(http_requests_total{job="tracking-api"}[{{window}}]))
    runbook_url: https://runbooks.example.com/tracking-api-slo
    labels: { tier: "1" }             # optional extra labels
```
`{{window}}` is replaced by each rule window (5m, 30m, 1h, 6h, 3d) and, for reports, by the SLO window.
Use `rate()` expressions: the report converts them back to event counts.

## Incident input
- PagerDuty: save `GET /incidents/{id}/log_entries` (REST v2) or the pagerduty-mcp output as JSON.
- Generic: `{"events":[{"time":"2026-12-03T09:10:00Z","kind":"detected","text":"…","who":"…"}]}` with kinds
  `impact_start, detected, acknowledged, mitigated, resolved, deploy, action, note`.

## Tests
See `TEST.md`. `pip install -e '.[test]' && pytest -q`.
