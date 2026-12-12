# TrackingApiErrorBudgetBurnFast
## What it means
tracking-api is failing requests fast enough to spend 2% of its 30-day budget in an hour. Carriers see errors.
## Diagnose
1. Open https://grafana.example.com/d/tracking-api and check the error ratio panel. Expected: under 0.1%.
2. Recent deploys:
```bash
argocd app history tracking-api | tail -5
```
## Mitigate
- If a deploy in the last 2 h: `kubectl argo rollouts abort tracking-api -n tracking`
## Escalate
Page the tracking team secondary if not mitigated in 30 minutes.
