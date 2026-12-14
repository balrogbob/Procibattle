"""3D landscapes and skies: shapes, queries, layers, meshes, textures, water and lighting."""

import math
import unittest

import numpy as np

from procibattle import atlas, landscape, sky

WILDS = set(atlas.layout("wilds").slots)


class LandscapeTests(unittest.TestCase):
    def test_every_style_has_its_relief_and_water_share(self):
        for style, spec in landscape.STYLES.items():
            with self.subTest(style=style):
                land = landscape.generate(style, 2, size=32)
                h = land.heights
                self.assertEqual(h.shape, (33, 33))
                self.assertAlmostEqual(float(h.max() - h.min()), spec["relief"], places=6)
                if spec["water"] is None:
                    self.assertIsNone(land.water)
                else:
                    self.assertAlmostEqual(float((h < land.water).mean()), spec["water"], delta=0.03)
                w = land.weights
                self.assertTrue(np.allclose(w.sum(-1), 1.0))
                self.assertGreaterEqual(float(w.min()), 0.0)

    def test_same_seed_same_land(self):
        a, b = landscape.generate("island", 5, size=24), landscape.generate("island", 5, size=24)
        self.assertTrue(np.array_equal(a.heights, b.heights))
        self.assertFalse(np.array_equal(a.heights, landscape.generate("island", 6, size=24).heights))

    def test_height_at_matches_the_vertices(self):
        land = landscape.generate("hills", 1, size=16, cell=3.0)
        for i, j in ((0, 0), (5, 7), (15, 15), (16, 16)):
            x, z = land.to_world(i, j)
            self.assertAlmostEqual(land.height_at(x, z), land.heights[j, i], places=6)
        x0, z0 = land.to_world(4, 4)
        mid = land.height_at(x0 + 1.5, z0)  # half way along a cell edge
        self.assertAlmostEqual(mid, (land.heights[4, 4] + land.heights[4, 5]) / 2.0, places=6)
        many = land.height_at(np.array([0.0, 3.0]), np.array([1.0, -2.0]))
        self.assertEqual(many.shape, (2,))
        n = land.normal_at(0.0, 0.0)
        self.assertAlmostEqual(math.sqrt(sum(c * c for c in n)), 1.0, places=6)
        self.assertGreater(n[1], 0.0)

    def test_walkable_and_scatter(self):
        land = landscape.generate("island", 3, size=48)
        ok = land.walkable()
        self.assertEqual(ok.shape, (48, 48))
        self.assertTrue(0.2 < ok.mean() < 0.9)
        spots = land.scatter(15, "grass", spacing=4.0)
        self.assertGreater(len(spots), 5)
        for k, (x, y, z) in enumerate(spots):
            self.assertAlmostEqual(y, land.height_at(x, z), places=6)
            self.assertGreater(y, land.water)
            for x2, _, z2 in spots[k + 1:]:
                self.assertGreaterEqual(math.hypot(x - x2, z - z2), 4.0 - 1e-9)
        self.assertGreater(len(landscape.generate("mountains", 3, size=48).scatter(10, "rock")), 5)

    def test_arrays_make_one_grid(self):
        land = landscape.generate("plains", 0, size=8)
        pos, nor, uv, weights, idx = land.arrays()
        self.assertEqual(pos.shape, (81, 3))
        self.assertEqual(idx.shape, (128, 3))
        self.assertEqual(weights.shape, (81, len(landscape.LAYERS)))
        self.assertTrue(np.allclose(np.linalg.norm(nor, axis=1), 1.0, atol=1e-5))
        self.assertEqual((float(uv.min()), float(uv.max())), (0.0, 1.0))
        # triangles face up
        a, b, c = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
        self.assertTrue((np.cross(b - a, c - a)[:, 1] > 0).all())

    def test_model_uses_the_wilds_atlas_and_faces_up(self):
        land = landscape.generate("hills", 4, size=16)
        m = land.model(chunks=2)
        self.assertEqual(m.meta["atlas"], "wilds")
        self.assertEqual(set(m.parts), {"chunk_0_0", "chunk_1_0", "chunk_0_1", "chunk_1_1", "water"})
        mats = {t[6] for p in m.parts.values() for t in p.mesh.tris}
        self.assertLessEqual(mats, WILDS)
        for p in m.parts.values():
            for a, b, c, *_ in p.mesh.tris:
                ab, ac = np.subtract(b, a), np.subtract(c, a)
                self.assertGreater(np.cross(ab, ac)[1], 0.0)
        dry = landscape.generate("dunes", 4, size=16).model()
        self.assertNotIn("water", dry.parts)

    def test_every_palette_is_in_the_atlas(self):
        for name, pal in landscape.PALETTES.items():
            with self.subTest(palette=name):
                self.assertEqual(set(pal), set(landscape.LAYERS))
                self.assertLessEqual(set(pal.values()), WILDS)

    def test_texture(self):
        land = landscape.generate("canyon", 1, size=16)
        img = land.texture(px=4, tile=32)
        self.assertEqual(img.shape, (64, 64, 3))
        self.assertEqual(img.dtype, np.uint8)
        self.assertGreater(img.std(), 5.0)
        flat = land.texture(px=4, tile=32, style="flat")
        self.assertEqual(flat.shape, img.shape)

    def test_water_tiles_and_loops(self):
        frames = landscape.water_frames(64, 8, seed=1)
        self.assertEqual(len(frames), 8)
        self.assertEqual(frames[0].shape, (64, 64, 4))
        h = landscape._waves(64, 8, 1)
        step = np.abs(np.diff(h, axis=2)).mean()
        self.assertLess(np.abs(h[:, :, 0] - h[:, :, -1]).mean(), step * 1.5)  # wraps across
        self.assertLess(np.abs(h[:, 0] - h[:, -1]).mean(), np.abs(np.diff(h, axis=1)).mean() * 1.5)
        self.assertLess(np.abs(h[0] - h[-1]).mean(), np.abs(np.diff(h, axis=0)).mean() * 1.5)  # loops
        normals = landscape.water_frames(64, 8, seed=1, normals=True)
        n = normals[0].astype(float) / 127.5 - 1.0
        self.assertTrue(np.allclose(np.linalg.norm(n, axis=-1), 1.0, atol=0.03))
        self.assertGreater(n[..., 2].min(), 0.3)


