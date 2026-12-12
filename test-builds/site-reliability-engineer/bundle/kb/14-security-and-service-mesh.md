# Security basics and service mesh

_Last verified: 2026-12-11. Covers JD items: secrets management (Vault or AWS Secrets Manager), CIS benchmarks (N, Edge); service mesh Istio or Linkerd (N, F; Supporting); Falco/GuardDuty, compliance frameworks (Edge)._

## What it is and when the role uses it
The SRE isn't the security team, but owns the platform defaults that keep incidents from becoming breaches:
secrets out of code and images, least-privilege access, hardened nodes and clusters, and encrypted service-to-service
traffic. A service mesh adds mTLS, retries/timeouts and traffic shifting, at an operational cost.

## Key concepts
- **Secrets flow on EKS**: AWS Secrets Manager or Vault → External Secrets Operator (`ExternalSecret` → K8s Secret)
  or Secrets Store CSI Driver (mounted files). Pods authenticate with IRSA/Pod Identity (AWS) or Vault Kubernetes auth.
- **Rotation**: Secrets Manager rotation Lambdas; Vault dynamic DB credentials (short TTL leases).
- **CIS benchmarks**: Kubernetes / EKS benchmark, Amazon Linux benchmark. Check with `kube-bench` (EKS profile).
- **Pod Security Standards**: `privileged` / `baseline` / `restricted`, enforced by namespace labels
  (`pod-security.kubernetes.io/enforce=restricted`).
- **Service mesh**: Istio (Envoy sidecars or ambient mode with ztunnel + waypoint proxies) or Linkerd (Rust
  micro-proxy). Gives mTLS, golden metrics per route, retries, timeouts, traffic split.
- **Detection**: GuardDuty (EKS audit log and runtime monitoring), Falco (runtime rules on syscalls).

## Procedures and commands
```bash
# Secrets: never echo values in shared terminals or logs
aws secretsmanager describe-secret --secret-id prod/tracking/db --query '{rotation:RotationEnabled,last:LastRotatedDate}'
kubectl get externalsecrets -A ; kubectl describe externalsecret tracking-db -n tracking   # sync status
vault kv get -field=username secret/tracking/db       # Vault KV v2
vault read database/creds/tracking-readonly             # dynamic creds

# Hardening checks
kubectl run kube-bench --rm -it --restart=Never --image=docker.io/aquasec/kube-bench:latest -- run --benchmark eks-1.7.0 # (verify benchmark id)
trivy k8s --report summary cluster                      # vulns + misconfig across the cluster
kubectl label ns tracking pod-security.kubernetes.io/enforce=restricted --dry-run=server -o yaml   # preview warnings

# Find secrets committed to git
gitleaks detect --source . --redact

# Mesh
istioctl analyze -A ; istioctl proxy-status
istioctl x describe pod $POD -n $NS
linkerd check ; linkerd viz stat deploy -n tracking ; linkerd viz tap deploy/tracking-api -n tracking
```
Istio timeouts/retries example:
```yaml
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata: { name: carrier-api, namespace: tracking }
spec:
  hosts: [carrier-api]
  http:
    - route: [{ destination: { host: carrier-api } }]
      timeout: 2s
      retries: { attempts: 2, perTryTimeout: 800ms, retryOn: "5xx,reset,connect-failure" }
```

## Decision rules
- Secrets never in Git, images, Helm values, Terraform variables files or CI logs; reference them by name.
- Prefer IRSA/Pod Identity over node instance-role permissions; one role per service.
- Adopt a mesh only for a concrete need (mTLS everywhere, per-route traffic shifting, cross-service retries
  policy). It adds a hop, memory per pod and a new failure domain.
- Retries: only on idempotent calls, with budgets and per-try timeouts, or they amplify outages (retry storms).
- Treat CIS findings by risk: fix privileged pods, hostPath, anonymous auth, public endpoints first.

## Pitfalls
- Kubernetes Secrets are base64, not encrypted; enable EKS envelope encryption with KMS and restrict `get secrets` RBAC.
- Rotating a secret without restarting consumers that read it once at startup.
- Mesh sidecar not ready before app starts (startup ordering) → failed first requests; use native sidecars / `holdApplicationUntilProxyStarts`.
- Mesh retries + client retries + LB retries multiply attempts (3 × 3 × 3 = 27).

## Versions and currency
| Component | Current | Checked |
|---|---|---|
| Istio | (verify) | 2026-12-11 |
| Linkerd | (verify) | 2026-12-11 |
| Vault | (verify) | 2026-12-11 |
| kube-bench EKS benchmark id | (verify) | 2026-12-11 |

## Sources
- AWS Secrets Manager + EKS: https://docs.aws.amazon.com/secretsmanager/latest/userguide/integrating_csi_driver.html
- External Secrets Operator: https://external-secrets.io/latest/
- Pod Security Standards: https://kubernetes.io/docs/concepts/security/pod-security-standards/
- kube-bench: https://github.com/aquasecurity/kube-bench
- Istio traffic management: https://istio.io/latest/docs/concepts/traffic-management/
- Linkerd: https://linkerd.io/2/overview/
- EKS security best practices: https://docs.aws.amazon.com/eks/latest/best-practices/security.html
