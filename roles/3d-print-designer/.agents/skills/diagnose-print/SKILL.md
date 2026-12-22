---
name: diagnose-print
description: Investigate a failed print, poor fit or surface defect using actual measurements and a controlled retest.
---

# diagnose print

Read `kb/08-validation.md` from the project root. Check `tools/tool-map.md` before selecting tools.

## Inputs
Sample revision, failure photos, measurements and original slicer settings.

## Procedure
1. Use the inspection table in templates/project.md. Compare observed dimensions to the tolerance interval, including the sign of the deviation.
2. Separate geometry, orientation, process and machine causes. A first-layer bulge affects the base. A scale error repeats at multiple heights. Compare those predictions and measure before recommending any correction.
3. Give the operator a small retest and the precise measurement needed. Log the changed variable and invalidate affected outputs.

## Completion and pitfalls
The next test can distinguish causes and has a pass criterion. Never declare resolution from a suggested setting.
