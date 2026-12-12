# jd-to-agent report: Site Reliability Engineer

_Run date: 2026-12-11. Headless, staged run; no git, nothing written outside this staging folder._

## Bundle location
`/Users/davedobbins/jd-to-agent-staging/site-reliability-engineer-20261211-150021/bundle/`
(the contents of `roles/site-reliability-engineer/`; 60 files, about 372 KB).

## Counts
| Item | Count |
|---|---|
| Postings used | 5 (target `jds/jd-1.md` plus Mirantis, SigNoz, GitLab job family, Fluidstack, found by web search); 2 more unreadable (PostHog truncated, Omilia 404) |
| Capability areas | 14 |
| KB files | 14 + `00-index.md` (largest about 6.8 KB) |
| Tools/systems mapped in `tools/tool-map.md` | 32 |
| MCP servers configured | 8 in `.mcp.json` (sre-kit, grafana, pagerduty, kubernetes, argocd, terraform, aws-billing, github) + 2 optional (aws-eks, datadog) |
| MCPs reused vs built | 9 existing servers reused (7 enabled + 2 optional), all official or vendor-org maintained; 1 kit built (`mcp/sre-kit`, 9 MCP tools, `srek` CLI) |
| Role skills | 13 (12 duty skills + `sre-kit`), including the quality-bar skill `production-readiness-review` |
| Acceptance tasks | 19, every Core item traced to KB, tool map and at least one task |

## Tests run and results
- `pytest` on `mcp/sre-kit/tests`: **29 passed** (Python 3.15.2, mcp 2.3.0, click 8.5.1, PyYAML 6.0.4,
  pytest 9.2.0). They cover the SLO maths, which match the SRE Workbook thresholds (14.4, 6 and 1 for 30d), rule
  generation and YAML round trip, alert lint, PagerDuty and generic incident timelines, postmortem drafts,
  capacity forecasts, Terraform plan risk and runbook lint. They also cover the CLI's `--json` output and exit
  codes, and MCP tool registration. Prometheus calls run against a real local HTTP server that fakes the
  Prometheus API.
- **MCP over stdio:** the `srek-mcp` server was started from a scratch venv and driven by the MCP Python client.
  It listed all 9 tools, and `slo_budget`, `incident_timeline` and `iac_plan_risk` returned the expected results.
- **`setup.sh`:** run twice against a scratch target in `work/setup-target`. It copied 13 skills, the KB and
  `.mcp.json`/`CLAUDE.md`, and on the second run it reported the existing files instead of overwriting them.
  `bash -n` passes. The `.mcp.json` files parse as JSON.
- **Not run:** `promtool check rules` on the generated rules. The download of the Prometheus release into
  `work/` was blocked by the sandbox's permission check, and promtool isn't installed locally. Recorded as a gap.
- Quality checks: no secrets or personal data found by pattern scan. The build artifacts (`sre_kit.egg-info`,
  `__pycache__`) were removed from `bundle/`.

## Defaults chosen (no one could be asked)
- **Role reading:** a hands-on, mid-to-senior production SRE for Kubernetes (EKS) and AWS. All postings agree.
  Bare-metal and GPU observability (Mirantis, Fluidstack) is tiered Edge and not covered.
- **Tiering:** Core means the item is in at least 3 of the 5 postings, or the target posting names it as a duty
  or requirement.
- **Read-only first:** Kubernetes MCP runs with `--read-only` and PagerDuty MCP without write tools. AWS uses a
  read-only profile and Argo CD a read-only token, since the server has no documented read-only flag. All
  writes, billed actions and outward-facing actions need a person's OK (`CLAUDE.md`).
- **Grafana:** `mcp-grafana` covers Prometheus, Loki and Tempo, instead of community Prometheus-only servers.
- **AWS:** cost goes through the billing/cost-management MCP, and investigation uses the AWS CLI. The EKS MCP
  is optional. The AWS-hosted AWS MCP Server is mentioned but not configured.
- **Terraform MCP:** configured through Docker.
- **Agent name:** none given, so the bundle uses the role name.
- **Delivery:** the headless rules replaced Phase 8. There was no branch, commit, `propose_skills` or
  `suggest_connectors`, and the root README "roles" list was not edited. Connector-registry lookup
  (`SearchMcpRegistry`) was not available in this run.

## Gaps
- The generated SLO rules have not been checked with real `promtool`. Run
  `srek slo rules mcp/sre-kit/tests/fixtures/slos.yaml -o /tmp/r.yaml && promtool check rules /tmp/r.yaml` on a
  workstation and add it to CI.
- The kit has not been run against live systems: a real Prometheus, a real PagerDuty export and a real Terraform
  plan.
- The third-party MCP tool names used in the skills (`pagerduty.list_incidents`,
  `grafana.query_loki_patterns`, …) came from vendor docs at build time. Confirm them with `/mcp` after setup.
- No Slack or status-page posting is set up. Comms are drafted for a person to send.
- Datadog and New Relic get optional config only. GPU, bare-metal and Slurm observability is not covered.
- These versions are marked `(verify)`: Argo Rollouts, OTel Collector, Istio, Linkerd, Vault, kube-bench
  benchmark id, the Chaos Mesh patch, the exact Terraform and Helm patch, and the Alertmanager patch.
- The four supporting postings came from job-board mirrors, and three were closed. The GitLab entry is a generic
  job family, and part of it was summarized by the fetcher.
