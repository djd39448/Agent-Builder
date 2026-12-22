# Key tray, revision 1

**Status — sliced for review.** This example demonstrates a digital workflow. It has no physical test result, operator release or client approval.

Open proof.svg for the dimensioned drawing. The rim is 2.4 mm thick. At the straight sections, the opening is 135.2 × 85.2 mm and the inside depth is 15.6 mm. The corners reduce available space. The outer radius is 12 mm. Confirm that the actual keys fit inside the rounded outline.

The example was generated on 22 December 2026 with `python -B tools/printkit.py tray --out examples/tray-r1` from the project root. Use another output directory to reproduce it. The editable source is [printkit.py](../../tools/printkit.py) with [parameters.json](parameters.json). The binary STL contains one closed component, 544 triangles, zero open edges and no winding conflicts. Its SHA-256 is `f3d76289ea4c25240cd8521d2430dd1ecb2492adc26cd9029c12ab82ccbc300a`.

| PLA configuration | Time estimate | Material estimate | Layers | Remaining check |
|---|---|---|---|---|
| Anycubic Kobra X, Slicer Next 2.0.0.7 | 1 h 7 min 57 s | 41.88 g | 90 | Textured PEI preset. The profile reported an empty exclusion list. Verify actual keep-outs. |
| Flashforge Adventurer 5M, OrcaSlicer 2.5.4 | 54 min 33 s | 44.46 g | 90 | Cool Plate preset. Verify the installed plate and its temperatures. |

These are independent 0.4 mm nozzle and 0.20 mm layer examples with supports off. Both reached 18 mm. The checks found extrusion on every layer and model extrusion endpoints within each nominal envelope. Estimates depend on the entire preset. They do not measure relative printer performance.

The [layer comparison](layers.png) shows projections of the extrusion paths. Both slices show a continuous base on layer 1, a finished floor on layer 12, an opening on layer 13, walls on layer 45 and a capped rim at layer 90. These views omit travel paths and physical machine limits. See the [Kobra X report](kobra-x.json) and [Adventurer 5M report](adventurer-5m.json) for exact settings and hashes.

Check the new slice, start moves and plate clearance in your own slicer before any print. The open side faces up. No assembly is required. Confirm dimensions after cooling and compare appearance under the intended lighting.
