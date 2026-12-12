# Logs, traces and dashboards (Grafana, Loki, OpenTelemetry, Tempo)

_Last verified: 2026-12-11. Covers JD items: Grafana, Loki, OpenTelemetry tracing, distributed tracing experience, Tempo, Datadog/New Relic (Edge)._

## What it is and when the role uses it
Metrics say something is wrong; logs and traces say where and why. The SRE runs the stack (Grafana, Loki, Tempo
or another trace backend, the OpenTelemetry Collector), sets instrumentation standards for Go and Python services,
and builds the dashboards on-call uses at 3 a.m.

## Key concepts
- **OpenTelemetry (OTel)**: vendor-neutral APIs/SDKs + OTLP protocol + Collector. Signals: traces, metrics, logs.
- **Collector pipeline**: `receivers → processors → exporters`. Run as DaemonSet (agent, node-local) and/or
  Deployment (gateway). Grafana Alloy is Grafana's Collector distribution.
- **Span / trace / context propagation**: W3C `traceparent` header carries trace id across services.
- **Sampling**: head (decide at start, cheap) vs tail (decide after the trace completes, in a gateway Collector
  with `tail_sampling` processor; keeps errors and slow traces).
- **Resource attributes**: `service.name`, `service.version`, `deployment.environment.name`, `k8s.*` (added by the
  `k8sattributes` processor). `service.name` is mandatory in practice.
- **Exemplars**: trace ids attached to histogram samples, so you click from a latency spike to a trace.
- **Loki**: indexes only labels, not log content. Few, low-cardinality labels (`namespace`, `app`, `level`);
  filter content with LogQL line filters.
- **RED / USE**: dashboards for services (Rate, Errors, Duration) and resources (Utilization, Saturation, Errors).

## Procedures and commands
LogQL:
```logql
{namespace="tracking", app="tracking-api"} |= "error" != "healthz"
{app="tracking-api"} | json | status >= 500 | line_format "{{.trace_id}} {{.path}}"
sum by (app) (rate({namespace="tracking"} |= "panic" [5m]))            # log-based metric
topk(5, sum by (path) (count_over_time({app="tracking-api"} | json | status="500" [15m])))
```
logcli (CLI for Loki):
```bash
logcli query '{app="tracking-api"} |= "timeout"' --since=1h --limit=200 --addr=$LOKI_ADDR
logcli series '{namespace="tracking"}' --analyze-labels      # find label cardinality problems
```
TraceQL (Tempo):
```traceql
{ resource.service.name = "tracking-api" && status = error }
{ span.http.route = "/v1/shipments/{id}" && duration > 500ms }
```
Collector gateway config (core of it):
```yaml
receivers:
  otlp: { protocols: { grpc: { endpoint: 0.0.0.0:4317 }, http: { endpoint: 0.0.0.0:4318 } } }
processors:
  memory_limiter: { check_interval: 1s, limit_percentage: 80, spike_limit_percentage: 20 }
  k8sattributes: {}
  tail_sampling:
    decision_wait: 10s
    policies:
      - { name: errors, type: status_code, status_code: { status_codes: [ERROR] } }
      - { name: slow, type: latency, latency: { threshold_ms: 500 } }
      - { name: sample, type: probabilistic, probabilistic: { sampling_percentage: 10 } }
  batch: {}
exporters:
  otlp/tempo: { endpoint: tempo-distributor:4317, tls: { insecure: true } }
service:
  pipelines:
    traces: { receivers: [otlp], processors: [memory_limiter, k8sattributes, tail_sampling, batch], exporters: [otlp/tempo] }
```
`memory_limiter` first, `batch` last. Validate with `otelcol-contrib validate --config=config.yaml`.

Instrumenting services:
- Go: `go.opentelemetry.io/otel` SDK + `otelhttp.NewHandler(mux, "server")` + `otelgrpc` stats handlers.
- Python: zero-code `pip install opentelemetry-distro opentelemetry-exporter-otlp && opentelemetry-bootstrap -a install`,
  then `opentelemetry-instrument python app.py`. Or the OTel Operator `Instrumentation` CR with pod annotation
  `instrumentation.opentelemetry.io/inject-python: "true"`.
- Env: `OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-agent:4317`, `OTEL_TRACES_SAMPLER=parentbased_traceidratio`, `OTEL_TRACES_SAMPLER_ARG=0.1`.
- Logs: write JSON with `trace_id` and `span_id` fields so Loki ↔ Tempo links work (Grafana derived fields).

Dashboards as code: keep JSON in Git and provision via Grafana provisioning, the Grafana Terraform provider
(`grafana_dashboard`), or Grafana Git Sync (GA in Grafana 13). Through MCP: `mcp-grafana` tools
(`search_dashboards`, `get_dashboard_by_uid`, `update_dashboard`, `query_prometheus`, `query_loki_logs`).

Service dashboard layout (top to bottom): SLO status and budget → RED for the service → per-dependency RED → saturation
(CPU throttle, memory vs limit, pool usage) → deploy annotations → links to logs and traces.

## Decision rules
- Prefer OTel SDKs/auto-instrumentation over vendor agents, so backends (Tempo, Datadog, New Relic) can change
  without touching code.
- Tail sampling in a gateway if you need all errors; head sampling alone loses most rare failures.
- If a Loki label would exceed ~100 values per stream selector, make it a parsed field (`| json`) instead.
- One dashboard per service with the same layout; on-call should not learn a new layout during an incident.
- Datadog or New Relic shops: same principles; their MCP servers (Datadog remote MCP, New Relic MCP in preview)
  replace mcp-grafana for queries.

## Pitfalls
- Missing `service.name` → traces show `unknown_service`.
- Broken propagation at proxies/queues (no `traceparent` forwarding) → traces split in two.
- Collector without `memory_limiter` OOMs under bursts and drops everything.
- High-cardinality Loki labels (pod uid, request id) → stream explosion, slow queries, ingestion limits.
- Dashboards with 40 panels nobody reads; prefer few panels tied to SLOs.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| Grafana | 13.x (13.0 launched 2026-04-21; 13.1 listed) (verify patch) | 2026-12-11 |
| Loki | 3.7.x (3.7 released 2026-04) (verify patch) | 2026-12-11 |
| OpenTelemetry Collector (contrib) | (verify) — monthly-ish v0.x releases | 2026-12-11 |
| mcp-grafana | (verify) — official, grafana/mcp-grafana | 2026-12-11 |

## Sources
- OpenTelemetry Collector configuration: https://opentelemetry.io/docs/collector/configuration/
- Tail sampling processor: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor
- Python zero-code instrumentation: https://opentelemetry.io/docs/zero-code/python/
- LogQL: https://grafana.com/docs/loki/latest/query/
- Loki 3.7 release notes: https://grafana.com/docs/loki/latest/release-notes/v3-7/
- Grafana 13 launch: https://grafana.com/press/2026/04/21/grafana-labs-launches-grafana-13-at-grafanacon-2026-makes-open-observability-easier-to-run-at-scale/
- mcp-grafana: https://github.com/grafana/mcp-grafana
