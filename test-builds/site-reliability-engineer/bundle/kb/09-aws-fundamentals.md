# AWS fundamentals for SRE

_Last verified: 2026-12-11. Covers JD items: AWS fundamentals (IAM, VPC, load balancers), EC2, RDS Postgres, S3, CloudFront (N, required)._

## What it is and when the role uses it
The platform runs on AWS. The SRE needs to read and change IAM, networking and load balancing safely, debug
connectivity, and know each core service's failure modes and quotas. Pair with `kb/07` (Terraform) and `kb/10` (cost).

## Key concepts
- **IAM**: identity policies + resource policies + SCPs + permission boundaries; explicit deny wins. Roles over
  users; IRSA / EKS Pod Identity for pods; GitHub OIDC for CI.
- **VPC**: subnets per AZ (public with IGW route, private with NAT GW route); security groups (stateful,
  allow-only) vs NACLs (stateless); VPC endpoints (gateway for S3/DynamoDB, interface for others) to avoid NAT costs.
- **Load balancers**: ALB (L7, path/host routing, target groups, health checks), NLB (L4, static IPs, TLS
  passthrough). Metrics: `HTTPCode_Target_5XX_Count`, `HTTPCode_ELB_5XX_Count` (LB itself), `TargetResponseTime`,
  `UnHealthyHostCount`. 502 = target returned garbage/closed; 503 = no healthy targets; 504 = target timeout.
- **EC2**: instance families, Spot (2-min interruption notice), Graviton (arm64, cheaper), EBS gp3.
- **RDS Postgres**: Multi-AZ (sync standby, failover 1 to 2 min), read replicas (async), automated backups + PITR,
  parameter groups, Performance Insights. See `kb/13`.
- **S3**: strong read-after-write consistency; Block Public Access on; versioning + lifecycle; 5xx `SlowDown` on hot prefixes.
- **CloudFront**: edge cache; origin failover groups; cache hit ratio and 5xx rate by origin; invalidations cost after free tier.
- **Service quotas**: per-region limits (ENIs, EIPs, vCPU per instance family) that break scaling silently.

## Procedures and commands
```bash
aws sts get-caller-identity
aws iam simulate-principal-policy --policy-source-arn $ROLE_ARN --action-names s3:GetObject --resource-arns arn:aws:s3:::bucket/key
aws ec2 describe-security-groups --group-ids $SG --query 'SecurityGroups[].IpPermissions'
aws ec2 describe-route-tables --filters Name=vpc-id,Values=$VPC --query 'RouteTables[].Routes'
aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC --query 'Subnets[].[SubnetId,AvailabilityZone,AvailableIpAddressCount]' --output table
aws elbv2 describe-target-health --target-group-arn $TG
aws cloudwatch get-metric-statistics --namespace AWS/ApplicationELB --metric-name HTTPCode_Target_5XX_Count \
  --dimensions Name=LoadBalancer,Value=app/my-alb/abc123 --start-time $(date -u -d '-1 hour' +%FT%TZ) \
  --end-time $(date -u +%FT%TZ) --period 60 --statistics Sum         # GNU date; on macOS use gdate
aws rds describe-db-instances --query 'DBInstances[].[DBInstanceIdentifier,MultiAZ,EngineVersion,DBInstanceStatus]' --output table
aws rds describe-events --source-type db-instance --duration 1440
aws service-quotas list-service-quotas --service-code ec2 --query 'Quotas[?contains(QuotaName,`On-Demand`)].[QuotaName,Value]'
aws cloudfront get-distribution --id $DIST --query 'Distribution.DistributionConfig.Origins'
aws ec2 describe-instance-status --filters Name=event.code,Values=system-reboot,instance-stop   # scheduled events
aws health describe-events --region us-east-1 --filter eventStatusCodes=open     # needs Business/Enterprise support
```
VPC Reachability Analyzer for "why can't A reach B": `aws ec2 create-network-insights-path` then
`start-network-insights-analysis` (billed per analysis; ask first). VPC Flow Logs (to S3/CloudWatch) show
ACCEPT/REJECT per ENI.

## Decision rules
- Least privilege: start from AWS-managed read-only policies for investigation roles; the agent uses a read-only
  profile by default.
- Spread every tier across ≥ 2 AZs (3 for EKS node groups); check subnet free IPs before scaling.
- S3 and DynamoDB traffic from private subnets goes through gateway endpoints (free) rather than NAT (per-GB charge).
- ALB 5xx: split `ELB_5XX` vs `Target_5XX` first; it tells you whether to look at the LB/targets registration or the app.
- RDS major-version upgrades and instance class changes cause downtime unless done via blue/green deployments; schedule them.

## Pitfalls
- Security group changes in the console: drift from Terraform; the next apply reverts them.
- NAT gateway in one AZ only: AZ outage takes out egress for all AZs, and cross-AZ data charges add up.
- Health check path that hits dependencies: one DB blip marks all targets unhealthy → 503 everywhere.
- CloudFront caching error responses (default error caching TTL) prolongs an origin outage.
- Hitting ENI/IP or vCPU quotas during a scale-out at peak; request increases ahead of events.

## Versions and currency
| Component | Current | Checked |
|---|---|---|
| AWS CLI | v2 (verify minor with `aws --version`) | 2026-12-11 |
| AWS MCP | AWS-hosted AWS MCP Server (GA reported May 2026 (verify)); awslabs servers (EKS, CloudWatch, billing-cost-management) | 2026-12-11 |

## Sources
- IAM policy evaluation logic: https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html
- ALB troubleshooting: https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html
- RDS Multi-AZ: https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZ.html
- VPC Reachability Analyzer: https://docs.aws.amazon.com/vpc/latest/reachability/what-is-reachability-analyzer.html
- AWS MCP servers (awslabs): https://github.com/awslabs/mcp
