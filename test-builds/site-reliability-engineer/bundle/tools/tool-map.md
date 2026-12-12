# Tool map: Site Reliability Engineer

_Checked 2026-12-11. Tiers come from `role-profile.md`. Connector availability in Claude was not queried in this
headless run (no `SearchMcpRegistry`); Grafana appears in the Claude connector marketplace per search results._

## Inventory and decisions

| Tool / system | Tier | Class | Decision | Server / CLI | Install / connect | Covers duties |
|---|---|---|---|---|---|---|
| Prometheus (queries, rules, targets) | Core | Self-hosted API | **Use MCP** (via Grafana) + Bash | `mcp-grafana` (official, Grafana Labs): `query_prometheus`, `list_prometheus_metric_names`, label tools; `promtool` for rule checks/tests | `uvx mcp-grafana` or Docker `mcp/grafana`; env `GRAFANA_URL`, `GRAFANA_SERVICE_ACCOUNT_TOKEN` | SLI queries, incident investigation, alert rule validation |
| Grafana (dashboards, alerting, OnCall/Incident) | Core | SaaS / self-hosted | **Use MCP** | `mcp-grafana` | as above; also a Claude connector (Grafana MCP Server) | search/read/update dashboards, annotations, Grafana alert rules |
| Loki | Core | Self-hosted API | **Use MCP** + Bash | `mcp-grafana` (`query_loki_logs`, `query_loki_patterns`, `query_loki_stats`); `logcli` | as above | log search during incidents, log patterns after deploys |
| Tempo / OpenTelemetry traces | Core | Self-hosted API | **Use MCP** (verify trace tools in your mcp-grafana version) + Grafana UI links | `mcp-grafana` (Tempo datasource) | as above | trace lookups by id/TraceQL |
| OpenTelemetry Collector / SDKs | Core | Library + config | **KB + skill** | `otelcol-contrib validate` | n/a | instrumentation standards |
| Alertmanager | Supporting | Self-hosted API | **CLI via Bash** | `amtool` | from Alertmanager release | route tests, silences (ask first) |
| SLO math, burn-rate rules, SLO reports | Core | Practice | **Built**: `sre-kit` | `srek slo …` / `slo_budget`, `slo_rules`, `slo_report` | `pip install -e mcp/sre-kit` | define SLOs, generate multiwindow rules, report budgets |
| Alert rule hygiene | Core | File format | **Built** + Bash | `srek alerts lint` / `alerts_lint`; `promtool check rules`, `promtool test rules` | bundled | alert reviews, PR checks |
| PagerDuty | Core | SaaS | **Use MCP** | `pagerduty-mcp` (official; read-only unless `--enable-write-tools`) | `uvx pagerduty-mcp` with env `PAGERDUTY_USER_API_KEY` (EU: `PAGERDUTY_API_HOST=https://api.eu.pagerduty.com`) | incidents, log entries, on-call schedules, services |
| Incident timeline and postmortem draft | Core | Practice | **Built** | `srek incident timeline|postmortem` / `incident_timeline`, `postmortem_draft` | bundled | TTD/TTA/TTM/TTR, postmortem skeleton from PagerDuty log entries |
| Kubernetes (EKS clusters) | Core | Local CLI / API | **Use MCP** (read-only) + Bash | `kubernetes-mcp-server` (containers org, Red Hat maintained) with `--read-only`; `kubectl` for anything else | `npx -y kubernetes-mcp-server@latest --read-only` | pods, events, logs, top, resources |
| Amazon EKS (cluster level) | Core | AWS API | **Use MCP** (optional) + AWS CLI | `awslabs.eks-mcp-server` (writes need `--allow-write`; left off) | `uvx awslabs.eks-mcp-server@latest` | cluster insights, CloudWatch logs/metrics for EKS |
| AWS (IAM, VPC, ELB, EC2, RDS, S3, CloudFront) | Core | CLI / API | **CLI via Bash** (read-only profile) | `aws` CLI v2; AWS-hosted AWS MCP Server as an option (verify GA and endpoint) | AWS CLI; `AWS_PROFILE=sre-readonly` | all AWS investigation |
| AWS cost (Cost Explorer, Compute Optimizer, Budgets) | Core | AWS API (billed per CE call) | **Use MCP** | `awslabs.billing-cost-management-mcp-server` (replaces the yanked cost-explorer server) | `uvx awslabs.billing-cost-management-mcp-server@latest`; `AWS_PROFILE` | monthly cost review, anomalies, rightsizing |
| Capacity forecasting | Core | Practice | **Built** | `srek capacity forecast` / `capacity_forecast` | bundled | days-to-threshold from Prometheus or CSV |
| Terraform | Core | Local CLI | **Use MCP** (registry/docs) + Bash (plan/apply) | `terraform-mcp-server` (HashiCorp, official, GA) for provider/module docs and HCP Terraform; `terraform` CLI for plan | Docker `hashicorp/terraform-mcp-server` | write correct HCL, look up provider args |
| Terraform plan risk review | Core | File format | **Built** | `srek iac plan-risk` / `iac_plan_risk` | bundled | deletes/replaces, risky types, IAM/SG/public exposure in plan JSON |
| Helm | Core | Local CLI | **CLI via Bash** | `helm` 4 + `helm-diff` plugin; `kubeconform` | `brew install helm kubeconform` | chart lint/template/diff, rollback (ask first) |
| GitHub + GitHub Actions | Core | SaaS | **Use MCP** or `gh` | GitHub MCP (official remote, `x/actions` toolset) | `https://api.githubcopilot.com/mcp/` with `GITHUB_PAT`, or `gh` CLI | PRs, workflow runs, failed job logs, reruns |
| Argo CD | Core | Self-hosted API | **Use MCP** + `argocd` CLI | `argocd-mcp` (argoproj-labs/mcp-for-argocd); no documented read-only flag found; use a read-only Argo CD account token | `npx -y argocd-mcp@latest stdio`; env `ARGOCD_BASE_URL`, `ARGOCD_API_TOKEN` | app status, diff, history, resource tree, sync (ask first) |
| Argo Rollouts | Core | kubectl plugin | **CLI via Bash** | `kubectl argo rollouts` | plugin binary | canary status, abort/promote (ask first) |
| Chaos Mesh / LitmusChaos | Core (game days) | K8s CRDs | **CLI via Bash** (`kubectl apply`) | manifests in `kb/12` | Helm chart in target cluster | inject pod/network faults (ask first) |
| AWS Fault Injection Service | Core (game days) | AWS API (billed) | **CLI via Bash** | `aws fis …` | AWS CLI | AZ/EC2/RDS/EKS fault experiments (ask first) |
| Runbooks | Core | Markdown | **Built** | `srek runbook lint` / `runbook_lint` | bundled | runbook completeness, alert ↔ runbook links |
| PostgreSQL / RDS | Supporting | DB | **CLI via Bash** | `psql` (read-only role), `aws rds` | `brew install libpq` | diagnosis queries in `kb/13` |
| Vault / AWS Secrets Manager | Edge | CLI / API | **CLI via Bash** | `vault`, `aws secretsmanager` (metadata only) | optional | secrets status, rotation |
| Istio / Linkerd | Supporting | CLI | **CLI via Bash** | `istioctl`, `linkerd` | optional | mesh health, config analysis |
| Datadog | Edge | SaaS | **Optional MCP** | Datadog remote MCP server (official) | `.mcp.optional.json`; `claude mcp add --transport http datadog-mcp <endpoint from Datadog docs>` (verify site URL) | metrics/logs/monitors in Datadog shops |
| New Relic | Edge | SaaS | **Optional MCP** | New Relic MCP (public preview) | see New Relic docs (verify) | as above |
| Slack / status page | Supporting (comms) | SaaS | **Use connector if present**, else skip | Claude Slack connector | Claude connectors | incident updates (ask before posting) |
| Linux tools (sysstat, ss, dig, tcpdump, bpftrace) | Core | Local CLI | **CLI via Bash** (on nodes via `kubectl debug node`) | — | AMI/debug image | node-level triage |
| Go / Python / Bash toolchains | Core | Language | **KB + skill** | `go`, `python3`, `shellcheck`, `ruff`, `golangci-lint` | brew | automation |

