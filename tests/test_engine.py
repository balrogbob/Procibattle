"""Animation clips, glTF export, camera views, tilesets and engine exporters."""

import contextlib
import io
import json
import os
import re
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ET

from procibattle import anim, gltf, units

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None


def _quat_matrix(q):
    x, y, z, w = q
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def _load_gltf(path):
    with open(path) as f:
        doc = json.load(f)
    with open(path[:-5] + ".bin", "rb") as f:
        blob = f.read()

    def accessor(i):
        a = doc["accessors"][i]
        view = doc["bufferViews"][a["bufferView"]]
        n = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
        return [struct.unpack_from(f"<{n}f", blob, view["byteOffset"] + k * 4 * n) for k in range(a["count"])]

    return doc, accessor


class ClipTests(unittest.TestCase):
    def test_clips_have_consistent_frames(self):
        for kind, variant in [("soldier", "rifle"), ("tank", "medium"), ("plane", "prop"), ("boat", "landing"),
                              ("building", "factory"), ("prop", "pine")]:
            clips = anim.clips(kind, variant)
            self.assertIn("idle", clips)
            for name, c in clips.items():
                self.assertTrue(c["models"], (kind, name))
                if c["rigid"]:
                    parts = set(clips["idle"]["models"][0].parts)
                    for m in c["models"]:
                        self.assertEqual(set(m.parts), parts, (kind, name))

    def test_soldier_poses_are_all_clips(self):
        self.assertTrue(set(units.SOLDIER_POSES) <= set(anim.clips("soldier", "rifle")))


class GltfTests(unittest.TestCase):
    def check_keyframes(self, kind, variant, skinned):
        """Rebuild every frame's world matrices from the written keyframes."""
        clips = anim.clips(kind, variant)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "m.gltf")
            gltf.export(clips["idle"]["models"][0], path, clips=clips, skinned=skinned)
            doc, accessor = _load_gltf(path)
        names = [n["name"] for n in doc["nodes"]]
        parent = {c: i for i, n in enumerate(doc["nodes"]) for c in n.get("children", [])}
        worst = 0.0
        self.assertEqual({a["name"] for a in doc["animations"]}, {k for k, c in clips.items() if c["rigid"]})
        for a in doc["animations"]:
            self.assertIn("fps", a["extras"])
            for k, frame in enumerate(clips[a["name"]]["models"]):
                local = {i: [list(n.get("translation", [0, 0, 0])), list(n.get("rotation", [0, 0, 0, 1]))]
                         for i, n in enumerate(doc["nodes"])}
                for ch in a["channels"]:
                    value = accessor(a["samplers"][ch["sampler"]]["output"])[k]
                    local[ch["target"]["node"]][0 if ch["target"]["path"] == "translation" else 1] = list(value)

                def world(i):
                    t, q = local[i]
                    r = _quat_matrix(q)
                    m = [r[0] + [t[0]], r[1] + [t[1]], r[2] + [t[2]], [0, 0, 0, 1]]
                    return gltf._mul(world(parent[i]), m) if i in parent else m

                for part in frame.parts:
                    w, f = world(names.index(part)), gltf._m4(frame.world_matrix(part))
                    worst = max(worst, max(abs(w[r][c] - f[r][c]) for r in range(3) for c in range(4)))
        self.assertLess(worst, 1e-4, (kind, variant, skinned))

    def test_node_animation_keyframes(self):
        for kind, variant in [("soldier", "officer"), ("tank", "medium"), ("boat", "landing")]:
            self.check_keyframes(kind, variant, False)

    def test_skinned_keyframes(self):
        for kind, variant in [("soldier", "rifle"), ("plane", "bomber")]:
            self.check_keyframes(kind, variant, True)

    def test_glb_layout(self):
        clips = anim.clips("soldier", "rifle")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.glb")
            gltf.export(clips["idle"]["models"][0], path, clips=clips, skinned=True)
            with open(path, "rb") as f:
                data = f.read()
        magic, version, length = struct.unpack_from("<III", data)
        self.assertEqual((magic, version, length), (0x46546C67, 2, len(data)))
        jlen, jtype = struct.unpack_from("<II", data, 12)
        self.assertEqual(jtype, 0x4E4F534A)
        doc = json.loads(data[20:20 + jlen])
        self.assertEqual(len(doc["skins"]), 1)
        attrs = doc["meshes"][0]["primitives"][0]["attributes"]
        self.assertIn("JOINTS_0", attrs)
        self.assertIn("WEIGHTS_0", attrs)


