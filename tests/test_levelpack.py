"""Ready-to-use level export (procibattle.levelpack)."""
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from procibattle import levelpack, nav, registry

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRYPT = registry.build("dungeon/dungeon", "crypt", 3)


def glb_json(path):
    with open(path, "rb") as f:
        blob = f.read()
    magic, version, length = struct.unpack_from("<4sII", blob, 0)
    size, kind = struct.unpack_from("<I4s", blob, 12)
    assert magic == b"glTF" and version == 2 and length == len(blob) and kind == b"JSON"
    return json.loads(blob[20:20 + size])


def on_segment(p, a, b):
    """Whether p lies strictly inside the segment a-b (in x and z, at the same height)."""
    ab, ap = b - a, p - a
    if abs(ab[0] * ap[2] - ab[2] * ap[0]) > 1e-6 or abs(p[1] - (a[1] + b[1]) / 2) > 0.5:
        return False
    t = np.dot(ap[[0, 2]], ab[[0, 2]]) / max(np.dot(ab[[0, 2]], ab[[0, 2]]), 1e-12)
    return 1e-6 < t < 1 - 1e-6


class NavmeshTest(unittest.TestCase):
    def test_covers_the_walk_grid_exactly(self):
        for asset, variant, seed in (("dungeon/dungeon", "crypt", 3), ("walkable/medieval", "tavern", 1)):
            grid = nav.from_model(registry.build(asset, variant, seed), cell=0.25, agent_radius=0.3)
            mesh = levelpack.navmesh(grid)
            V = np.array(mesh["vertices"])
            area = 0.0
            for poly in mesh["polygons"]:
                x, z = V[poly, 0], V[poly, 2]
                signed = 0.5 * (np.dot(x, np.roll(z, -1)) - np.dot(z, np.roll(x, -1)))
                self.assertGreater(signed, 0, "clockwise seen from above (x east, z south)")
                area += signed
            self.assertAlmostEqual(area, int(grid.walk.sum()) * grid.cell ** 2, places=3)
            reg = grid.regions()
            self.assertEqual(levelpack.navmesh_components(mesh), len(set(reg[reg >= 0])))

    def test_polygons_meet_edge_to_edge(self):
        data, _ = levelpack.pack(CRYPT, level=2, seed=3)
        V = np.array(data["nav"]["vertices"])
        polys = data["nav"]["polygons"]
        used = sorted({i for p in polys for i in p})
        for poly in polys:
            ring = set(poly)
            for a, b in zip(poly, poly[1:] + poly[:1]):
                for i in used:  # no corner of another polygon sits part-way along this edge
                    if i not in ring:
                        self.assertFalse(on_segment(V[i], V[a], V[b]), f"T-junction at {V[i]}")


class PackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.grid = levelpack.pack(CRYPT, level=2, seed=3)

    def test_everything_reachable_is_one_piece(self):
        d = self.data
        self.assertEqual(d["format"], levelpack.FORMAT)
        self.assertEqual(d["nav"]["pieces"], 1)
        self.assertEqual(levelpack.navmesh_components(d["nav"]), 1)
        V = np.array(d["nav"]["vertices"])
        self.assertLess(V[:, 1].max(), 3.0, "the rock caps over the crypt (3.5 m up) are left out")

    def test_markers_stand_on_the_navmesh(self):
        d = self.data
        e = d["encounters"]
        kinds = [m["kind"] for m in d["markers"]]
        self.assertEqual(kinds.count("start"), 1)
        self.assertEqual(kinds.count("enemy"), sum(len(x["spawns"]) for x in e["encounters"]))
        self.assertEqual(kinds.count("loot"), len(e["loot"]))
        V = np.array(d["nav"]["vertices"])
        boxes = [(V[p, 0].min(), V[p, 2].min(), V[p, 0].max(), V[p, 2].max()) for p in d["nav"]["polygons"]]
        for m in d["markers"]:
            if m["kind"] in ("start", "enemy"):
                x, _, z = m["pos"]
                near = min(max(x0 - x, x - x1, z0 - z, z - z1, 0) for x0, z0, x1, z1 in boxes)
                self.assertLess(near, 0.75, f"{m['name']} off the navmesh")
        boss = [m for m in d["markers"] if m["kind"] == "enemy" and m["data"]["boss"]]
        self.assertEqual(len(boss), 1)
        self.assertIn("health", boss[0]["data"]["enemy"])

    def test_lights_where_it_glows(self):
        lights = self.data["lights"]
        self.assertGreater(len(lights), 2)
        for L in lights:
            self.assertGreaterEqual(L["color"][0], L["color"][2], "candle and sconce light is warm")
            self.assertTrue(0 < L["energy"] <= 2.5 and 0 < L["range"] <= 10)
        lit = levelpack.lights(registry.build("walkable/modern", "office_block", 1))
        self.assertGreater(len(lit), 10, "light panels light the offices")
        self.assertLessEqual(len(lit), levelpack.MAX_LIGHTS)

    def test_a_lamp_is_one_light(self):
        """However it lies across the bins, a lamp isn't lit twice over."""
        spots = [L["pos"] for L in levelpack.lights(registry.build("walkable/titan", "bridge", 6))]
        self.assertGreater(len(spots), 8)
        self.assertGreater(min(np.linalg.norm(np.subtract(a, b)) for i, a in enumerate(spots) for b in spots[:i]), 1.0)

    def test_start_and_sounds(self):
        d = self.data
        rows, ox, oz = CRYPT.meta["map"]["start"], CRYPT.meta["origin"][0], CRYPT.meta["origin"][2]
        self.assertAlmostEqual(d["start"][0], ox + (rows[0] + 0.5) * 2, delta=1.0)
        self.assertAlmostEqual(d["start"][2], oz + (rows[1] + 0.5) * 2, delta=1.0)
        self.assertEqual((d["ambient"], d["music"]), ("amb_dungeon", "dungeon"))
        empty, _ = levelpack.pack(registry.build("interior/room", "tavern", 3), encounters=False)
        self.assertEqual([m["kind"] for m in empty["markers"]], ["start"])
        self.assertIsNone(empty["encounters"])

    def test_image(self):
        img = levelpack.image(self.data, 4)
        self.assertEqual(img.dtype, np.uint8)
        self.assertGreater(len(np.unique(img.reshape(-1, 3), axis=0)), 5)


