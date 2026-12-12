# Incident response, on-call and postmortems

_Last verified: 2026-12-11. Covers JD items: incident commander on a weekly rotation, PagerDuty, blameless postmortems and action items to done, clear written communication, owning the on-call program (N, S, G, F)._

## What it is and when the role uses it
When production breaks, the SRE either is the incident commander (IC) or supports one. The IC coordinates, does
not debug. After the incident the SRE writes or facilitates a blameless postmortem and tracks action items until
they ship. The SRE also owns the on-call program itself: rotations, escalation policies, handoffs, page load.

## Key concepts
- **Severity** (example scale; adapt to the org's):
  SEV1 = major user-facing outage or data loss, all hands; SEV2 = significant degradation or one major feature down;
  SEV3 = minor/partial, no immediate user impact. Declare high and downgrade; never the reverse for speed.
- **Roles**: IC (decisions, delegation, timeline), Ops/Tech lead (hands on keyboard), Comms lead (status page,
  stakeholders), Scribe (timeline). Small incidents: IC + one responder.
- **Mitigate first**: roll back, fail over, shed load, scale out, feature-flag off. Root cause comes after.
- **Timestamps**: start (impact began), detected, acknowledged, mitigated, resolved. Metrics:
  TTD = detected − start; TTA = acknowledged − detected; TTM = mitigated − start; TTR = resolved − start.
- **Blameless**: describe what the system allowed people to do, not who erred. "Why did it make sense at the time?"
- **Contributing factors** over single root cause; complex systems fail for several reasons at once.
- **Action item types**: prevent, detect, mitigate, process. Each has an owner, a ticket and a due date.

## Procedures and commands
IC opening moves (first 5 minutes):
1. Acknowledge the page. Open an incident channel `#inc-YYYYMMDD-short-name`, post: "I am IC. Severity SEVn.
   Impact: … Next update in 15 min."
2. Assign a tech lead; ask "what changed?" (deploys in Argo CD / GitHub Actions in the last 2 h, config, traffic,
   dependency status pages).
3. Choose a mitigation within 15 to 30 min of declaring; prefer reversible ones (rollback over hotfix).
4. Post updates on a fixed cadence (SEV1: 15 min; SEV2: 30 min): status, impact, what we're doing, next update.
5. Declare mitigated only when the SLI is back within target for 15+ min; resolved after cleanup.
6. Handoff template if the incident outlives your shift: current state, hypotheses ruled out, open actions, owners.

Status update template:
```
[SEV2][Investigating] Shipment tracking updates delayed up to 20 min for ~30% of carriers since 14:05 UTC.
Cause under investigation; a 13:58 deploy of tracking-ingest is the lead suspect and is being rolled back.
Next update 14:45 UTC.
```

PagerDuty (REST API v2, `Authorization: Token token=$PD_API_TOKEN`; prefer the PagerDuty MCP server):
```bash
curl -s -H "Authorization: Token token=$PD_API_TOKEN" -H "Accept: application/json" \
  "https://api.pagerduty.com/incidents?statuses[]=triggered&statuses[]=acknowledged"
curl -s -H "Authorization: Token token=$PD_API_TOKEN" \
  "https://api.pagerduty.com/incidents/$ID/log_entries?is_overview=true" > inc-log.json
curl -s -H "Authorization: Token token=$PD_API_TOKEN" "https://api.pagerduty.com/oncalls?escalation_policy_ids[]=$EP"
# Events API v2 (trigger/resolve from automation): POST https://events.pagerduty.com/v2/enqueue
#   {"routing_key":"…","event_action":"trigger","payload":{"summary":"…","source":"…","severity":"critical"}}
```
Building the timeline and postmortem draft with the bundle tool:
```bash
srek incident timeline inc-log.json --format pagerduty --impact-start 2026-12-01T14:05:00Z --json
srek incident postmortem inc-log.json --format pagerduty --title "Tracking updates delayed" \
  --severity SEV2 --impact-start 2026-12-01T14:05:00Z -o postmortems/2026-12-01-tracking-delay.md
```
Postmortem sections: Summary (3 lines) · Impact (users, duration, SLO budget spent) · Timeline (UTC) · Detection ·
Response and mitigation · Contributing factors · What went well · Where we got lucky · Action items (table: id,
type, owner, ticket, due) · Lessons.

Postmortem meeting (within 5 business days): read the doc silently first (10 min), walk the timeline, ask
"what made this hard to detect/mitigate?", agree action items, assign owners. Track items weekly until done;
report open/overdue counts in the reliability review.

On-call program health metrics (monthly): pages per shift (target ≤ 2 median), off-hours pages, % pages with a
runbook, % actionable (not auto-resolved/noise), MTTA, and postmortem action-item completion rate.

## Decision rules
- If you're unsure whether it's an incident, declare it. Closing a false alarm costs little.
- If a deploy happened within the impact window, roll it back first and investigate second.
- If the IC is also debugging, hand off one of the roles; an IC with a terminal open stops coordinating.
- Write a postmortem for every SEV1/SEV2, every page that broke an SLO, and any near miss someone flags.
- Action items must be specific and testable ("add burn-rate alert for ingest freshness SLO"), not "be more careful".

## Pitfalls
- Status updates that stop when things get busy; stakeholders then escalate and add noise.
- Root-causing during the outage instead of mitigating.
- Postmortem action items with no owner or ticket: they never ship, and the incident repeats.
- Blame language ("engineer X forgot"): people stop reporting near misses.
- Paging the whole team for a SEV3; burns goodwill and the rotation.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| PagerDuty REST API | v2 | 2026-12-11 |
| PagerDuty MCP (`pagerduty-mcp`, official, read-only unless `--enable-write-tools`) | 0.15.0 seen on PyPI (verify patch) | 2026-12-11 |

## Sources
- Google SRE Book, Managing Incidents: https://sre.google/sre-book/managing-incidents/
- Google SRE Book, Postmortem Culture: https://sre.google/sre-book/postmortem-culture/
- PagerDuty Incident Response docs: https://response.pagerduty.com/
- PagerDuty Postmortem guide: https://postmortems.pagerduty.com/
- PagerDuty REST API: https://developer.pagerduty.com/api-reference/
- pagerduty-mcp: https://pypi.org/project/pagerduty-mcp/
