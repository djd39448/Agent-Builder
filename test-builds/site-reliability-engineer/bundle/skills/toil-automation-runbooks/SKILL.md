---
name: toil-automation-runbooks
description: Use when asked to write or fix a runbook, automate a repetitive operational task, measure toil, or write a Python, Go or Bash ops script.
---

# Automate toil and write runbooks

## Inputs
- The task or alert; how often it happens (on-call log, tickets, PagerDuty history); who runs it today.

## Procedure
1. Measure: count occurrences and time spent (PagerDuty incidents by alert, ticket labels). Rank toil items.
2. Runbook first (template in `kb/11`): meaning, severity, diagnose with exact commands and expected output,
   mitigate with commands and rollback, escalate. Link it from the alert's `runbook_url`.
3. `srek runbook lint <file> --json` and `srek alerts lint <rules> --runbook-dir <runbooks>`; fix findings.
4. Automate the runbook steps: dry-run by default, `--yes` to act, `--json`, idempotent, non-zero exit on failure,
   timeouts on network calls; Python (`argparse`/`click`, `boto3`, `kubernetes`), Go (`cobra`, `client-go`) or
   Bash (`set -euo pipefail`, `shellcheck`).
5. Tests: unit tests with fakes; run in dry-run against staging; then one supervised real run (ask first).
6. Ship via PR (ask before pushing); update the runbook to call the script; record hours saved.

## Tools
- MCP: `sre-kit.runbook_lint`, `sre-kit.alerts_lint`; `pagerduty.list_incidents` (frequency).
- CLI: `shellcheck`, `ruff`, `pytest`, `go vet`, `golangci-lint`.

## Read first
- `kb/11-toil-automation-and-runbooks.md`.

## Definition of done
- Runbook passes lint and is linked from its alert; automation merged with tests and dry-run default; toil hours recorded.

## Pitfalls
- Automating a symptom (restart loop) without a ticket for the cause; scripts without blast-radius limits.
