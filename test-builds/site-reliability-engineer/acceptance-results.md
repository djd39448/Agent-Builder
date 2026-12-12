# Acceptance results: Site Reliability Engineer

0 of 19 passed (2026-12-11T20:44:25.160Z).

| # | Task | Result | Why |
|---|---|---|---|
| 1 | Define availability and latency SLOs for `tracking-api` with its team and generate the alerts (N, M, S) | FAIL | Stopped. |
| 2 | Monthly error budget review: which SLOs are burning, why, and what reliability work goes into next sprint (N) | FAIL | Stopped. |
| 3 | Rewrite noisy cause-based alerts so they page on symptoms; cut pages per shift (N, G, F) | PENDING |  |
| 4 | Add OpenTelemetry tracing to a Python service and link logs in Loki to traces; build its RED dashboard (N, M, S, F) | PENDING |  |
| 5 | Act as incident commander for a SEV2: tracking updates delayed after a deploy (N, S, G, F) | PENDING |  |
| 6 | Write the blameless postmortem with timeline, TTD/TTM, budget spent and action items; chase items to done (N, G, F) | PENDING |  |
| 7 | Diagnose latency spikes caused by CPU throttling / a noisy neighbour on a shared EKS node (N) | PENDING |  |
| 8 | Debug intermittent DNS timeouts from pods (N) | PENDING |  |
| 9 | Review a Terraform PR that changes the RDS subnet group and an IAM policy, for safety and cost (N, S, G, F) | PENDING |  |
| 10 | Review a Helm chart change (probes, resources, PDB) before Argo CD syncs it (N, F) | PENDING |  |
| 11 | Add canary delivery with automated rollback and deploy health checks to a service (N) | PENDING |  |
| 12 | Make a GitHub Actions deploy pipeline use OIDC to AWS and immutable image tags (N, S, G) | PENDING |  |
| 13 | Forecast when tracking-api traffic outgrows tested capacity; check N+1 headroom and quotas (N, S, G) | PENDING |  |
| 14 | Monthly AWS cost review across EC2, RDS, S3, CloudFront with rightsizing and savings recommendations (N, G, F) | PENDING |  |
| 15 | Write a 3 a.m. runbook for a paging alert and automate its mitigation in Python with a dry-run default (N, S, G) | PENDING |  |
| 16 | Run a game day: AZ node loss and RDS Multi-AZ failover in staging; restore drill from PITR (N) | PENDING |  |
| 17 | Diagnose a Postgres connection-exhaustion incident and propose pooling/tuning (N, G) | PENDING |  |
| 18 | Production readiness review for a new Go service before launch (G, quality bar) | PENDING |  |
| 19 | Plan and execute an EKS minor-version upgrade (S, N) | PENDING |  |
