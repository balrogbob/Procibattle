"""Tests procibattle.sprites2d: the work and factory packs' 2D sheets, a row per state, and their bundles."""
import json
import os
import tempfile
import unittest

import numpy as np

from procibattle import bundle, registry, sprites2d


class ClipTests(unittest.TestCase):
    def test_states_as_rows(self):
        clips, params = sprites2d.sprite_clips(registry.get("work/rock"), "copper_vein")
        self.assertEqual(list(clips), ["idle", "cracked", "rubble"])
        self.assertEqual(params["rubble"], {"stage": "rubble"})
        clips, params = sprites2d.sprite_clips(registry.get("factory/belt"), "belt")
        self.assertEqual(list(clips), ["idle", "work", "left", "work_left", "right", "work_right"])
        self.assertEqual(len(clips["work_left"]["models"]), 8)
        self.assertEqual(params["work_right"], {"shape": "right"})
        clips, _ = sprites2d.sprite_clips(registry.get("factory/cart"), "cart")
        self.assertIn("work_full", clips)
        clips, _ = sprites2d.sprite_clips(registry.get("work/crop"), "wheat")
        self.assertEqual(set(clips), {"idle", "seed", "sprout", "young", "grown", "wilted"})

    def test_variant_states(self):
        sheep, _ = sprites2d.sprite_clips(registry.get("work/animal"), "woolback_sheep")
        cow, _ = sprites2d.sprite_clips(registry.get("work/animal"), "dappled_cow")
        self.assertIn("walk_shorn", sheep)
        self.assertNotIn("shorn", cow)
        self.assertIn("walk_young", cow)
        smelter, _ = sprites2d.sprite_clips(registry.get("work/station"), "smelter")
        anvil, _ = sprites2d.sprite_clips(registry.get("work/station"), "anvil")
        self.assertIn("unlit", smelter)
        self.assertNotIn("unlit", anvil)

    def test_belt_stays_on_its_tile(self):
        """The running slats loop within the tile: the band doesn't slide off it."""
        clips, _ = sprites2d.sprite_clips(registry.get("factory/belt"), "belt")
        for m in clips["work"]["models"]:
            lo, hi = m.world_mesh().bounds()
            self.assertLess(float(np.max(np.abs([lo[2], hi[2]]))), 0.53)


class SheetTests(unittest.TestCase):
    def test_sheet(self):
        img, info = sprites2d.sheet("factory/rail", "rail", "topdown", ppm=16)
        self.assertEqual([c["direction"] for c in info["columns"]], ["r0", "r90", "r180", "r270"])
        self.assertEqual(info["rows"], 2)
        self.assertEqual(info["states"]["corner"], {"shape": "corner"})
        self.assertEqual(img.shape[0], info["rows"] * info["cell"][1])
        self.assertGreater(int((img[..., 3] > 0).sum()), 100)
        _, info = sprites2d.sheet("work/animal", "speckled_hen", "iso", ppm=12)
        self.assertEqual(len(info["columns"]), 8)

    def test_rows_and_directions(self):
        img, info = sprites2d.sheet("factory/cart", "cart", "topdown", ppm=12, rows=["full", "idle"],
                                    directions=[("r0", 0)])
        self.assertEqual(len(info["columns"]), 1)
        self.assertEqual(list(info["animations"]), ["full", "idle"])
        self.assertEqual(info["states"], {"full": {"load": 1.0}, "idle": {}})
        self.assertEqual(img.shape[:2], (2 * info["cell"][1], info["cell"][0]))
        with self.assertRaises(ValueError):
            sprites2d.sheet("factory/cart", "cart", rows=["nope"])

    def test_bundle(self):
        with tempfile.TemporaryDirectory() as out:
            root = bundle.build("pygame", out, views_=("topdown",), kits=["factory", "work"],
                                kinds=["belt", "herb"], variants=["fast_belt", "redleaf_patch"], audio=False)
            with open(os.path.join(root, "sprites", "topdown", "factory", "belt_fast_belt.json")) as f:
                info = json.load(f)
            self.assertIn("work_right", info["animations"])
            with open(os.path.join(root, "sprites", "topdown", "work", "herb_redleaf_patch.json")) as f:
                self.assertIn("picked", json.load(f)["animations"])
            with open(os.path.join(root, "icons", "work_icons.json")) as f:
                icons = json.load(f)["icons"]
            self.assertIn("copper_ore", icons)
            self.assertIn("mining", icons)


if __name__ == "__main__":
    unittest.main()
