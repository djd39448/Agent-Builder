# Design for additive manufacturing

_Reviewed 22 December 2026. Confirm local versions and equipment._

Record intended units. For STL, confirm one independent measured dimension after import. Compare the bounding box in the intended orientation to the usable bed after reserving space for adhesion, excluded areas and purge structures. A part that fits the nominal rectangular envelope can still hit a clip or exceed travel limits. Split large objects along a low-stress interface and key the alignment. Consider layer separation across tension loads. Prefer a stable broad base and keep supports off cosmetic faces when possible.

Estimate perimeter count from the chosen extrusion width, then verify actual paths. A thin wall may vanish or be widened by the slicer. Replace an unsupported ledge with a chamfer, rotate the part or add accessible supports. Check bottom edge expansion and elephant-foot compensation. Never specify one clearance for every printer.

For a 20.00 mm measured pin, test holes of 20.20, 20.40 and 20.60 mm on a small coupon in the same orientation and material. These are exploratory diametral differences, respectively 0.10, 0.20 and 0.30 mm per side. Measure the printed holes and use the smallest reliably acceptable fit. For a box opening, subtract both wall thicknesses. Check rounded corners against the actual part.

Run `python -B tools/printkit.py inspect examples/tray-r1/tray.stl --bed 220 220 220` for a binary STL. Investigate nonpositive volume, conflicting faces, open boundaries and unexpected shells. The check does not certify self-intersections, wall thickness, supports or loads. Inspect in a mesh editor and slicer too. Verify after repairs.

Sources include [Prusa modeling guidance](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135), [Blender toolbox](https://docs.blender.org/manual/en/3.6/addons/mesh/3d_print_toolbox.html) and [test limits](../tools/TEST.md).
