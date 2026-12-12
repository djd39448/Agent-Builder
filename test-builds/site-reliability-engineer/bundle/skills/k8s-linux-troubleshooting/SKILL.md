---
name: k8s-linux-troubleshooting
description: Use when pods are crashing, pending, slow or OOMKilled, nodes are unhealthy, or there are DNS, network, resource-limit or noisy-neighbour problems on Kubernetes/EKS or Linux hosts.
---

# Troubleshoot Kubernetes and Linux

## Inputs
- Cluster/context, namespace, workload name, symptom and start time.

## Procedure
1. Scope: which pods/nodes/zones? `kubernetes` MCP (read-only): pods list with status, events, `top`; or
   `kubectl get pods -o wide`, `kubectl get events --sort-by=.lastTimestamp`.
2. Match the symptom table in `kb/05` (Pending, CrashLoopBackOff, OOMKilled, ImagePullBackOff, latency, 5xx on deploy, DNS, NotReady).
3. Evidence: `kubectl logs --previous`, termination reason/exit code, throttling and memory-vs-limit queries
   (`kb/02`), node conditions. Correlate with deploys (Argo CD history).
4. Node level when needed: `kubectl debug node/<node> -it --image=…` and the 60-second checklist in `kb/06`
   (PSI, vmstat, conntrack, DNS timing with `curl -w`). Creating debug pods writes to the cluster: ask first in prod.
5. Noisy neighbours: list pods on the node with usage vs requests; check CPU throttling and memory pressure of
   victims; propose request/limit changes or topology spread.
6. Propose the fix with exact commands/manifests; a person approves write actions (scale, restart, cordon/drain,
   limit changes go through Git/Argo CD).
7. Record findings; if it was an incident, feed `skills/postmortem`.

## Tools
- MCP: `kubernetes.*` (read-only), `grafana.query_prometheus`, `grafana.query_loki_logs`, optional `aws-eks.*`.
- CLI: `kubectl`, `kubectl debug`, `aws eks …`, node tools from `kb/06`.

## Read first
- `kb/05-kubernetes-and-eks.md`, `kb/06-linux-and-network-troubleshooting.md`.

## Definition of done
- Cause identified with evidence (logs, metrics, events); fix applied via the normal change path or a ticket filed.

## Pitfalls
- Restarting pods hides evidence; capture logs and describe output first.
- `kubectl top` shows usage, not throttling; container `top` shows host CPUs.
