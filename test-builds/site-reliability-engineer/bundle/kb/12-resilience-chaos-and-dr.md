# Resilience: game days, chaos experiments and disaster recovery

_Last verified: 2026-12-11. Covers JD items: run game days and chaos experiments to test failover and recovery (N); backup/restore drills (N, preferred)._

## What it is and when the role uses it
Failover paths that are never exercised don't work when needed. The SRE runs planned experiments (inject a
failure on purpose, with a hypothesis and an abort plan) and game days (a team practices responding to a
scenario), then fixes what broke and updates runbooks.

## Key concepts
- **Steady-state hypothesis**: measurable normal (SLI within SLO). "If we kill one AZ's nodes, the tracking-api
  availability SLI stays ≥ 99.9% and p99 < 300 ms."
- **Blast radius**: start small (one pod, one service, staging), grow only after passing.
- **Abort conditions**: SLO burn above a threshold, error ratio, manual stop; defined and automated before starting.
- **RTO / RPO**: max time to restore / max data loss window. Drills measure the real numbers.
- **Tools**: Chaos Mesh and LitmusChaos (Kubernetes CRDs: PodChaos, NetworkChaos, StressChaos, DNSChaos);
  AWS Fault Injection Service (FIS) for AWS-level faults (EC2 stop/terminate, AZ power interruption scenario,
  RDS failover, EKS node group termination, network disruption) with CloudWatch-alarm stop conditions.

## Procedures and commands
Experiment plan (write before running; template in `skills/game-day`):
hypothesis · scope and blast radius · injected fault · steady-state SLIs and dashboards · abort conditions and
how to abort · who approves · who is on point · comms (announce in #eng, tell on-call) · rollback · results.

Chaos Mesh examples:
```yaml
apiVersion: chaos-mesh.org/v1alpha1
kind: PodChaos
metadata: { name: kill-one-tracking-pod, namespace: tracking }
spec:
  action: pod-kill
  mode: one
  selector: { namespaces: [tracking], labelSelectors: { app: tracking-api } }
---
apiVersion: chaos-mesh.org/v1alpha1
kind: NetworkChaos
metadata: { name: db-latency, namespace: tracking }
spec:
  action: delay
  mode: all
  selector: { namespaces: [tracking], labelSelectors: { app: tracking-api } }
  delay: { latency: "200ms", jitter: "50ms" }
  direction: to
  target: { mode: all, selector: { namespaces: [tracking], labelSelectors: { app: pgbouncer } } }
  duration: "10m"
```
```bash
kubectl apply -f podchaos.yaml        # outward-facing in shared envs: ask first
kubectl delete -f podchaos.yaml       # abort
```
AWS FIS (billed per action-minute; ask first):
```bash
aws fis list-experiment-templates
aws fis start-experiment --experiment-template-id $TPL --tags Name=gameday-2026-12
aws fis stop-experiment --id $EXP_ID   # abort
aws rds reboot-db-instance --db-instance-identifier $DB --force-failover   # Multi-AZ failover test (causes brief outage)
```
Backup/restore drill (RDS):
```bash
aws rds describe-db-instance-automated-backups --db-instance-identifier $DB
aws rds restore-db-instance-to-point-in-time --source-db-instance-identifier $DB \
  --target-db-instance-identifier ${DB}-drill-$(date +%Y%m%d) --restore-time 2026-12-10T12:00:00Z \
  --db-subnet-group-name $SUBNETS --no-multi-az --db-instance-class db.r7g.large   # billed; ask first
# verify: row counts / checksums on key tables vs source at restore time; measure elapsed time = real RTO
aws rds delete-db-instance --db-instance-identifier ${DB}-drill-... --skip-final-snapshot   # cleanup, ask first
```
Game day run sheet: brief (15 min) → inject → observe and let on-call respond as for real (the facilitator
watches, doesn't help) → abort or end → hot wash (30 min): what we expected vs what happened, gaps in detection,
runbooks, tooling → action items with owners (same tracking as postmortems).

Starter experiment catalogue, in order: kill one pod → kill all pods of one deployment's zone → node drain under
load → dependency latency (DB +200 ms) → DNS failure for one external API → RDS Multi-AZ failover → AZ power
interruption (FIS scenario) in staging → backup restore to new instance.

## Decision rules
- Staging first, then production in low-traffic hours with the service owner present; never during an active incident or a freeze.
- Only run when the error budget can absorb the worst case; skip if remaining budget is low.
- Automate abort on SLO burn (FIS stop conditions on CloudWatch alarms; for Chaos Mesh, watch the burn-rate alert and delete the CR).
- Every finding becomes a ticket; rerun the experiment after the fix to prove it.
- Run a restore drill at least quarterly; an unrestored backup is not a backup.

## Pitfalls
- Experiments without a hypothesis become random breakage and teach nothing.
- Forgetting to remove chaos CRs (scheduled experiments keep running).
- Measuring failover from the control plane ("RDS says available") instead of from the client (connection errors, DNS TTL caching old endpoint).
- Drill restores that skip application-level verification.

## Versions and currency
| Component | Current | Checked |
|---|---|---|
| Chaos Mesh | 2.8.x (sources disagree on patch; verify) | 2026-12-11 |
| LitmusChaos | 3.x (verify) | 2026-12-11 |
| AWS FIS | managed service | 2026-12-11 |

## Sources
- Principles of Chaos Engineering: https://principlesofchaos.org/
- Chaos Mesh docs: https://chaos-mesh.org/docs/
- Chaos Mesh supported releases: https://chaos-mesh.org/supported-releases/
- AWS FIS user guide: https://docs.aws.amazon.com/fis/latest/userguide/what-is.html
- RDS point-in-time restore: https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html
