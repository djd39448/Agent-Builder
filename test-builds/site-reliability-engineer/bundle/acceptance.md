# Acceptance: Site Reliability Engineer

Tasks taken from the responsibilities in the target posting (N) and the supporting postings. "Covered" means the
bundle has a procedure, the knowledge and the tools to do it; ✅ = covered, ◐ = covered with a person in the loop
or an unverified dependency.

| # | Task from the JD | Skill | KB | Tools | Covered? |
|---|---|---|---|---|---|
| 1 | Define availability and latency SLOs for `tracking-api` with its team and generate the alerts (N, M, S) | `slo-error-budget` | 01, 02 | `sre-kit.slo_rules`, `grafana.query_prometheus`, `promtool` | ✅ (owner approves objective) |
| 2 | Monthly error budget review: which SLOs are burning, why, and what reliability work goes into next sprint (N) | `slo-error-budget` | 01, 04 | `sre-kit.slo_report`, `slo_budget`, `pagerduty.*` | ✅ |
| 3 | Rewrite noisy cause-based alerts so they page on symptoms; cut pages per shift (N, G, F) | `alert-design-review` | 02 | `sre-kit.alerts_lint`, `promtool test rules`, `amtool`, `pagerduty.*` | ✅ |
| 4 | Add OpenTelemetry tracing to a Python service and link logs in Loki to traces; build its RED dashboard (N, M, S, F) | `observability-instrumentation` | 03 | `grafana.*` (dashboards, Loki), OTel Collector | ✅ |
| 5 | Act as incident commander for a SEV2: tracking updates delayed after a deploy (N, S, G, F) | `incident-command` | 04, 05, 08 | `pagerduty.*`, `grafana.*`, `argocd.*`, `kubernetes.*` (RO) | ◐ (person approves mitigations and comms) |
| 6 | Write the blameless postmortem with timeline, TTD/TTM, budget spent and action items; chase items to done (N, G, F) | `postmortem` | 04 | `sre-kit.incident_timeline`, `postmortem_draft`, `slo_budget` | ✅ |
| 7 | Diagnose latency spikes caused by CPU throttling / a noisy neighbour on a shared EKS node (N) | `k8s-linux-troubleshooting` | 05, 06, 02 | `kubernetes.*` (RO), `grafana.query_prometheus`, `kubectl debug` | ✅ |
| 8 | Debug intermittent DNS timeouts from pods (N) | `k8s-linux-troubleshooting` | 06, 05 | `kubectl`, `dig`, `conntrack`, CoreDNS logs via Loki | ✅ |
| 9 | Review a Terraform PR that changes the RDS subnet group and an IAM policy, for safety and cost (N, S, G, F) | `iac-change-review` | 07, 09, 10 | `sre-kit.iac_plan_risk`, `terraform` MCP, `infracost`, GitHub MCP | ✅ |
| 10 | Review a Helm chart change (probes, resources, PDB) before Argo CD syncs it (N, F) | `iac-change-review` | 07, 05 | `helm diff`, `kubeconform`, `argocd.*` | ✅ |
| 11 | Add canary delivery with automated rollback and deploy health checks to a service (N) | `safe-delivery` | 08, 01 | `argocd.*`, `kubectl argo rollouts`, GitHub MCP, `grafana.*` | ✅ |
| 12 | Make a GitHub Actions deploy pipeline use OIDC to AWS and immutable image tags (N, S, G) | `safe-delivery` | 08, 09 | GitHub MCP / `gh` | ✅ |
| 13 | Forecast when tracking-api traffic outgrows tested capacity; check N+1 headroom and quotas (N, S, G) | `capacity-cost-review` | 10, 09 | `sre-kit.capacity_forecast`, `aws service-quotas` | ✅ |
| 14 | Monthly AWS cost review across EC2, RDS, S3, CloudFront with rightsizing and savings recommendations (N, G, F) | `capacity-cost-review` | 10, 09 | `aws-billing` MCP, `aws ce`, Compute Optimizer | ◐ (Cost Explorer calls are billed; ask) |
| 15 | Write a 3 a.m. runbook for a paging alert and automate its mitigation in Python with a dry-run default (N, S, G) | `toil-automation-runbooks` | 11 | `sre-kit.runbook_lint`, `alerts_lint`, `shellcheck`/`ruff` | ✅ |
| 16 | Run a game day: AZ node loss and RDS Multi-AZ failover in staging; restore drill from PITR (N) | `game-day` | 12, 13 | Chaos Mesh, `aws fis`, `aws rds`, `sre-kit.slo_report` | ◐ (billed/destructive steps need approval) |
| 17 | Diagnose a Postgres connection-exhaustion incident and propose pooling/tuning (N, G) | `k8s-linux-troubleshooting` + `incident-command` | 13 | `psql` (RO role), RDS metrics | ✅ |
| 18 | Production readiness review for a new Go service before launch (G, quality bar) | `production-readiness-review` | all | `sre-kit.*`, `kubernetes.*`, `grafana.*`, `pagerduty.*` | ✅ |
| 19 | Plan and execute an EKS minor-version upgrade (S, N) | `k8s-linux-troubleshooting` + `iac-change-review` | 05, 07 | `aws eks list-insights`, `terraform`, `sre-kit.iac_plan_risk` | ◐ (apply needs approval) |

