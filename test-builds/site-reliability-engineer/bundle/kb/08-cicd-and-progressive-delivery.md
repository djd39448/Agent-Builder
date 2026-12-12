# CI/CD and progressive delivery (GitHub Actions, Argo CD, Argo Rollouts)

_Last verified: 2026-12-11. Covers JD items: improve CI/CD so teams deploy safely many times a day, GitHub Actions, Argo CD (or Flux) GitOps, progressive delivery, automated rollbacks, deploy health checks (N, S, G)._

## What it is and when the role uses it
Most incidents start with a change. The SRE makes deploys small, observable and reversible: CI builds and tests
an immutable image, GitOps (Argo CD) syncs the desired state, and progressive delivery (Argo Rollouts canaries)
checks SLO metrics before shifting more traffic, rolling back automatically when they degrade.

## Key concepts
- **GitOps**: Git is the source of truth; Argo CD reconciles the cluster to it. Rollback = revert the commit (or
  Argo CD history rollback, which disables auto-sync until re-enabled).
- **Argo CD Application**: source (repo, path/chart, revision) + destination; `syncPolicy.automated` with `prune`
  and `selfHeal`; health status (Healthy/Progressing/Degraded) and sync status (Synced/OutOfSync).
- **Sync waves / hooks**: ordering (`argocd.argoproj.io/sync-wave`), `PreSync` jobs for migrations.
- **Argo Rollouts**: `Rollout` CRD replacing a Deployment; canary steps (`setWeight`, `pause`, `analysis`) or
  blue-green; `AnalysisTemplate` queries Prometheus and fails the rollout on bad metrics → automatic abort.
- **DORA metrics**: deploy frequency, lead time, change failure rate, time to restore.
- **GitHub Actions OIDC**: workflows assume AWS IAM roles via `id-token: write`, no long-lived keys.

## Procedures and commands
Canary with automated analysis:
```yaml
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata: { name: tracking-api }
spec:
  strategy:
    canary:
      canaryService: tracking-api-canary
      stableService: tracking-api-stable
      trafficRouting: { alb: { ingress: tracking-api, servicePort: 80 } }   # or istio/nginx/SMI
      analysis:
        templates: [{ templateName: success-rate }]
        startingStep: 1
        args: [{ name: service, value: tracking-api-canary }]
      steps:
        - setWeight: 5
        - pause: { duration: 5m }
        - setWeight: 25
        - pause: { duration: 10m }
        - setWeight: 50
        - pause: { duration: 10m }
---
apiVersion: argoproj.io/v1alpha1
kind: AnalysisTemplate
metadata: { name: success-rate }
spec:
  args: [{ name: service }]
  metrics:
    - name: success-rate
      interval: 1m
      failureLimit: 2
      successCondition: result[0] >= 0.995
      provider:
        prometheus:
          address: http://prometheus-operated.monitoring:9090
          query: |
            sum(rate(http_requests_total{service="{{args.service}}",code!~"5.."}[2m]))
            / sum(rate(http_requests_total{service="{{args.service}}"}[2m]))
```
CLI:
```bash
kubectl argo rollouts get rollout tracking-api -n tracking --watch
kubectl argo rollouts abort tracking-api -n tracking        # back to stable (ask first in prod)
kubectl argo rollouts promote tracking-api -n tracking
argocd app list; argocd app get tracking-api --refresh
argocd app diff tracking-api; argocd app history tracking-api
argocd app sync tracking-api --dry-run                     # real sync/rollback: ask first
argocd app rollback tracking-api <HISTORY_ID>
```
GitHub Actions essentials:
```yaml
permissions: { contents: read, id-token: write }
concurrency: { group: deploy-${{ github.ref }}, cancel-in-progress: false }
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4                 # pin third-party actions to a commit SHA
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: arn:aws:iam::123456789012:role/gha-ecr-push, aws-region: us-east-1 }
      - run: make test
      - run: docker build -t $ECR/tracking-api:${{ github.sha }} . && docker push $ECR/tracking-api:${{ github.sha }}
      - run: ./scripts/bump-image-tag.sh tracking-api ${{ github.sha }}   # PR/commit to the GitOps repo
```
```bash
gh run list --workflow deploy.yml --limit 20 --json conclusion,createdAt,headSha
gh run view $RUN_ID --log-failed
```
Deploy health check after every rollout: SLO burn (fast window) normal, error ratio and p99 of new vs old
ReplicaSet, restarts = 0, no new error log patterns (`query_loki_patterns`). Add Grafana annotations for deploys
so dashboards show change markers.

## Decision rules
- Every service with an SLO deploys through a canary with an AnalysisTemplate tied to its SLI; manual eyeballing
  doesn't scale to many deploys a day.
- Prefer rolling back over fixing forward during an incident; fix forward only when rollback is impossible
  (irreversible migration) and say so in the incident channel.
- DB migrations: expand-contract (add columns, dual write, backfill, switch reads, remove later); never a breaking
  migration in the same deploy as the code that needs it.
- Image tags immutable (git SHA); never deploy `latest`.
- Freeze or slow deploys when the error budget is exhausted (per the error budget policy, `kb/01`).

## Pitfalls
- Analysis on too little traffic at 5% weight → no data → `inconclusive` or false pass; set `count`/`inconclusiveLimit` and minimum request thresholds.
- Argo CD auto-sync re-applying a bad commit after a manual rollback; revert in Git.
- Long-lived AWS keys in GitHub secrets; use OIDC roles scoped per repo/branch.
- Third-party actions pinned by tag can change under you; pin by SHA.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| Argo CD | 3.6.x (3.6.4, 2026-12-02); 3.7 scheduled 2026-12-15 | 2026-12-11 |
| Argo Rollouts | (verify) | 2026-12-11 |
| argocd-mcp (argoproj-labs/mcp-for-argocd) | v0.9.0 per an Oct 2026 guide (verify) | 2026-12-11 |
| GitHub MCP server (official, remote) | GA; Actions toolset at `/mcp/x/actions` | 2026-12-11 |

## Sources
- Argo CD releases and cadence: https://argo-cd.readthedocs.io/en/stable/developer-guide/release-process-and-cadence/
- Argo CD endoflife: https://endoflife.date/argo-cd
- Argo Rollouts canary + analysis: https://argo-rollouts.readthedocs.io/en/stable/features/analysis/
- GitHub Actions OIDC with AWS: https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services
- Argo CD MCP: https://github.com/argoproj-labs/mcp-for-argocd
- GitHub MCP toolsets: https://docs.github.com/en/copilot/how-tos/provide-context/use-mcp-in-your-ide/configure-toolsets
