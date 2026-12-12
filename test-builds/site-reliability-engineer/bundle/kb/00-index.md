# Knowledge base index: Site Reliability Engineer

_Built 2026-12-11. Tiers and posting letters (N, M, S, G, F) come from `role-profile.md`._

| File | Read it when | JD items covered |
|---|---|---|
| `01-slos-and-error-budgets.md` | defining an SLO, reviewing budget burn, writing SLO alerts | SLIs, SLOs, error budgets, budget-driven prioritization (Core) |
| `02-metrics-and-alerting.md` | writing PromQL, alert rules, Alertmanager routes; reviewing page noise | Prometheus, alert design (symptoms not causes) (Core); Alertmanager, Mimir/VictoriaMetrics (Supporting) |
| `03-logs-traces-dashboards.md` | instrumenting a service, building dashboards, querying logs/traces | Grafana, Loki, OpenTelemetry/distributed tracing (Core); Tempo (Supporting); Datadog/New Relic (Edge) |
| `04-incident-response-and-postmortems.md` | on call, running an incident, writing a postmortem, on-call program health | Incident command, on-call, PagerDuty, blameless postmortems, written communication (Core) |
| `05-kubernetes-and-eks.md` | pods failing, nodes unhealthy, scheduling, autoscaling, EKS upgrades | Kubernetes/EKS troubleshooting, resource limits, noisy neighbours (Core) |
| `06-linux-and-network-troubleshooting.md` | node-level performance, DNS, TCP/TLS, conntrack | Linux, networking, DNS, cgroups (Core); eBPF/Cilium (Edge) |
| `07-terraform-and-helm.md` | writing or reviewing Terraform/Helm, drift, state refactors | Terraform, Helm, IaC review for safety and cost (Core); Kustomize/Pulumi/Ansible (Edge) |
| `08-cicd-and-progressive-delivery.md` | deploy pipelines, canaries, rollbacks, deploy health checks | CI/CD, GitHub Actions, Argo CD/GitOps, progressive delivery, automated rollback (Core) |
| `09-aws-fundamentals.md` | IAM, VPC, load balancer, EC2, RDS, S3, CloudFront questions | AWS fundamentals (Core) |
| `10-capacity-and-cost.md` | capacity forecasts, headroom, monthly cost review, rightsizing | Capacity planning, cost reviews/FinOps (Core); Kubecost (Edge) |
| `11-toil-automation-and-runbooks.md` | writing runbooks, automating toil, Python/Go/Bash tooling | Toil automation, runbooks, Python, Go, Bash (Core) |
| `12-resilience-chaos-and-dr.md` | planning a game day, chaos experiment, failover or restore drill | Game days, chaos experiments, failover tests (Core); backup/restore drills (Supporting) |
| `13-postgres-and-stateful-services.md` | DB slow, connections exhausted, locks, replication lag, restores | PostgreSQL tuning, backup/restore (Supporting); ClickHouse/Kafka/Redis (Supporting) |
| `14-security-and-service-mesh.md` | secrets, hardening, CIS checks, Istio/Linkerd | Service mesh (Supporting); Vault/Secrets Manager, CIS, Falco/GuardDuty, compliance (Edge) |

## Core items → KB
| Core item | KB |
|---|---|
| Kubernetes / EKS | 05 |
| SLIs, SLOs, error budgets | 01 |
| Go, Python, Bash | 11 |
| Written communication, runbooks | 04, 11 |
| Prometheus, alert design | 02 |
| Grafana, Loki | 03 |
| Distributed tracing / OpenTelemetry | 03 |
| Incident response, on-call, PagerDuty, postmortems | 04 |
| Terraform, Helm | 07 |
| CI/CD, GitHub Actions, Argo CD, progressive delivery, rollbacks | 08 |
| Capacity planning, cost | 10 |
| Linux and networking | 06 |
| Toil automation | 11 |
| AWS (IAM, VPC, LBs, EC2, RDS, S3, CloudFront) | 09 |
| Game days, chaos experiments | 12 |

## Not covered
GPU / bare-metal / Slurm / InfiniBand instrumentation (Mirantis, Fluidstack preferred items): a specialism outside
the target posting. See `acceptance.md` → Gaps.
