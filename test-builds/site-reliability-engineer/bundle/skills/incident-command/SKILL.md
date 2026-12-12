---
name: incident-command
description: Use when there is a live production incident or page, when asked to act as incident commander, or to help triage an outage right now.
---

# Run an incident as incident commander

## Inputs
- The page or report (PagerDuty incident id, alert name, user report). Incident channel if one exists.

## Procedure
1. Get the facts: `pagerduty.get_incident` / list alerts on it; open the service dashboard
   (`grafana.search_dashboards`); confirm user impact from the SLI (`grafana.query_prometheus` on the SLO
   ratio rules). Declare severity (`kb/04`); when unsure, declare higher.
2. Draft the opening message (IC, severity, impact, next update time). Posting to Slack/status page and paging
   more responders is outward-facing: show the text and ask the person to send or approve it.
3. "What changed?": recent deploys (`argocd` app history, GitHub Actions runs via GitHub MCP / `gh run list`),
   config/infra changes (recent merged PRs), traffic shape, dependency status, AWS Health.
4. Pick a reversible mitigation and propose it with the exact command: Argo CD rollback / `kubectl argo
   rollouts abort`, scale out, feature flag off, fail over. A person approves and runs it (or approves you running it).
5. Keep the timeline as you go (times in UTC, what was seen, what was done) and draft updates on cadence
   (SEV1 15 min, SEV2 30 min).
6. Mitigated when the SLI is back within target for 15 minutes (`srek slo budget` for budget spent).
   Hand off with the template in `kb/04` if needed.
7. After resolution: save the PagerDuty log entries (`pagerduty` log entries tool or REST) to a file and run
   `skills/postmortem`.

## Tools
- MCP: `pagerduty.*` (read-only by default), `grafana.query_prometheus`, `grafana.query_loki_logs`,
  `kubernetes.*` (read-only), `argocd.*`, GitHub MCP; `sre-kit.incident_timeline`, `sre-kit.slo_budget`.
- CLI: `kubectl`, `argocd`, `kubectl argo rollouts`, `aws` (read-only profile).

## Read first
- `kb/04-incident-response-and-postmortems.md`; then the area file for the failing layer (`kb/05`, `06`, `09`, `13`).

## Definition of done
- Impact mitigated and verified on the SLI; timeline captured; postmortem owner and date set.

## Pitfalls
- Debugging instead of coordinating; root-causing before mitigating; silent periods with no updates.
- Running write actions without an explicit OK: every mitigation command is shown and approved first.
