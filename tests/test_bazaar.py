"""The walled market city kit (houses, halls, the caravan inn, walls and
arcades, market stalls, street things, trees and plants, animals, ground
tiles, patches) and the bazaar atlas layout it uses."""

import unittest

from procibattle import assembly as asm
from procibattle import atlas, foley, registry, texgen
from procibattle.kits import bazaar


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_the_bazaar_layout(self):
        seen = 0
        slots = set(atlas.layout("bazaar").slots)
        for a in registry.assets(kit="bazaar"):
            self.assertEqual(a.layout, "bazaar", a.id)
            if a.name == "patch":
                continue
            for v in a.variants:
                for seed in (0, 1):
                    m = a.build(v, seed)
                    with self.subTest(asset=a.id, variant=v, seed=seed):
                        self.assertGreater(m.triangle_count(), 0)
                        self.assertLessEqual(materials(m) - slots, set())
                        self.assertEqual(m.meta.get("atlas", "bazaar"), "bazaar")
                        lo, hi = m.world_mesh().bounds()
                        self.assertGreater(lo[1], -0.06)
                        self.assertLess(hi[1], 30.0)
                seen += 1
        self.assertGreater(seen, 45)

    def test_every_bazaar_material_has_a_painter(self):
        tiles = texgen.layout_tiles("bazaar", tile=32)
        lay = atlas.layout("bazaar")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual(len(lay.slots), 128)
        self.assertLessEqual({"glow", "fire", "lamp_glass"}, set(lay.unlit))

    def test_new_names_are_the_bazaar_painters(self):
        # a name another module also paints would silently use that one
        from procibattle import bazaartex
        self.assertEqual(set(bazaartex.PAINTERS), set(atlas.BAZAAR_COLOURS))
        for name in bazaartex.PAINTERS:
            self.assertIs(texgen.painter_for(name), bazaartex.PAINTERS[name], name)
        tiles = texgen.layout_tiles("bazaar", tile=32)
        white, blue = tiles["whitewash_wall"].reshape(-1, 3).mean(0), tiles["plaster_blue"].reshape(-1, 3).mean(0)
        self.assertGreater(white.min(), 180)
        self.assertGreater(blue[2], blue[0] + 40)
        red, yellow = tiles["spice_red"].reshape(-1, 3).mean(0), tiles["spice_yellow"].reshape(-1, 3).mean(0)
        self.assertGreater(red[0], red[1] + 60)
        self.assertGreater(yellow[1], yellow[2] + 60)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("bazaar/building", "house"), ("bazaar/tree", "olive"), ("bazaar/prop", "pottery")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)

    def test_ground_tiles_are_eight_metres(self):
        for v in registry.get("bazaar/ground").variants:
            m = registry.build("bazaar/ground", v)
            lo, hi = m.world_mesh().bounds()
            self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=1)
            self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=1)
            self.assertAlmostEqual(hi[1], 0.05, delta=0.5)


class ArchTests(unittest.TestCase):
    def test_an_arch_is_round_headed(self):
        m = bazaar.arch(2.0, 3.0, "arch_stone", 8, z=0.5)
        lo, hi = m.bounds()
        self.assertAlmostEqual(hi[0] - lo[0], 2.0, places=3)
        self.assertAlmostEqual(hi[1], 3.0, places=3)
        self.assertAlmostEqual(lo[2], 0.5, places=6)
        self.assertAlmostEqual(hi[2], 0.5, places=6)
        n = m.tris[0]                                                       # it faces +z
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = n[:3]
        nz = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        self.assertGreater(nz, 0.0)


class BuildingTests(unittest.TestCase):
    def test_doors_at_the_floor(self):
        for v in ("house", "tower_house", "domed_hall", "courtyard_house", "caravanserai", "tower"):
            m = registry.build("bazaar/building", v, 0)
            with self.subTest(variant=v):
                self.assertAlmostEqual(asm.sockets(m)["door"]["pos"][1], m.meta["floor"], delta=0.08)
                self.assertTrue(asm.colliders(m))
        gate = registry.build("bazaar/building", "gate", 0)
        self.assertIn("gate", asm.sockets(gate))
        self.assertEqual(len(asm.colliders(gate)), 2)

    def test_flat_roofs_to_stand_on(self):
        for v in ("house", "tower_house", "courtyard_house", "caravanserai"):
            m = registry.build("bazaar/building", v, 1)
            with self.subTest(variant=v):
                self.assertAlmostEqual(asm.sockets(m)["roof"]["pos"][1], m.meta["roof"], places=3)
                self.assertIn("roof_plaster", materials(m))

    def test_courtyards_are_open(self):
        for v in ("courtyard_house", "caravanserai"):
            m = registry.build("bazaar/building", v, 0)
            x, y, z = asm.sockets(m)["courtyard"]["pos"]
            with self.subTest(variant=v):
                self.assertLess(y, 0.1)
                for c in asm.colliders(m):                                  # nothing solid where the socket is
                    (cx, _, cz), (sx, _, sz) = c["center"], c["size"]
                    self.assertFalse(abs(x - cx) <= sx / 2 and abs(z - cz) <= sz / 2, c)
        self.assertIn("zellige", materials(registry.build("bazaar/building", "courtyard_house", 0)))

    def test_domes_and_towers(self):
        hall = registry.build("bazaar/building", "domed_hall", 0)
        self.assertIn("dome_tile", materials(hall))
        self.assertGreater(hall.meta["dome"], hall.meta["height"] - 2.0)
        tower = registry.build("bazaar/building", "tower", 0)
        self.assertGreater(tower.meta["height"], 15.0)
        self.assertIn("lookout", asm.sockets(tower))


