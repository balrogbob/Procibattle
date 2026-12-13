"""The cyber city kit and its neon atlas."""

import unittest
from unittest import mock

import numpy as np

from procibattle import atlas, cybertex, texgen, urbantex
from procibattle.texgen import _rng

GLYPH_TILES = ["glyph_sign", "glyph_bar", "holo_ad", "ad_screen", "menu_board"]


def erode(mask):
    """A 2 x 2 erosion: what is left of strokes at least 2 px wide."""
    right, down = np.roll(mask, -1, 1), np.roll(mask, -1, 0)
    return mask & right & down & np.roll(right, -1, 0)


class NeonAtlasTests(unittest.TestCase):
    def test_every_material_has_a_painter(self):
        tiles = texgen.layout_tiles(layout="neon", tile=32)
        self.assertEqual(set(tiles), set(atlas.layout("neon").slots))

    def test_glyphs_are_bold_enough_to_read(self):
        # a glyph on a 64 px tile is at least 14 px with strokes about 2 px wide
        # (plus glow): a good share of its bright core survives a 2 x 2 erosion,
        # which wipes out 1 px lines
        x, y = urbantex._xy(64)
        for seed in range(12):
            img = np.zeros((64, 64, 3))
            cybertex._glyph(img, x, y, 0.5, 0.5, 0.1, (60, 230, 255), np.random.default_rng(seed))
            ink = img.max(axis=2) > 200
            with self.subTest(seed=seed):
                self.assertGreater(np.ptp(np.where(ink.any(axis=0))[0]) + 1, 13)  # 0.1 is raised to GLYPH_MIN
                self.assertGreater(erode(ink).sum() / ink.sum(), 0.25)

    def test_glyph_tiles_have_glyphs(self):
        for name in GLYPH_TILES:
            with mock.patch.object(cybertex, "_glyph", wraps=cybertex._glyph) as spy:
                cybertex.PAINTERS[name](64, _rng("atlas", "neon", 0, name))
            self.assertGreaterEqual(spy.call_count, 3, name)

    def test_words_are_drawn_full_size(self):
        # every word on the billboard and poster tiles uses the 5 x 7 font at
        # full size or more (7 px tall) on a 64 px tile, as the town signs do
        heights = []
        real = urbantex._text_mask

        def spy(s, max_w, max_h):
            m = real(s, max_w, max_h)
            heights.append((s, m.shape[0]))
            return m

        with mock.patch.object(urbantex, "_text_mask", spy):
            for seed in range(6):
                for name in ("billboard", "poster"):
                    urbantex.PAINTERS[name](64, _rng("atlas", "neon", seed, name))
        self.assertTrue(heights)
        for s, h in heights:
            self.assertGreaterEqual(h, 7, s)


if __name__ == "__main__":
    unittest.main()