## Built
| Kit | Fills gap | Tools |
|---|---|---|
| `mcp/sre-kit` (`srek` CLI, `srek-mcp` server) | No MCP server found that computes error budgets, generates multiwindow burn-rate rules, lints alerts for paging hygiene, builds incident timelines/postmortem drafts from PagerDuty log entries, forecasts capacity, scores Terraform plan risk, or lints runbooks | 9 MCP tools, all read-only (no billed or outward-facing actions, so no `confirm` gates) |

## Skipped
- **Community Prometheus-only MCP servers** (e.g. `prometheus-mcp-server` variants): `mcp-grafana` covers Prometheus with official maintenance; use a direct server only if there is no Grafana.
- **Flux MCP**: Flux is an alternative to Argo CD in the target posting; the role's stack is Argo CD. Add `flux-operator-mcp` if a team runs Flux (verify).
- **Community Kubernetes servers with write tools by default** (e.g. `mcp-server-kubernetes`): the read-only official-org server is safer for an agent.
- **Kubecost/OpenCost MCP**: Edge item; use Prometheus queries and the AWS billing MCP instead.
- **GPU / bare-metal tooling** (Redfish, DCGM, Slurm): outside the target role.

## Sources
- mcp-grafana: https://github.com/grafana/mcp-grafana
- PagerDuty MCP: https://pypi.org/project/pagerduty-mcp/
- Kubernetes MCP server: https://github.com/containers/kubernetes-mcp-server ; Red Hat article: https://developers.redhat.com/articles/2025/09/25/kubernetes-mcp-server-ai-powered-cluster-management
- AWS MCP servers: https://github.com/awslabs/mcp ; Billing MCP: https://aws.amazon.com/blogs/aws-cloud-financial-management/aws-announces-billing-and-cost-management-mcp-server
- Terraform MCP server: https://github.com/hashicorp/terraform-mcp-server
- Argo CD MCP: https://github.com/argoproj-labs/mcp-for-argocd
- GitHub MCP server: https://github.com/github/github-mcp-server
- Datadog MCP server: https://docs.datadoghq.com/mcp_server/