class SkyTests(unittest.TestCase):
    def test_every_preset_renders(self):
        for preset in sky.PRESETS:
            with self.subTest(preset=preset):
                s = sky.make(preset, 1)
                faces = s.cubemap(16)
                self.assertEqual(list(faces), sky.FACES)
                for img in faces.values():
                    self.assertEqual(img.shape, (16, 16, 3))
                self.assertEqual(s.panorama(64).shape, (32, 64, 3))
                light = s.lighting()
                self.assertAlmostEqual(math.sqrt(sum(c * c for c in light["sun_dir"])), 1.0, places=6)
                self.assertGreater(light["sun_dir"][1], 0.0)
                for key in ("sun_colour", "ambient", "ground", "fog", "clear_colour"):
                    self.assertTrue(all(0.0 <= c <= 1.0 for c in light[key]), key)

    def test_faces_meet_at_their_edges(self):
        faces = {k: v.astype(float) for k, v in sky.make("day", 3).cubemap(64).items()}
        # the top row of +Z meets the bottom row of +Y; the right column of +Z meets the left of +X
        self.assertLess(np.abs(faces["pz"][0] - faces["py"][-1]).mean(), 12.0)
        self.assertLess(np.abs(faces["pz"][:, -1] - faces["px"][:, 0]).mean(), 12.0)
        self.assertLess(np.abs(faces["nx"][:, -1] - faces["pz"][:, 0]).mean(), 12.0)

    def test_sun_is_brightest_where_it_should_be(self):
        s = sky.make("day", 0, cover=0.0)
        d = np.array([s.sun_dir, -s.sun_dir])
        bright = s.colour(d).sum(-1)
        self.assertGreater(bright[0], 700.0)
        self.assertGreater(bright[0], bright[1] + 200.0)
        night = sky.make("night", 0).lighting()
        self.assertLess(sum(night["ambient"]), sum(sky.make("day", 0).lighting()["ambient"]) / 3.0)


if __name__ == "__main__":
    unittest.main()
