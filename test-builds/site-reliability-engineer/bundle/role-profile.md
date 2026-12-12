# Role profile: Site Reliability Engineer

_Built 2026-12-11. Target posting: "Site Reliability Engineer (Mid-Senior), Northwind Freight" (`jds/jd-1.md`, a fictional sample posting).
Supporting postings, read to avoid overfitting to one company:_

| # | Posting | Level | Status when read |
|---|---|---|---|
| N | Northwind Freight, SRE (target): Go/Python services on Amazon EKS | Mid-Senior, 4+ yrs | sample posting |
| M | Mirantis, Senior SRE (Golang / Kubernetes): jobs.sapphireventures.com/companies/mirantis/jobs/91803249 | Senior, 5+ yrs | closed (posted 2026-09-01) |
| S | SigNoz, Sr SRE: jobs.signalfire.com/companies/signoz/jobs/83712722 | Senior, 5 to 8 yrs | closed (posted 2026-06-23) |
| G | GitLab, SRE job family: handbook.gitlab.com/job-description-library/engineering/infrastructure/site-reliability-engineer | Associate to Staff | generic job family (page partly summarized by the fetcher) |
| F | Fluidstack, Senior/Staff SRE (Observability): talent.seedcamp.com/companies/fluidstack/jobs/58479115 | Senior/Staff, 7+ yrs | closed |

Two more postings (PostHog, Omilia) could not be read (truncated page, HTTP 404) and are not counted.

**Role reading:** a hands-on, mid-to-senior production SRE for a cloud-native (Kubernetes + AWS) service fleet. The role owns SLOs and alerting, the observability stack, incident command and postmortems, IaC, safe delivery, capacity/cost, toil automation and resilience testing. All five postings agree on this reading. Two postings lean toward specialisms the target does not need (Mirantis: bare-metal/GPU signals; Fluidstack: observability at very large scale); those items are tiered Edge.

**Tiering rule:** Core = in at least 3 of 5 postings, or named as a duty or requirement in the target posting (N). Supporting = 2+ postings or required somewhere. Edge = one posting, preferred only.

## Frequency table and tiers
| Item | Postings | Count | Tier | KB |
|---|---|---|---|---|
| Kubernetes operations and troubleshooting (EKS in N) | N M S G F | 5 | Core | 05 |
| SLIs, SLOs, error budgets | N M S G F | 5 | Core | 01 |
| Go | N M S G F | 5 | Core | 11 |
| Clear written communication, runbooks, docs | N M S G F | 5 | Core | 04, 11 |
| Prometheus (metrics, PromQL) | N M G F | 4 | Core | 02 |
| Alert design: page on symptoms, low noise | N M G F | 4 | Core | 02 |
| Grafana dashboards | N M G F | 4 | Core | 03 |
| Distributed tracing / OpenTelemetry | N M S F | 4 | Core | 03 |
| Python | N M G F | 4 | Core | 11 |
| Incident response, on-call, incident command | N S G F | 4 | Core | 04 |
| Blameless postmortems and action items | N G F | 3 | Core | 04 |
| Terraform / infrastructure as code | N S G F | 4 | Core | 07 |
| CI/CD | N S G | 3 | Core | 08 |
| Capacity planning | N S G | 3 | Core | 10 |
| Cost optimization (FinOps) | N G F | 3 | Core | 10 |
| Linux and networking troubleshooting (DNS, cgroups, TCP/TLS) | N G F | 3 | Core | 06 |
| Bash | N G F | 3 | Core | 11 |
| Toil automation | N G | 2 + target duty | Core | 11 |
| Helm | N F | 2 + target duty | Core | 07 |
| Loki (logs) | N F | 2 + target duty | Core | 03 |
| AWS: IAM, VPC, load balancers, EC2, RDS, S3, CloudFront | N | target required | Core | 09 |
| PagerDuty | N | target duty | Core | 04 |
| GitHub Actions | N | target duty | Core | 08 |
| Argo CD / GitOps | N | target duty + preferred | Core | 08 |
| Progressive delivery, automated rollback, deploy health checks | N | target duty | Core | 08 |
| Game days, chaos experiments, failover tests | N | target duty | Core | 12 |
| Alertmanager | F (implied by N, G) | 1 + implied | Supporting | 02 |
| Long-term metrics backends (Mimir, VictoriaMetrics) and Tempo | M G F | 3 (preferred/scale) | Supporting | 02, 03 |
| PostgreSQL tuning, backup/restore drills | N G | 2 | Supporting | 13 |
| Service mesh (Istio, Linkerd, Envoy) | N F | 2 | Supporting | 14 |
| Stateful data systems on K8s (ClickHouse, Kafka, Redis) | S G F | 3 (preferred) | Supporting | 13 |
| Secrets management (Vault, AWS Secrets Manager), CIS benchmarks | N | 1 preferred | Edge | 14 |
| Datadog / New Relic | N | 1 preferred | Edge | 03 |
| Kustomize, Pulumi, Chef, Ansible | F G | preferred | Edge | 07 |
| eBPF / Cilium / Hubble, Falco, GuardDuty | F | 1 preferred | Edge | 06, 14 |
| Kubecost / Cloudability | F | 1 preferred | Edge | 10 |
| GPU, bare-metal, Slurm, InfiniBand instrumentation | M F | preferred, specialism | Edge (not covered) | — |
| Compliance frameworks (SOC 2, ISO, FedRAMP) | G | 1 | Edge | 14 |

## Capability areas
1. SLOs and error budgets → `kb/01`
2. Metrics and alerting (Prometheus, PromQL, Alertmanager, alert design) → `kb/02`
3. Logs, traces and dashboards (Grafana, Loki, OpenTelemetry, Tempo) → `kb/03`
4. Incident response, on-call and postmortems (PagerDuty) → `kb/04`
5. Kubernetes and EKS operations → `kb/05`
6. Linux and network troubleshooting → `kb/06`
7. Infrastructure as code (Terraform, Helm) → `kb/07`
8. CI/CD and progressive delivery (GitHub Actions, Argo CD, Argo Rollouts) → `kb/08`
9. AWS fundamentals → `kb/09`
10. Capacity planning and cost → `kb/10`
11. Toil automation, runbooks and coding (Python, Go, Bash) → `kb/11`
12. Resilience: chaos, game days, DR → `kb/12`
13. Data stores: PostgreSQL/RDS and stateful services → `kb/13`
14. Security basics and service mesh → `kb/14`

## Recurring duties → skills
| Duty (from responsibilities) | Skill |
|---|---|
| Define SLIs/SLOs with teams, track budgets, turn burn into work | `slo-error-budget` |
| Write and review alerts that page on symptoms | `alert-design-review` |
| Instrument services, build dashboards, query logs/traces | `observability-instrumentation` |
| Act as incident commander on call | `incident-command` |
| Write blameless postmortems and drive action items | `postmortem` |
| Troubleshoot Kubernetes and Linux (networking, DNS, limits, noisy neighbours) | `k8s-linux-troubleshooting` |
| Build and review Terraform/Helm changes for safety and cost | `iac-change-review` |
| Ship safely: progressive delivery, deploy health, rollback | `safe-delivery` |
| Capacity planning and AWS cost review | `capacity-cost-review` |
| Automate toil, write 3 a.m. runbooks | `toil-automation-runbooks` |
| Run game days and chaos experiments | `game-day` |
| Quality bar: production readiness review | `production-readiness-review` |
| Operate the bundle's own tooling | `sre-kit` |
