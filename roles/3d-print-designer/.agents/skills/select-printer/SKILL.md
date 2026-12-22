---
name: select-printer
description: Match an exact Anycubic or Flashforge machine, nozzle, material and build plate to a supported slicing workflow.
---

# select printer

Read `kb/05-anycubic.md` and `kb/06-flashforge.md` from the project root. Check `tools/tool-map.md` before selecting tools.

## Inputs
Printer label including suffix, firmware, material, nozzle or resin process, actual plate and output format.

## Procedure
1. Compare the operator details with the specific manufacturer's documentation and installed slicer profile. Run `python -B setup.py` to find optional apps.
2. Route resin to a verified resin workflow. Route filament to compatible machine, nozzle, process and material presets. Check plate origin, exclusions and color slots.
3. Record exact matches in the project record. If any critical detail is missing, give a neutral model and ask for the minimum missing information.

## Completion and pitfalls
Verified setup or a clear hold. Never substitute a sibling model, nozzle or firmware target.
