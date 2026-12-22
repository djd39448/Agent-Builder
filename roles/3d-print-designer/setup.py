"""Optional local readiness check. No installations, changes or network."""
import json
from pathlib import Path
import shutil
import sys

base = Path(__file__).resolve().parent
paths = ["tools/printkit.py", "tools/slice_review.py", "tools/presets.json", "kb/00-index.md",
         "AGENTS.md", "examples/tray-r1/tray.stl", "templates/project.md"]
missing = [item for item in paths if not (base / item).is_file()]
skills = sorted(p.parent.name for p in (base / ".agents/skills").glob("*/SKILL.md"))
apps = {"Blender": "blender", "FreeCAD": "FreeCAD", "Inkscape": "inkscape",
        "OrcaSlicer": "orca-slicer", "Anycubic Slicer Next": "AnycubicSlicerNext"}
found = {name: bool(shutil.which(cmd)) for name, cmd in apps.items()}
for name, folder in [("Anycubic Slicer Next","AnycubicSlicerNext"), ("OrcaSlicer","OrcaSlicer")]:
    if (Path("C:/Program Files") / folder / (apps[name] + ".exe")).is_file():
        found[name] = True
ok = sys.version_info >= (3, 11) and not missing and len(skills) == 8
print(json.dumps({"local_kit_ready": ok, "python": sys.version.split()[0],
    "missing": missing, "skills": skills, "optional_apps_detected": found,
    "note": "Python 3.11+ for the tools. Apps outside PATH may need an explicit path. Verify each version, printer and material separately."}, indent=2))
sys.exit(0 if ok else 1)
