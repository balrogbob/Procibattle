import json
import os
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from procibattle import decals, foley, sky, weather

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class DecalTests(unittest.TestCase):
    def test_every_decal(self):
        for name in decals.NAMES:
            with self.subTest(name):
                img, info = decals.make(name, 64, 1)
                self.assertEqual(img.shape, (64, 64, 4))
                self.assertEqual(img.dtype, np.uint8)
                a = img[:, :, 3]
                self.assertGreater((a > 128).sum(), 20)  # something there, and see-through round it
                self.assertGreater((a < 8).sum(), 64 * 64 * 0.2)
                self.assertIn(info["surface"], ("ground", "wall", "any"))
                self.assertGreater(info["size_m"], 0)
                if info["tile"] == "none":  # fades out before the edges, so no hard square shows
                    rim = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
                    self.assertLess(rim.max(), 40)
                else:  # a trail: the bottom row runs on into the top row of the next tile
                    rows = np.abs(np.diff(a.astype(float), axis=0)).mean(axis=1)
                    self.assertLessEqual(np.abs(a[0].astype(float) - a[-1]).mean(), rows.max() + 1)
                nrm = decals.normal(name, 64, 1)
                self.assertEqual(nrm.shape, (64, 64, 3))
                near = a > 0
                for _ in range(4):  # the normal map is blurred: stay a few pixels clear of the decal
                    near = (near | np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1)
                            | np.roll(near, -1, 1))
                flat = nrm[~near]
                if len(flat):  # flat where there is nothing
                    self.assertLess(np.abs(flat.astype(int) - [128, 128, 255]).max(), 12)
                self.assertTrue((img == decals.make(name, 64, 1)[0]).all())
        self.assertFalse((decals.make("crack", 64, 1)[0] == decals.make("crack", 64, 2)[0]).all())

    def test_atlas(self):
        sheet, index, nsheet = decals.atlas(["puddle", "crack", "moss"], 32, normals=True)
        self.assertEqual(sheet.shape, (64, 64, 4))
        self.assertEqual(nsheet.shape, (64, 64, 3))
        u0, v0, u1, v1 = index["crack"]["uv"]
        self.assertEqual((u0, v0, u1, v1), (0.5, 0.0, 1.0, 0.5))
        tile = sheet[0:32, 32:64]
        self.assertTrue((tile == decals.make("crack", 32)[0]).all())
        self.assertEqual(json.loads(json.dumps(index))["moss"]["surface"], "any")
        with self.assertRaises(ValueError):
            decals.make("nope")


