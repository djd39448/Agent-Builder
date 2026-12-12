# Infrastructure as code: Terraform and Helm

_Last verified: 2026-12-11. Covers JD items: Terraform in production, Helm, reviewing changes for safety and cost (N, S, G, F); Kustomize, Pulumi, Ansible (Edge)._

## What it is and when the role uses it
AWS infrastructure (VPCs, EKS, RDS, S3, CloudFront, IAM) is in Terraform; Kubernetes apps ship as Helm charts
(often rendered by Argo CD). The SRE writes modules and charts, and reviews every change for blast radius,
destroy/replace risk, drift, security and cost.

## Key concepts
- **State**: remote backend (S3 with locking; Terraform ≥ 1.10 supports S3-native locking via `use_lockfile = true`,
  replacing the DynamoDB lock table (verify for your version)). One state per environment and component; small
  states = small blast radius.
- **Plan actions**: `create`, `update` (in place), `delete`, `replace` (delete+create; `-/+` or `+/-` with
  `create_before_destroy`). Replace on a database or load balancer = outage or data loss.
- **`lifecycle`**: `prevent_destroy`, `create_before_destroy`, `ignore_changes`. **`moved` / `import` / `removed`
  blocks**: refactor state without destroying resources.
- **Drift**: real infra differs from code; `terraform plan -refresh-only` shows it.
- **Helm release**: chart + values → manifests; `helm diff` (plugin) shows changes; history allows `rollback`.
  Helm 4 is current; Helm 3 gets security fixes until 2027-02-10.

## Procedures and commands
```bash
terraform fmt -check -recursive && terraform validate
terraform init -backend-config=env/prod.backend.hcl
terraform plan -out=tfplan -lock-timeout=5m
terraform show -json tfplan > plan.json                    # machine-readable plan
srek iac plan-risk plan.json --json                        # bundle tool: deletes/replaces, risky types, IAM/SG changes
terraform plan -refresh-only                               # drift
terraform state list | grep aws_db_instance
terraform apply tfplan                                     # only the reviewed plan; never `apply` without a saved plan in prod
tflint --recursive; trivy config . ; checkov -d .          # lint and policy/security scan
infracost breakdown --path plan.json                       # cost estimate (or `infracost diff`)
```
jq on the plan without the bundle tool:
```bash
jq -r '.resource_changes[] | select(.change.actions|index("delete")) | "\(.change.actions|join("/")) \(.address)"' plan.json
```
Safe refactor:
```hcl
moved { from = aws_s3_bucket.logs  to = module.logging.aws_s3_bucket.this }
resource "aws_db_instance" "main" {
  # ...
  deletion_protection = true
  lifecycle { prevent_destroy = true }
}
```
Helm:
```bash
helm lint ./charts/tracking-api -f values/prod.yaml
helm template tracking-api ./charts/tracking-api -f values/prod.yaml | kubeconform -strict -summary
helm diff upgrade tracking-api ./charts/tracking-api -n tracking -f values/prod.yaml   # helm-diff plugin
helm history tracking-api -n tracking; helm rollback tracking-api <REV> -n tracking --wait   # ask first in prod
```
Review checklist for a Terraform/Helm PR (use with `skills/iac-change-review`):
1. Any `delete` or `replace` on stateful or shared resources (RDS, EBS, S3, EKS cluster/node groups, ALB, Route53, IAM roles used by others)?
2. IAM: wildcards (`Action: "*"`, `Resource: "*"`), new trust relationships, public S3/ACLs, `0.0.0.0/0` ingress.
3. Cost: instance types/counts, NAT gateways, cross-AZ data, provisioned IOPS, log retention (Infracost delta).
4. Availability: multi-AZ, PDBs, replica counts, resource requests, probes, `maxUnavailable` in rollout.
5. Rollback: can this be reverted by reverting the commit? If not (data migrations, replaces), require a written plan.
6. Pinning: provider and module versions pinned (`~>`), chart versions pinned, image tags immutable (digest or semver).

## Decision rules
- Prefer many small states over one big one; a bad apply then hurts one component.
- If a plan shows `replace` on a stateful resource, stop and find the attribute forcing it; use `moved`,
  `ignore_changes` or a migration plan, never apply as-is.
- Apply in CI from the reviewed saved plan (Atlantis, HCP Terraform, or GitHub Actions with OIDC), not from laptops.
- Pin chart versions in Argo CD Applications; upgrade charts in their own PRs.
- Keep secrets out of state where possible (use Secrets Manager references); state is readable by anyone with backend access.

## Pitfalls
- `terraform apply` without `-out`: the plan you reviewed is not the one applied.
- `count` index shifts: removing an element in the middle re-creates everything after it; prefer `for_each` with stable keys.
- `ignore_changes = all` hides drift forever.
- Helm `--force` / immutable field changes (selectors) cause delete+recreate of Deployments.
- Upgrading the AWS provider major version and resources in the same PR; separate them.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| Terraform | 1.16.x (1.16.1 seen 2026-09-03; 1.17 in alpha) (verify on releases.hashicorp.com) | 2026-12-11 |
| Helm | 4.x (4.2.0 2026-05-14; newer may exist (verify)); Helm 3 security support until 2027-02-10 | 2026-12-11 |
| terraform-mcp-server (HashiCorp, official, GA) | (verify) | 2026-12-11 |

## Sources
- Terraform S3 backend: https://developer.hashicorp.com/terraform/language/backend/s3
- Refactoring with moved blocks: https://developer.hashicorp.com/terraform/language/modules/develop/refactoring
- Plan JSON format: https://developer.hashicorp.com/terraform/internals/json-format
- Helm 4 released: https://helm.sh/blog/helm-4-released
- Helm 3 end of life: https://helm.sh/blog/helm-v3-end-of-life
- Terraform MCP server: https://github.com/hashicorp/terraform-mcp-server
- Infracost: https://www.infracost.io/docs/
