---
name: safe-delivery
description: Use when improving a CI/CD pipeline, setting up canary or progressive delivery, adding automated rollback or deploy health checks, or deciding whether to roll back a deploy.
---

# Ship safely: pipelines, canaries, rollbacks

## Inputs
- Service, its GitHub Actions workflows, Argo CD Application, SLO/SLI queries, traffic routing (ALB, Istio, NGINX).

## Procedure
1. Assess: deploy frequency, change failure rate, time to restore from the last 30 days (GitHub runs via
   `gh run list --json`, Argo CD history, incidents caused by deploys).
2. Pipeline: immutable image tags (SHA), tests before build push, OIDC to AWS, actions pinned by SHA,
   `concurrency` on deploy jobs (`kb/08`).
3. Progressive delivery: convert the Deployment to an Argo Rollouts `Rollout` with canary steps and an
   `AnalysisTemplate` using the service's SLI (error ratio, p99) with minimum traffic guards.
4. Deploy health check: after each step compare canary vs stable error ratio and latency; watch fast-burn SLO
   alert and new Loki error patterns (`grafana.query_loki_patterns`).
5. Test the rollback path in staging: force a failing analysis and confirm automatic abort.
6. Decide on a bad deploy: if SLI degraded within the deploy window, recommend rollback (`argocd app rollback` or
   `kubectl argo rollouts abort`, then revert in Git). These are write actions: show the command and ask.
7. Open PRs for pipeline/rollout changes (ask before pushing).

## Tools
- MCP: GitHub MCP (Actions toolset), `argocd.*`, `grafana.query_prometheus`, `grafana.query_loki_patterns`,
  `kubernetes.*` (read-only).
- CLI: `gh`, `argocd`, `kubectl argo rollouts`.

## Read first
- `kb/08-cicd-and-progressive-delivery.md`; `kb/01` (SLIs for analysis).

## Definition of done
- Canary with automated analysis live for the service; a staged failure aborted automatically; DORA baseline recorded.

## Pitfalls
- Analysis on too little canary traffic; auto-sync re-applying a reverted bad commit; breaking DB migrations in the same deploy.
