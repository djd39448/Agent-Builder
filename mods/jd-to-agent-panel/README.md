# jd-to-agent-panel

A Claude Code mod that adds `/jd-to-agent`: a side panel for turning job descriptions into an agent bundle with the `meta-skill/jd-to-agent` skill.

1. **Describe**: name the role, paste one or more job descriptions, pick the repo and branch.
2. **Build**: runs the skill in a local staging folder (`~/jd-to-agent-staging/` by default), never in the repo. Shows progress, with a toggle for the raw output.
3. **Test**: a sandbox tab where you chat with the built agent (its CLAUDE.md, skills, knowledge base and MCP config), and a button that runs the scenarios in its `acceptance.md` and shows pass or fail.
4. **Ship**: **Approve** pushes the bundle to `roles/<slug>/` on the branch you chose. **Discard** deletes the staging folder.

Load it in a session with:

```bash
claude --plugin-dir ./mods/jd-to-agent-panel
```

It needs the `claude` CLI signed in on its own (`claude auth login`), since builds and sandbox chats run as `claude -p` children.

Settings (in the mod's options): `stagingRoot`, `defaultRepo`, `buildPermissionMode`, `sandboxPermissionMode`, `judgeModel`.

Checks: `claude plugin validate mods/jd-to-agent-panel` and `claude plugin test mods/jd-to-agent-panel`.
