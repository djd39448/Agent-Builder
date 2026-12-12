# SLOs and error budgets

_Last verified: 2026-12-11. Covers JD items: SLIs, SLOs, error budgets, turning budget burn into prioritized reliability work (N, M, S, G, F)._

## What it is and when the role uses it
SLOs are the contract between the SRE team and service teams: how reliable a service must be, measured from the
user's side. The error budget (1 − SLO) is how much unreliability is allowed in the window. The SRE uses it to
decide when to page, when to freeze risky launches, and which reliability work comes first. Use this file when
defining a new SLO, reviewing budget burn, or writing SLO-based alerts.

## Key concepts
- **SLI**: ratio of good events to valid events, measured as close to the user as possible (load balancer or
  gateway, not the pod). Forms: availability (non-5xx / all), latency (requests under threshold / all),
  freshness (records updated within N min / all), correctness, throughput.
- **SLO**: target for the SLI over a rolling window, e.g. 99.9% of requests succeed over 30 days.
- **Error budget**: `1 − SLO`. 99.9% over 30 days = 0.1% of requests, or 43.2 min of full outage.
- **Burn rate**: how fast the budget is spent relative to plan. `burn = error_ratio / (1 − SLO)`. Burn 1 spends
  exactly the budget in the window; burn 14.4 spends 2% of a 30-day budget in 1 hour.
- **Budget remaining**: `1 − (bad_events / (total_events × (1 − SLO)))`. Negative means overspent.
- **Multiwindow, multi-burn-rate alert**: fire when burn exceeds a threshold over a long window AND a short window
  (1/12 of the long one), so alerts start fast and stop fast once the problem is over.
- **Error budget policy**: written agreement on what happens when the budget is spent (feature freeze except
  reliability fixes, postmortem required, etc.). Without one, SLOs are just dashboards.
- **SLA**: external contract with penalties; always looser than the internal SLO.

## Procedures and commands
Downtime allowed per target (30-day window): 99% = 7.2 h · 99.5% = 3.6 h · 99.9% = 43.2 min · 99.95% = 21.6 min ·
99.99% = 4.32 min.

Availability SLI from ingress metrics (PromQL):
```promql
# error ratio over 5m for one service (recording rule input)
sum(rate(http_requests_total{job="tracking-api",code=~"5.."}[5m]))
/
sum(rate(http_requests_total{job="tracking-api"}[5m]))
```
Latency SLI from a histogram (share of requests under 300 ms):
```promql
sum(rate(http_request_duration_seconds_bucket{job="tracking-api",le="0.3"}[5m]))
/
sum(rate(http_request_duration_seconds_count{job="tracking-api"}[5m]))
```
The `le` value must be an existing bucket boundary. Choose buckets with the threshold as a boundary.

Recommended alert set (SRE Workbook ch. 5, for a 30-day SLO):

| Severity | Long window | Short window | Burn rate | Budget spent when it fires |
|---|---|---|---|---|
| Page | 1h | 5m | 14.4 | 2% |
| Page | 6h | 30m | 6 | 5% |
| Ticket | 3d | 6h | 1 | 10% |

Burn threshold = `budget_fraction × window_hours_of_SLO / long_window_hours` (0.02 × 720 / 1 = 14.4).

Generate the recording and alert rules with the bundle tool instead of hand-writing them:
```bash
srek slo rules slos.yaml -o rules/slo-tracking-api.yaml   # writes Prometheus rule groups
promtool check rules rules/slo-tracking-api.yaml
srek slo budget --slo 99.9 --good 9_993_100 --total 10_000_000 --json
srek slo report slos.yaml --prom-url "$PROM_URL" --json   # live budget status per SLO
```
`slos.yaml` format (see `mcp/sre-kit/README.md`):
```yaml
slos:
  - name: tracking-api-availability
    service: tracking-api
    objective: 99.9          # percent
    window: 30d
    good: sum(rate(http_requests_total{job="tracking-api",code!~"5.."}[{{window}}]))
    total: sum(rate(http_requests_total{job="tracking-api"}[{{window}}]))
    runbook_url: https://runbooks.example.com/tracking-api/slo
```
Alternatives: Sloth (`sloth generate -i slo.yaml`) and Pyrra (Kubernetes CRDs with a UI) generate similar rules.
Grafana Cloud and Datadog have native SLO objects.

Turning burn into work (monthly review):
1. List SLOs with remaining budget < 25% or burn > 1 over the last 7 days.
2. For each, list the incidents and deploys that spent budget (postmortems, `kb/04`).
3. Rank fixes by budget minutes recovered per engineer-week; put the top items in the service team's next sprint.
4. Apply the error budget policy where the budget is gone; record the decision.

## Decision rules
- If a service has no user-facing SLI yet, start with availability + latency at the edge (ALB/ingress), because
  they cover most user pain and need no code changes.
- Prefer request-based SLIs over time-based ("minutes up"), because they weight busy periods correctly.
- Set the first SLO slightly below current performance (from 4 weeks of data), then tighten. An SLO you miss on
  day one gets ignored.
- If an SLO burns budget faster than the team can respond, raise the alert threshold only after checking that the
  SLI measures user pain; otherwise fix the service.
- Low-traffic services (< ~1 req/s): a few errors swing the ratio. Use longer windows, synthetic probes to add
  traffic, or group services into one SLO.
- Never page on an SLO without a runbook link and an owner.

## Pitfalls
- Measuring at the pod: misses load-balancer, DNS and network failures. Measure at the edge or with probes.
- Counting 4xx as errors: client errors are usually not budget spend, except 429s and auth outages you caused.
- `rate()` over a window shorter than 4× the scrape interval returns gaps; use ≥ 2m for 30 s scrapes.
- 100% targets: there is no budget, so every deploy is a risk. Nothing user-facing needs 100%.
- Budget dashboards with no policy: nothing changes when the budget runs out. Get the policy signed by the
  service owner and the product lead.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| Prometheus | 3.16.0 (regular, 2026-11-05); 3.13.x LTS | 2026-12-11 |
| Sloth | (verify) | 2026-12-11 |
| Pyrra | (verify) | 2026-12-11 |

## Sources
- SRE Workbook, Alerting on SLOs: https://sre.google/workbook/alerting-on-slos/
- SRE Workbook, Implementing SLOs: https://sre.google/workbook/implementing-slos/
- SRE Book, Service Level Objectives: https://sre.google/sre-book/service-level-objectives/
- Grafana, multi-window multi-burn-rate alerts: https://grafana.com/blog/how-to-implement-multi-window-multi-burn-rate-alerts-with-grafana-cloud/
- Prometheus releases: https://github.com/prometheus/prometheus/releases
