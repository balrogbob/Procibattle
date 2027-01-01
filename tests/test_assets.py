"""Run with: python -m unittest discover tests"""

import json
import os
import struct
import tempfile
import unittest

from procibattle import atlas, mesh, units


def signed_volume(m):
    return sum(mesh.dot(a, mesh.cross(b, c)) for a, b, c, *_ in m.tris) / 6.0


class UnitTests(unittest.TestCase):
    def test_every_unit_builds_and_faces_outwards(self):
        for kind, (_, variants) in units.UNITS.items():
            for variant in variants:
                for seed in range(3):
                    model = units.build(kind, variant, seed)
                    self.assertGreater(model.triangle_count(), 50, (kind, variant))
                    for name, part in model.parts.items():
                        if part.mesh.tris:
                            # outward winding gives every closed part a positive volume
                            self.assertGreater(signed_volume(part.mesh), 0, (kind, variant, seed, name))
                        for tri in part.mesh.tris:
                            self.assertIn(tri[6], atlas.SLOT_INDEX)
                            for u, v in tri[3:6]:
                                self.assertTrue(-1e-6 <= u <= 1 + 1e-6 and -1e-6 <= v <= 1 + 1e-6)

    def test_same_seed_same_model(self):
        a = units.tank("heavy", 7).world_mesh().tris
        b = units.tank("heavy", 7).world_mesh().tris
        c = units.tank("heavy", 8).world_mesh().tris
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_soldier_poses(self):
        for pose in units.SOLDIER_POSES:
            for phase in (0.0, 0.25, 0.5):
                model = units.soldier("rifle", 0, pose, phase)
                lo, hi = model.world_mesh().bounds()
                top = {"crouch": (1.0, 1.7), "die": (0.4, 2.2), "jump": (1.4, 2.2)}.get(pose, (1.6, 2.2))
                self.assertTrue(top[0] < hi[1] < top[1], (pose, phase, hi))
                self.assertGreater(lo[1], -0.15)
                self.assertEqual(sorted(model.parts), sorted(units.soldier("rifle", 0).parts))  # same rig
        lying = units.soldier("rifle", 0, "die", 1.0).world_mesh().bounds()[1][1]
        self.assertLess(lying, 0.9)

    def test_ground_units_sit_on_the_ground(self):
        for variant in units.TANK_VARIANTS:
            lo, _ = units.tank(variant, 0).world_mesh().bounds()
            self.assertAlmostEqual(lo[1], 0.0, places=3)

    def test_exporters(self):
        model = units.plane("bomber", 1)
        with tempfile.TemporaryDirectory() as d:
            glb = os.path.join(d, "b.glb")
            mesh.export_glb(model, glb, texture_png=b"\x89PNG fake")
            with open(glb, "rb") as f:
                data = f.read()
            magic, version, total = struct.unpack("<4sII", data[:12])
            self.assertEqual((magic, version, total), (b"glTF", 2, len(data)))
            jlen = struct.unpack("<I", data[12:16])[0]
            gltf = json.loads(data[20:20 + jlen])
            self.assertEqual(len(gltf["nodes"]), len(model.parts))
            mesh.export_obj(model, os.path.join(d, "b.obj"))
            with open(os.path.join(d, "b.obj")) as f:
                faces = sum(1 for line in f if line.startswith("f "))
            self.assertEqual(faces, model.triangle_count())
            mesh.export_meta(model, os.path.join(d, "b.json"))


try:
    import numpy as np
except ImportError:  # texture and render tests need numpy
    np = None


@unittest.skipIf(np is None, "numpy not installed")
class TextureTests(unittest.TestCase):
    def test_atlas(self):
        from procibattle import texgen
        img = texgen.atlas_image("desert", "#ff8800", tile=32)
        self.assertEqual(img.shape, (256, 256, 3))
        self.assertEqual(img.dtype, np.uint8)

    def test_world_textures_tile(self):
        from procibattle import texgen
        for name in texgen.WORLD_TEXTURES:
            img = texgen.world_texture(name, 64).astype(int)
            # opposite edges must be about as similar as neighbouring columns are
            seam = np.abs(img[:, 0] - img[:, -1]).mean()
            inner = np.abs(img[:, 1:] - img[:, :-1]).mean()
            self.assertLess(seam, inner * 3 + 6, name)

    def test_png_roundtrip(self):
        from procibattle import pngio, texgen
        img = texgen.world_texture("rock", 32)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "r.png")
            pngio.write_png(path, img)
            back = pngio.read_png(path)
        self.assertTrue((back[:, :, :3] == img).all())

    def test_png_palette(self):
        import struct
        import sys
        import zlib
        from unittest import mock
        from procibattle import pngio

        def chunk(kind, body):
            return struct.pack(">I4s", len(body), kind) + body + struct.pack(">I", zlib.crc32(kind + body))
        data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 2, 8, 3, 0, 0, 0)) + \
            chunk(b"PLTE", bytes((255, 0, 0, 0, 255, 0, 0, 0, 255))) + chunk(b"tRNS", bytes((9,))) + \
            chunk(b"IDAT", zlib.compress(bytes((0, 0, 1, 2, 2, 0)))) + chunk(b"IEND", b"")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "p.png")
            with open(path, "wb") as f:
                f.write(data)
            with mock.patch.dict(sys.modules, {"PIL": None}):
                back = pngio.read_png(path)
        self.assertEqual(back.tolist(), [[[255, 0, 0, 9], [0, 255, 0, 255]], [[0, 0, 255, 255], [0, 255, 0, 255]]])

    def test_render(self):
        from procibattle import render, texgen
        sprite = render.render(units.tank("light", 0), texgen.atlas_image(tile=32), size=48)
        self.assertEqual(sprite.shape, (48, 48, 4))
        self.assertGreater((sprite[:, :, 3] > 0).mean(), 0.1)


if __name__ == "__main__":
    unittest.main()
