# TEST.md

## Plan
- Unit, synthetic data: duration parsing/formatting; error budget maths (whole window, partial window with
  projection and time to exhaustion, exhausted, invalid inputs); burn-rate thresholds against the SRE Workbook
  table (14.4 / 6 / 1 for 30d; 13.44 for 28d); SLO spec validation; generated rules structure (windows, severities,
  thresholds, labels, runbook) and YAML round trip; generated rules pass the kit's own alert lint.
- Alert lint: good file and PrometheusRule CRD clean (with runbook-dir resolution through URL anchors); bad file
  flags no-runbook, no-for, cause-page, no-severity, slow-page, runbook-missing; directory scan, unparsable and
  missing files.
- Incidents: PagerDuty log-entries parsing (unordered input, notes from channel summary, notifications hidden),
  TTD/TTA/TTM/TTR, generic events, warnings for missing mitigation, unknown kinds; postmortem sections and timeline rows.
- Capacity: CSV with header; trend, R², days to threshold; flat and over-threshold series; too few points;
  range query from Prometheus.
- Terraform plan risk: replace of RDS with forcing attribute and destroy-before-create, IAM `*`, SSH open to the
  world (and 443 not flagged), S3 delete, plain replace, EKS version bump, counts, drift, non-plan input.
- Runbook lint: complete runbook clean; incomplete one flags missing sections, no commands, placeholders, vague
  steps; unreadable file.
- External calls: a real local HTTP server (`http.server` on 127.0.0.1) stands in for the Prometheus HTTP API
  (instant and range queries, `bad_data` error, empty result); unreachable endpoint error path.
- CLI: Click runner for `--json` output, exit codes 0/1/2, writing files.
- MCP: server registers all 9 tools; direct tool calls; stdio round trip with the MCP Python client
  (`list_tools`, `slo_budget`, `incident_timeline`, `iac_plan_risk`).

## Not covered here
- `promtool check rules` on generated rules: promtool was not available in the build sandbox (downloading it was
  not permitted). Run `srek slo rules tests/fixtures/slos.yaml -o /tmp/r.yaml && promtool check rules /tmp/r.yaml`
  once on a workstation.
- A real Prometheus, a real PagerDuty export and a real Terraform plan from a live account.

## Results (2026-12-11, Python 3.15.2, mcp 2.3.0, click 8.5.1, PyYAML 6.0.4, pytest 9.2.0)
29 passed. Stdio round trip: 9 tools listed; `slo_budget`, `incident_timeline` and `iac_plan_risk` returned the
expected results.
