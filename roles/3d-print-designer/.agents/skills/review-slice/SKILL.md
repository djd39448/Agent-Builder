---
name: review-slice
description: Prepare a printer-specific slice, compare print estimates and inspect layers and toolpaths before handoff.
---

# review slice

Read `kb/07-slicing.md` from the project root. Check `tools/tool-map.md` before selecting tools.

## Inputs
Checked geometry, selected printer record and installed trusted slicer.

## Procedure
1. Read tools/SLICING.md. For supported presets use `python -B tools/slice_review.py --help` and the documented command. Get consent before the optional profile fetch. Otherwise use the matching slicer UI.
2. Check layer preview, first contact, unsupported starts, paths, clearance and final height. Record settings, time, grams and waste. If preview is unavailable, mark the hold.
3. Compare one practical alternative if useful. For cost or time comparisons, state the exact plate for each estimate, profile differences and what the price excludes. Preserve separate outputs by revision and hardware. Never initiate a print.

## Completion and pitfalls
A labeled candidate and evidence showing what is checked. Missing physical or preview evidence remains visible.
