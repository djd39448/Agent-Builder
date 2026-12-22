# JD to Agent for Codex

Reviewed source revision a25d286. The original 202 tracked files include the marketplace, default settings, eight-phase skill and templates, Claude panel and tests, two example roles and a staged SRE example. Existing Claude projects stay usable. The Codex edition generates new Codex projects. It does not silently activate existing Claude servers, convert the old roles or publish the unapproved SRE fixture.

| Original behavior | Codex implementation |
|---|---|
| Claude skill and templates | Project-local .agents/skills/jd-to-agent and references/contract.md, plus a project entry point in AGENTS.md |
| Slash command and Claude-specific UI hooks | Explicit $jd-to-agent, natural language in the project, or a separate cross-platform Tk window. The Claude panel API and automatic side-panel opening are host-specific. |
| Headless Claude subprocess | Codex exec with JSON events, ephemeral read-only session, prompt on stdin and a schema for returned text files. The local runner checks paths and creates the project. |
| Build staging | Fresh runs inside the interactive project or ~/jd-to-agent-staging for the panel. Report, chat and input stay outside bundle. |
| Persona, capabilities and connectors | AGENTS.md, indexed KB, project skills and disabled TOML examples. Review servers and install prerequisites separately in the destination project. |
| Sandbox and scenarios | Temporary copy for chat and test. Offline reference checks, then blind tasks in one model call and assessment in a second. No automatic setup or generated MCP activation. Verify executable tasks in the interactive role project. |
| Approve, push or discard | Local ZIP, explicit confirmation to push a new role to a new GitHub branch, or confirmed deletion of a recognized panel run. No default shared repo or automatic merge. |

The panel deliberately keeps build and scenario execution separate from running generated tools. A model assessment is a review. A measured result requires actual execution. The Codex app workflow supports deeper tool use and interactive setup once the project is reviewed.

## Verification

Use Python 3.11 or newer. From this checkout run `python -B tests/test_codex.py`. Git testing uses an isolated local fixture and permits only file transport. The designer includes a separate geometry suite and applied slicing evidence. The packaging entry points are codex/ and roles/3d-print-designer/. Preserve hidden skills. Exclude local runs, generated profiles and machine files.

A live Codex CLI structured build of a fictional museum workshop planner generated six project skills, six topics and ten acceptance tasks. Its preflight reported zero structural issues on two runs. The example designer was built interactively using the same eight-phase skill. It uses two local CLIs with no required MCP services.

[Skills](https://developers.openai.com/codex/skills/) · [Non-interactive runs](https://developers.openai.com/codex/noninteractive/) · [MCP](https://developers.openai.com/codex/mcp/)
