---
name: iac-change-review
description: Use when writing or reviewing a Terraform or Helm change, a plan output, or an infrastructure PR, for safety, blast radius and cost.
---

# Build and review Terraform/Helm changes

## Inputs
- PR or branch; Terraform root/workspace; Helm chart and values; target environment.

## Procedure
1. Static checks: `terraform fmt -check -recursive`, `terraform validate`, `tflint`, `trivy config .` or
   `checkov -d .`; `helm lint`, `helm template … | kubeconform -strict`.
2. Plan with a read-only/plan role: `terraform plan -out=tfplan && terraform show -json tfplan > plan.json`
   (plans read real infra; confirm the credentials are the plan role).
3. `srek iac plan-risk plan.json --json`. For every high finding, find the cause (`replace_paths`, forcing
   attribute) and propose a safer path: `moved`/`import` blocks, `create_before_destroy`, `ignore_changes`, or a
   migration plan.
4. Walk the checklist in `kb/07` (destroy/replace, IAM, network exposure, cost, availability, rollback, pinning).
   Use `terraform` MCP (registry docs) to confirm provider arguments and defaults.
5. Cost: `infracost diff --path plan.json` if available; otherwise estimate from instance types/counts.
6. Helm: `helm diff upgrade …` against the live release; check probes, resources, PDB, rollout strategy.
7. Write review comments with file:line and the exact change requested. Posting the review is outward-facing:
   show it and ask before posting. Never run `apply` or `helm upgrade` in prod without explicit approval.

## Tools
- MCP: `sre-kit.iac_plan_risk`; `terraform.*` (provider/module docs); GitHub MCP (PR diff, comments).
- CLI: `terraform`, `tflint`, `trivy`, `checkov`, `infracost`, `helm`, `helm diff`, `kubeconform`.

## Read first
- `kb/07-terraform-and-helm.md`; `kb/09` (AWS); `kb/10` (cost).

## Definition of done
- No unexplained high-risk findings; review posted (after approval) with a clear approve/request-changes verdict.

## Pitfalls
- Reviewing the diff without the plan; applying without a saved plan; provider upgrades mixed with resource changes.
