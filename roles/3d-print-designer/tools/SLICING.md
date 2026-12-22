# Review a single PLA slice

Run the commands from the role directory with Python 3.11 or newer. The script uses the Python standard library and a separately installed slicer. Supply a trusted local executable, one local **binary STL in millimeters**, and a new local output directory. These two reference configurations were tested on Windows.

| Target | Matching executable and version | Nominal XYZ limits (mm) | Material | Plate reported by slicer |
| --- | --- | --- | --- | --- |
| `kobra-x` | AnycubicSlicerNext 2.0.0.7 | 260 × 260 × 260 | Anycubic PLA | Textured PEI Plate |
| `ad5m` | OrcaSlicer 2.5.4 | 220 × 220 × 220 | Generic PLA | Cool Plate |

Both use a 0.4 mm nozzle, 0.20 mm Standard process and one filament with supports off. The slicer arranges the object and can rotate it on the plate. Automatic reorientation is disabled. Confirm the actual machine, plate, temperatures, nozzle and material separately. A mismatch calls for a new slice using the correct setup.

## Run a review

In PowerShell, adapt the executable and output paths to your installation. Use a separate revision folder for each run. Keep review files outside the role bundle.

```powershell
python -B tools/slice_review.py --target kobra-x --slicer "C:\Program Files\AnycubicSlicerNext\AnycubicSlicerNext.exe" --out "$HOME\slice-reviews\tray-kobra-r1" examples/tray-r1/tray.stl
```

The following example explicitly allows downloading the 11 Flashforge profile JSON files. It sends no model or printer data.

```powershell
python -B tools/slice_review.py --target ad5m --slicer "C:\OrcaSlicer\orca-slicer.exe" --out "$HOME\slice-reviews\tray-ad5m-r1" --fetch-profiles examples/tray-r1/tray.stl
```

Without `--fetch-profiles`, the script looks beside the executable for `resources/profiles/Anycubic` or `resources/profiles/Flashforge`. Each tree must contain `machine`, `process` and `filament` subfolders with the named JSON files in [presets.json](presets.json). A compiled `.opc` archive alone cannot supply the JSON. The download option works only for `ad5m` and requests files directly from the [OrcaSlicer v2.5.4 Flashforge profile tree](https://github.com/OrcaSlicer/OrcaSlicer/tree/v2.5.4/resources/profiles/Flashforge).

The tool verifies the SHA-256 of each source file before parsing it. It merges parent profiles before child overrides. For Anycubic's single-filament CLI, temporary settings specify white preview color, one zero flush-matrix entry and two 140 flush-vector entries. Temporary settings and the STL copy are removed after the run. A newer slicer, a local profile edit or line-ending conversion can invalidate these checks. Review the changed settings and retest before updating pins.

## Read the result

Exit status 0 means automated checks passed. Open `estimate.json` for the input and G-code hashes, profile identifiers, layer count, extrusion bounds, estimated grams, normal-mode time and warnings. Read `slicer.log` for diagnostics. Some Windows OrcaSlicer builds leave this log empty. Open `plate_1.gcode` locally in a compatible G-code viewer for layer review. Keep this machine-specific output local. The script offers no printer connection, upload or print command.

The [STL inspector](TEST.md) checks the supplied orientation against the nominal build volume before any profile request. After slicing, the tool checks one plate, generator version, settings, layer heights, header and footer counts, positive extruding XY moves on every layer and their endpoints against the nominal rectangle. It also checks for a complete executable block and usable estimates. An unsuccessful run returns nonzero. Check stderr and any log that remains, then use a fresh output folder.

**Kobra X diagnostic.** AnycubicSlicerNext 2.0.0.7 can log “Unable to create exclude triangles” when its installed profile has an empty exclusion list. The tool reports this specific condition as a review warning only when the output also has an empty list. Check all physical keep-out areas manually. Other logged slicer errors stop the review.

## Tray reference

The included 140 × 90 × 18 mm tray produced the following software estimates. Both slices reached Z = 18 mm.

| Target | Layers | Extruding XY moves | PLA | Normal time |
| --- | ---: | ---: | ---: | ---: |
| Kobra X | 90 | 51,681 | 41.88 g | 1 h 7 min 57 s |
| Adventurer 5M | 90 | 54,810 | 44.46 g | 54 min 33 s |

Review the first layer, unsupported islands, walls, gaps, seams, travel, purge paths, clamps and clearances in preview. The endpoint check does not simulate arcs, nozzle width, firmware macros or collisions. A successful slice cannot establish adhesion, dimensions after cooling, structural performance or physical fit. Record a measured test print before approving production.
