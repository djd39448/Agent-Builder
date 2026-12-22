---
name: deliver-design
description: Package a reviewed 3D design with an editable source, operator guide, revision record and explicit release status.
---

# deliver design

Read `kb/09-release.md` from the project root. Check `tools/tool-map.md` before selecting tools.

## Inputs
Revision, approval evidence, geometry and any applicable checked slicer results.

## Procedure
1. Compare the manifest with the revision log. Check filenames, units and target profile and remove old drafts, secrets and unintended client information.
2. Include a plain-language operator guide, project files, estimates, preview notes and physical checks outstanding. Use a local ZIP and reopen it. Exclude machine jobs for unknown targets.
3. Name the demonstrated evidence stage and next decision. Record measurements and customer acceptance only when received. Do not publish or send without authorization.

## Completion and pitfalls
Another operator can repeat the work. A wrong-profile job, unresolved safety issue or missing inspection blocks a claim of readiness.
