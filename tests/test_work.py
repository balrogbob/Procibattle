"""Work groundwork: skills, resources, recipes, inventory, gathering, icons, models, clips and sounds."""

import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from procibattle import work  # noqa: E402

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None


class DataTests(unittest.TestCase):
    def test_levels_grow_with_xp(self):
        self.assertEqual(work.level(0), 1)
        for lv in range(1, work.MAX_LEVEL):
            self.assertLess(work.xp_for(lv), work.xp_for(lv + 1))
            self.assertEqual(work.level(work.xp_for(lv)), lv)
        self.assertEqual(work.level(10 ** 9), work.MAX_LEVEL)

    def test_skills_level_up_and_round_trip(self):
        s = work.Skills()
        self.assertEqual(s.level("mining"), 1)
        up = s.add("mining", work.xp_for(3))
        self.assertEqual(up, 3)
        self.assertIsNone(s.add("mining", 1))
        s2 = work.Skills.from_dict(s.to_dict())
        self.assertEqual(s2.level("mining"), 3)

    def test_everything_named_exists(self):
        for name, r in work.RESOURCES.items():
            self.assertIn(r["kind"], work.RESOURCE_KINDS, name)
            self.assertTrue(r["skill"] is None or r["skill"] in work.SKILLS, name)
        for name, s in work.SOURCES.items():
            self.assertIn(s["skill"], work.SKILLS)
            self.assertTrue(s["tool"] is None or s["tool"] in work.TOOLS, name)
            for res in s["yields"]:
                self.assertIn(res, work.RESOURCES, name)
        for name, r in work.RECIPES.items():
            self.assertIn(r["station"], work.STATIONS, name)
            for res in list(r["inputs"]) + list(r["outputs"]):
                self.assertTrue(res in work.RESOURCES or res in work.TOOLS, (name, res))
        for name in work.ANIMALS:
            a = work.animal(name)
            for res in a["produce"]:
                self.assertIn(res, work.RESOURCES, name)
            self.assertIn(name, work.ANIMAL_CALLS)
        for name in work.CROPS:
            self.assertIn(work.crop(name)["seed"], work.RESOURCES)

    def test_crops_grow_to_ripe(self):
        for name in work.CROPS:
            c = work.crop(name)
            self.assertEqual(work.crop_stage(name, 0.0), "seed")
            stages = [work.crop_stage(name, t) for t in range(0, int(c["grow"] * c["stages"]) + 2)]
            self.assertEqual(stages[-1], "ripe", name)
            seen = list(dict.fromkeys(stages))
            self.assertEqual(seen, sorted(seen, key=work.CROP_STAGES.index), name)

    def test_shops_sell_dearer_than_they_buy(self):
        for prof in work.SHOPS:
            sh = work.shop(prof)
            self.assertTrue(sh["sells"], prof)
            for name, price in sh["sells"].items():
                self.assertGreater(price, 0)
                self.assertGreaterEqual(price, work.value(name))


class InventoryTests(unittest.TestCase):
    def test_add_take_and_capacity(self):
        bag = work.Inventory(capacity=2)
        self.assertEqual(bag.add("stone", 3), 3)
        self.assertTrue(bag.has({"stone": 3}))
        self.assertEqual(bag.take("stone", 2), 2)
        self.assertFalse(bag.has({"stone": 2}))
        stack = work.RESOURCES["coal"]["stack"]
        left = bag.add("coal", stack * 5)
        self.assertLess(left, stack * 5)  # only one more stack fits
        self.assertGreater(bag.worth(), 0)
        self.assertEqual(work.Inventory.from_dict(bag.to_dict()).to_dict(), bag.to_dict())

    def test_crafting_uses_inputs_and_gives_xp(self):
        name, r = next((n, r) for n, r in work.RECIPES.items() if r["level"] == 1)
        bag = work.Inventory(capacity=40)
        skills = work.Skills()
        self.assertFalse(bag.craft(name, skills))
        for res, n in r["inputs"].items():
            bag.add(res, n)
        self.assertTrue(bag.can_craft(name, skills))
        self.assertTrue(bag.craft(name, skills))
        for res, n in r["outputs"].items():
            self.assertGreaterEqual(bag.count(res), n)
        self.assertGreater(skills.xp[r["skill"]], 0)

    def test_high_recipes_need_the_level(self):
        name = max(work.RECIPES, key=lambda n: work.RECIPES[n]["level"])
        r = work.RECIPES[name]
        bag = work.Inventory(capacity=40)
        for res, n in r["inputs"].items():
            bag.add(res, n)
        self.assertFalse(bag.can_craft(name, work.Skills()))


