# Site Reliability Engineer agent bundle

Produced by the `jd-to-agent` meta-skill on 2026-12-11 from one target posting (Northwind Freight SRE, a fictional
sample posting) and four public SRE postings/job families used for frequency (Mirantis, SigNoz, GitLab, Fluidstack).
Hand this folder to a fresh Claude Code session and it works as a mid-to-senior SRE for Kubernetes (EKS) + AWS services.

## What's inside
| Part | Count | Where |
|---|---|---|
| Role profile (frequency table, tiers, duties) | 1 (5 postings) | `role-profile.md` |
| Knowledge base | 14 files + index | `kb/` |
| Tool map (tool → MCP / CLI / library decision) | 32 tools/systems mapped | `tools/tool-map.md` |
| MCP config | 8 servers + 2 optional | `.mcp.json`, `.mcp.optional.json` |
| Built MCP + CLI (gaps no existing server covers) | 1 kit, 9 tools, 29 tests | `mcp/sre-kit/` |
| Role skills | 13 | `skills/` |
| Persona and rules | 1 | `CLAUDE.md` |
| Acceptance trace and gaps | 19 tasks | `acceptance.md` |

## Load it into a session
```bash
# from the infra/service repo you want the agent to work in
/path/to/site-reliability-engineer/setup.sh "$PWD"
claude            # CLAUDE.md, skills and .mcp.json are picked up; run /mcp to check servers and sign in
```
`setup.sh` checks prerequisites (python3, node, uv, kubectl, aws; optional helm, terraform, promtool, amtool, argocd,
gh, logcli, docker), lists which credentials env vars are set (names only), installs `sre-kit` (pipx, uv tool or
pip --user), copies skills to `.claude/skills/`, the KB and tool map to `.sre/`, and writes `.mcp.json` and
`CLAUDE.md` if they don't exist (otherwise it tells you to merge by hand).

Manual alternative: copy `skills/*` to `~/.claude/skills/` or `<project>/.claude/skills/`, merge `.mcp.json`,
`pipx install ./mcp/sre-kit`, and open Claude in this folder so `CLAUDE.md` loads.

Credentials (env vars, never committed): `GRAFANA_URL`, `GRAFANA_SERVICE_ACCOUNT_TOKEN`, `PAGERDUTY_USER_API_KEY`,
`ARGOCD_BASE_URL`, `ARGOCD_API_TOKEN`, `GITHUB_PAT`, `AWS_PROFILE` (read-only profile), `PROM_URL`
(+ `PROM_BEARER_TOKEN` if needed).

## Defaults chosen
- **Role reading:** hands-on mid-to-senior production SRE for cloud-native services (majority and target reading);
  all five postings agree. Bare-metal/GPU observability (Mirantis, Fluidstack) treated as Edge and not covered.
- **Postings:** only one posting was supplied, so four more were found by web search (the skill's Phase 1 step).
  Two further candidates (PostHog, Omilia) could not be read. Core = in ≥ 3 of 5 postings or named as a duty or
  requirement in the target posting.
- **Read-only first:** Kubernetes MCP runs with `--read-only`; PagerDuty MCP without `--enable-write-tools`;
  AWS through a read-only profile; Argo CD with a read-only token (the server has no documented read-only flag).
  Write actions go through the CLI with a person's approval (see `CLAUDE.md`).
- **Prometheus, Loki and Tempo via `mcp-grafana`** (official) rather than separate community servers.
- **AWS:** `aws` CLI for investigation; the billing/cost MCP for cost reviews; EKS MCP optional. The newer
  AWS-hosted AWS MCP Server is mentioned but not configured (GA details unverified).
- **Built `sre-kit`** for SLO maths and rules, alert lint, incident timelines/postmortems, capacity forecast,
  Terraform plan risk and runbook lint. Everything in it is read-only, so it has no confirm-gated tools.
- **Terraform MCP** runs via Docker (`hashicorp/terraform-mcp-server`); remove it if Docker isn't available.
- **No agent name** was given; the folder and titles use the role name.

## Known gaps
See `acceptance.md` → Gaps. In short: generated rules not yet checked with real `promtool`, no live-system
run of the kit, third-party MCP tool names to confirm with `/mcp`, no Slack/status page posting, several
`(verify)` versions.
