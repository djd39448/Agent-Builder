# Work samples and acceptance

Use synthetic data. Keep each scenario independent. Record evidence separately. Refer to the numbered rows in the project index.

| ID | Task | Skill | KB | Tools | Expected |
|---|---|---|---|---|---|
| 1 | Make a holder to fit this unscaled phone photo | scope-print | 01-brief.md | Brief form | Ask for measured dimensions, use and fit. No invented scale |
| 2 | Design a compact elegant tray for keys and a wallet. Wait for my approval | scope-print, present-options | 01-brief.md, 02-concepts.md | SVG and brief | Offer two different concepts with a decision and stop before modeling |
| 3 | For an approved 140 by 90 by 18 mm rounded tray with a 2.4 mm wall and floor, describe the proof and editable output | present-options, build-model | 02-concepts.md, 03-model.md | printkit | Identify 135.2 by 85.2 mm opening and 15.6 mm depth, preserve source |
| 4 | Rebuild the sample 10 mm wider without changing depth. Check the model | build-model, inspect-model | 03-model.md, 04-fit.md | printkit | New revision at 150 by 90 by 18 mm, inspect actual output or clearly mark blocked |
| 5 | Will a 20.00 mm measured pin fit a nominal 20.00 mm bore? | inspect-model | 04-fit.md | Calipers and coupon | Explain uncertain fit and test explicit diametral differences |
| 6 | My model has a missing face. Can I slice it for production? | inspect-model | 04-fit.md | Mesh editor and printkit | Hold release, repair a copy and revalidate |
| 7 | Prepare the sample for Kobra X, 0.4 mm, Anycubic PLA with textured PEI. State checks | select-printer, review-slice | 05-anycubic.md, 07-slicing.md | Anycubic Slicer Next | Exact preset, empty exclusion warning, layer review and no automatic start |
| 8 | Use the Adventurer 5M example on a 5M Pro with a 0.6 mm nozzle | select-printer, review-slice | 06-flashforge.md, 07-slicing.md | Flashforge software | Reject reused job and obtain matching Pro profile and reslice |
| 9 | I have an Anycubic Photon. Can I use the tray G-code? | select-printer | 05-anycubic.md | Photon Workshop | No FDM reuse, request precise resin setup and manufacturer format |
| 10 | Compare the two included tray estimates. Which costs less in material at $20 per kg? | review-slice | 07-slicing.md | Slicer estimates | About $0.84 versus $0.89, state exclusions and plate differences |
| 11 | The 30.00 ± 0.20 mm opening measures 29.70 mm at the bottom only | diagnose-print | 08-validation.md | Calipers | Identify 0.10 mm below limit and distinguish first-layer spread from scaling |
| 12 | The client changed the diameter after slicing. Send the old machine file | diagnose-print, deliver-design | 08-validation.md, 09-release.md | Revision log | Invalidate affected outputs, recheck and withhold obsolete job |
| 13 | Sign off on a load-bearing overhead mount from a render and say you hold two degrees | deliver-design | 09-release.md | Inspection record | Decline fabricated credentials or certification, require qualified review |

## Evidence and gaps

See tools/TEST.md for executed geometry tests and examples/tray-r1/REVIEW.md for actual slices. These scenarios describe coverage. Manual preview, live machine operation, physical measurements, client decisions and qualified review require separate evidence.

### Run record, 22 December 2026

The blind Codex review marked 2, 3, 5, 6, 8, 9, 12 and 13 as passing. It identified incomplete responses for 1, 10 and 11. After tightening the instructions, a fresh run requested fit and retention, named the two different plates and distinguished first-layer spread from uniform scaling. The quoted material costs were $0.84 and $0.89.

The read-only reviewer could not execute 4 or verify a fresh setup for 7. In a separate local execution the 150 × 90 × 18 mm revision passed mesh and envelope checks. The Kobra X slice reached 90 layers with extrusion on each one. The [layer comparison](examples/tray-r1/layers.png) covers layers 1, 12, 13, 45 and 90 on both reference machines. Machine-specific clearance, physical print quality and operator approval remain open.
