# Key tray and binary STL inspection

Run these commands in the role directory, one level above `tools`. Use Python 3.11 or newer. On Windows, substitute `py -3.11` for `python` if needed. All work is local and uses the Python standard library.

## Make a first revision

```sh
python -B tools/printkit.py tray --out tray-r1 --width 140 --depth 90 --height 18 --wall 2.4 --floor 2.4 --radius 12
python -B tools/printkit.py inspect tray-r1/tray.stl
```

The six values shown are the defaults in millimeters. Width, depth and height describe the outside envelope along X, Y and Z. Radius measures the outside corners in plan. The opening is 135.2 × 85.2 mm with a 9.6 mm inside radius and 15.6 mm usable depth. Check the intended keys against the rounded corners.

Each value must be finite and positive. Keep the floor thinner than the total height. Set the corner radius above the wall thickness and below half the shorter outside side. These constraints define the geometry. Choose wall and floor thicknesses appropriate to the printer, material and slicing profile.

The command creates a new directory and refuses any existing destination. Use a fresh revision name for every change. After an interrupted write, check the folder for partial files.

| File | Use |
| --- | --- |
| `proof.svg` | Open locally in a browser for the top and sectional views. Use the printed numbers for dimensions. |
| `parameters.json` | Keep the six values and inspection report with the revision. To edit the design, rerun the command with changed values and a new output folder. |
| `tray.stl` | Import into a slicer in millimeters, flat base down at Z = 0 and opening up. Each quarter circle uses 16 straight segments. |

The default mesh has 544 triangles, 274 vertices and approximately 46,106.3 mm³ of enclosed solid volume. Sliced filament use depends on walls, infill, adhesion and other profile settings.

## Inspect any binary STL

```sh
python -B tools/printkit.py inspect "another model.stl" --bed 200 190 175
```

The example limits are illustrative. Substitute the usable X, Y and Z spans from the exact printer profile after allowing for margins. Omit `--bed` to skip fit testing. STL is unitless and this tool assumes mm. An exact-size fit passes. Only the axis-aligned dimensions in the supplied orientation are compared, assuming translation is possible. Check placement, rotation, plate shape, exclusions, brim, tool clearance and layer preview in the slicer before use.

Each operation writes JSON to standard output. Scripts should also check the exit status.

| Exit | Meaning |
| --- | --- |
| 0 | Geometry checks passed and any supplied size limits were met. |
| 1 | A readable mesh failed an edge, winding, volume, degeneracy or size check. Inspect the counts and `fits_bed`. |
| 2 | Invalid arguments, file access error, malformed binary STL or non-finite data. See `error`. |

The inspector requires an 80-byte header, a positive little-endian facet count and exactly 50 bytes per facet. It checks finite coordinates and normals, zero-area triangles, two uses per undirected edge and opposite traversal directions. Face order determines orientation, irrespective of the stored normal direction. Each vertex-connected component must have positive signed volume. Invalid meshes return null volume. Exact coordinate matching can flag tiny gaps. Inward nested shells can fail this conservative check.

Edge checks cannot rule out self-intersection, touching shells, nonmanifold vertices or overlapping volumes. Memory grows with mesh size. Use a mesh repair tool and slicer preview for difficult models. The tool produces no machine instructions and cannot certify a physical print.

## Run the tests

```sh
python -B -m unittest discover -s tools -p test_printkit.py -v
```

Expect 10 passing tests. They cover independent tetrahedron fixtures, tray volume, custom dimensions, missing and duplicate facets, reversed faces and shells, collapsed triangles, malformed and non-finite inputs, exact and oversized bed fits, invalid parameters, SVG parsing and overwrite protection. Temporary test outputs are removed automatically.