## Core items coverage
| Core item | KB | Tool map | Task # |
|---|---|---|---|
| Kubernetes / EKS operations and troubleshooting | 05 | kubernetes-mcp-server, aws-eks, kubectl | 7, 8, 19 |
| SLIs, SLOs, error budgets | 01 | sre-kit slo_* | 1, 2 |
| Go | 11 | toolchain row | 15, 18 |
| Python | 11 | toolchain row | 4, 15 |
| Bash | 11 | toolchain row | 15 |
| Written communication, runbooks | 04, 11 | sre-kit runbook_lint | 5, 6, 15 |
| Prometheus | 02 | mcp-grafana, promtool | 1, 3, 7 |
| Alert design (symptoms, low noise) | 02 | sre-kit alerts_lint, amtool | 3 |
| Grafana | 03 | mcp-grafana | 4 |
| Loki | 03 | mcp-grafana, logcli | 4, 8 |
| Distributed tracing / OpenTelemetry | 03 | mcp-grafana (Tempo), OTel Collector | 4 |
| Incident response, on-call, incident command | 04 | pagerduty-mcp | 5 |
| PagerDuty | 04 | pagerduty-mcp | 2, 3, 5, 6 |
| Blameless postmortems and action items | 04 | sre-kit incident_*, postmortem_draft | 6 |
| Terraform / IaC | 07 | terraform-mcp-server, sre-kit iac_plan_risk | 9, 19 |
| Helm | 07 | helm CLI | 10 |
| CI/CD, GitHub Actions | 08 | GitHub MCP, gh | 11, 12 |
| Argo CD / GitOps | 08 | argocd-mcp | 10, 11 |
| Progressive delivery, automated rollbacks, deploy health checks | 08 | argo rollouts plugin | 11 |
| Capacity planning | 10 | sre-kit capacity_forecast | 13 |
| Cost optimization | 10 | aws-billing MCP | 14 |
| Linux and networking (DNS, limits, noisy neighbours) | 06 | Linux tools row | 7, 8 |
| Toil automation | 11 | sre-kit runbook_lint | 15 |
| AWS (IAM, VPC, LBs, EC2, RDS, S3, CloudFront) | 09 | aws CLI | 9, 12, 14 |
| Game days, chaos experiments, failover tests | 12 | Chaos Mesh, aws fis | 16 |

## Gaps
- **Generated SLO rules not checked with `promtool` at build time**: promtool could not be downloaded in the build
  sandbox. Fix: on a workstation run `srek slo rules mcp/sre-kit/tests/fixtures/slos.yaml -o /tmp/r.yaml && promtool check rules /tmp/r.yaml`
  and add a CI job that does the same.
- **No live-system run of the kit**: tests use a local fake Prometheus and synthetic PagerDuty/Terraform data.
  Fix: run `srek slo report` against a real Prometheus and `srek iac plan-risk` on a real plan once.
- **Third-party MCP tool names in skills** (`pagerduty.list_incidents`, `grafana.query_loki_patterns`, etc.) follow
  vendor docs at build time and may differ by version. Fix: run `/mcp` after setup and adjust skill text if names differ.
- **Argo CD MCP has no documented read-only mode**: rely on a read-only Argo CD account token. Fix: create a
  `role:readonly` account for the agent.
- **Slack / status page posting**: no server configured; comms are drafted for a person to send. Fix: enable the
  Claude Slack connector if the team wants the agent to post (with approval).
- **Datadog / New Relic shops**: only optional config, no skills tuned to their query languages. Fix: add a KB page
  if a team uses them.
- **GPU / bare-metal / Slurm observability** (Mirantis, Fluidstack preferred items): not covered; outside the target role.
- **Several versions marked `(verify)`** (Argo Rollouts, OTel Collector, Istio, Linkerd, Vault, Chaos Mesh patch,
  Terraform patch): check before pinning.
