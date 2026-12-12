"""Risk review of a Terraform plan (`terraform show -json tfplan`)."""
from __future__ import annotations

import json

# Resources whose delete/replace means data loss, an outage, or breaks other teams
STATEFUL_OR_SHARED = {
    "aws_db_instance", "aws_rds_cluster", "aws_rds_cluster_instance", "aws_s3_bucket", "aws_ebs_volume",
    "aws_efs_file_system", "aws_dynamodb_table", "aws_elasticache_cluster", "aws_elasticache_replication_group",
    "aws_eks_cluster", "aws_eks_node_group", "aws_lb", "aws_alb", "aws_lb_listener", "aws_route53_zone",
    "aws_route53_record", "aws_kms_key", "aws_iam_role", "aws_cloudfront_distribution", "aws_vpc", "aws_subnet",
    "aws_nat_gateway", "aws_msk_cluster", "aws_opensearch_domain", "aws_secretsmanager_secret",
    "kubernetes_namespace", "kubernetes_namespace_v1", "helm_release", "aws_db_subnet_group", "aws_acm_certificate",
}
IAM_TYPES = {"aws_iam_policy", "aws_iam_role_policy", "aws_iam_user_policy", "aws_iam_group_policy",
             "aws_iam_role", "aws_s3_bucket_policy", "aws_kms_key", "aws_sqs_queue_policy", "aws_sns_topic_policy"}
SG_TYPES = {"aws_security_group", "aws_security_group_rule", "aws_vpc_security_group_ingress_rule"}
RANK = {"high": 3, "medium": 2, "low": 1, "none": 0}