class StructureTests(unittest.TestCase):
    def test_walls_and_arcades_run_their_length(self):
        for v in registry.get("bazaar/structure").variants:
            for L in (6.0, 18.0):
                m = registry.build("bazaar/structure", v, 0, length=L)
                s = asm.sockets(m)
                with self.subTest(variant=v, length=L):
                    self.assertAlmostEqual(s["end_b"]["pos"][0] - s["end_a"]["pos"][0], L, places=3)
                    lo, hi = m.world_mesh().bounds()
                    self.assertLess(lo[0], 0.4)
                    self.assertGreater(hi[0], L - 0.4)
        self.assertEqual(registry.build("bazaar/structure", "wall", 0).meta["walkway"], 5.0)


class StallTests(unittest.TestCase):
    def test_stalls_show_their_goods(self):
        goods = {"spices": "spice_red", "fruit": "oranges", "rugs": "carpet_star", "pottery": "pottery_blue",
                 "lamps": "lamp_glass", "brass": "brass_tray", "cloth": "cloth_teal"}
        for v, mat in goods.items():
            m = registry.build("bazaar/stall", v, 0)
            with self.subTest(variant=v):
                self.assertEqual(m.meta["goods"], v)
                self.assertIn("trader", asm.sockets(m))
                self.assertTrue({"awning_red", "awning_blue"} & materials(m))
        for v, mat in goods.items():
            seen = set().union(*(materials(registry.build("bazaar/stall", v, s)) for s in range(4)))
            self.assertIn(mat, seen, v)
        self.assertIn("light", asm.sockets(registry.build("bazaar/stall", "lamps", 0)))


class PropTests(unittest.TestCase):
    def test_water_and_light(self):
        for v in ("fountain", "well"):
            self.assertTrue(registry.build("bazaar/prop", v, 0).meta["water"], v)
        self.assertIn("light", asm.sockets(registry.build("bazaar/prop", "hanging_lamp", 0)))

    def test_the_laundry_sways(self):
        frames = registry.get("bazaar/prop").clips("laundry_line", 0)["sway"]["models"]
        self.assertGreater(len({round(f.parts["laundry"].rot[0], 3) for f in frames}), 3)


class LivingTests(unittest.TestCase):
    def test_trees_and_plants_sway(self):
        for aid in ("bazaar/tree", "bazaar/plant"):
            a = registry.get(aid)
            for v in a.variants:
                m = a.build(v, 0)
                with self.subTest(asset=aid, variant=v):
                    self.assertIn("crown", m.parts)
                    self.assertTrue(a.clips(v, 0)["sway"]["models"])
        tall = registry.build("bazaar/tree", "date_palm", 0, height=15.0).meta["height"]
        short = registry.build("bazaar/tree", "date_palm", 0, height=6.0).meta["height"]
        self.assertGreater(tall, short + 6.0)
        self.assertIn("dates", materials(registry.build("bazaar/tree", "date_palm", 0)))

    def test_animals_have_voices_and_clips(self):
        a = registry.get("bazaar/animal")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertEqual(m.meta["animal"], v)
                self.assertEqual(m.meta["atlas"], "bazaar")
                for sound, _ in m.meta["voice"].values():
                    self.assertIn(sound, foley.SOUNDS)
                clips = a.clips(v, 0)
                self.assertLessEqual({"idle", "attack", "hit", "die"}, set(clips))
                self.assertTrue({"walk", "fly"} & set(clips))

    def test_the_camel_has_a_hump(self):
        camel = registry.build("bazaar/animal", "camel", 0)
        lo, hi = camel.parts["body"].mesh.bounds()
        self.assertGreater(hi[1], 0.7)                                      # well above the round of the back


class PatchTests(unittest.TestCase):
    def test_patches_build_for_every_variant(self):
        a = registry.get("bazaar/patch")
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
        want = {"market": {("prop", "fountain"), ("stall", "spices"), ("stall", "rugs")},
                "street": {("building", "house")},
                "courtyard": {("building", "courtyard_house"), ("plant", "bougainvillea")},
                "caravan": {("building", "caravanserai"), ("animal", "camel"), ("tree", "date_palm")},
                "oasis": {("prop", "well"), ("animal", "goat"), ("tree", "date_palm")}}
        for v, need in want.items():
            sc = registry.build("bazaar/patch", v, 0, size=48)
            got = {(i.get("asset"), i.get("variant")) for i in sc.meta["instances"]}
            self.assertLessEqual(need, got, v)

    def test_nothing_grows_inside_the_caravan_inn(self):
        for seed in range(3):
            sc = registry.build("bazaar/patch", "caravan", seed, size=48)
            inn = [i for i in sc.meta["instances"] if i.get("variant") == "caravanserai"][0]
            cx, _, cz = inn["pos"]
            for i in sc.meta["instances"]:
                if i.get("asset") in ("tree", "animal", "plant"):
                    x, _, z = i["pos"]
                    self.assertGreater(max(abs(x - cx), abs(z - cz)), 16.5, (seed, i["variant"], x, z))

    def test_density_thins_the_plants(self):
        full = registry.build("bazaar/patch", "oasis", 2, size=40, density=1.0)
        thin = registry.build("bazaar/patch", "oasis", 2, size=40, density=0.2)
        self.assertLess(len(thin.meta["instances"]), len(full.meta["instances"]))


if __name__ == "__main__":
    unittest.main()
