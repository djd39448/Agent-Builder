"""Slice one local binary STL for review. No printer control or upload."""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote

import printkit


MANIFEST = Path(__file__).with_name("presets.json")
FLASH_BASE = "/OrcaSlicer/OrcaSlicer/v2.5.4/resources/profiles/Flashforge/"
GENERATORS = {"ad5m": "OrcaSlicer 2.5.4", "kobra-x": "AnycubicSlicerNext 2.0.0.7"}
EXCLUSION_ERROR = "Slic3r::GUI::PartPlate::calc_exclude_triangles:Unable to create exclude triangles"


def local(path):
    for candidate in (path, path.absolute()):
        if str(candidate).startswith(("//", "\\\\")) or ";" in str(candidate):
            raise ValueError("Use local paths without semicolons.")
    resolved = path.resolve()
    if str(resolved).startswith(("//", "\\\\")) or ";" in str(resolved):
        raise ValueError("Use local paths without semicolons.")
    return resolved


def download(relative):
    # Fixed origin and tag. Do not follow redirects or send credentials.
    connection = http.client.HTTPSConnection("raw.githubusercontent.com", timeout=20)
    try:
        connection.request("GET", FLASH_BASE + quote(relative))
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f"Profile download returned HTTP {response.status} for {relative}")
        return response.read(256 * 1024)
    finally:
        connection.close()


def prepare_profiles(preset, directory, fetch, work, kobra):
    for kind, chain in preset["profiles"].items():
        merged = {}
        for item in chain:
            relative = f"{kind}/{item['name']}.json"
            if fetch:
                data = download(relative)
            else:
                path = local(directory / relative)
                if not path.is_file():
                    raise ValueError(f"Missing {relative}. See SLICING.md for profile options.")
                data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise ValueError(f"Unexpected profile bytes for {relative}. Check the slicer version.")
            profile = json.loads(data)
            if profile["name"] != item["name"] or profile.get("inherits", "") != merged.get("name", ""):
                raise ValueError(f"Unexpected profile inheritance in {relative}")
            merged.update(profile)
        merged.pop("inherits", None)
        if merged.get("post_process"):
            raise ValueError("External post-processing is unsupported.")
        if kobra and kind == "filament":
            merged.update(filament_colour=["#FFFFFF"], default_filament_colour=["#FFFFFF"])
        if kobra and kind == "process":
            merged.update(flush_volumes_matrix=["0"], flush_volumes_vector=["140", "140"])
        (work / f"{kind}.json").write_text(json.dumps(merged), encoding="utf-8")


def run_slicer(binary, work, log_path):
    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE", "TEMP", "TMP"):
        folder = work / key
        folder.mkdir()
        env[key] = str(folder)
    options = {}
    if os.name == "nt":
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
        options.update(startupinfo=startup, creationflags=subprocess.CREATE_NO_WINDOW)
    command = [
        str(binary), "model.stl", "--datadir", env["APPDATA"],
        "--load-settings", "machine.json;process.json", "--load-filaments", "filament.json",
        "--arrange", "1", "--orient", "0", "--slice", "0", "--outputdir", str(work),
        "--debug", "2",
    ]
    with log_path.open("xb") as log:
        result = subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT, timeout=600, **options)
    if result.returncode:
        raise ValueError(f"Slicer exited {result.returncode}. Inspect slicer.log.")
    if list(work.glob("*.gcode")) != [work / "plate_1.gcode"]:
        raise ValueError("Expected exactly one G-code plate. Inspect slicer.log.")


