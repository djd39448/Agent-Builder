# jd-to-agent panel

A Claude Code mod that puts the `jd-to-agent` skill in a side panel beside the chat.

1. **Describe**: name the role, paste one or more job descriptions, pick the repo and branch.
2. **Build**: runs `meta-skill/jd-to-agent/SKILL.md` into a local staging folder (`~/jd-to-agent-staging/`), never into the repo. Shows each phase, with a toggle for the raw output.
3. **Test**: a sandbox tab to chat with the built agent (its CLAUDE.md, skills, knowledge base and MCP config), and a button that runs the scenarios in its `acceptance.md` and shows pass or fail.
4. **Ship**: **Approve** pushes the bundle to `roles/<slug>/` on the branch you chose (`add-<slug>` by default). **Discard** deletes the staging folder.

## Install

At the prompt of a terminal session (`claude`):

```
/plugin install jd-to-agent-panel --marketplace Just-Sendem/Agent-Builder
```

Answer `y` to add the marketplace, then pick the user scope. From a shell instead:

```bash
claude plugin install jd-to-agent-panel --marketplace Just-Sendem/Agent-Builder
```

In the desktop app, where `/plugin` doesn't run: click **+** next to the prompt box, then **Plugins**, **Add marketplace** with `Just-Sendem/Agent-Builder`, then **Add plugin**.

Opening Claude Code in a clone of this repo also offers to install it, from `.claude/settings.json`.

## Use

- Type `/jd-to-agent`, or ask Claude to use the jd-to-agent skill. Either one opens the panel. If you pasted job descriptions in the chat, Claude puts them in the panel for you. Check them and press **Build**.
- Builds and sandbox chats run as separate `claude -p` processes, so the CLI needs its own sign-in once: run `claude auth login` in a terminal. The panel says so if it's missing.
- Started inside a clone of Agent-Builder, the panel builds from and pushes to that clone. Anywhere else it uses `Just-Sendem/Agent-Builder` from GitHub, cloned into `~/jd-to-agent-staging/.repos/`. Approve needs push access to the repo.
- Needs macOS or Linux (the scripts are bash). A build takes about 15 to 20 minutes and costs roughly $10 to $15 in model usage.

## Settings

In the plugin's options: `stagingRoot`, `defaultRepo` (blank picks the repo as above), `buildPermissionMode`, `sandboxPermissionMode`, `judgeModel`, and `openOnSkill` (turn off to run the skill in the chat as before).

## Develop

`claude plugin validate mods/jd-to-agent-panel` and `claude plugin test mods/jd-to-agent-panel`. Bump `version` in `.claude-plugin/plugin.json` with each change so `claude plugin update` picks it up.
