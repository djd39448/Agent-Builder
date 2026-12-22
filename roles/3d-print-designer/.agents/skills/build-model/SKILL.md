---
name: build-model
description: Create or revise parametric solids, decorative prints, lettering and organic 3D models from an approved design.
---

# build model

Read `kb/03-model.md` from the project root. Check `tools/tool-map.md` before selecting tools.

## Inputs
Approved dimensions, visual treatment, named revision and expected file types.

## Procedure
1. Select an available solid, mesh or scripted route. Use the project tool map. Define named inputs and units and preserve an editable source.
2. For the supplied family use `python -B tools/printkit.py tray --out work/tray-r2` with approved parameter flags. For other forms create original geometry using a suitable installed tool. Do not force unrelated designs into a tray.
3. Export STL or 3MF with scale and STEP for appropriate solids. Regenerate and compare a changed parameter. Route the actual geometry to inspect-model.

## Completion and pitfalls
Source and outputs reopen at intended size. Identify any unexecuted modeling step. Never infer the presence of editable geometry from a render.
