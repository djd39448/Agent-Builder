"""Create a rounded key tray or inspect a binary STL. All dimensions use mm."""
from __future__ import annotations

import argparse
import io
import json
import math
from pathlib import Path
import struct
import sys


DEFAULTS = dict(width=140.0, depth=90.0, height=18.0, wall=2.4, floor=2.4, radius=12.0)
FACET = struct.Struct("<12fH")
COUNT = struct.Struct("<I")
STEPS = 16  # segments per quarter circle


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b))


def positive(n):
    return math.isfinite(n) and n > 0


def check_params(width, depth, height, wall, floor, radius):
    if not all(positive(v) for v in (width, depth, height, wall, floor, radius)):
        raise ValueError("All six dimensions must be finite and positive in mm.")
    if not wall < radius < min(width, depth)/2:
        raise ValueError("Radius must exceed wall thickness and be below half the shorter side.")
    if floor >= height:
        raise ValueError("Floor must be thinner than total height.")


def tray_faces(width, depth, height, wall, floor, radius):
    """Four CCW outlines, from outside bottom over the lip to inside floor."""
    x, y = width/2-radius, depth/2-radius

    def ring(r, z):
        points = []
        for k, (cx, cy) in enumerate(((x, y), (-x, y), (-x, -y), (x, -y))):
            for j in range(STEPS+1):
                t = (k+j/STEPS)*math.pi/2
                points.append((cx+r*math.cos(t), cy+r*math.sin(t), z))
        return points

    bottom, rim = ring(radius, 0), ring(radius, height)
    lip, base = ring(radius-wall, height), ring(radius-wall, floor)
    for i in range(len(bottom)):
        j = (i+1) % len(bottom)
        yield (0, 0, 0), bottom[j], bottom[i]
        for a, b in ((bottom, rim), (rim, lip), (lip, base)):
            yield a[i], a[j], b[j]
            yield a[i], b[j], b[i]
        yield (0, 0, floor), base[i], base[j]


def encode(params):
    check_params(**params)
    records = bytearray()
    for a, b, c in tray_faces(**params):
        n = cross(sub(b, a), sub(c, a))
        length = math.hypot(*n)
        if not positive(length):
            raise ValueError("Dimensions outside numeric range.")
        records.extend(FACET.pack(*(v/length for v in n), *a, *b, *c, 0))
    return b"Key tray | millimeters | printkit".ljust(80, b" ") + COUNT.pack(
        len(records)//FACET.size
    ) + records


def inspect(stream, bed=None):
    """Check actual float32 coordinates. Ignore stored normal directions."""
    if bed is not None and (len(bed) != 3 or not all(positive(n) for n in bed)):
        raise ValueError("Bed needs three positive, finite XYZ limits in mm.")
    size = stream.seek(0, 2)
    stream.seek(80)
    if size < 84:
        raise ValueError("Incomplete binary STL header.")
    count, = COUNT.unpack(stream.read(4))
    if not count or size != 84 + FACET.size*count:
        raise ValueError("Expected a nonempty binary STL with an exact facet count.")
    vertices, edges = {}, {}
    parent = []
    weights = []
    volumes = []
    bad_faces = 0

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def connect(i, j):
        i, j = root(i), root(j)
        if i == j:
            return
        if weights[i] < weights[j]:
            i, j = j, i
        parent[j] = i
        weights[i] += weights[j]

    for index in range(count):
        data = FACET.unpack(stream.read(FACET.size))
        if not all(map(math.isfinite, data[:12])):
            raise ValueError(f"Non-finite vertex or normal in facet {index+1}.")
        a, b, c = data[3:6], data[6:9], data[9:12]
        if index == 0:
            origin = a
        normal = cross(sub(b, a), sub(c, a))
        bad_faces += not any(normal)
        ids = []
        for point in (a, b, c):
            v = vertices.setdefault(point, len(vertices))
            if v == len(parent):
                parent.append(v)
                weights.append(1)
            ids.append(v)
        volumes.append((ids[0], dot(sub(a, origin), normal)/6))
        for i, j in ((ids[0], ids[1]), (ids[1], ids[2]), (ids[2], ids[0])):
            connect(i, j)
            key = (i, j) if i < j else (j, i)
            n, balance = edges.get(key, (0, 0))
            edges[key] = n+1, balance + (1 if i < j else -1)

    lower = [min(p[k] for p in vertices) for k in range(3)]
    upper = [max(p[k] for p in vertices) for k in range(3)]
    dims = sub(upper, lower)
    boundary = sum(n == 1 for n, _ in edges.values())
    multiple = sum(n > 2 for n, _ in edges.values())
    flipped = sum(n == 2 and delta != 0 for n, delta in edges.values())
    components = {}
    for i, v in volumes:
        components.setdefault(root(i), []).append(v)
    signed = [math.fsum(v) for v in components.values()]
    closed = not (boundary or multiple or bad_faces)
    oriented = not flipped and all(v > 0 for v in signed)
    valid = closed and oriented
    fits = None if bed is None else all(d <= limit for d, limit in zip(dims, bed))
    return dict(ok=valid and fits is not False, units="mm", facets=count,
                vertices=len(vertices), bounds_mm=[lower, upper], size_mm=dims,
                components=len(signed), degenerate_faces=bad_faces,
                boundary_edges=boundary, nonmanifold_edges=multiple,
                winding_conflicts=flipped, nonpositive_components=sum(v <= 0 for v in signed),
                watertight_edges=closed, winding_ok=oriented,
                volume_mm3=math.fsum(signed) if valid else None, bed_mm=bed, fits_bed=fits)


