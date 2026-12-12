---
name: observability-instrumentation
description: Use when a service needs metrics, logs or tracing added, when building or fixing a Grafana dashboard, or when asked to find something in logs or traces.
---

# Instrument services and build dashboards

## Inputs
- Service repo and language (Go or Python), deployment manifests, Collector endpoint, Grafana folder.

## Procedure
1. Check what exists: `grafana.search_dashboards` for the service; `grafana.list_prometheus_metric_names` with
   the job; `grafana.query_loki_logs` for a sample of its logs; trace search in Tempo.
2. Metrics: RED histograms on every inbound endpoint (`http_request_duration_seconds` with buckets including the
   SLO threshold), outbound dependency calls, saturation (pool usage, queue depth). Avoid unbounded labels.
3. Traces: OTel SDK or auto-instrumentation (`kb/03`); set `OTEL_SERVICE_NAME`, resource attributes; check
   `traceparent` propagation through proxies and queues.
4. Logs: JSON with `level`, `msg`, `trace_id`, `span_id`; keep Loki labels to namespace/app/level.
5. Dashboard: standard layout (SLO status → RED → dependencies → saturation → deploy annotations → links). Keep it
   as JSON in Git; apply via provisioning or `grafana.update_dashboard` (ask before changing shared dashboards).
6. Verify end to end: generate traffic in staging, follow a request from a metric exemplar to its trace and logs.

## Tools
- MCP: `grafana.search_dashboards`, `get_dashboard_by_uid`, `update_dashboard`, `query_prometheus`,
  `query_loki_logs`, `query_loki_patterns`; `kubernetes.*` (read-only) to inspect pods/env.
- CLI: `otelcol-contrib validate --config=…`, `logcli`.

## Read first
- `kb/03-logs-traces-dashboards.md`; `kb/02` (metric types, cardinality).

## Definition of done
- Service shows RED metrics, traces with correct `service.name`, logs linked to traces; dashboard in Git.

## Pitfalls
- High-cardinality labels (user id, raw URL) in metrics or Loki; missing `memory_limiter` in Collectors.
