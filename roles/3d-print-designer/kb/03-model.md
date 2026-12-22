# Editable geometry and artwork

_Reviewed 22 December 2026. Confirm local versions and equipment._

Choose a parametric solid for fitted parts, bosses, slots and assemblies. Put measured inputs, design offsets and tolerances in separate named parameters. Sketch from functional datums, constrain critical faces, add cuts and joins, then cosmetic rounds. For organic work, keep a subdividable source in Blender, check silhouette from multiple angles, apply scale to a duplicate, preserve sharp interfaces with separate solids and inspect again after remeshing. Verify physical size on reimport.

For lettering or logos, request authorized vector artwork. Keep a text master and convert a production copy to closed paths in Inkscape. Resolve overlaps and counters. Import as curves, give strokes real thickness, then union raised graphics or cut recessed shapes. Test the thinnest stroke and smallest opening in the layer preview. Color by separate registered parts when appropriate. A plain STL carries no dependable color assignments.

For the included tray family, run `python -B tools/printkit.py tray --width 140 --depth 90 --height 18 --wall 2.4 --floor 2.4 --radius 12 --out work/tray-r2`. Preserve the Python source and parameters. For other geometries author a purpose-built model. A minimal optional CadQuery starting point in a fresh directory follows. Confirm the installed API first.

```python
import cadquery as cq
w, d, h, bore = 45, 25, 6, 4
part = cq.Workplane("XY").box(w, d, h).edges("|Z").fillet(3)
part = part.faces(">Z").workplane().hole(bore)
assert part.val().isValid()
cq.exporters.export(part, "spacer.step")
cq.exporters.export(part, "spacer.stl")
```

This optional example is separate from the tested tray. Confirm hole allowance on a coupon. Never just rename extensions. Retain the native solid or script for revision even when delivering STEP.

Sources include [CadQuery export documentation](https://cadquery.readthedocs.io/en/latest/importexport.html), [Blender mesh checks](https://docs.blender.org/manual/en/3.6/addons/mesh/3d_print_toolbox.html) and [Inkscape paths](https://inkscape-manuals.readthedocs.io/en/latest/objects-to-paths.html). Verify local menu labels.
