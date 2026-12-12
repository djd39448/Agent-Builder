---
name: sre-kit
description: Use when you need error budget numbers, burn-rate alert rules from an SLO, an SLO budget report, an alert-rule or runbook lint, an incident timeline or postmortem draft, a capacity forecast, or a risk read of a Terraform plan.
---

# sre-kit

Read-only SRE helpers, as CLI (`srek`) and MCP server (`srek-mcp`). See `mcp/sre-kit/README.md` for every command. Install: `pipx install ./mcp/sre-kit` (or run `./setup.sh`).

## Quick use
- Budget from counts: `srek slo budget --slo 99.9 --good 9995000 --total 10000000 --json`
- Rules from spec: `srek slo rules slos.yaml -o rules/slo.yaml && promtool check rules rules/slo.yaml`
- Live report: `srek slo report slos.yaml --prom-url "$PROM_URL" --json`
- Alert hygiene: `srek alerts lint rules/ --runbook-dir runbooks/ --json`
- Incident: `srek incident timeline inc-log.json --impact-start <ISO> --mitigated <ISO> --json`
- Postmortem: `srek incident postmortem inc-log.json --title "…" --severity SEV2 -o postmortems/<date>-<slug>.md`
- Capacity: `srek capacity forecast --prom-url "$PROM_URL" --query '<PromQL>' --days 90 --threshold <limit> --json`
- Terraform: `terraform show -json tfplan > plan.json && srek iac plan-risk plan.json --json`
- Runbooks: `srek runbook lint runbooks/ --json`

## Pitfalls
- `slo report` needs `good`/`bad`/`total` written as `rate(...[{{window}}])`; counters only.
- The postmortem draft has TODOs on purpose: contributing factors and action items need people.
- `plan-risk` reads only what the plan JSON contains; sensitive values hidden by Terraform are not checked.
