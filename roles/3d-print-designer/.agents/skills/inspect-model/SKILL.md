---
name: inspect-model
description: Check STL geometry, design clearances, orientation, material efficiency and usable bed fit before slicing.
---

# inspect model

Read `kb/04-fit.md` from the project root. Check `tools/tool-map.md` before selecting tools.

## Inputs
Model, units, critical dimensions, nozzle or process and intended orientation.

## Procedure
1. Run `python -B tools/printkit.py inspect examples/tray-r1/tray.stl --bed 220 220 220` with the actual binary STL and usable envelope. Use an appropriate editor for other formats.
2. Compare topology, shell count, bounding dimensions, load direction and critical clearances. Inspect details and wall paths. Design a fit coupon if behavior is uncertain.
3. Compare one alternative for material, waste, assembly and visible surfaces. Recheck repaired exports. Report unresolved overhangs or keep-outs.

## Completion and pitfalls
Measured geometry, tolerance plan and remaining risks are recorded. A closed mesh alone cannot establish printability.
