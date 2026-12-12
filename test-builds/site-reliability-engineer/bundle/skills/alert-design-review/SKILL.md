---
name: alert-design-review
description: Use when writing a new alert, reviewing alert rules in a PR, or when on-call says the pager is too noisy and alerts need cleaning up.
---

# Design and review alerts

## Inputs
- Rule files or PrometheusRule manifests (repo path), Alertmanager config, runbook directory.
- For noise reviews: page history for the last 30 to 90 days (PagerDuty).

## Procedure
1. Lint: `srek alerts lint <rules-dir> --runbook-dir <runbooks-dir> --json` and `promtool check rules <files>`.
2. For each paging alert, ask: does it measure user pain (symptom)? Must a human act within minutes? Is there a
   runbook with exact steps? If not, convert to an SLO burn-rate alert (`skills/slo-error-budget`), a ticket
   (`severity: ticket`) or a dashboard panel.
3. Noise review: pull incidents for the period (`pagerduty.list_incidents` with date range), group by alert
   name; for each top alert compute count, off-hours share, auto-resolved share (resolved < 5 min without ack),
   and whether a postmortem or action followed. Propose delete/merge/retune/convert per alert.
4. Write unit tests for changed rules (`promtool test rules`, `alert_rule_test` cases for fire and no-fire).
5. Check routing: `amtool config routes test --config.file=alertmanager.yaml severity=page team=<team>`.
6. Prepare the PR with the before/after page estimate; ask before pushing.

## Tools
- MCP: `sre-kit.alerts_lint`, `sre-kit.runbook_lint`; `pagerduty.list_incidents`; `grafana.query_prometheus`
  (backtest an expression over past incidents).
- CLI: `promtool check rules`, `promtool test rules`, `amtool`.

## Read first
- `kb/02-metrics-and-alerting.md` (decision rules, pitfalls); `kb/01` (burn rates).

## Definition of done
- `srek alerts lint` has no errors; every page has severity, summary, runbook, owner, and a fire/no-fire test.
- Noise review: list of changes with expected pages/week before and after.

## Pitfalls
- Deleting an alert that was the only detection for a failure mode; replace it with a symptom alert first.
- Alerts that never fire on missing data; add `absent()`/`up == 0` for critical jobs.
