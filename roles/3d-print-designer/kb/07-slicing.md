# Slice, compare and inspect

_Reviewed 22 December 2026. Confirm local versions and equipment._

Record the exact setup and source revision before generating a candidate. Review imported settings, custom start and end code, extruder assignments and any post-processing. Use trusted profiles. Never execute embedded scripts or send a job. Read [local CLI instructions](../tools/SLICING.md) for the two supported examples. Use the slicer UI for other verified machines.

1. Import the verified geometry at its actual size. Orient to protect load paths, the first layer and visible faces. Check plate boundary, origin, purge and exclusions.
2. Select a compatible baseline. Record plate, filament, nozzle, layer height, line width, walls, top and bottom layers, infill, supports, brim, seam placement, speeds and thermal settings. Derive limits from the verified preset and material data.
3. Inspect first layer coverage, thin features, the first layer over each cavity, bridges, floating islands, support access, travel moves and the last closing surfaces. View by feature and by layer. Confirm that critical wall paths actually exist. Keep a screenshot or describe the exact inspected layers.
4. Compare variants at fixed machine and material. Record slicer estimates for duration, filament and waste, including purge where available. Material estimate = grams used ÷ 1000 × price per kg. Label labor, failures, electricity and packaging separately if requested. Do not use solid model volume as spool consumption.
5. Save the project and settings, inspect the output metadata and hash, and record remaining checks. A successful CLI exit cannot prove physical fit, adhesion or a good finish. Keep a candidate on hold when preview or machine checks are outstanding.

Sources include [Orca CLI options](https://github.com/OrcaSlicer/OrcaSlicer/wiki/cli_misc), [actions](https://github.com/OrcaSlicer/OrcaSlicer/wiki/cli_actions) and the two brand guides in this folder.