def read_plate(path, target, preset):
    kobra = target == "kobra-x"
    profiles = preset["profiles"]
    expected = {
        "printer_model": preset["printer_model"],
        "printer_settings_id": profiles["machine"][-1]["name"],
        "print_settings_id": profiles["process"][-1]["name"],
        "filament_settings_id": profiles["filament"][-1]["name"],
        "nozzle_diameter": "0.4", "layer_height": "0.2", "filament_type": "PLA",
        "use_relative_e_distances": "1", "enable_support": "0",
        "curr_bed_type": "Textured PEI Plate" if kobra else "Cool Plate",
        "printable_area": "0x0,260x0,260x260,0x260" if kobra else "-110x-110,110x-110,110x110,-110x110",
        "printable_height": str(preset["bed_mm"][2]),
    }
    low, high = (0, 260) if kobra else (-110, 110)
    fields, positions, levels, counts = {}, {}, [], []
    mins, maxs = [high, high], [low, low]
    generated = finished = False
    declared = None
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for data in file:
            digest.update(data)
            if data.startswith(b";"):
                line = data.decode("utf-8", errors="replace").rstrip("\r\n")
                if line.startswith("; generated by " + GENERATORS[target] + " on "):
                    generated = True
                elif line.startswith("; total layer number: "):
                    declared = int(line.split(":")[1])
                elif line == "; EXECUTABLE_BLOCK_END":
                    finished = True
                elif line == ";LAYER_CHANGE":
                    counts.append(0)
                elif line.startswith(";Z:"):
                    levels.append(float(line[3:]))
                elif " = " in line:
                    key, value = line[2:].split(" = ", 1)
                    fields[key] = value.strip().strip('"')
                continue
            if not counts or finished or not data.startswith((b"G0 ", b"G1 ")):
                continue
            move = {axis: float(n) for axis, n in re.findall(rb" ([XYE])(-?[0-9.]+)", data.split(b";")[0])}
            positions.update(move)
            if move.get(b"E", 0) > 0 and (b"X" in move or b"Y" in move):
                counts[-1] += 1
                for i, axis in enumerate((b"X", b"Y")):
                    value = positions[axis]
                    if not low <= value <= high:
                        raise ValueError("Extrusion endpoint outside the nominal bed.")
                    mins[i], maxs[i] = min(mins[i], value), max(maxs[i], value)
    if not generated or not finished:
        raise ValueError(f"Expected complete output from {GENERATORS[target]}.")
    for key, value in expected.items():
        if fields.get(key) != value:
            raise ValueError(f"Expected {key} = {value}, found {fields.get(key)!r}.")
    if (not counts or not all(counts) or len(levels) != len(counts) or declared != len(counts)
            or int(fields["total layers count"]) != len(counts)
            or not all(a < b <= preset["bed_mm"][2] for a, b in zip([0] + levels, levels))):
        raise ValueError("Inconsistent layer count, layer heights or extrusion moves.")
    grams = float(fields["filament used [g]"])
    estimate = fields["estimated printing time (normal mode)"]
    if (not math.isfinite(grams) or grams <= 0
            or not re.fullmatch(r"(?:\d+[dhms] ?)+", estimate)
            or not re.search("[1-9]", estimate)):
        raise ValueError("Missing or invalid slicer estimates.")
    return dict(generator=GENERATORS[target], settings=expected, plate=fields["curr_bed_type"],
                layers=len(counts), top_layer_mm=levels[-1], extrusion_moves=sum(counts),
                extrusion_xy_bounds_mm=[mins, maxs], filament_g=grams, normal_time=estimate,
                gcode_sha256=digest.hexdigest(), excluded_area=fields.get("bed_exclude_area"))


def review(args):
    kobra = args.target == "kobra-x"
    if kobra and args.fetch_profiles:
        raise ValueError("Kobra X uses installed Anycubic profiles only.")
    source, binary, out = map(local, (args.file, args.slicer, args.out))
    if source.suffix.lower() != ".stl" or not source.is_file():
        raise ValueError("Select one local binary STL.")
    allowed = ["anycubicslicernext"] if kobra else ["orca-slicer", "orcaslicer"]
    if not binary.is_file() or binary.name.lower().removesuffix(".exe") not in allowed:
        raise ValueError("Select the matching slicer executable. See SLICING.md.")
    vendor = "Anycubic" if kobra else "Flashforge"
    directory = binary.parent / "resources" / "profiles" / vendor
    preset = json.loads(MANIFEST.read_bytes())[args.target]
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        work = Path(temp)
        model = work / "model.stl"
        shutil.copyfile(source, model)
        with model.open("rb") as file:
            geometry = printkit.inspect(file, preset["bed_mm"])
            if not geometry["ok"]:
                raise ValueError("STL failed geometry or bed checks. Run printkit.py inspect for details.")
            file.seek(0)
            stl_hash = hashlib.file_digest(file, "sha256").hexdigest()
        prepare_profiles(preset, directory, args.fetch_profiles, work, kobra)
        log = out / "slicer.log"
        run_slicer(binary, work, log)
        plate = work / "plate_1.gcode"
        result = read_plate(plate, args.target, preset)
        warnings = []
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            if "[error]" in line.lower() or "[fatal]" in line.lower():
                if not (kobra and line.endswith(EXCLUSION_ERROR) and result["excluded_area"] == ""):
                    raise ValueError("Slicer logged an error. Inspect slicer.log.")
                warnings.append("Empty Kobra exclusion list. Confirm all physical keep-outs manually.")
        report = dict(ok=True, target=args.target, stl_sha256=stl_hash, size_mm=geometry["size_mm"],
                      bed_mm=preset["bed_mm"], review_required=True, warnings=warnings, **result)
        plate.rename(out / "plate_1.gcode")
    (out / "estimate.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", required=True, choices=GENERATORS)
    parser.add_argument("--slicer", required=True, type=Path, help="Trusted local slicer executable")
    parser.add_argument("--out", required=True, type=Path, help="New local review directory")
    parser.add_argument("--fetch-profiles", action="store_true", help="Download pinned AD5M presets only")
    parser.add_argument("file", type=Path, help="One binary STL in millimetres")
    try:
        print(json.dumps(review(parser.parse_args()), indent=2))
        return 0
    except (OSError, ValueError, OverflowError, KeyError, http.client.HTTPException,
            subprocess.SubprocessError) as exc:
        print(json.dumps(dict(ok=False, error=str(exc))), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