class WeatherTests(unittest.TestCase):
    def test_sprites(self):
        for name in weather.SPRITES:
            with self.subTest(name):
                frames, info = weather.sprite(name, 32, 2)
                self.assertEqual(len(frames), info["frames"])
                self.assertGreater(info["frames"], 1)
                for f in frames:
                    self.assertEqual(f.shape, (32, 32, 4))
                for f in frames if info["variants"] else frames[:1]:  # animations fade out
                    self.assertGreater(f[:, :, 3].max(), 60, name)
                self.assertIn(info["blend"], ("alpha", "additive"))
                self.assertEqual(info["variants"], name not in weather.ANIMATED)
        self.assertEqual(weather.sprite("ember")[1]["blend"], "additive")
        _, info = weather.sprite("lightning")
        self.assertFalse(info["loop"])

    def test_overlays_tile_and_loop(self):
        for name in weather.OVERLAYS:
            with self.subTest(name):
                frames, info = weather.overlay(name, 64, 8, 1)
                a = np.array([f[:, :, 3].astype(float) for f in frames])
                if name == "frost":  # clear in the middle, ice at the edges
                    self.assertLess(a[0, 24:40, 24:40].max(), 10)
                    self.assertGreater(a[0, 0, 0], 150)
                    continue
                self.assertTrue(info["loop"])
                for f in a:  # tiles: each edge runs on into the opposite one like any neighbouring rows
                    inner = np.abs(np.diff(f, axis=0)).mean() + np.abs(np.diff(f, axis=1)).mean()
                    seam = np.abs(f[0] - f[-1]).mean() + np.abs(f[:, 0] - f[:, -1]).mean()
                    self.assertLess(seam, inner * 3 + 1)
                # loops: the last frame steps into the first like the frames step into each other
                steps = [np.abs(a[i] - a[(i + 1) % len(a)]).mean() for i in range(len(a))]
                self.assertLess(steps[-1], max(steps[:-1]) * 1.5 + 1)

    def test_presets_name_real_things(self):
        for name in weather.NAMES:
            p = weather.preset(name)
            json.dumps(p)
            self.assertIn(p["sky"], sky.PRESETS)
            for key, pool in (("sprite", weather.SPRITES), ("splash", weather.SPRITES),
                              ("overlay", weather.OVERLAYS), ("ambient", foley.SOUNDS)):
                if p[key] is not None:
                    self.assertIn(p[key], pool, (name, key))
            self.assertEqual(p["sprite"] is None, p["density"] == 0)
        p = weather.preset("rain")
        p["wind"][0] = 99  # a copy
        self.assertNotEqual(weather.preset("rain")["wind"][0], 99)

    def test_particles_follow_the_camera(self):
        sim = weather.Particles("rain", seed=1, box=(10.0, 8.0, 10.0))
        self.assertEqual(sim.count, int(weather.PRESETS["rain"]["density"] * 800))
        landed = 0
        cam = np.zeros(3)
        for i in range(90):
            cam = np.array([i * 0.1, 0.0, -i * 0.05])
            sim.step(1 / 30, cam)
            landed += sim.landed.sum()
            rel = sim.pos - cam
            self.assertTrue((np.abs(rel) <= np.array([5.0, 4.0, 5.0]) + 1e-9).all())
        self.assertGreater(landed, 0)  # drops hit the bottom (and come round again)
        # snow sways, so it does not drift exactly with the wind
        snow = weather.Particles("snow", seed=1, box=(10.0, 8.0, 10.0))
        before = snow.pos.copy()
        snow.step(0.5)
        drift = snow.pos - before
        self.assertGreater(np.std(drift[:, 0] / weather.PRESETS["snow"]["wind"][0]), 0.05)
        self.assertEqual(weather.Particles("clear").count, 0)
        weather.Particles("clear").step(0.1)
        json.dumps(weather.Particles("autumn", box=(4.0, 4.0, 4.0)).to_dict())

    def test_lightning(self):
        times = weather.lightning_times("storm", 600, 3)
        self.assertTrue(20 < len(times) < 60)  # about four a minute
        self.assertEqual(times, sorted(times))
        self.assertLess(times[-1], 600)
        self.assertEqual(weather.lightning_times("clear", 600), [])


class CliTests(unittest.TestCase):
    def test_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, PYTHONPATH=ROOT)
            for cmd in (["decals", "--decals", "puddle,footprints", "--size", "32"],
                        ["weather", "--sprites", "snow", "--overlays", "rain", "--overlay-size", "32",
                         "--frames", "4"]):
                subprocess.run([sys.executable, "-m", "procibattle", *cmd, "--out", tmp], check=True, env=env,
                               capture_output=True)
            with open(os.path.join(tmp, "decals", "decals.json")) as f:
                self.assertEqual(set(json.load(f)), {"puddle", "footprints"})
            with open(os.path.join(tmp, "weather", "weather.json")) as f:
                data = json.load(f)
            self.assertIn("storm", data["presets"])
            self.assertTrue(os.path.exists(os.path.join(tmp, "weather", "overlay_rain.png")))
            self.assertTrue(os.path.exists(os.path.join(tmp, "decals", "puddle_normal.png")))


if __name__ == "__main__":
    unittest.main()
