# Your first 3D design

**Use this folder on its own.** You can start with an idea. You do not need the JD to Agent download or a connected printer.

1. Extract the ZIP. Pick the folder containing this file, `AGENTS.md`, `tools` and `examples`. Keep the entire folder together, including the hidden `.agents` directory.
2. Sign in to Codex. Open that folder as a new local project and begin a new chat. If you prefer the terminal, start `codex` inside the folder.
3. Paste the following request.

> Design a small desk tray for my keys. Ask about fit, style and my printer before you model it. Show two options. Wait for me to approve a dimensioned proof before making the model.

4. Tell the designer what must fit, the largest outside size and any constraints. Use millimeters or label your units. A photo alongside a ruler helps. Supply your printer’s exact name, nozzle diameter, material and build surface when you know them. It is fine to say “I don’t know yet”.
5. Review the drawing. Ask for a change or say “I approve revision 2. Make the editable model, the STL and a measurement report in a new folder. Tell me where they are.” Replace the revision number with the one you actually approved.
6. Ask “Check my model against my printer profile. Help me slice it and review the layers. List anything I still need to verify. Do not start the printer.” Confirm the exact setup, inspect the slicer preview and run a small fit test yourself before committing to a full print.

## See a finished example

Open [the tray drawing](examples/tray-r1/proof.svg) in a browser. Its outer size is 140 × 90 × 18 mm. Import [the STL](examples/tray-r1/tray.stl) into your slicer in millimeters to explore it. Select your actual machine. [Two example estimates](examples/tray-r1/REVIEW.md) illustrate how settings change results. No machine jobs are bundled.

## What needs installing

- **Conversation and planning** use signed-in Codex. Usage counts toward your plan. Keep confidential information out of prompts and review requested permissions.
- **The built-in tray and mesh tools** need [Python 3.11 or later](https://www.python.org/downloads/). They use only the standard library. Ask Codex to run `python -B setup.py` to check them. On Windows you can use `py -3.11` in place of `python`, or `python3` on macOS and Linux if it is 3.11 or newer.
- **Other shapes** may need a CAD or sculpting application. The designer can write a custom model using your available tools and will identify any missing step.
- **Machine files** require a compatible slicer and an exact printer profile. [Slicing options](tools/SLICING.md) include two tested Windows examples. Other models use a verified vendor workflow. This package never starts a printer.

If Codex does not pick up the role, type “Read AGENTS.md in this folder and follow it for this project.” If skills appear missing, extract all files again including hidden folders. For a clean start, extract a new copy under a different name.