class WriteTest(unittest.TestCase):
    def test_engines(self):
        room = registry.build("dungeon/dungeon", "crypt", 3)
        with tempfile.TemporaryDirectory() as tmp:
            for engine in levelpack.ENGINES:
                out = os.path.join(tmp, engine)
                data = levelpack.write(room, out, engine, level=2, seed=3, tile=32, res_root="res://levels/crypt")
                for name in ("level.glb", "level.json", "navmesh.obj", "README.txt"):
                    self.assertTrue(os.path.exists(os.path.join(out, name)), (engine, name))
                with open(os.path.join(out, "level.json")) as f:
                    self.assertEqual(json.load(f)["nav"], data["nav"])
                doc = glb_json(os.path.join(out, "level.glb"))
                names = {n["name"] for n in doc["nodes"]}
                moving = set(data["moving_parts"])
                self.assertTrue(moving, "the crypt's doors and lids move")
                with open(os.path.join(out, "navmesh.obj")) as f:
                    obj = f.read()
                self.assertEqual(obj.count("\nf "), len(data["nav"]["polygons"]))
                if engine == "godot":
                    self.assertTrue(any(n.endswith("-col") for n in names))
                    self.assertTrue(moving <= names, "parts that move get no collision")
                    with open(os.path.join(out, "level.tscn")) as f:
                        tscn = f.read()
                    self.assertIn('path="res://levels/crypt/level.glb"', tscn)
                    self.assertIn('type="NavigationRegion3D"', tscn)
                    self.assertEqual(tscn.count("PackedInt32Array("), len(data["nav"]["polygons"]))
                    self.assertEqual(tscn.count('type="OmniLight3D"'), len(data["lights"]))
                    self.assertEqual(tscn.count('type="Marker3D"'), len(data["markers"]))
                    self.assertTrue(os.path.exists(os.path.join(out, "level.gd")))
                else:
                    self.assertFalse(any(n.endswith("-col") for n in names))
                if engine == "unity":
                    with open(os.path.join(out, "level_unity.json")) as f:
                        u = json.load(f)
                    self.assertEqual(u["start"][0], -data["start"][0])
                    self.assertEqual(len(u["nav"]["triangles"]) % 3, 0)
                    self.assertEqual(len(u["markers"]), len(data["markers"]))
                    self.assertIsInstance(u["markers"][0]["data"], str)
                    self.assertTrue(os.path.exists(os.path.join(out, "ProcibattleLevel.cs")))
                if engine == "web":
                    with open(os.path.join(out, "index.html")) as f:
                        page = f.read()
                    self.assertIn("level.json", page)
                    self.assertIn("level.glb", page)
        with self.assertRaises(ValueError):
            levelpack.write(room, "unused", "nope")

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "lvl")
            r = subprocess.run([sys.executable, "-m", "procibattle", "level", "interior/room", "tavern", "--seed", "3",
                                "--engine", "godot", "--tile", "32", "--out", out], cwd=ROOT, capture_output=True,
                               text=True, env=dict(os.environ, PYTHONPATH=ROOT))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("level (godot)", r.stdout)
            for name in ("level.tscn", "level.gd", "map.png"):
                self.assertTrue(os.path.exists(os.path.join(out, name)))


if __name__ == "__main__":
    unittest.main()
