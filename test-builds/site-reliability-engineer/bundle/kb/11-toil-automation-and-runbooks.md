# Toil automation, runbooks and coding (Python, Go, Bash)

_Last verified: 2026-12-11. Covers JD items: automate toil with Python, Go or Bash; write runbooks the next on-call engineer can follow at 3 a.m.; coding in Python or Go; clear written communication (N, M, S, G, F)._

## What it is and when the role uses it
Toil is manual, repetitive, automatable, reactive work that scales with traffic. SRE keeps it under ~50% of time
(Google's cap) by measuring it and automating the biggest items. Runbooks cover what isn't automated yet, and are
the first step toward automating it.

## Key concepts
- **Toil** test: manual, repetitive, automatable, tactical, no lasting value, grows with service size.
- **Toil budget**: track hours per category per sprint (from on-call log and tickets); automate the top item each quarter.
- **Runbook**: steps for one alert or task. Good ones: start with "what this alert means" and "how bad is it",
  give exact commands with expected output, decision points, rollback, and when to escalate.
- **Automation ladder**: runbook → script the runbook steps (with `--dry-run`) → run it from chat/CI → self-healing
  (operator/controller) → design the problem away.
- **Idempotent**: running twice is safe. Every automation must be.

## Procedures and commands
Runbook template (store next to the alert; `runbook_url` points here):
```markdown
# <AlertName>
## What it means
<one paragraph: which SLO/symptom, user impact>
## Severity and urgency
<page/ticket; how fast it burns budget>
## Diagnose
1. <dashboard link>; check <panel>. Expected: <value>.
2. `kubectl -n tracking get pods -l app=tracking-api` → all Running?
## Mitigate
- If <condition>: `<exact command>` (rollback: `<command>`)
## Escalate
<team/rotation, when>
## History
<links to past incidents>
```
Check runbooks and alert links with the bundle tool:
```bash
srek runbook lint runbooks/ --json                          # required sections, commands present, placeholders left
srek alerts lint rules/ --runbook-dir runbooks/ --json      # every paging alert links to a runbook that exists
```
Script skeletons that behave well for operators and agents:
```python
#!/usr/bin/env python3
"""Restart stuck consumers. Dry-run by default."""
import argparse, json, subprocess, sys
p = argparse.ArgumentParser()
p.add_argument("--namespace", required=True)
p.add_argument("--yes", action="store_true", help="actually act")
p.add_argument("--json", action="store_true")
a = p.parse_args()
pods = json.loads(subprocess.run(["kubectl", "-n", a.namespace, "get", "pods", "-l", "app=consumer", "-o", "json"],
                                 check=True, capture_output=True, text=True).stdout)["items"]
stuck = [x["metadata"]["name"] for x in pods if x["status"].get("phase") != "Running"]
for name in stuck:
    cmd = ["kubectl", "-n", a.namespace, "delete", "pod", name]
    print(("RUN " if a.yes else "DRY ") + " ".join(cmd), file=sys.stderr)
    if a.yes: subprocess.run(cmd, check=True)
print(json.dumps({"stuck": stuck, "acted": a.yes}) if a.json else f"{len(stuck)} stuck")
sys.exit(0)
```
Bash: start with `set -euo pipefail`, quote variables, `trap` cleanup, check tools with `command -v`. Lint with `shellcheck`.
Go: `client-go` / `controller-runtime` for Kubernetes automation; `cobra` for CLIs; `go vet`, `golangci-lint run`;
`prometheus/client_golang` to export metrics from tools; context timeouts on every network call.
Python: `kubernetes`, `boto3`, `requests`/`httpx` with timeouts and retries (`tenacity`); `ruff`, `pytest`.

Measuring toil: tag on-call tickets/pages with a category; monthly `count by category, hours`; report top 3 and
the automation planned for each.

## Decision rules
- Automate when (time per run × runs per quarter) > a few days of engineering, or when manual steps are error-prone at 3 a.m.
- Every script that changes state: dry-run default, `--yes` to act, prints exact actions, idempotent, exits non-zero on failure, logs who ran it.
- Prefer fixing the cause (memory leak) over automating the symptom (restart pods hourly); if you must automate the symptom, file the cause ticket.
- A runbook step that says "investigate" is not a step; replace it with a command and an expected result.
- Test runbooks during game days (`kb/12`); an untested runbook is a guess.

## Pitfalls
- Runbooks that drift from reality (renamed dashboards, removed namespaces). Lint links and review after each incident.
- Automation without rate limits or blast-radius guards (restarting all pods in all namespaces).
- Scripts that hide errors (`|| true`, bare `except:`).
- Cron jobs nobody owns; every automation has an owner and alerting on its own failures.

## Versions and currency
| Component | Current | Checked |
|---|---|---|
| Python | 3.14 current major (verify); bundle tool tested on 3.15 | 2026-12-11 |
| Go | (verify) | 2026-12-11 |

## Sources
- SRE Book, Eliminating Toil: https://sre.google/sre-book/eliminating-toil/
- SRE Workbook, Eliminating Toil: https://sre.google/workbook/eliminating-toil/
- ShellCheck: https://www.shellcheck.net/
- client-go: https://github.com/kubernetes/client-go
