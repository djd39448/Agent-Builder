# Capacity planning and cost

_Last verified: 2026-12-11. Covers JD items: capacity planning and cost reviews for AWS (EC2, RDS Postgres, S3, CloudFront), autoscaling, cost optimization / FinOps (N, S, G, F); Kubecost (Edge)._

## What it is and when the role uses it
Keep enough headroom to meet SLOs through peaks and failures, without paying for idle capacity. The SRE forecasts
demand, sets scaling policies and headroom targets, and runs a monthly cost review with service owners.

## Key concepts
- **Headroom**: capacity left at peak. Plan for N+1 (lose one AZ or node group and still meet SLO): with 3 AZs,
  peak utilization ≤ ~66% of total.
- **Saturation point**: load where latency SLO breaks, found by load test, not by CPU%. Capacity = that load × safety factor.
- **Forecast**: fit trend (and seasonality) to a demand metric (RPS, shipments/day), project to the planning horizon,
  convert to resources via measured per-unit cost (e.g. cores per 1k RPS).
- **Unit cost**: $ per business unit (per shipment tracked, per carrier). The number to report, because absolute spend grows with the business.
- **Purchase options**: On-Demand, Savings Plans (Compute SP flexible across EC2/Fargate/Lambda), Reserved
  Instances (RDS), Spot (interruptible, good for stateless and batch).
- **Rightsizing**: requests vs actual usage in Kubernetes; instance class vs CPU/memory on RDS/EC2.
- **Cost allocation**: tags (`team`, `service`, `env`) activated as cost allocation tags; Kubernetes cost by
  namespace via Kubecost/OpenCost or split cost allocation data for EKS in CUR.

## Procedures and commands
Forecasting with the bundle tool:
```bash
# from Prometheus: daily peak RPS for 90 days, forecast when it hits the tested capacity of 12k RPS
srek capacity forecast --prom-url "$PROM_URL" \
  --query 'max_over_time(sum(rate(http_requests_total{job="tracking-api"}[5m]))[1d:5m])' \
  --days 90 --step 1d --threshold 12000 --json
srek capacity forecast --csv usage.csv --threshold 0.8 --json      # csv: timestamp,value
```
Kubernetes rightsizing queries:
```promql
# requested vs used CPU per namespace (cores)
sum by (namespace) (kube_pod_container_resource_requests{resource="cpu"})
sum by (namespace) (rate(container_cpu_usage_seconds_total{container!=""}[1h]))
# p95 memory use per container over 7d vs request
quantile_over_time(0.95, container_memory_working_set_bytes{container!=""}[7d])
```
AWS cost (Cost Explorer API calls are billed at about $0.01 each; batch them):
```bash
aws ce get-cost-and-usage --time-period Start=2026-11-01,End=2026-12-01 --granularity MONTHLY \
  --metrics UnblendedCost --group-by Type=DIMENSION,Key=SERVICE
aws ce get-cost-and-usage --time-period Start=2026-11-01,End=2026-12-01 --granularity DAILY \
  --metrics UnblendedCost --filter '{"Dimensions":{"Key":"SERVICE","Values":["Amazon Relational Database Service"]}}' \
  --group-by Type=DIMENSION,Key=USAGE_TYPE
aws ce get-savings-plans-utilization --time-period Start=2026-11-01,End=2026-12-01
aws compute-optimizer get-ec2-instance-recommendations --max-results 50
aws ce get-anomalies --date-interval StartDate=2026-11-01,EndDate=2026-12-01
```
Or via MCP: `awslabs.billing-cost-management-mcp-server` (Cost Explorer, Budgets, Compute Optimizer, Savings Plans, anomalies).

Monthly cost review agenda: total and unit cost trend → top 10 movers by service and usage type → anomalies →
idle/underused (unattached EBS, old snapshots, idle load balancers, low-CPU RDS, oversized requests) →
commitments coverage/utilization → data transfer (NAT, cross-AZ, CloudFront egress) → actions with owners and $ estimates.

Usual savings, in order of effort: delete idle resources; S3 lifecycle to IA/Glacier and expire old versions;
gp2 → gp3; Graviton instance families; rightsize requests (cluster shrinks via Karpenter consolidation); Spot for
stateless node pools; Savings Plans for the steady baseline (cover ~70 to 80% of it); VPC endpoints to cut NAT.

## Decision rules
- Plan capacity against the SLO (latency at peak), not against CPU%.
- Don't buy commitments for spend you plan to rightsize next month; rightsize first, then commit.
- Spot only for workloads that tolerate 2-minute interruption and have PDBs and multiple instance types.
- Every cost action states the SLO risk; never cut redundancy (Multi-AZ, replicas) to save money without the service owner's sign-off.
- Forecast horizon ≥ lead time to add capacity (quota increases, RI purchase, DB resize) + one month.

## Pitfalls
- Linear forecasts across seasonal peaks (end of quarter, holidays for freight): use peak-of-period values and compare year over year.
- Rightsizing on averages; use p95/p99 usage over at least 7 days including peaks.
- Untagged resources make cost allocation guesswork; enforce tags in Terraform (`default_tags`) and SCP/tag policies.
- Cross-AZ traffic charges from chatty services spread across AZs; check before enabling topology spread everywhere.

## Versions and currency
| Component | Current | Checked |
|---|---|---|
| awslabs billing-cost-management MCP server (replaces cost-explorer server) | (verify) | 2026-12-11 |
| OpenCost / Kubecost | (verify) | 2026-12-11 |

## Sources
- SRE Book, Software Engineering in SRE (capacity planning): https://sre.google/sre-book/software-engineering-in-sre/
- AWS Cost Explorer API pricing and CLI: https://docs.aws.amazon.com/cli/latest/reference/ce/
- AWS Billing and Cost Management MCP server: https://aws.amazon.com/blogs/aws-cloud-financial-management/aws-announces-billing-and-cost-management-mcp-server
- EKS cost optimization best practices: https://docs.aws.amazon.com/eks/latest/best-practices/cost-opt.html
- FinOps Foundation framework: https://www.finops.org/framework/
