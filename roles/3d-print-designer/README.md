# 3D Print Designer

Start with [the walkthrough](START-HERE.md). This self-contained Codex project turns a design conversation into editable geometry, checks, a verified-profile slice where possible, and an operator handoff. Created from [the professional description](job-description.md) with JD to Agent for Codex. It uses one lead, eight project skills, nine reference topics and two local CLIs. There are no bundled accounts or MCP servers.

- [Role and comparison postings](role-profile.md)
- [Knowledge index](kb/00-index.md) and [tool choices](tools/tool-map.md)
- [Client and release record](templates/project.md)
- [Test requests and expected outcomes](acceptance.md)
- [Geometry test record](tools/TEST.md), [slice procedure](tools/SLICING.md) and [sample evidence](examples/tray-r1/REVIEW.md)

Run `python -B setup.py` for the local check and `python -B -m unittest discover -s tools -p test_printkit.py -v` for geometry tests. Python 3.11 or later is required for those commands. Setup never installs software.

**Limits.** A simple tray is the included parametric family. Other designs require custom work. The STL checker covers binary STL topology and dimensions within its documented limits. Hardware, physical QA, real client acceptance, other machines, resin slicing and third-party GUI automation have not been tested. The two exact Windows reference profiles and their exclusions are documented in tools/SLICING.md. Consult current manufacturer information for each job.
