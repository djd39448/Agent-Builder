"""Offline checks for printkit, including independent tetrahedron fixtures."""
import io
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

import printkit as pk


A, B, C, D = (0, 0, 0), (2, 0, 0), (0, 3, 0), (0, 0, 4)
FACES = [(A, C, B), (A, B, D), (A, D, C), (B, C, D)]


def fixture(faces):
    return struct.pack("<80sI", b"solid binary fixture", len(faces)) + b"".join(
        struct.pack("<12fH", 0, 0, 0, *a, *b, *c, 0) for a, b, c in faces)


def measure(faces):
    return pk.inspect(io.BytesIO(fixture(faces)))


class Mesh(unittest.TestCase):
    def test_tetrahedron(self):
        r = measure(FACES)
        self.assertTrue(r["ok"])
        self.assertEqual(r["volume_mm3"], 4)
        self.assertEqual(r["size_mm"], (2, 3, 4))

    def test_open(self):
        r = measure(FACES[:-1])
        self.assertFalse(r["ok"])
        self.assertEqual(r["boundary_edges"], 3)
        self.assertIsNone(r["volume_mm3"])

    def test_flipped(self):
        r = measure([FACES[0][::-1]] + FACES[1:])
        self.assertFalse(r["ok"])
        self.assertEqual(r["winding_conflicts"], 3)

    def test_inside_out(self):
        r = measure([f[::-1] for f in FACES])
        self.assertFalse(r["ok"])
        self.assertEqual(r["nonpositive_components"], 1)

    def test_disconnected_reversed_shell(self):
        second = [[(10+x/2, y/2, z/2) for x, y, z in f[::-1]] for f in FACES]
        r = measure(FACES + second)
        self.assertFalse(r["ok"])
        self.assertEqual(r["components"], 2)

    def test_nonmanifold_and_degenerate(self):
        self.assertEqual(measure(FACES + FACES[:1])["nonmanifold_edges"], 3)
        self.assertEqual(measure([(A, A, C)])["degenerate_faces"], 1)

    def test_bad_bytes(self):
        good = fixture(FACES)
        for bad in (b"solid ascii", fixture([]), good[:-1], good+b"x",
                    fixture([(A, B, (math.nan, 0, 1))]), fixture([(A, B, (math.inf, 0, 1))])):
            with self.assertRaises(ValueError):
                pk.inspect(io.BytesIO(bad))

    def test_independent_area_check(self):
        for p in (pk.DEFAULTS, dict(width=88, depth=105, height=21, floor=2, wall=3, radius=10)):
            def area(offset):
                arc_loss = 4 - 2*pk.STEPS*math.sin(math.pi/(2*pk.STEPS))
                return ((p["width"]-2*offset)*(p["depth"]-2*offset)
                        - arc_loss*(p["radius"]-offset)**2)
            expected = area(0)*p["height"] - area(p["wall"])*(p["height"]-p["floor"])
            report = pk.inspect(io.BytesIO(pk.encode(p)))
            self.assertTrue(report["ok"])
            self.assertEqual(report["components"], 1)
            self.assertAlmostEqual(expected, report["volume_mm3"], delta=0.1)


class CLI(unittest.TestCase):
    def command(self, code, *args):
        result = subprocess.run([sys.executable, "-B", pk.__file__, *map(str, args)],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, code, result.stdout+result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["ok"], code == 0)
        return data

    def test_delivery_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)/"test r1"
            self.command(0, "tray", "--out", out, "--width", 155)
            self.assertEqual({p.name for p in out.iterdir()}, {"tray.stl", "proof.svg", "parameters.json"})
            ElementTree.parse(out/"proof.svg")
            spec = json.loads((out/"parameters.json").read_text("utf-8"))
            self.assertEqual(spec["parameters"]["width"], 155)
            stl = out/"tray.stl"
            before = stl.read_bytes()
            self.command(2, "tray", "--out", out)
            self.assertEqual(before, stl.read_bytes())
            r = self.command(0, "inspect", stl, "--bed", 155, 90, 18)
            self.assertEqual(r["size_mm"], [155, 90, 18])
            r = self.command(1, "inspect", stl, "--bed", 154, 90, 18)
            self.assertFalse(r["fits_bed"])
            self.command(2, "inspect", stl, "--bed", 220, "nan", 220)
            stl.write_bytes(fixture(FACES[:-1]))
            self.command(1, "inspect", stl)
            stl.write_bytes(b"bad")
            self.command(2, "inspect", stl)

    def test_invalid_parameters(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)/"bad"
            for key, value in (("width", "nan"), ("depth", "inf"), ("height", -1),
                               ("floor", 18), ("wall", 0), ("radius", 2), ("radius", 45)):
                self.command(2, "tray", "--out", out, "--"+key, value)
                self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