def _walk_policy_docs(obj):
    """Yield parsed IAM policy documents found in attribute values (JSON strings)."""
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _walk_policy_docs(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_policy_docs(v)
    elif isinstance(obj, str) and '"Statement"' in obj:
        try:
            yield json.loads(obj)
        except ValueError:
            return


def _policy_findings(after) -> list[str]:
    out = []
    for doc in _walk_policy_docs(after):
        stmts = doc.get("Statement", [])
        stmts = stmts if isinstance(stmts, list) else [stmts]
        for st in stmts:
            if st.get("Effect") != "Allow":
                continue
            acts = st.get("Action", [])
            acts = acts if isinstance(acts, list) else [acts]
            res = st.get("Resource", [])
            res = res if isinstance(res, list) else [res]
            princ = st.get("Principal")
            if "*" in acts or any(a.endswith(":*") for a in acts):
                out.append(f"wildcard action {acts}")
            if "*" in res and any(not a.lower().startswith(("logs:", "cloudwatch:", "xray:")) for a in acts):
                out.append("Resource '*'")
            if princ == "*" or (isinstance(princ, dict) and "*" in json.dumps(princ)):
                if not st.get("Condition"):
                    out.append("public principal '*' without Condition")
    return out


def _open_ingress(after) -> bool:
    if not isinstance(after, dict):
        return False
    rules = list(after.get("ingress") or [])
    if after.get("type") == "ingress" or "cidr_ipv4" in after:
        rules.append(after)
    for r in rules:
        cidrs = (r.get("cidr_blocks") or []) + (r.get("ipv6_cidr_blocks") or [])
        for key in ("cidr_ipv4", "cidr_ipv6"):
            if r.get(key):
                cidrs.append(r[key])
        if any(c in ("0.0.0.0/0", "::/0") for c in cidrs):
            ports = (r.get("from_port"), r.get("to_port"))
            if ports not in ((443, 443), (80, 80)):
                return True
    return False


def plan_risk(plan) -> dict:
    """plan: path to plan JSON, JSON string, or parsed dict."""
    if isinstance(plan, str):
        if plan.lstrip().startswith("{"):
            plan = json.loads(plan)
        else:
            with open(plan, encoding="utf-8") as fh:
                plan = json.load(fh)
    if "resource_changes" not in plan:
        raise ValueError("not a Terraform plan JSON (no resource_changes); use `terraform show -json tfplan`")
    counts = {"create": 0, "update": 0, "delete": 0, "replace": 0, "no-op": 0, "read": 0}
    findings = []
    for rc in plan.get("resource_changes", []):
        ch = rc.get("change", {})
        actions = ch.get("actions", [])
        rtype, addr = rc.get("type", ""), rc.get("address", "")
        after = ch.get("after") or {}
        before = ch.get("before") or {}
        if "delete" in actions and "create" in actions:
            kind = "replace"
        elif actions == ["delete"]:
            kind = "delete"
        elif actions == ["create"]:
            kind = "create"
        elif actions == ["update"]:
            kind = "update"
        elif actions == ["read"]:
            kind = "read"
        else:
            kind = "no-op"
        counts[kind] += 1
        reasons, risk = [], "none"

        def bump(level, why):
            nonlocal risk
            reasons.append(why)
            if RANK[level] > RANK[risk]:
                risk = level

        if kind in ("delete", "replace"):
            if rtype in STATEFUL_OR_SHARED:
                bump("high", f"{kind} of stateful/shared resource {rtype}")
            else:
                bump("medium", f"{kind}")
            if kind == "replace" and rc.get("action_reason"):
                reasons.append(f"reason: {rc['action_reason']}")
            if ch.get("replace_paths"):
                reasons.append(f"forced by: {ch['replace_paths']}")
            if kind == "replace" and actions == ["delete", "create"] and rtype in STATEFUL_OR_SHARED:
                reasons.append("destroy happens before create (no create_before_destroy)")
        if kind in ("create", "update", "replace"):
            if rtype in IAM_TYPES or "policy" in rtype:
                for why in _policy_findings(after):
                    bump("high", f"IAM: {why}")
            if rtype in SG_TYPES and _open_ingress(after):
                bump("high", "security group opens a non-HTTP(S) port to 0.0.0.0/0 or ::/0")
            if rtype == "aws_s3_bucket_public_access_block" and not all(
                    after.get(k, True) for k in ("block_public_acls", "block_public_policy", "ignore_public_acls", "restrict_public_buckets")):
                bump("high", "S3 public access block weakened")
            if rtype == "aws_s3_bucket_acl" and str(after.get("acl", "")).startswith("public"):
                bump("high", f"public S3 ACL {after.get('acl')}")
            if rtype in ("aws_db_instance", "aws_rds_cluster"):
                if after.get("deletion_protection") is False:
                    bump("medium", "deletion_protection is false")
                if after.get("skip_final_snapshot") is True:
                    bump("medium", "skip_final_snapshot is true")
                if after.get("publicly_accessible") is True:
                    bump("high", "database publicly_accessible")
                if before and after.get("instance_class") and before.get("instance_class") not in (None, after.get("instance_class")):
                    bump("medium", f"instance class {before.get('instance_class')} -> {after.get('instance_class')} (restart / brief outage)")
                if before and after.get("engine_version") and before.get("engine_version") not in (None, after.get("engine_version")):
                    bump("medium", f"engine version {before.get('engine_version')} -> {after.get('engine_version')}")
            if rtype == "aws_eks_cluster" and before and before.get("version") not in (None, after.get("version")):
                bump("medium", f"EKS control plane upgrade {before.get('version')} -> {after.get('version')}")
            if rtype == "aws_eks_node_group" and kind == "update":
                bump("low", "node group update rolls nodes; check PDBs")
        if reasons:
            findings.append({"address": addr, "type": rtype, "action": kind, "risk": risk, "reasons": reasons})
    findings.sort(key=lambda f: -RANK[f["risk"]])
    overall = max((f["risk"] for f in findings), key=lambda r: RANK[r], default="none")
    drift = [d.get("address") for d in plan.get("resource_drift", []) or []]
    return {"terraform_version": plan.get("terraform_version"), "counts": counts, "overall_risk": overall,
            "findings": findings, "drift": drift,
            "summary": f"{counts['create']} to add, {counts['update']} to change, {counts['delete']} to destroy, "
                       f"{counts['replace']} to replace; overall risk {overall}"}
