import json
import os
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from procibattle import icons

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class IconTest(unittest.TestCase):
    def test_every_icon_in_every_style(self):
        self.assertGreaterEqual(len(icons.ICONS), 80)
        for name in icons.ICONS:
            for style in icons.STYLES:
                img = icons.icon(name, 32, style)
                self.assertEqual(img.shape, (32, 32, 4))
                a = img[..., 3]
                cover = (a > 128).mean()
                self.assertGreater(cover, 0.04, (name, style))
                if style != "badge":  # the picture keeps inside its square, off the edges
                    self.assertLess(a[0].max() + a[-1].max() + a[:, 0].max() + a[:, -1].max(), 200, (name, style))

    def test_styles_differ(self):
        flat, outline, glyph = (icons.icon("potion", 64, s) for s in ("flat", "outline", "glyph"))
        self.assertGreater((glyph[..., 3] > 128).sum(), (outline[..., 3] > 128).sum())
        ink = glyph[..., 3] > 200
        self.assertTrue((glyph[ink][:, :3] > 200).all())  # a white glyph to tint
        colours = {tuple(c // 32) for c in flat[flat[..., 3] > 250][:, :3]}
        self.assertGreater(len(colours), 3)  # the flat icon has its layers' colours
        badge = icons.icon("potion", 64, "badge")
        self.assertGreater(badge[32, 2, 3], 200)  # the badge reaches the edge
        tinted = icons.icon("play", 32, "glyph", colour=(255, 0, 0))
        self.assertTrue((tinted[tinted[..., 3] > 200][:, 1] < 40).all())

    def test_sizes(self):
        for size in (16, 24, 128):
            self.assertEqual(icons.icon("settings", size).shape, (size, size, 4))
        big = icons.icon("sword", 128)
        small = icons.icon("sword", 32)
        self.assertAlmostEqual((big[..., 3] > 128).mean(), (small[..., 3] > 128).mean(), delta=0.06)

    def test_errors(self):
        with self.assertRaises(ValueError):
            icons.icon("spaceship")
        with self.assertRaises(ValueError):
            icons.icon("sword", style="neon")

    def test_sets_and_sheets(self):
        self.assertEqual(set(icons.ICONS), {n for names in icons.SETS.values() for n in names})
        img, index = icons.sheet("markers", 24, "flat")
        self.assertEqual(set(index), set(icons.SETS["markers"]))
        for name, (x, y, w, h) in index.items():
            np.testing.assert_array_equal(img[y:y + h, x:x + w], icons.icon(name, 24, "flat"))
        img, index = icons.sheet("all", 16, "glyph")
        self.assertEqual(len(index), len(icons.ICONS))

    def test_save_and_cli(self):
        with tempfile.TemporaryDirectory() as d:
            n = icons.save(d, ["stats"], (16,), ["flat", "badge"])
            self.assertEqual(n, 2)
            data = json.load(open(os.path.join(d, "stats_16_badge.json")))
            self.assertEqual(set(data["icons"]), set(icons.SETS["stats"]))
            r = subprocess.run([sys.executable, "-m", "procibattle", "icons", "--out", d, "--sets", "menu",
                                "--sizes", "24", "--styles", "outline"], capture_output=True, text=True, cwd=ROOT,
                               env={**os.environ, "PYTHONPATH": ROOT})
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(os.path.exists(os.path.join(d, "icons", "menu_24_outline.png")))


if __name__ == "__main__":
    unittest.main()
