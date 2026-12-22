# Flashforge routing

_Reviewed 22 December 2026. Confirm local versions and equipment._

Confirm model, suffix, nozzle, build plate, filament and firmware with the operator. Adventurer 5M and 5M Pro have separate profiles. Do not assume that a file for one works on the other. For an AD5X or another model, select that machine's profile and confirm material system, tool assignments and file support independently.

**Adventurer 5M reference.** The manual lists a 220 × 220 × 220 mm envelope. The exercised OrcaSlicer 2.5.4 preset is Flashforge Adventurer 5M 0.4 Nozzle with 0.20mm Standard and Generic PLA. Its XY coordinates are centered. Check origin and the visible bed in Preview instead of shifting coordinates by hand. Review the actual import scale and adhesion footprint.

Flashforge lists Flash Studio Desktop as successor to Orca-Flashforge. Verify current model support before choosing it. For a compatible older installation use the manufacturer's Orca-Flashforge or FlashPrint workflow. Select machine and nozzle first, then material and process. Import, verify scale, orient, slice, preview and export in the format the operator's actual firmware accepts. A project archive and a machine job serve different purposes. Never rename G-code to create a proprietary job format.

Sources include [Adventurer 5M manual](https://wiki.flashforge.com/resource/adventurer_series_manual/adventurer_5m_manual.pdf), [Flashforge software](https://www.flashforge.com/pages/flash-studio-desktop), [legacy quick start](https://www.flashforge.com/a/docs/orca-flashforge/orca-flashforge-quick-start-guide) and [versioned Orca profiles](https://github.com/OrcaSlicer/OrcaSlicer/tree/v2.5.4/resources/profiles/Flashforge).
