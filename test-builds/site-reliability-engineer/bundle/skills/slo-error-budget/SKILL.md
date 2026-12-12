---
name: slo-error-budget
description: Use when asked to define or revise an SLO or SLI for a service, check how much error budget is left, explain budget burn, or turn burn into a prioritized reliability backlog.
---

# Define SLOs and run error budget reviews

## Inputs
- Service name, its users and critical user journeys (ask the service team if unknown).
- Where metrics live (Prometheus/Grafana datasource) and the request metric names; find them with
  `grafana.list_prometheus_metric_names` / `list_prometheus_label_values`.
- Existing SLO spec file (`slos.yaml`) if any, and the error budget policy document.

## Procedure
1. Pick SLIs per journey (availability and latency first; freshness for pipelines). Measure at the edge
   (ALB/ingress/gateway metrics) where possible. Write them as good/total `rate()` expressions (`kb/01`).
2. Get 4 weeks of history: run the SLI ratio over 28d with `grafana.query_prometheus` and weekly over the last
   4 weeks. Propose an objective slightly below observed performance; show allowed downtime per window.
3. Write or update `slos.yaml` (format in `mcp/sre-kit/README.md`), including `runbook_url` and `team`.
4. Generate rules: `srek slo rules slos.yaml -o rules/slo-<service>.yaml`; run
   `promtool check rules` and `srek alerts lint rules/slo-<service>.yaml --runbook-dir runbooks/`.
5. Open a PR with spec + rules + runbook stub (ask before pushing). Service owner must approve the objective.
6. Budget review (monthly or on request): `srek slo report slos.yaml --prom-url $PROM_URL --json`. For SLOs in
   `attention`, list the incidents (`pagerduty.list_incidents` for the window) and deploys that spent budget.
7. Rank fixes by budget recovered per engineer-week; write the top items as tickets with owners (ask before
   creating). Apply the error budget policy where the budget is exhausted and record the decision.

## Tools
- MCP: `sre-kit.slo_budget`, `slo_rules`, `slo_report`, `alerts_lint`; `grafana.query_prometheus`,
  `grafana.list_prometheus_metric_names`; `pagerduty.list_incidents`.
- CLI: `srek slo …`, `promtool check rules`, `promtool test rules`.

## Read first
- `kb/01-slos-and-error-budgets.md`; `kb/02-metrics-and-alerting.md` (alert rules).

## Definition of done
- Spec, generated rules and runbook merged; rules load in Prometheus (`/api/v1/rules` shows them).
- Budget report shared with per-SLO status and a ranked action list with owners.

## Pitfalls
- SLIs measured at the pod miss LB/DNS failures. Latency thresholds must match histogram bucket boundaries.
- Low-traffic services make noisy SLOs; use longer windows or synthetic traffic.
- An SLO without an agreed error budget policy changes nothing.