def proof(width, depth, height, wall, floor, radius):
    """Two views at a common scale. Dimensions are nominal, not pixel lengths."""
    s = min(490/width, 294/depth, 122/height)
    w, d, h, t, f = (n*s for n in (width, depth, height, wall, floor))
    x, y, z = 346-w/2, 295-d/2, 616-h/2
    cavity_w, cavity_d = width-2*wall, depth-2*wall
    measure = 'stroke="#405a71" stroke-width="1.4" fill="none"'
    part = 'fill="#a7daca" stroke="#155f51" stroke-width="1.7" stroke-linejoin="round"'
    label = 'font-size="14" font-weight="bold" letter-spacing="2" fill="#315475"'

    def vertical(at, mid, size, value):
        return f'''<path {measure} d="M {at} {mid-size/2} v {size}
            m -6 0 h 12 m -12 {-size} h 12"/>
            <text text-anchor="middle" transform="translate({at-12} {mid}) rotate(-90)">{value:g} mm</text>'''

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 768" width="960" height="768"
    role="img" aria-labelledby="title desc" font-family="sans-serif" font-size="18" fill="#112539">
    <title id="title">Key tray dimensions in millimeters</title>
    <desc id="desc">Rounded open tray, {width:g} by {depth:g} by {height:g} mm.
    Wall {wall:g}, floor {floor:g}, outer corner radius {radius:g} mm.</desc>
    <rect width="960" height="768" fill="#fff"/>
    <text font-weight="bold" font-size="31" x="42" y="53">Key tray</text>
    <text {label} x="908" y="49" text-anchor="end">DIMENSIONAL REVIEW</text>
    <path stroke="#c3d2dd" d="M42 75 H918 M42 713 H918 M640 105 V687"/>
    <text {label} x="42" y="112">TOP</text>
    <rect {part} x="{x}" y="{y}" width="{w}" height="{d}" rx="{radius*s}"/>
    <rect x="{x+t}" y="{y+t}" width="{w-2*t}" height="{d-2*t}" rx="{(radius-wall)*s}" fill="#eff8f6" stroke="#155f51"/>
    <path {measure} d="M{x} {y-20} h{w} m0 -6 v12 m{-w} -12 v12"/>
    <text text-anchor="middle" x="346" y="{y-30}">{width:g} mm</text>
    {vertical(x-21,295,d,depth)}
    <text {label} x="42" y="509">SIDE SECTION</text>
    <path {part} d="M{x} {z} h{t} v{h-f} h{w-2*t} v{f-h} h{t} v{h} h{-w} Z"/>
    {vertical(x-21,616,h,height)}
    <text {label} x="674" y="151">OPENING</text>
    <text x="674" y="188">{cavity_w:g} × {cavity_d:g} mm</text>
    <text x="674" y="219">{height-floor:g} mm deep</text>
    <text {label} x="674" y="305">CORNER RADII</text>
    <text x="674" y="342">Outside  {radius:g} mm</text>
    <text x="674" y="373">Inside  {radius-wall:g} mm</text>
    <text {label} x="674" y="530">THICKNESS</text>
    <text x="674" y="567">Wall  {wall:g} mm</text>
    <text x="674" y="598">Floor  {floor:g} mm</text>
    <text x="42" y="746">Nominal dimensions in mm. Confirm the fit with a test print.</text>
    </svg>'''


def make_tray(out, params):
    stl = encode(params)
    report = inspect(io.BytesIO(stl))
    if not report["ok"]:
        raise ValueError("Geometry collapsed at binary STL precision. Check dimensions.")
    spec = dict(units="mm", parameters=params, segments_per_quarter=STEPS, inspection=report)
    svg = proof(**params)
    out.mkdir(parents=True, exist_ok=False)
    with (out/"tray.stl").open("xb") as f:
        f.write(stl)
    for name, text in [("proof.svg", svg), ("parameters.json", json.dumps(spec, indent=2))]:
        with (out/name).open("x", encoding="utf-8", newline="\n") as f:
            f.write(text+"\n")
    return dict(ok=True, folder=str(out), **spec)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main():
    parser = Parser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    tray = cmds.add_parser("tray", help="Write tray.stl, proof.svg and parameters.json.")
    tray.add_argument("--out", type=Path, required=True, help="New revision directory.")
    for key, default in DEFAULTS.items():
        tray.add_argument("--"+key, type=float, default=default, help=f"mm, default {default:g}")
    scan = cmds.add_parser("inspect", help="Measure and validate binary STL geometry.")
    scan.add_argument("file", type=Path)
    scan.add_argument("--bed", nargs=3, type=float, metavar=("X", "Y", "Z"),
                      help="Usable XYZ limits in mm, in the supplied orientation.")
    try:
        args = parser.parse_args()
        if args.command == "tray":
            result = make_tray(args.out, {k: getattr(args, k) for k in DEFAULTS})
        else:
            with args.file.open("rb") as stream:
                result = inspect(stream, args.bed)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0 if result["ok"] else 1
    except (OSError, ValueError, OverflowError, struct.error) as exc:
        print(json.dumps(dict(ok=False, error=str(exc))))
        return 2


if __name__ == "__main__":
    sys.exit(main())
