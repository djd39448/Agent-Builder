# jd-to-agent

## Codex edition

Open [codex](codex/START-HERE.md) as its own Codex project and ask `$jd-to-agent` to build a specialist. The optional standalone panel works alongside a signed-in Codex CLI. See [migration and checks](CODEX.md).

The [3D Print Designer](roles/3d-print-designer/START-HERE.md) is a complete standalone example. Open its folder directly in Codex. It includes eight skills, editable geometry, a dimensioned drawing and slicing checks for two printer profiles.

## Claude edition

Give it a job description; get back everything a fresh Claude session needs to work as that specialist:
a knowledge base, a tool inventory, each tool mapped to an MCP server (or a new one built where none
exists), the role's skills, and a bootstrap (`CLAUDE.md`, `.mcp.json`, `setup.sh`).

```
meta-skill/jd-to-agent/        the generic skill (SKILL.md + templates/)
roles/android-sdet/            first output: Android SDET, from 9 real postings
roles/geospatial-data-sourcing-lead/   "Magellan": Geospatial Data Sourcing Lead (digital cartographer)
```

## Use the meta-skill
Install `meta-skill/jd-to-agent/` into `~/.claude/skills/jd-to-agent/` (or accept it from the skill card
in Claude), then: "Use jd-to-agent on this job description: …". It runs 8 phases: normalize the JD,
research the KB, inventory tools, map tools to MCPs (connectors → official → registries → CLI-Hub),
build missing MCPs with the CLI-Anything method, write role skills, bootstrap and acceptance check,
deliver.

## Use the panel (recommended)
`mods/jd-to-agent-panel/` puts the meta-skill in a side panel in Claude Code: paste job descriptions, build
into a local staging folder, chat with the agent in a sandbox, run its acceptance scenarios, then Approve
(push) or Discard. Install it at a `claude` prompt:

```
/plugin install jd-to-agent-panel --marketplace Just-Sendem/Agent-Builder
```

Then type `/jd-to-agent`, or ask Claude to use the jd-to-agent skill: both open the panel. Details in
`mods/jd-to-agent-panel/README.md`.

## Use the Android SDET bundle
See `roles/android-sdet/README.md`.

## Use the Geospatial Data Sourcing Lead bundle (Magellan)
See `roles/geospatial-data-sourcing-lead/README.md`.

## References
- CLI-Anything (method used to build missing tools): https://github.com/HKUDS/CLI-Anything
- MCP registry: https://registry.modelcontextprotocol.io
