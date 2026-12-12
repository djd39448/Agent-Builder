---
name: production-readiness-review
description: Use when a new service or major change is about to launch, or when asked whether a service meets the SRE quality bar for production or on-call handover.
---

# Production readiness review (the SRE quality bar)

## Inputs
- Service repo, manifests/charts, Terraform, dashboards, alert rules, runbooks, SLO spec, owners.

## Procedure
Score each item pass / gap / n/a with evidence (file path or link):
1. **SLOs**: availability + latency SLIs at the edge, objective agreed, error budget policy (`kb/01`).
2. **Alerting**: burn-rate pages with runbooks; `srek alerts lint` clean; routing to the owning team (`kb/02`).
3. **Observability**: RED metrics, traces with `service.name`, JSON logs with trace ids, standard dashboard (`kb/03`).
4. **Runbooks**: one per page, `srek runbook lint` clean (`kb/11`).
5. **Kubernetes**: requests set from data, memory limits, probes (no dependency checks in liveness), PDB,
   topology spread across zones, graceful shutdown (`preStop`), ≥ 2 replicas (`kb/05`).
6. **Delivery**: canary with automated analysis, rollback tested, migrations expand-contract (`kb/08`).
7. **Infrastructure**: Terraform with remote state, deletion protection on stateful resources, multi-AZ (`kb/07`, `kb/09`).
8. **Capacity**: load-tested limit, forecast, autoscaling bounds, quotas checked (`kb/10`).
9. **Data**: backups enabled, restore drill done, connection pooling (`kb/13`).
10. **Security**: secrets from Secrets Manager/Vault, IRSA/Pod Identity per service, restricted pod security (`kb/14`).
11. **Resilience**: at least one game day or failure test on the critical path (`kb/12`).
12. **On-call**: owning rotation exists in PagerDuty, escalation policy set, team trained.

Write the review as a table with gaps, severity (blocker / before-GA / later) and owners.

## Tools
- MCP: `sre-kit.alerts_lint`, `runbook_lint`, `slo_rules`, `iac_plan_risk`; `kubernetes.*`, `grafana.*`, `pagerduty.*`.

## Read first
- `kb/00-index.md`, then the KB files linked per item.

## Definition of done
- Review table delivered; blockers either fixed or the launch decision recorded by the owner.

## Pitfalls
- Checkbox reviews without evidence; launching with "we'll add alerts later".