@unittest.skipIf(np is None, "numpy not installed")
class ViewTests(unittest.TestCase):
    def test_side_sheet_layout(self):
        from procibattle import texgen, views

        atlas_img = texgen.atlas_image("woodland", "blue", 32)
        clips = anim.clips("soldier", "rifle")
        img, info = views.sheet(clips, atlas_img, "side", 16.0, supersample=1)
        cw, ch = info["cell"]
        self.assertEqual(img.shape[1], cw * len(info["columns"]))
        rows = sum(a["frames"] for a in info["animations"].values())
        self.assertEqual(img.shape[0], ch * rows)
        self.assertEqual([c["direction"] for c in info["columns"]], ["e", "w"])
        ax, ay = info["anchor"]
        self.assertTrue(0 <= ax < cw and 0 < ay <= ch)
        # the feet stand on the anchor row: opaque pixels near it in the idle frame
        idle = img[info["animations"]["idle"]["row"] * ch:(info["animations"]["idle"]["row"] + 1) * ch, :cw, 3]
        rows_with_pixels = np.nonzero(idle.max(axis=1) > 0)[0]
        self.assertLessEqual(abs(rows_with_pixels.max() - ay), 3)
        # 1.8 m soldier at 16 px/m
        self.assertTrue(22 <= rows_with_pixels.max() - rows_with_pixels.min() <= 36)

    def test_ppm_matches_tiles(self):
        from procibattle import tiles, views

        self.assertAlmostEqual(views.topdown_ppm(64), 16.0)
        self.assertAlmostEqual(views.iso_ppm(96), tiles.ppm_for({"tile_width": 96, "view": "iso"}))


