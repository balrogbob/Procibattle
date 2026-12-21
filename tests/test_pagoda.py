"""The East Asian-inspired kit (buildings under curved roofs, bridges and
walls, garden things, trees and plants, animals, ground tiles, patches) and
the pagoda atlas layout it uses."""

import unittest

from procibattle import assembly as asm
from procibattle import atlas, foley, registry, texgen
from procibattle.kits import eastern
from procibattle.mesh import Mesh


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_the_pagoda_layout(self):
        seen = 0
        slots = set(atlas.layout("pagoda").slots)
        for a in registry.assets(kit="eastern"):
            self.assertEqual(a.layout, "pagoda", a.id)
            if a.name == "patch":
                continue
            for v in a.variants:
                for seed in (0, 1):
                    m = a.build(v, seed)
                    with self.subTest(asset=a.id, variant=v, seed=seed):
                        self.assertGreater(m.triangle_count(), 0)
                        self.assertLessEqual(materials(m) - slots, set())
                        self.assertEqual(m.meta.get("atlas", "pagoda"), "pagoda")
                        lo, hi = m.world_mesh().bounds()
                        self.assertGreater(lo[1], -0.06)
                        self.assertLess(hi[1], 40.0)
                seen += 1
        self.assertGreater(seen, 40)

    def test_every_pagoda_material_has_a_painter(self):
        tiles = texgen.layout_tiles("pagoda", tile=32)
        lay = atlas.layout("pagoda")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual(len(lay.slots), 128)
        self.assertLessEqual({"glow", "fire", "lantern_paper"}, set(lay.unlit))

    def test_new_names_are_the_pagoda_painters(self):
        # a name another module also paints would silently use that one
        from procibattle import pagodatex
        self.assertEqual(set(pagodatex.PAINTERS), set(atlas.PAGODA_COLOURS))
        for name in pagodatex.PAINTERS:
            self.assertIs(texgen.painter_for(name), pagodatex.PAINTERS[name], name)
        tiles = texgen.layout_tiles("pagoda", tile=32)
        red, black = tiles["lacquer_red"].reshape(-1, 3).mean(axis=0), tiles["lacquer_black"].reshape(-1, 3).mean(0)
        self.assertGreater(red[0], red[1] + 80)
        self.assertGreater(red.sum(), black.sum() + 100)
        gravel = tiles["raked_gravel"]
        rows = gravel.mean(axis=(1, 2))                                     # furrows run across: rows differ
        self.assertGreater(rows.max() - rows.min(), 20)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("eastern/building", "pagoda"), ("eastern/tree", "garden_pine"), ("eastern/prop", "scholar_rock")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)

    def test_ground_tiles_are_eight_metres(self):
        for v in registry.get("eastern/ground").variants:
            m = registry.build("eastern/ground", v)
            lo, hi = m.world_mesh().bounds()
            self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=1)
            self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=1)
        self.assertTrue(registry.build("eastern/ground", "pond").meta["water"])
        self.assertTrue(registry.build("eastern/ground", "rice_paddy").meta["water"])
        self.assertFalse(registry.build("eastern/ground", "raked_gravel").meta["water"])
        self.assertIn("koi_skin", materials(registry.build("eastern/ground", "pond", 0)))


class RoofTests(unittest.TestCase):
    def test_the_corners_turn_up(self):
        b = Mesh()
        eave = eastern.curved_roof(b, 3.0, 2.0, 4.0, 2.0, overhang=1.0, lift=0.5)
        self.assertAlmostEqual(eave, 4.5)
        lo, hi = b.bounds()
        self.assertAlmostEqual(hi[1], 6.0 + 0.1 + 0.6, delta=0.15)          # the ridge and its curled ends
        self.assertAlmostEqual(lo[0], -4.0, places=3)
        self.assertAlmostEqual(hi[2], 3.0, places=3)
        mid = [p for t in b.tris for p in t[:3] if abs(p[2] - 3.0) < 1e-6 and abs(p[0]) < 0.5]
        corner = [p for t in b.tris for p in t[:3] if abs(p[2] - 3.0) < 1e-6 and abs(abs(p[0]) - 4.0) < 1e-6]
        self.assertGreater(max(p[1] for p in corner), max(p[1] for p in mid) + 0.4)

    def test_a_deep_plan_turns_the_ridge(self):
        b = Mesh()
        eastern.curved_roof(b, 1.0, 4.0, 0.0, 1.0, overhang=0.5)
        lo, hi = b.bounds()
        self.assertGreater(hi[2] - lo[2], hi[0] - lo[0])


class BuildingTests(unittest.TestCase):
    def test_doors_at_the_floor(self):
        for v in ("pagoda", "hall", "tea_house", "house", "bell_tower", "pavilion"):
            m = registry.build("eastern/building", v, 0)
            with self.subTest(variant=v):
                self.assertAlmostEqual(asm.sockets(m)["door"]["pos"][1], m.meta["floor"], delta=0.08)
                self.assertTrue(asm.colliders(m))
        gate = registry.build("eastern/building", "gate", 0)
        self.assertIn("gate", asm.sockets(gate))
        self.assertEqual(len(asm.colliders(gate)), 2)

    def test_pagoda_tiers(self):
        low = registry.build("eastern/building", "pagoda", 0, tiers=3)
        high = registry.build("eastern/building", "pagoda", 0, tiers=7)
        self.assertEqual(low.meta["tiers"], 3)
        self.assertEqual(high.meta["tiers"], 7)
        self.assertGreater(high.meta["height"], low.meta["height"] + 6.0)
        self.assertLessEqual({"cast_bronze", "plaster_white", "painted_beam"}, materials(high))

    def test_the_bell_swings(self):
        clips = registry.get("eastern/building").clips("bell_tower", 0)
        frames = clips["ring"]["models"]
        self.assertGreater(len(frames), 4)
        self.assertGreater(len({round(f.parts["bell"].rot[0], 3) for f in frames}), 3)


