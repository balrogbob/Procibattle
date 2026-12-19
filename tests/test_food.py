"""The food kit (produce, the bakery, meals cooked raw, cooked or burnt,
drinks and the kitchen) and the pantry atlas layout it uses."""

import importlib
import pkgutil
import unittest

import procibattle
from procibattle import assembly as asm
from procibattle import atlas, registry, texgen

KEYS = {"hunger", "thirst", "health", "stamina", "sick", "keeps_days"}


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_table_in_their_layout(self):
        seen = 0
        slots = set(atlas.layout("pantry").slots)
        for a in registry.assets(kit="food"):
            self.assertEqual(a.layout, "pantry", a.id)
            for v in a.variants:
                for seed in (0, 1):
                    m = a.build(v, seed)
                    with self.subTest(asset=a.id, variant=v, seed=seed):
                        self.assertGreater(m.triangle_count(), 3)
                        self.assertLessEqual(materials(m) - slots, set())
                        lo, hi = m.world_mesh().bounds()
                        self.assertGreater(lo[1], -0.01)
                        self.assertLess(hi[1], 3.0)
                seen += 1
        self.assertGreater(seen, 60)

    def test_every_pantry_material_has_a_painter(self):
        tiles = texgen.layout_tiles("pantry", tile=32)
        lay = atlas.layout("pantry")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual(len(lay.slots), 128)

    def test_new_names_are_the_pantry_painters(self):
        from procibattle import pantrytex
        lay = atlas.layout("pantry")
        self.assertEqual(set(pantrytex.PAINTERS), set(atlas.PANTRY_COLOURS))
        self.assertLessEqual(set(pantrytex.PAINTERS), set(lay.slots))
        for info in pkgutil.iter_modules(procibattle.__path__):
            if info.name.endswith("tex") and info.name != "pantrytex":
                other = importlib.import_module("procibattle." + info.name)
                self.assertFalse(set(pantrytex.PAINTERS) & set(getattr(other, "PAINTERS", {})), info.name)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("food/produce", "grapes"), ("food/kitchen", "pantry_shelf"), ("food/produce", "potato")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)


class FoodTests(unittest.TestCase):
    def test_everything_edible_has_nutrition(self):
        for name in ("produce", "bakery", "meal", "drink"):
            a = registry.get("food/" + name)
            for v in a.variants:
                n = a.build(v, 0).meta["nutrition"]
                with self.subTest(asset=a.id, variant=v):
                    self.assertLessEqual(KEYS, set(n))
                    self.assertGreaterEqual(n["hunger"] + n["thirst"], 1)
                    self.assertTrue(0.0 <= n["sick"] <= 1.0)
        self.assertGreater(registry.build("food/drink", "water_jug").meta["nutrition"]["thirst"],
                           registry.build("food/drink", "coffee_mug").meta["nutrition"]["thirst"])
        self.assertIn("tipsy", registry.build("food/drink", "wine_glass").meta["nutrition"])

    def test_cooking_changes_the_dish(self):
        a = registry.get("food/meal")
        for v in ("steak", "burger", "roast_chicken", "pancakes", "pizza"):
            raw, done, burnt = (a.build(v, 0, cooked=c) for c in ("raw", "cooked", "burnt"))
            with self.subTest(variant=v):
                self.assertNotEqual(materials(raw), materials(done))
                self.assertIn("char", materials(burnt))
                self.assertLess(burnt.meta["nutrition"]["hunger"], done.meta["nutrition"]["hunger"])
                self.assertEqual(burnt.meta["cooked"], "burnt")
        steak = a.build("steak", 0, cooked="raw").meta["nutrition"]
        self.assertGreater(steak["sick"], 0.0)
        self.assertLess(steak["health"], 0)
        salad = (a.build("salad", 0, cooked=c) for c in ("raw", "burnt"))
        self.assertEqual(*(s.meta["cooked"] for s in salad))     # salads are not cooked
        with self.assertRaises(ValueError):
            a.build("steak", 0, cooked="medium")

    def test_hot_food_steams(self):
        self.assertIn("steam", registry.get("food/meal").clips("soup", 0))
        self.assertIn("steam", registry.get("food/drink").clips("coffee_mug", 0))
        self.assertNotIn("steam", registry.get("food/drink").clips("soda_can", 0))
        self.assertNotIn("steam", registry.build("food/meal", "steak", 0, cooked="raw").parts)
        self.assertIn("fork", asm.sockets(registry.build("food/meal", "burger", 0)))
        self.assertIn("sip", asm.sockets(registry.build("food/drink", "teacup", 0)))

    def test_the_kitchen_works(self):
        k = registry.get("food/kitchen")
        self.assertIn("open", k.clips("stove", 0))
        self.assertIn("open", k.clips("fridge", 0))
        self.assertIn("boil", k.clips("pot", 0))
        self.assertIn("flicker", registry.get("food/bakery").clips("layer_cake", 0))
        stove = k.build("stove", 0)
        self.assertEqual(sum(s.startswith("burner_") for s in asm.sockets(stove)), 4)
        table = k.build("table", 0)
        self.assertEqual(sum(s.startswith("place_") for s in asm.sockets(table)), 6)
        for v in ("plate", "bowl", "frying_pan", "cutting_board"):
            self.assertIn("food", asm.sockets(k.build(v, 0)))
        self.assertIn("vendor", asm.sockets(k.build("market_stall", 0)))


if __name__ == "__main__":
    unittest.main()
