---
name: capacity-cost-review
description: Use when asked for a capacity plan or forecast, whether we have enough headroom for peak, or for a monthly AWS cost review, rightsizing or savings recommendations.
---

# Capacity planning and cost review

## Inputs
- Services/clusters in scope; demand metric (RPS, shipments/day); tested capacity limit (load test) or SLO
  latency limit; AWS account(s) and cost allocation tags; planning horizon.

## Procedure
1. Demand: `srek capacity forecast --prom-url $PROM_URL --query '<daily peak demand>' --days 90 --threshold
   <capacity> --json`. Check R²/confidence; compare with the same period last year for seasonality.
2. Headroom: confirm N+1 (zone loss) at forecast peak (`kb/10`). Check quotas (`aws service-quotas`), subnet IPs,
   RDS instance limits, node group max sizes.
3. Rightsizing: requests vs p95 usage per namespace/workload (queries in `kb/10`); RDS/EC2 utilisation;
   Compute Optimizer recommendations.
4. Cost: via `aws-billing` MCP or `aws ce` (each Cost Explorer call is billed about $0.01; batch queries and
   tell the person how many calls you will make). Top movers by service and usage type, anomalies, commitments
   utilisation/coverage, data transfer.
5. Write the report: unit cost trend, forecast and date capacity runs out, actions with $ impact, SLO risk and
   owner. Never recommend removing redundancy without the owner's sign-off.

## Tools
- MCP: `sre-kit.capacity_forecast`; `aws-billing.*`; `grafana.query_prometheus`.
- CLI: `aws ce`, `aws compute-optimizer`, `aws service-quotas`, `kubectl top`.

## Read first
- `kb/10-capacity-and-cost.md`; `kb/09` (AWS services); `kb/05` (requests/limits).

## Definition of done
- Report with forecast (date, confidence), headroom status, ranked savings with $ and risk, owners and dates.

## Pitfalls
- Forecasting through a seasonal peak with a straight line; rightsizing on averages; committing before rightsizing.
