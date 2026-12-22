# Turn a job description into a Codex project

## Start here

1. **Extract the whole ZIP.** On Windows choose **Extract All**. On a Mac double-click the ZIP. Find the folder that contains this guide and `AGENTS.md`. Keep all of the files together, including the hidden `.agents` folder.
2. **Open the folder in Codex.** Sign in, choose the extracted `JD-to-Agent-Codex` folder as a local project and start a new chat there. In a terminal, start `codex` from inside the folder. No Python, API key or GitHub account is required for this conversation.
3. **Give it a job.** Copy the example below into the chat. Replace the museum description with your own when you are ready. A rough paragraph is enough to begin. Leave out confidential details.

> $jd-to-agent Build a specialist for this job. A museum educator designs hands-on workshops for ages 8–12, adapts activities for different access needs and writes a one-page guide for each facilitator. First refine the job description. Then build the project, include a sample workshop and give me three tasks I can use to test it. Keep the work local.

4. **Review the result.** The builder writes a fresh `runs/<role>-<revision>/bundle` folder. Ask “Show me the finished folder, missing tools and test results. What still needs a person?” Review generated code and permissions before running setup. If your environment cannot write files, open a local project with normal editing permissions.
5. **Use your new agent.** Open the new `bundle` folder itself in a separate Codex project. Read its `START-HERE.md` and ask for a real task, such as “Plan a 30-minute workshop for eight children with an alternative to handling small objects.” Compare the result to `acceptance.md`.
6. **Share only the finished project.** Ask Codex to zip just `bundle` with hidden skills included. Review for private information. Keep the parent folder, which can contain your input and test history, private.

If Codex does not recognize the skill, paste “Read .agents/skills/jd-to-agent/SKILL.md and follow it for this job.” If that file is missing, extract the complete archive again. You can copy just `.agents/skills/jd-to-agent` into your personal `~/.agents/skills/` folder to use it in other projects. Check for an existing copy first.

## Optional desktop panel

The companion window runs beside Codex. Use the steps above if you prefer to work entirely in chat. The panel needs [Python 3.11 or later with Tk](https://www.python.org/downloads/) and a recent [Codex CLI](https://developers.openai.com/codex/cli/) on your PATH. Run `codex login status` in a terminal. Sign in with `codex login` if needed. Desktop sign-in alone may not sign in the CLI.

1. Open a terminal in this extracted folder. On Windows, right-click the folder and choose **Open in Terminal**. Run `py -3 panel.py` on Windows or `python3 panel.py` on Mac or Linux. Make sure the selected Python is at least 3.11.
2. In **Build**, name one role, paste its posting or several similar postings and click **Build a new agent**. A run can take several minutes. The activity pane shows the location. Let it finish. Reopen a prior run with **Open existing run** and choose the folder that contains `bundle`.
3. In **Review & test**, use **Check offline** to verify project files. Send a sample question or run live scenarios. A scenario run uses two Codex calls. The first tries all tasks without the answer key and the second assesses those answers. Review the saved report and separately try any task that requires real software, hardware or access.
4. In **Export & publish**, choose **Save ZIP** for a local copy. GitHub is optional. Publishing needs Git, push access, a new branch name and confirmation of the destination. It does not merge. **Discard** removes a panel-created local run only after confirmation.

**Privacy and usage.** Codex uses your plan. Builds, live questions and scenario reviews send the supplied content to Codex and use allowance. Local checks and ZIP exports do not use a model. The panel stores brief, report and any conversation locally in `~/jd-to-agent-staging/`. Live chat and scenario review use the bundle’s Markdown as context. The panel requests a read-only Codex session, stages generated files itself and never installs dependencies or starts generated servers. For large projects, custom tools or real execution, open the resulting project in Codex.

**Troubleshooting.** For a failed build read the last error and inspect the run before starting again. A missing tool or access gap is not a successful test. If the CLI does not recognize a flag, use interactive project mode or update your CLI. If Python reports a missing Tk module, use a distribution with Tk or the standard chat workflow.
