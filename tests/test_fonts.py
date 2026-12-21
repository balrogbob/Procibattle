import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from procibattle import fonts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class GlyphTest(unittest.TestCase):
    def test_every_printable_character_has_a_design(self):
        for ch in fonts.ASCII:
            if ch != " ":
                self.assertIn(ch, fonts.GLYPHS, repr(ch))
                for pts, _ in fonts.strokes(ch):
                    for x, y in pts:
                        self.assertTrue(0 <= x <= 6 and 0 <= y <= fonts.DESC, (ch, x, y))

    def test_pixel_glyphs_sit_on_the_grid(self):
        for ch in "AgM.":
            mask = fonts._pixel_mask(ch, False)
            self.assertEqual(mask.shape[0], fonts.DESC + 1)
            self.assertTrue(mask.any(), ch)
        self.assertFalse(fonts._pixel_mask("A", False)[fonts.BASE + 1:].any())  # no descender
        self.assertTrue(fonts._pixel_mask("g", False)[fonts.BASE + 1:].any())
        self.assertEqual(fonts._pixel_mask("H", True).shape[1], fonts._pixel_mask("H", False).shape[1] + 1)

    def test_unknown_style(self):
        with self.assertRaises(ValueError):
            fonts.font("gothic")


class FontTest(unittest.TestCase):
    def check(self, f):
        h, w = f.image.shape[:2]
        self.assertEqual(f.image.dtype, np.uint8)
        self.assertEqual(f.image.shape[2], 4)
        self.assertLessEqual(h, w)
        for ch, g in f.glyphs.items():
            self.assertTrue(0 <= g["x"] and g["x"] + g["w"] <= w and 0 <= g["y"] and g["y"] + g["h"] <= h, ch)
            self.assertGreater(g["xadvance"], 0, ch)
            if ch != " ":
                self.assertTrue(f.image[g["y"]:g["y"] + g["h"], g["x"]:g["x"] + g["w"], 3].any(), ch)
        boxes = sorted((g["y"], g["x"], g["h"], g["w"]) for g in f.glyphs.values())
        for i, (y, x, hh, ww) in enumerate(boxes):  # no two glyphs share pixels
            for y2, x2, h2, w2 in boxes[i + 1:]:
                if y2 >= y + hh:
                    break
                self.assertFalse(x < x2 + w2 and x2 < x + ww and y < y2 + h2 and y2 < y + hh)

    def test_every_style(self):
        for style in fonts.STYLES:
            f = fonts.font(style, size=16)
            self.check(f)
            self.assertEqual(set(f.glyphs), set(fonts.ASCII))
            self.assertGreater(f.base, 0)
            self.assertGreater(f.line_height, f.base)

    def test_size_scales(self):
        for style in ("pixel", "rounded", "slab"):
            small, big = fonts.font(style, size=14), fonts.font(style, size=42)
            self.assertGreater(big.measure("Hello")[0], small.measure("Hello")[0] * 2.4, style)
            self.assertGreater(big.line_height, small.line_height * 2.4, style)

    def test_cap_height_is_the_size(self):
        f = fonts.font("rounded", size=30)
        img, g = f.cell("H")
        rows = np.nonzero(img[..., 3].max(axis=1) > 128)[0]
        self.assertAlmostEqual(rows[-1] - rows[0] + 1, 30, delta=2)

    def test_render_and_measure_agree(self):
        f = fonts.preset("menu")
        img = f.render("Hi there\nline two")
        self.assertEqual(img.shape[:2][::-1], f.measure("Hi there\nline two"))
        self.assertEqual(img.shape[0], 2 * f.line_height)
        self.assertGreater(img[..., 3].mean(), 10)
        red = f.render("A", colour=(255, 0, 0))
        ink = red[..., 3] > 200
        self.assertTrue((red[..., 1][ink & (red[..., 0] > 200)] < 60).all())
        self.assertEqual(f.measure("")[0], 0)

    def test_options(self):
        plain = fonts.font("square", size=20)
        lean = fonts.font("square", size=20, italic=0.25)
        self.assertGreater(lean.cell("I")[0].shape[1], plain.cell("I")[0].shape[1])
        heavy = fonts.font("rounded", size=20, weight=1.6)
        light = fonts.font("rounded", size=20, weight=0.6)
        self.assertGreater(heavy.render("l")[..., 3].sum(), light.render("l")[..., 3].sum() * 1.5)
        out = fonts.font("pixel", size=14, outline=(0, 0, 0), outline_px=2).cell("I")[0]
        self.assertTrue(((out[..., 3] > 0) & (out[..., :3].max(axis=2) == 0)).any())  # a black ring
        grad = fonts.font("slab", size=40, gradient=((255, 255, 0), (255, 0, 0)))
        img = grad.cell("I")[0]
        ink = np.nonzero(img[..., 3] > 250)
        top, bottom = img[ink[0].min() + 2, ink[1][0]], img[ink[0].max() - 2, ink[1][-1]]
        self.assertGreater(int(top[1]), int(bottom[1]) + 100)
        self.assertEqual(fonts.font("pixel", size=7, chars="AB").glyphs.keys(), {"A", "B", "?"})

    def test_presets(self):
        for name in fonts.PRESETS:
            f = fonts.preset(name)
            self.check(f)
        self.assertEqual(fonts.preset("menu", size=12).params["size"], 12)


class ExportTest(unittest.TestCase):
    def test_bmfont_and_json(self):
        f = fonts.preset("hud")
        with tempfile.TemporaryDirectory() as d:
            png, fnt, js = fonts.save(f, d, "hud")
            self.assertTrue(all(os.path.exists(p) for p in (png, fnt, js)))
            text = open(fnt).read()
            data = json.load(open(js))
        lines = text.splitlines()
        self.assertTrue(lines[0].startswith('info face="hud" size=16'))
        common = dict(re.findall(r"(\w+)=(\d+)", lines[1]))
        self.assertEqual(int(common["lineHeight"]), f.line_height)
        self.assertEqual(int(common["scaleW"]), f.image.shape[1])
        self.assertIn('file="hud.png"', lines[2])
        chars = [dict(re.findall(r"(\w+)=(-?\d+)", ln)) for ln in lines if ln.startswith("char ")]
        self.assertEqual(len(chars), len(f.glyphs))
        a = next(c for c in chars if c["id"] == str(ord("A")))
        self.assertEqual(int(a["xadvance"]), f.glyphs["A"]["xadvance"])
        self.assertEqual(data["glyphs"]["A"], f.glyphs["A"])
        self.assertEqual(data["params"]["style"], "square")

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            env = {**os.environ, "PYTHONPATH": ROOT}
            for extra in ([], ["--style", "pixel,serif", "--size", "18", "--outline", "1"]):
                r = subprocess.run([sys.executable, "-m", "procibattle", "font", "--out", d] + extra,
                                   capture_output=True, text=True, cwd=ROOT, env=env)
                self.assertEqual(r.returncode, 0, r.stderr)
            names = set(os.listdir(os.path.join(d, "fonts")))
        self.assertLessEqual({f"{p}.{e}" for p in fonts.PRESETS for e in ("png", "fnt", "json")}, names)
        self.assertLessEqual({"pixel_18.fnt", "serif_18.png"}, names)


if __name__ == "__main__":
    unittest.main()