class GatherTests(unittest.TestCase):
    def test_gather_yields_and_needs_level_and_tool(self):
        skills = work.Skills()
        got = work.gather("boulder", skills, random.Random(1), tool="pickaxe")
        self.assertGreaterEqual(got.get("stone", 0), 2)
        self.assertFalse(work.gather("gold_vein", work.Skills(), random.Random(1), tool="pickaxe"))
        self.assertFalse(work.gather("boulder", work.Skills(), random.Random(1), tool=None))

    def test_skill_makes_it_quicker(self):
        low = work.hits("gem_geode", work.Skills())
        s = work.Skills()
        s.add("mining", work.xp_for(work.MAX_LEVEL))
        self.assertLess(work.hits("gem_geode", s), low)

    def test_every_activity_has_a_clip_and_known_sounds(self):
        from procibattle import figure, sfx
        names = (list(work.ACTIVITIES) + list(work.RECIPES) + list(work.STATIONS) + list(work.SOURCES)
                 + list(work.ANIMALS))
        for n in names:
            a = work.activity(n)
            self.assertIn(a["clip"], figure.CLIPS, n)
            for s in (a["sound"], a["loop"], a["done"]):
                self.assertTrue(s is None or s in sfx.SOUNDS, (n, s))
        for v in work.ANIMAL_CALLS.values():
            self.assertIn(v if isinstance(v, str) else v[0], sfx.SOUNDS)


@unittest.skipIf(np is None, "numpy not installed")
class IconTests(unittest.TestCase):
    def test_every_icon_draws(self):
        for n in work.ICON_NAMES:
            img = work.icon(n, 24)
            self.assertEqual(img.shape, (24, 24, 4), n)
            self.assertGreater((img[..., 3] > 0).mean(), 0.05, n)

    def test_sheet_places_every_icon(self):
        sheet, where = work.icon_sheet(16, columns=8)
        self.assertEqual(set(where), set(work.ICON_NAMES))
        x, y, w, h = where["iron_ore"]
        self.assertTrue(sheet[y:y + h, x:x + w, 3].any())


@unittest.skipIf(np is None, "numpy not installed")
class ModelTests(unittest.TestCase):
    def test_every_resource_and_tool_builds(self):
        from procibattle import atlas, registry
        folk = set(atlas.FOLK_SLOTS)
        for name, r in work.RESOURCES.items():
            asset, variant = r["model"]
            m = registry.build(asset, variant or name, 0)
            self.assertTrue(m.parts, name)
            mats = {t[6] for p in m.parts.values() for t in p.mesh.tris}
            self.assertLessEqual(mats, folk, name)
        for name in work.TOOLS:
            self.assertTrue(registry.build("items/tool", name, 0).parts, name)

    def test_work_clips_and_workers(self):
        from procibattle import figure, registry
        for c in figure.WORK_CLIPS:
            self.assertIn(c, figure.CLIPS)
        want = {"miner": "mine", "farmer": "hoe", "herder": "milk", "apothecary": "grind", "healer": "tend",
                "blacksmith": "hammer"}
        for who, clip in want.items():
            registry.build("characters/fantasy", who, 2)
            clips = registry.get("characters/fantasy").clips(who, 1)
            self.assertIn(clip, clips, who)
            frames = clips[clip]["models"]
            self.assertGreater(len(frames), 1)
            self.assertTrue(clips[clip]["loop"], who)


@unittest.skipIf(np is None, "numpy not installed")
class SoundTests(unittest.TestCase):
    def test_work_sounds(self):
        from procibattle import foley, sfx
        for name in foley.WORK_SOUNDS:
            self.assertIn(name, sfx.SOUNDS)
            x = sfx.make(name, 1)
            self.assertTrue(np.isfinite(x).all(), name)
            self.assertGreater(np.abs(x).max(), 0.1, name)
        self.assertLessEqual({"amb_farm", "amb_forge", "amb_mine"}, sfx.LOOPING)


if __name__ == "__main__":
    unittest.main()
