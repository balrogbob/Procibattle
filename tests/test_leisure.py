"""The fishing and golf kits (fish, tackle, boats, docks and huts, shore
plants, ground and patches; whole holes, minigolf, gear, carts and course
buildings) and the leisure atlas layout they share."""

import importlib
import math
import pkgutil
import unittest

import procibattle
from procibattle import golf, assembly as asm
from procibattle import atlas, registry, texgen
from procibattle.mesh import cross, sub

# below the ground on purpose: hulls under the waterline, piles in the water, a hole's dirt skirt;
# items held in the hand are centred on their grip
BELOW = {"fishing/boat", "fishing/tackle", "golf/hole"}
DOCKS = {("fishing/place", "dock"), ("fishing/place", "fishing_pier")}


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_their_layout(self):
        seen = 0
        slots = set(atlas.layout("leisure").slots)
        for kit in ("fishing", "golf"):
            for a in registry.assets(kit=kit):
                self.assertEqual(a.layout, "leisure", a.id)
                if a.name in ("patch", "hole"):
                    continue
                for v in a.variants:
                    for seed in (0, 1):
                        m = a.build(v, seed)
                        with self.subTest(asset=a.id, variant=v, seed=seed):
                            self.assertGreater(m.triangle_count(), 0)
                            self.assertLessEqual(materials(m) - slots, set())
                            lo, hi = m.world_mesh().bounds()
                            if a.id not in BELOW and (a.id, v) not in DOCKS:
                                self.assertGreater(lo[1], -0.06)
                            self.assertLess(hi[1], 30.0)
                    seen += 1
        self.assertGreater(seen, 70)

    def test_every_leisure_material_has_a_painter(self):
        tiles = texgen.layout_tiles("leisure", tile=32)
        lay = atlas.layout("leisure")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual(len(lay.slots), 128)

    def test_new_names_are_the_leisure_painters(self):
        from procibattle import leisuretex
        lay = atlas.layout("leisure")
        self.assertEqual(set(leisuretex.PAINTERS), set(atlas.LEISURE_COLOURS))
        self.assertLessEqual(set(leisuretex.PAINTERS), set(lay.slots))
        for info in pkgutil.iter_modules(procibattle.__path__):
            if info.name.endswith("tex") and info.name != "leisuretex":
                other = importlib.import_module("procibattle." + info.name)
                self.assertFalse(set(leisuretex.PAINTERS) & set(getattr(other, "PAINTERS", {})), info.name)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("fishing/plant", "willow"), ("fishing/fish", "trout"), ("golf/gear", "ball_bucket")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)


class FishingTests(unittest.TestCase):
    def test_fish_swim_and_know_their_water(self):
        a = registry.get("fishing/fish")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                lo, hi = m.meta["weight_range"]
                self.assertTrue(lo <= m.meta["weight"] <= hi)
                self.assertIn(m.meta["habitat"], ("river", "lake", "pond"))
                self.assertTrue(m.meta["bait"])
                self.assertIn("mouth", asm.sockets(m))
                self.assertIn("swim", a.clips(v, 0))
        self.assertGreater(a.build("koi", 0).meta["rarity"], a.build("perch", 0).meta["rarity"])

    def test_tackle_moves(self):
        a = registry.get("fishing/tackle")
        for v in ("rod", "fly_rod"):
            self.assertIn("cast", a.clips(v, 0))
            self.assertIn("tip_line", asm.sockets(a.build(v, 0)))
        self.assertIn("reel", a.clips("reel", 0))
        for v in ("tackle_box", "cooler"):
            self.assertIn("open", a.clips(v, 0))

    def test_boats_float_and_hold_rods(self):
        a = registry.get("fishing/boat")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertLess(m.meta["waterline"], 0.0)
                self.assertIn("rod_0", asm.sockets(m))
        body = a.build("rowboat", 0).parts["body"].mesh.tris        # you look down into it, between its sides
        self.assertTrue(any(t[6] == "planks" and max(p[1] for p in t[:3]) < 0.05 for t in body))
        walls = [t for t in body if max(p[1] for p in t[:3]) - min(p[1] for p in t[:3]) > 0.4 and abs(t[0][2]) < 1.0]
        self.assertEqual({t[6] == "planks" for t in walls}, {True, False})
        for t in walls:
            n = cross(sub(t[1], t[0]), sub(t[2], t[0]))
            self.assertEqual(n[0] * t[0][0] < 0, t[6] == "planks")
        self.assertIn("row", a.clips("rowboat", 0))
        self.assertIn("run", a.clips("bass_boat", 0))

    def test_docks_chain(self):
        for length in (6.0, 20.0):
            m = registry.build("fishing/place", "dock", 0, length=length)
            s = asm.sockets(m)
            self.assertAlmostEqual(math.dist(s["shore"]["pos"], s["end"]["pos"]), length, places=3)
        self.assertTrue(registry.build("fishing/place", "ice_hut", 0).meta["on_ice"])

    def test_patches_have_spots_and_float_their_boats(self):
        a = registry.get("fishing/patch")
        fish = set(registry.get("fishing/fish").variants)
        for v in a.variants:
            m = a.build(v, 1)
            with self.subTest(variant=v):
                self.assertGreater(len(m.parts), 8)
                self.assertTrue(m.meta["spots"])
                for spot in m.meta["spots"]:
                    self.assertLessEqual(set(spot[2:]), fish)
        m = a.build("marina", 0)
        boats = [p for p in m.parts.values() if p.offset[1] > 0.1]
        self.assertGreaterEqual(len(boats), 2)


