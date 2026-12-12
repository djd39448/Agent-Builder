# Kubernetes and EKS operations

_Last verified: 2026-12-11. Covers JD items: Kubernetes (Amazon EKS) troubleshooting, resource limits, noisy neighbours, autoscaling, upgrades, stateful workloads (N, M, S, G, F)._

## What it is and when the role uses it
All ~120 services in the target posting run on EKS. The SRE debugs pods that won't start or keep dying, nodes
under pressure, scheduling failures, DNS and network problems, and plans cluster upgrades and autoscaling.

## Key concepts
- **Requests vs limits**: requests drive scheduling and QoS; CPU limits cause CFS throttling; memory limits cause
  OOMKill (exit 137). QoS classes: Guaranteed (req = lim), Burstable, BestEffort (evicted first).
- **Noisy neighbour**: a pod using more than its request on a shared node (CPU, memory, disk I/O, network,
  conntrack). Signs: throttling or latency on other pods on the same node.
- **Probes**: startup (protects slow starts), readiness (removes from Service endpoints), liveness (restarts). A
  liveness probe that checks dependencies causes cascading restarts.
- **PodDisruptionBudget (PDB)**: limits voluntary evictions (drains, upgrades). `maxUnavailable: 1` typical.
- **HPA / KEDA**: scale pods on CPU, memory or custom metrics/events. **Karpenter / Cluster Autoscaler**: scale nodes.
- **EKS specifics**: managed control plane; VPC CNI gives pods VPC IPs (IP exhaustion is a real limit; prefix
  delegation helps); IRSA or EKS Pod Identity for AWS credentials; add-ons (vpc-cni, coredns, kube-proxy,
  aws-ebs-csi-driver) need upgrading with the cluster; AWS Load Balancer Controller for ALB/NLB.
- **Version support**: EKS standard support ~14 months per minor, then paid extended support.

## Procedures and commands
Triage flow for a failing workload:
```bash
kubectl get pods -n $NS -o wide | grep -v Running
kubectl describe pod $POD -n $NS | sed -n '/Events/,$p'          # scheduling, image pull, probe failures
kubectl logs $POD -n $NS -c $C --previous --tail=200               # logs from the crashed container
kubectl get events -n $NS --sort-by=.lastTimestamp | tail -30
kubectl get pod $POD -n $NS -o jsonpath='{.status.containerStatuses[*].lastState.terminated}'  # reason, exitCode
kubectl top pod -n $NS --containers ; kubectl top node
kubectl debug -it $POD -n $NS --image=nicolaka/netshoot --target=$C   # ephemeral debug container
kubectl debug node/$NODE -it --image=busybox                          # node shell (host at /host)
```
| Symptom | Likely cause | Check / fix |
|---|---|---|
| `Pending` | no capacity, taints, affinity, PVC zone, IP exhaustion | `describe` events; Karpenter logs; `kubectl get nodes -L topology.kubernetes.io/zone` |
| `CrashLoopBackOff` | app error, bad config/secret, failing liveness | `logs --previous`; exit code |
| `OOMKilled` / exit 137 | memory limit too low or leak | `container_memory_working_set_bytes` trend; raise limit or fix leak |
| `ImagePullBackOff` | tag missing, ECR auth, rate limit | `describe`; node IAM role ECR policy |
| Latency spikes, no errors | CPU throttling, noisy neighbour, GC | throttling ratio query (`kb/02`); consider removing CPU limits, set requests right |
| 5xx after deploy | readiness wrong, no graceful shutdown | `preStop` sleep, `terminationGracePeriodSeconds`, readiness gate |
| DNS timeouts | CoreDNS overloaded, `ndots:5`, conntrack races | see `kb/06`; NodeLocal DNSCache; scale CoreDNS |
| Node `NotReady` | kubelet, disk pressure, ENI/IP issues | `describe node` conditions; node shell; replace node |

EKS operations:
```bash
aws eks describe-cluster --name $CLUSTER --query 'cluster.{version:version,status:status}'
aws eks describe-cluster-versions          # supported versions and support end dates
aws eks list-insights --cluster-name $CLUSTER          # upgrade readiness (deprecated APIs etc.)
aws eks describe-addon-versions --kubernetes-version 1.37 --addon-name vpc-cni
aws eks update-kubeconfig --name $CLUSTER --region $REGION
kubectl get --raw /metrics | grep apiserver_requested_deprecated_apis   # who still calls removed APIs
```
Upgrade order: read the Kubernetes changelog and EKS insights → upgrade control plane one minor at a time
(`aws eks update-cluster-version` or Terraform) → add-ons → node groups / Karpenter AMIs → verify SLOs. Always in
a non-prod cluster first; PDBs must allow drains.

Safe drain: `kubectl cordon $NODE && kubectl drain $NODE --ignore-daemonsets --delete-emptydir-data --timeout=10m`.

Through MCP: `kubernetes-mcp-server` (`--read-only` by default in this bundle) for get/list/logs/events/top; the
AWS EKS MCP server for cluster insights and CloudWatch logs.

## Decision rules
- Set requests from observed p95 usage + headroom; set memory limit = request (or close); CPU limits only where
  you need hard isolation, because throttling hurts latency.
- If a pod is evicted or OOMKilled repeatedly, fix the request/limit before adding replicas.
- Use topology spread constraints across zones for every service with an SLO; PDB for every multi-replica service.
- Upgrade EKS before standard support ends; extended support costs extra per cluster-hour.
- Read-only cluster access by default for the agent; write actions (scale, rollout restart, delete) need a person's OK.

## Pitfalls
- Liveness probes that hit the database: DB blip → every pod restarts → full outage.
- Missing `preStop` delay: pods get SIGTERM before the load balancer deregisters them → 502s on every deploy.
- VPC CNI IP exhaustion in small subnets → pods `Pending` with "failed to assign an IP address".
- Draining nodes with single-replica deployments or PDB `maxUnavailable: 0` → drain hangs forever.
- `kubectl top` shows usage, not throttling; check CFS metrics.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| Kubernetes on EKS (standard support) | 1.37, 1.36 (1.36 on EKS since 2026-06-02) | 2026-12-11 |
| EKS extended support | 1.33, 1.32, 1.31 listed (verify current list) | 2026-12-11 |
| kubernetes-mcp-server | (verify) | 2026-12-11 |

## Sources
- EKS Kubernetes versions: https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions.html
- EKS 1.36 announcement: https://aws.amazon.com/about-aws/whats-new/2026/06/amazon-eks-distro-kubernetes-version-1-36
- EKS Best Practices Guide: https://docs.aws.amazon.com/eks/latest/best-practices/introduction.html
- Kubernetes debugging pods: https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/
- Resource management: https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/
- Kubernetes MCP server (read-only mode): https://github.com/containers/kubernetes-mcp-server
