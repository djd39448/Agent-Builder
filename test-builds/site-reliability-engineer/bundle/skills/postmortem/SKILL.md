---
name: postmortem
description: Use after an incident to write or review a blameless postmortem, build the incident timeline, or chase postmortem action items to done.
---

# Write a blameless postmortem and drive action items

## Inputs
- PagerDuty incident id (or exported log entries JSON), incident channel export, impact start/mitigation times,
  dashboards and SLO for the affected service.

## Procedure
1. Export the log entries (PagerDuty MCP or `curl …/incidents/$ID/log_entries > inc-log.json`, `kb/04`). Add deploys
   and key chat events as a generic events file if needed.
2. `srek incident timeline inc-log.json --impact-start <ISO> --mitigated <ISO> --json`; check warnings.
3. Budget spent: SLI ratio over the impact window (`grafana.query_prometheus`), then `srek slo budget … --elapsed`.
4. Draft: `srek incident postmortem inc-log.json --title "…" --severity SEVn --impact-start … --mitigated …
   --service … --budget-spent "…" -o postmortems/<date>-<slug>.md`.
5. Fill Summary, Impact, Detection, Response from evidence (graphs, logs, chat). Contributing factors: several,
   each with "why it made sense at the time". No names attached to mistakes.
6. Action items: specific, testable, typed (prevent/detect/mitigate/process), with owner, ticket and due date.
   Propose tickets; ask before creating them.
7. After the review meeting, track items weekly; report open/overdue counts in the reliability review.

## Tools
- MCP: `sre-kit.incident_timeline`, `sre-kit.postmortem_draft`, `sre-kit.slo_budget`; `pagerduty.*`; `grafana.*`.

## Read first
- `kb/04-incident-response-and-postmortems.md`.

## Definition of done
- Postmortem reviewed within 5 business days; every action item has owner, ticket, due date; no TODOs left.

## Pitfalls
- Single "root cause" stories; blame language; action items like "be more careful"; items with no owner.