class GolfTests(unittest.TestCase):
    def test_holes_run_from_tee_to_pin(self):
        a = registry.get("golf/hole")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                pin = m.meta["pin"]
                self.assertEqual(m.meta["centre_line"][0], [0.0, 0.0])
                self.assertAlmostEqual(math.hypot(*pin), m.meta["length"], delta=m.meta["length"] * 0.1)
                self.assertIn(m.meta["par"], (3, 4, 5))
                s = asm.sockets(m)
                self.assertIn("tee", s)
                self.assertIn("pin", s)
                self.assertIn("putting_green", materials(m))
                self.assertIn("wind", a.clips(v, 0))
        self.assertGreater(a.build("par5", 0).meta["length"], a.build("par4", 0).meta["length"])
        self.assertGreater(a.build("par4", 0).meta["length"], a.build("par3", 0).meta["length"])
        self.assertIn("water", [h["kind"] for h in a.build("island_green", 0).meta["hazards"]])
        left = a.build("dogleg_left", 0).meta["pin"][0]
        right = a.build("dogleg_right", 0).meta["pin"][0]
        self.assertLess(left, -20.0)
        self.assertGreater(right, 20.0)
        self.assertAlmostEqual(a.build("par4", 2, length=350.0).meta["length"], 350.0)

    def test_minigolf(self):
        a = registry.get("golf/minigolf")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                s = asm.sockets(m)
                self.assertIn("tee", s)
                self.assertIn("cup", s)
                self.assertGreaterEqual(m.meta["par"], 2)
        self.assertIn("run", a.clips("windmill", 0))
        self.assertIn("run", a.clips("slider", 0))

    def test_minigolf_models_match_the_rules(self):
        """Where the model has felt, a rail or a block is where procibattle.golf says it is."""
        for v in golf.MINI:
            for seed in (0, 3):
                hole, m = golf.mini_hole(v, seed), registry.build("golf/minigolf", v, seed)
                felt = [t for t in m.world_mesh().tris if t[6] == "minigolf_felt"]
                xs, zs = [p[0] for t in felt for p in t[:3]], [p[2] for t in felt for p in t[:3]]
                for got, want in zip((min(xs), min(zs), max(xs), max(zs)), hole.bounds):
                    self.assertAlmostEqual(got, want, places=3, msg=v)
                for t in felt:                              # the felt's corners are at the rules' height
                    cx, cz = sum(p[0] for p in t[:3]) / 3, sum(p[2] for p in t[:3]) / 3
                    cy = sum(p[1] for p in t[:3]) / 3
                    self.assertAlmostEqual(cy, hole.height(cx, cz), delta=0.02, msg=v)
                s = asm.sockets(m)
                self.assertEqual([round(s["cup"]["pos"][k], 3) for k in (0, 2)], [round(q, 3) for q in hole.pin])

    def test_clubs_and_carts(self):
        for v in ("driver", "iron", "wedge", "putter"):
            m = registry.build("golf/gear", v, 0)
            self.assertIn("grip", asm.sockets(m))
        carry = {v: registry.build("golf/gear", v, 0).meta["carry"] for v in ("driver", "iron", "wedge")}
        self.assertGreater(carry["driver"], carry["iron"])
        self.assertGreater(carry["iron"], carry["wedge"])
        a = registry.get("golf/vehicle")
        for v in a.variants:
            self.assertIn("drive", a.clips(v, 0))
        self.assertEqual(len(a.build("cart", 0).meta["wheels"]), 4)
        self.assertEqual(registry.build("golf/building", "range_bay", 0).meta["bays"], 5)