@unittest.skipIf(np is None, "numpy not installed")
class TileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from procibattle import terrain, tiles

        cls.ts = tiles.tileset(32, "topdown")
        cls.iso = tiles.tileset(32, "iso")
        cls.map = terrain.generate(24, 2, "temperate", 0)

    def test_tileset_shape(self):
        from procibattle import tiles

        n = len(tiles.ORDER)
        self.assertEqual(self.ts["image"].shape, (32 * n, 32 * tiles.COLUMNS, 4))
        self.assertEqual(self.iso["image"].shape, (16 * n, 32 * tiles.COLUMNS, 4))
        self.assertEqual(self.ts["image"][:32, :32, 3].max(), 0)  # column 0 is empty
        self.assertEqual(self.ts["image"][:32, 15 * 32:16 * 32, 3].min(), 255)  # all four corners

    def test_neighbouring_edges_match(self):
        a = self.ts["image"][:32, :, 3].astype(float) / 255

        def tile(mask):
            return a[:, mask * 32:(mask + 1) * 32]

        worst = 0.0
        for left in range(1, 16):
            for right in range(1, 16):
                ne, se = bool(left & 2), bool(left & 4)
                nw, sw = bool(right & 1), bool(right & 8)
                if (ne, se) == (nw, sw):
                    worst = max(worst, np.abs(tile(left)[:, -1] - tile(right)[:, 0]).max())
        self.assertLess(worst, 0.2)

    def test_map_layers(self):
        from procibattle import tiles

        layers = tiles.map_layers(self.map, self.ts)
        self.assertTrue(layers)
        n = self.map.size
        covered = np.zeros((n, n), bool)
        for layer in layers:
            data = np.array(layer["data"])
            self.assertEqual(data.shape, (n, n))
            valid = data[data >= 0]
            self.assertTrue(((valid % tiles.COLUMNS) != 0).all())  # never the empty column
            self.assertTrue((valid // tiles.COLUMNS == self.ts["terrains"].index(layer["terrain"])).all())
            covered |= data >= 0
        self.assertTrue(covered.all())
        img = tiles.render_layers(layers, self.ts)
        self.assertEqual(img.shape[:2], (n * 32, n * 32))


@unittest.skipIf(np is None, "numpy not installed")
class ExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from procibattle import terrain, texgen, tiles, views

        cls.dir = tempfile.TemporaryDirectory()
        cls.ts = tiles.tileset(32, "iso")
        cls.map = terrain.generate(16, 2, "temperate", 0)
        atlas_img = texgen.atlas_image("woodland", "blue", 32)
        cls.sheet = views.sheet(anim.clips("tank", "medium"), atlas_img, "iso", 6.0, supersample=1)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def test_sheet_formats(self):
        from procibattle import export

        d = self.dir.name
        img, info = self.sheet
        export.write_sheet(d, "tank", img, info, export.SHEET_FORMATS, "res://", "pack/sprites")
        with open(os.path.join(d, "tank.json")) as f:
            self.assertEqual(json.load(f)["cell"], info["cell"])
        with open(os.path.join(d, "tank.tp.json")) as f:
            tp = json.load(f)
        self.assertEqual(len(tp["frames"]), len(export.sheet_frames(info)))
        with open(os.path.join(d, "tank.tres")) as f:
            tres = f.read()
        self.assertTrue(tres.startswith('[gd_resource type="SpriteFrames"'))
        self.assertIn('path="res://pack/sprites/tank.png"', tres)
        self.assertEqual(tres.count("[sub_resource"), len(export.sheet_frames(info)))
        with open(os.path.join(d, "tank.atlas")) as f:
            self.assertEqual(f.read().split("\n")[1], "tank.png")  # libGDX atlases start with a blank line
        with open(os.path.join(d, "tank.h")) as f:
            header = f.read()
        self.assertEqual(header.count("{"), header.count("}"))

    def test_tileset_and_map_formats(self):
        from procibattle import export, tiles

        d = self.dir.name
        export.write_tileset(os.path.join(d, "tiles"), "terrain", self.ts, export.TILESET_FORMATS)
        layers = tiles.map_layers(self.map, self.ts)
        export.write_tilemap(os.path.join(d, "maps"), "m", self.map, self.ts, "../tiles/terrain.tsx", layers,
                             export.MAP_FORMATS)
        tsx = ET.parse(os.path.join(d, "tiles", "terrain.tsx")).getroot()
        self.assertEqual(len(tsx.find("wangsets")), len(self.ts["terrains"]))
        tmx = ET.parse(os.path.join(d, "maps", "m.tmx")).getroot()
        self.assertEqual(tmx.get("orientation"), "isometric")
        csv = tmx.find("layer/data").text
        self.assertEqual(len(re.findall(r"-?\d+", csv)), 16 * 16)
        self.assertGreater(len(tmx.findall("objectgroup/object")), 2)
        with open(os.path.join(d, "maps", "m.tmj")) as f:
            tmj = json.load(f)
        self.assertEqual(tmj["tilesets"][0]["firstgid"], 1)
        with open(os.path.join(d, "maps", "m.json")) as f:
            self.assertEqual(len(json.load(f)["layers"]), len(layers))
        with open(os.path.join(d, "tiles", "terrain.tres")) as f:
            self.assertIn("tile_shape = 1", f.read())


@unittest.skipIf(np is None, "numpy not installed")
class BundleTests(unittest.TestCase):
    def test_small_bundles(self):
        from procibattle import bundle

        cache = {}
        with tempfile.TemporaryDirectory() as d:
            for target in ("godot", "pygame", "gltf"):
                with contextlib.redirect_stdout(io.StringIO()):
                    root = bundle.build(target, d, ("side", "topdown"), ["soldier", "building"],
                                        variants=["rifle", "depot"], topdown_tile=32, side_ppm=12, map_size=16,
                                        atlas_tile=32, audio=False, cache=cache)
                files = {os.path.relpath(os.path.join(r, f), root) for r, _, fs in os.walk(root) for f in fs}
                if target == "godot":
                    for f in ["models/soldier_rifle.glb", "sprites/side/soldier_rifle.tres",
                              "tiles/terrain_topdown.tres", "maps/temperate_topdown.json", "procibattle_map.gd"]:
                        self.assertIn(f, files)
                    self.assertTrue(any(f.startswith("models/building_depot_build") for f in files))
                    with open(os.path.join(root, "sprites/side/soldier_rifle.tres")) as f:
                        self.assertIn("res://godot/sprites/side/soldier_rifle.png", f.read())
                elif target == "pygame":
                    for f in ["sprites/side/soldier_rifle.json", "maps/temperate_topdown.tmx",
                              "tiles/terrain_topdown.tsx", "procibattle_pygame.py", "pygame_demo.py"]:
                        self.assertIn(f, files)
                else:
                    self.assertIn("models/soldier_rifle.gltf", files)
                    self.assertIn("models/skinned/soldier_rifle.glb", files)


if __name__ == "__main__":
    unittest.main()