class StructureTests(unittest.TestCase):
    def test_bridges_and_walls_run_their_length(self):
        for v in registry.get("eastern/structure").variants:
            for L in (5.0, 14.0):
                m = registry.build("eastern/structure", v, 0, length=L)
                s = asm.sockets(m)
                with self.subTest(variant=v, length=L):
                    self.assertAlmostEqual(s["end_b"]["pos"][0] - s["end_a"]["pos"][0], L, places=3)
                    lo, hi = m.world_mesh().bounds()
                    self.assertLess(lo[0], 0.6)
                    self.assertGreater(hi[0], L - 0.6)

    def test_moon_bridge_arches(self):
        m = registry.build("eastern/structure", "moon_bridge", 0, length=10.0)
        self.assertTrue(m.meta["walkable"])
        self.assertGreater(m.meta["crown"], m.meta["deck"] + 2.5)
        self.assertTrue(registry.build("eastern/structure", "zigzag_bridge", 0).meta["walkable"])


class PropTests(unittest.TestCase):
    def test_lanterns_light(self):
        for v in ("stone_lantern", "paper_lantern"):
            self.assertIn("light", asm.sockets(registry.build("eastern/prop", v, 0)), v)
        self.assertIn("lantern_paper", materials(registry.build("eastern/prop", "paper_lantern", 0)))

    def test_the_tipper_rocks(self):
        frames = registry.get("eastern/prop").clips("water_basin", 0)["tip"]["models"]
        self.assertGreater(len({round(f.parts["tipper"].rot[2], 3) for f in frames}), 3)


class LivingTests(unittest.TestCase):
    def test_trees_and_plants_sway(self):
        for aid in ("eastern/tree", "eastern/plant"):
            a = registry.get(aid)
            for v in a.variants:
                m = a.build(v, 0)
                with self.subTest(asset=aid, variant=v):
                    self.assertIn("crown", m.parts)
                    self.assertTrue(a.clips(v, 0)["sway"]["models"])
        tall = registry.build("eastern/tree", "willow", 0, height=12.0).meta["height"]
        short = registry.build("eastern/tree", "willow", 0, height=5.0).meta["height"]
        self.assertGreater(tall, short + 5.0)
        self.assertEqual(registry.build("eastern/tree", "cherry", 0).meta["leaf"], "blossom")
        maples = {registry.build("eastern/tree", "maple", s).meta["leaf"] for s in range(8)}
        self.assertLessEqual(maples, {"maple_red", "maple_gold"})

    def test_animals_have_voices_and_clips(self):
        a = registry.get("eastern/animal")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertEqual(m.meta["animal"], v)
                self.assertEqual(m.meta["atlas"], "pagoda")
                for sound, _ in m.meta["voice"].values():
                    self.assertIn(sound, foley.SOUNDS)
                clips = a.clips(v, 0)
                self.assertLessEqual({"idle", "attack", "hit", "die"}, set(clips))
                self.assertTrue({"walk", "fly"} & set(clips))
        self.assertIn("face_pink", materials(a.build("macaque", 0)))


class PatchTests(unittest.TestCase):
    def test_patches_build_for_every_variant(self):
        a = registry.get("eastern/patch")
        for v in a.variants:
            sc = a.build(v, 0, size=40)
            with self.subTest(variant=v):
                self.assertGreater(len(sc.meta["instances"]), 10)
                self.assertEqual(sc.meta["footprint"], [40.0, 40.0])
                lo, hi = sc.world_mesh().bounds()
                self.assertGreater(lo[1], -0.15)
                for i in sc.meta["instances"]:
                    x, _, z = i["pos"]
                    self.assertLessEqual(max(abs(x), abs(z)), 20.0, i["name"])

    def test_set_pieces_keep_their_asset_names(self):
        want = {"temple": {("building", "gate"), ("building", "hall"), ("building", "pagoda"),
                           ("building", "bell_tower")},
                "garden": {("structure", "moon_bridge"), ("plant", "lotus"), ("prop", "water_basin"),
                           ("animal", "crane")},
                "village": {("building", "house"), ("plant", "tea")},
                "bamboo_grove": {("tree", "bamboo"), ("animal", "deer")},
                "cherry_park": {("building", "pavilion"), ("tree", "cherry")}}
        for v, need in want.items():
            sc = registry.build("eastern/patch", v, 0, size=48)
            got = {(i.get("asset"), i.get("variant")) for i in sc.meta["instances"]}
            self.assertLessEqual(need, got, v)

    def test_tea_stays_out_of_the_paddies(self):
        sc = registry.build("eastern/patch", "village", 0, size=48)
        tiles = {tuple(round(c) for c in i["pos"][::2]): i["variant"] for i in sc.meta["instances"]
                 if i.get("asset") == "ground"}
        for i in sc.meta["instances"]:
            if i.get("variant") == "tea":
                x, _, z = i["pos"]
                near = min(tiles, key=lambda t: max(abs(t[0] - x), abs(t[1] - z)))
                self.assertNotEqual(tiles[near], "rice_paddy")

    def test_density_thins_the_plants(self):
        full = registry.build("eastern/patch", "cherry_park", 2, size=40, density=1.0)
        thin = registry.build("eastern/patch", "cherry_park", 2, size=40, density=0.2)
        self.assertLess(len(thin.meta["instances"]), len(full.meta["instances"]))


if __name__ == "__main__":
    unittest.main()
