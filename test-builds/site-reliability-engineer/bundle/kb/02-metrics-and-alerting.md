# Metrics and alerting (Prometheus, PromQL, Alertmanager)

_Last verified: 2026-12-11. Covers JD items: Prometheus, alert design that pages on symptoms not causes, Alertmanager, long-term metrics backends (Mimir, VictoriaMetrics), cardinality control._

## What it is and when the role uses it
Prometheus scrapes metrics, evaluates recording and alerting rules, and sends alerts to Alertmanager, which groups,
silences and routes them (to PagerDuty for pages, Slack for tickets). The SRE owns the rules, the routing, and the
noise level of the pager. On EKS this is usually kube-prometheus-stack (Prometheus Operator) with `ServiceMonitor`
and `PrometheusRule` CRDs.

## Key concepts
- **Counter / gauge / histogram / summary**: counters only go up (use `rate()`); gauges go up and down; histograms
  have `_bucket{le=…}`, `_sum`, `_count` and aggregate across pods; summaries do not aggregate.
- **Native histograms**: sparse exponential buckets; stable in Prometheus 3.x but must be enabled per scrape
  (`scrape_native_histograms` / feature flag depending on version (verify)).
- **Recording rule**: precomputed query (`level:metric:operation` naming, e.g. `job:http_requests:rate5m`).
- **Symptom vs cause alert**: symptom = users are hurt (error ratio, latency SLO burn, queue age). Cause = CPU 90%,
  pod restarted. Page on symptoms; send causes to dashboards or tickets.
- **`for:`** duration the condition must hold before firing; **`keep_firing_for:`** stops flapping on recovery.
- **Cardinality**: number of unique label sets. Unbounded labels (user id, URL path, request id) blow up memory.
- **Inhibition**: suppress child alerts while a parent fires (e.g. cluster-down inhibits per-service alerts).
- **Long-term storage**: Mimir, Thanos, VictoriaMetrics via `remote_write` for retention and global queries.

## Procedures and commands
Core PromQL patterns:
```promql
sum by (job) (rate(http_requests_total{code=~"5.."}[5m])) / sum by (job) (rate(http_requests_total[5m]))
histogram_quantile(0.99, sum by (le, job) (rate(http_request_duration_seconds_bucket[5m])))
# saturation: CPU throttling per container
sum by (namespace, pod) (rate(container_cpu_cfs_throttled_periods_total[5m]))
  / sum by (namespace, pod) (rate(container_cpu_cfs_periods_total[5m]))
# memory near limit
max by (namespace, pod, container) (container_memory_working_set_bytes / on(namespace,pod,container) group_left
  kube_pod_container_resource_limits{resource="memory"})
# predict disk full in 4h
predict_linear(node_filesystem_avail_bytes{fstype!~"tmpfs"}[6h], 4*3600) < 0
# top cardinality offenders
topk(10, count by (__name__) ({__name__=~".+"}))
```
A good paging rule:
```yaml
groups:
- name: tracking-api.slo
  rules:
  - alert: TrackingApiErrorBudgetBurnFast
    expr: |
      slo:sli_error:ratio_rate1h{slo="tracking-api-availability"} > (14.4 * 0.001)
      and
      slo:sli_error:ratio_rate5m{slo="tracking-api-availability"} > (14.4 * 0.001)
    for: 2m
    labels: { severity: page, team: tracking }
    annotations:
      summary: "tracking-api is burning its 30d error budget 14.4x too fast"
      description: "Error ratio {{ $value | humanizePercentage }} over 1h."
      runbook_url: "https://runbooks.example.com/tracking-api/slo"
      dashboard: "https://grafana.example.com/d/tracking-api"
```
Validate and unit-test rules before merging:
```bash
promtool check rules rules/*.yaml
promtool test rules tests/*.test.yaml        # alert_rule_test / promql_expr_test cases
srek alerts lint rules/ --json               # bundle tool: paging hygiene (severity, runbook, for:, symptom)
amtool check-config alertmanager.yaml
amtool config routes test --config.file=alertmanager.yaml severity=page team=tracking
amtool silence add alertname=TrackingApiErrorBudgetBurnFast --duration=2h --comment="INC-123 mitigation" \
  --alertmanager.url=$AM_URL    # outward-facing: ask first
```
Alertmanager routing skeleton:
```yaml
route:
  receiver: slack-default
  group_by: [alertname, team]
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - matchers: [severity="page"]
      receiver: pagerduty
receivers:
  - name: pagerduty
    pagerduty_configs:
      - routing_key_file: /etc/alertmanager/secrets/pd-routing-key   # Events API v2 integration key
  - name: slack-default
    slack_configs: [{ api_url_file: /etc/alertmanager/secrets/slack-url, channel: "#alerts" }]
inhibit_rules:
  - source_matchers: [alertname="KubeClusterUnreachable"]
    target_matchers: [severity="page"]
    equal: [cluster]
```
Prometheus HTTP API (for scripts): `GET $PROM_URL/api/v1/query?query=…`, `GET /api/v1/query_range?query=…&start=…&end=…&step=60`,
`GET /api/v1/rules`, `GET /api/v1/alerts`, `GET /api/v1/status/tsdb` (cardinality stats).

## Decision rules
- Page only if a human must act within minutes AND users are affected or will be soon. Everything else is a
  ticket or a dashboard.
- Every paging alert has `severity`, `team`, `summary`, `runbook_url`, and a `for:` (≥ 1m) or a two-window guard.
- Prefer SLO burn-rate alerts over static thresholds on error rate; they adapt to the SLO and cut noise.
- Keep cause alerts that predict user pain with long lead time (disk full in 4h, cert expiring in 14d) as
  tickets, not pages.
- If alerts > ~2 pages per on-call shift on average, run an alert review (`skills/alert-design-review`).
- Drop or relabel high-cardinality labels at scrape time (`metric_relabel_configs`) rather than querying around them.

## Pitfalls
- `rate()` on a gauge, or `sum()` before `rate()`: wrong numbers that look plausible.
- `histogram_quantile` without `le` in the `by` clause returns NaN.
- Alerts with no data: when the target is down, `expr` returns nothing and the alert never fires. Add `up == 0`
  / `absent()` alerts for critical jobs.
- Alerts that page on pod restarts or CPU: wake people for things Kubernetes already fixes.
- Silences without expiry or comment hide the next real incident.
- Alertmanager HA peers not meshed: duplicate pages.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| Prometheus | 3.16.0 (2026-11-05); LTS 3.13.x (3.13.5, 2026-10-21) | 2026-12-11 |
| Alertmanager | 0.33.1 (verify) | 2026-12-11 |
| kube-prometheus-stack chart | (verify) | 2026-12-11 |

## Sources
- Prometheus docs, alerting rules: https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/
- Rule unit tests: https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/
- Rob Ewaschuk, My Philosophy on Alerting: https://docs.google.com/document/d/199PqyG3UsyXlwieHaqbGiWVa8eMWi8zzAn0YfcApr8Q
- Alertmanager configuration: https://prometheus.io/docs/alerting/latest/configuration/
- Prometheus endoflife: https://endoflife.date/prometheus
