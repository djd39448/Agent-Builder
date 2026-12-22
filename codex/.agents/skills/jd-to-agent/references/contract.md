# Portable project contract

The folder named `bundle` is the standalone project. Keep these paths directly inside it.

| Path | What to include |
|---|---|
| AGENTS.md | Role, priorities, routing by intent to specific project skills, KB paths, approval rules, stop conditions and first prompt. |
| START-HERE.md | Open the folder in Codex, give an example prompt, list prerequisites for each output, show how to verify results and get help. |
| README.md | Scope, defaults, source dates, commands, gaps, relevant limitations and validation status. |
| role-profile.md | Requirements and evidence, frequency, assumptions, Core mapping, credentials versus capabilities. |
| kb/00-index.md | Map requirements to KB files, skills and scenario IDs. Put each capability in a named Markdown file. |
| tools/tool-map.md | Named tool or process, tier, class, chosen route, installation or detection, duties and gaps. |
| tools/mcp.example.toml | Parseable TOML. Leave just a comment if no service is needed. |
| setup.py | Idempotent Python 3.11+ preflight. Default to inspection. Document any separate opt-in installs. |
| .agents/skills/<slug>/SKILL.md | One skill per task. Keep supporting files adjacent or use paths from the project root. |
| acceptance.md | Scenarios, coverage and gaps, following the table below. |

### Skill template

```markdown
---
name: review-brief
description: Review a new client brief for missing constraints before estimating work.
---
# Review a brief
Read kb/01-intake.md. Identify the input, numbered steps, exact tools, approval point, completion test and a pitfall. Replace this example with the real procedure.
```

Use lowercase kebab-case slugs, at most 64 characters. Frontmatter uses plain single-line values, quote descriptions containing punctuation. The name equals the folder. Reference the installed skill directly in AGENTS.md as a fallback.

### Scenario template

Create 8–15 numbered tasks with observable criteria, one row per task. Copy this header exactly. Use comma-separated skill folder names, KB basenames including .md and tool names. Each skill and KB reference must exist. Avoid pipes within cells. Keep additional coverage tables separate.

| ID | Task | Skill | KB | Tools | Expected |
|---|---|---|---|---|---|
| 1 | Estimate a job without dimensions | review-brief | 01-intake.md | Brief | Identifies missing size and defers a fixed quote |

List gaps and evidence after the table. A matching reference proves coverage only. Record actual results separately including commands, data, observed result and blockers.

### Integrations

Review a proposed server's provenance and permissions with the user before enabling it in a trusted project's `.codex/config.toml`. Do not ship active hooks or project configuration. Example syntax for a hypothetical local server:

```toml
[mcp_servers.review]
command = "review-kit"
args = ["serve"]
env_vars = ["REVIEW_KEY"]
enabled = false
```

HTTP entries use `url` and, if needed, `bearer_token_env_var` instead of a command. Keep live credentials in the user's environment. Verify configured tools in the receiving session before relying on them.

When building a missing integration, analyze the underlying interface, group operations around real tasks, build a CLI with structured JSON and nonzero errors, and default writes or costly calls to a dry run. Test against synthetic data and mocked services including failed inputs. For a new MCP kit in `mcp/<name>/` reuse those functions through the installed SDK, require confirmation for writes, document command-to-tool mapping in README.md, include discovery instructions, tests and TEST.md, and verify initialize, tools/list and a harmless tools/call using an actual stdio client.

[Codex skills](https://developers.openai.com/codex/skills/) · [MCP configuration](https://developers.openai.com/codex/mcp/) · [MCP registry](https://registry.modelcontextprotocol.io/) · [CLI-Anything](https://github.com/HKUDS/CLI-Anything)
