---
name: game-day
description: Use when planning or running a game day, chaos experiment, failover test, or backup/restore drill.
---

# Plan and run game days and chaos experiments

## Inputs
- Target service/system, environment (staging first), failure mode to test, current error budget, participants.

## Procedure
1. Check readiness: error budget remaining (`srek slo report`) is healthy; no freeze or active incident; dashboards
   and alerts exist for the steady-state SLIs.
2. Write the experiment plan (`kb/12`): hypothesis, blast radius, fault, steady-state SLIs, abort conditions and
   how to abort, approvers, comms, rollback. Get the service owner's approval.
3. Prepare manifests/templates: Chaos Mesh CRs or AWS FIS templates with stop conditions on CloudWatch alarms.
   Dry-run what you can (`kubectl apply --dry-run=server`).
4. Run (a person approves the start; FIS and restore drills are billed): inject, observe SLIs, let on-call respond;
   abort if conditions trigger (`kubectl delete -f …`, `aws fis stop-experiment`).
5. Restore drills: PITR to a new instance, verify data, measure real RTO/RPO, clean up (ask before deleting).
6. Hot wash: expected vs actual, detection gaps, runbook gaps; action items with owners (same tracking as postmortems).
7. Re-run after fixes to prove them.

## Tools
- MCP: `sre-kit.slo_report`, `grafana.query_prometheus`, `kubernetes.*` (read-only for observation).
- CLI: `kubectl` (Chaos Mesh CRs), `aws fis`, `aws rds`.

## Read first
- `kb/12-resilience-chaos-and-dr.md`; `kb/13` (database failover and restores).

## Definition of done
- Plan approved, experiment run or aborted cleanly, findings documented with owners, chaos resources removed.

## Pitfalls
- No hypothesis; forgetting to delete scheduled chaos; judging failover from the control plane, not the client.
