# JD to Agent

Turn a job description into a specialist AI agent with a knowledge base, a tool inventory, reusable skills, and acceptance tests. You can build a specialist in **Claude Code** or **Codex**, or open the **3D Print Designer** in Codex and start designing immediately.

| Goal | Start here | First action |
| --- | --- | --- |
| Build an agent in Claude Code | [Claude Code setup](#claude-code) | Install the original skill or side panel. |
| Build an agent in Codex | [Codex setup](#codex) | Open `codex/` as a project and use `$jd-to-agent`. |
| Design a printable object in Codex | [3D Print Designer](#3d-print-designer) | Open `roles/3d-print-designer/` as its own project. |

[Download the repository ZIP](https://github.com/djd39448/Agent-Builder/archive/refs/heads/main.zip) and extract it, or clone it with Git.

```sh
git clone https://github.com/djd39448/Agent-Builder.git
cd Agent-Builder
```

Keep hidden folders such as `.agents` and `.claude-plugin` when copying files. Start with a fictional or public job description. Review generated files, permissions, and test results before connecting services or sharing a project.

## Claude Code

### Use the original skill

1. Copy the complete [`meta-skill/jd-to-agent/`](meta-skill/jd-to-agent/) folder, including `templates/`, to `~/.claude/skills/jd-to-agent/`. Keep an existing installation if you already have one.
2. Start a new Claude Code session in your clone. Paste the example below or substitute your own job description.
3. Review the resulting `roles/<role-slug>/` folder. Follow its README to load `CLAUDE.md`, install the role skills, and review `.mcp.json` and `setup.sh`. Try the tasks in `acceptance.md`.

> Use jd-to-agent to build a museum educator who plans hands-on workshops for ages 8–12, adapts activities for different access needs, and writes a one-page facilitator guide. Include a sample workshop and keep the work local.

### Use the Claude Code side panel

The original panel uses Bash on macOS or Linux and a signed-in Claude Code CLI. At the Claude Code prompt, run these commands one at a time to install the panel from this repository.

```text
/plugin marketplace add djd39448/Agent-Builder
/plugin install jd-to-agent-panel@agent-builder
```

If the `agent-builder` marketplace is already configured, check its source before adding it again. The original [project settings](.claude/settings.json) reference the shared `Just-Sendem/Agent-Builder` marketplace. Its [installation instructions](mods/jd-to-agent-panel/README.md) remain available.

Open `/jd-to-agent`, enter the role and job descriptions, and confirm the target repository and branch. Select **Build** to stage the role locally. Chat with it in the sandbox and run the acceptance scenarios. **Approve** pushes to the selected branch. **Discard** removes the staged run.

## Codex

1. Sign in to Codex and open the [`codex/`](codex/) subfolder as a local project. For the CLI, run `cd codex` from the repository root and then `codex`.
2. Start a new chat and paste the prompt below. If the skill is missing from the picker, ask Codex to read [`.agents/skills/jd-to-agent/SKILL.md`](codex/.agents/skills/jd-to-agent/SKILL.md) inside that project.
3. Review the generated `runs/<role>-<revision>/bundle/` folder. Open **that bundle** as a separate Codex project, read its `START-HERE.md`, and try a task from `acceptance.md`.

> $jd-to-agent Build a museum educator who plans hands-on workshops for ages 8–12, adapts activities for different access needs, and writes a one-page facilitator guide. Refine the description first, then create the project and a sample workshop. Keep the work local.

**Optional desktop panel.** This opens in a separate window alongside Codex. It requires Python 3.11 or later with Tk and a signed-in Codex CLI. From inside `codex/`, run `py -3 panel.py` on Windows or `python3 panel.py` on macOS or Linux. Use **Build**, **Review & test**, then **Export & publish** to save a ZIP or confirm a push to a new GitHub branch. The panel saves each run in `~/jd-to-agent-staging/`.

See the [Codex walkthrough](codex/START-HERE.md) for troubleshooting and the [compatibility notes](CODEX.md) for how the two editions differ.

## 3D Print Designer

This ready-to-use Codex project includes eight skills for client intake, concept selection, editable modeling, geometry checks, printer selection, slicing, troubleshooting, and delivery. You can use it independently of the builder.

1. Open [`roles/3d-print-designer/`](roles/3d-print-designer/) as its own Codex project and read [START-HERE.md](roles/3d-print-designer/START-HERE.md).
2. Paste the prompt below. Supply measurements, the exact printer model, nozzle, material, and build plate when available.
3. Approve a dimensioned drawing before requesting the editable model and STL. Check your printer profile and inspect the layers in a compatible slicer before printing.

> Design a small desk tray for my keys. Ask about fit, style, and my printer. Show me two options and wait for approval of a dimensioned drawing before making the model.

**Try the example.** Open the [tray drawing](roles/3d-print-designer/examples/tray-r1/proof.svg), [STL](roles/3d-print-designer/examples/tray-r1/tray.stl), or [layer comparison](roles/3d-print-designer/examples/tray-r1/layers.png). The geometry tools use Python 3.11 or later. From the designer folder, run `python -B setup.py` to check local prerequisites.

The [slicing guide](roles/3d-print-designer/tools/SLICING.md) covers the Anycubic Kobra X and Flashforge Adventurer 5M with 0.4 mm nozzles and PLA. These profiles were tested in software. Verify the actual plate and clearance limits, including the Kobra X profile’s empty exclusion list. The project does not start a printer.

## Other example agents

- [Android SDET](roles/android-sdet/README.md) was built from nine postings for a software development engineer in test.
- [Magellan](roles/geospatial-data-sourcing-lead/README.md) is a geospatial data sourcing lead for digital cartography.

## How the builder works

Both editions follow eight phases. They normalize the job description, research the knowledge base, inventory tools, map integrations, build missing tools, write role skills, set up acceptance checks, and deliver the project. Model calls use your account allowance. A structural check verifies file references. Test real tasks separately before relying on the agent.

[Claude Code plugin installation](https://code.claude.com/docs/en/plugins/install) · [Codex skills](https://developers.openai.com/codex/skills/) · [CLI-Anything](https://github.com/HKUDS/CLI-Anything) · [MCP registry](https://registry.modelcontextprotocol.io)
