# Tool choices

Checked 22 December 2026. These are alternative routes for specific tasks. Start with the tools available on the operator's machine.

| Duty | Tool and class | Decision and availability | Fallback |
|---|---|---|---|
| C1, C2 | Codex, supplied references, project form | Use the project conversation, templates/project.md and an original SVG. No account connector required. | Request missing measurements, use a scaled sketch |
| C2, C3 | Inkscape, Illustrator, KeyShot and vector or rendering tools | Optional artist tools. Use approved local installations for editable curves, material previews or renders. | SVG or annotated drawing |
| C3 | Blender and its mesh utilities | Optional local app for sculpting, reliefs, color proofs and topology checks. Verify add-ons separately. | Author source and identify missing render or mesh verification |
| C3, C4 | FreeCAD, Fusion, SolidWorks, Rhino or CadQuery | Use an installed solid modeler, or author an editable script and a STEP export where appropriate. Do not imply a licensed tool is present. | Built-in tray family or tested geometry script |
| C3, C4 | Python 3.11+, tools/printkit.py | Built and tested locally. Generates an adjustable rounded tray, binary STL, SVG proof and parameters. Inspects arbitrary binary STL files within documented limits. | Slicer measurements and manual mesh checks |
| C4, C6 | Calipers, gauges, fit coupons, physical printer | Human-operated. Gather repeated measurements and photos. | Flag missing physical evidence |
| C5 | Anycubic Slicer Next, Photon Workshop | Kobra X filament CLI exercised. Check manufacturer installer for exact model. Photon uses a separate resin process, untested here. | Manufacturer UI and reviewed profile |
| C5 | OrcaSlicer, Flash Studio Desktop, Orca-Flashforge, FlashPrint | OrcaSlicer CLI exercised on Adventurer 5M. Other applications require local compatibility review. | Select profile in supported vendor UI |
| C5 | tools/slice_review.py with presets.json | Built CLI for two reference presets. Uses local Kobra X presets or explicitly requested pinned Orca JSON profiles. See SLICING.md. No printer connection. | Deliver checked geometry and manual slicing plan |
| C6, C7 | Slicer preview, ZIP, JSON, STL, 3MF, STEP, G-code | Inspect layers and archive verified files, preserve units and revision identity. | Provide an exception list with the package |

## Integrations

No MCP service is required or enabled. The local tools produce structured results and errors. Printer control, cloud submission, customer messaging and licensed app automation stay separate from the design project. Download software only from the publisher. Sources and machine-specific limits are in [the reference index](../kb/00-index.md).
