"""The volcanic and step-pyramid city kits (rock, vents, volcanoes, burnt
and pioneer plants, research posts; monuments, homes, carved things,
crops, ground tiles, patches) and the ember atlas layout they share."""

import unittest

from procibattle import assembly as asm
from procibattle import atlas, registry, texgen


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


KITS = ("volcanic", "stepped")


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_the_ember_layout(self):
        seen = 0
        slots = set(atlas.layout("ember").slots)
        for kit in KITS:
            for a in registry.assets(kit=kit):
                self.assertEqual(a.layout, "ember", a.id)
                if a.name == "patch":
                    continue
                for v in a.variants:
                    for seed in (0, 1):
                        m = a.build(v, seed)
                        with self.subTest(asset=a.id, variant=v, seed=seed):
                            self.assertGreater(m.triangle_count(), 0)
                            self.assertLessEqual(materials(m) - slots, set())
                            self.assertEqual(m.meta.get("atlas", "ember"), "ember")
                            lo, hi = m.world_mesh().bounds()
                            self.assertGreater(lo[1], -0.06)
                            self.assertLess(hi[1], 40.0 if a.name != "peak" else 140.0)
                    seen += 1
        self.assertGreater(seen, 75)

    def test_every_ember_material_has_a_painter(self):
        tiles = texgen.layout_tiles("ember", tile=32)
        lay = atlas.layout("ember")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual(len(lay.slots), 128)
        self.assertLessEqual({"glow", "fire", "lava", "magma"}, set(lay.unlit))

    def test_new_names_are_the_ember_painters(self):
        from procibattle import embertex
        lay = atlas.layout("ember")
        self.assertLessEqual(set(embertex.PAINTERS), set(lay.slots))
        tiles = texgen.layout_tiles("ember", tile=32)
        magma, scoria = tiles["magma"].reshape(-1, 3).mean(axis=0), tiles["scoria"].reshape(-1, 3).mean(axis=0)
        self.assertGreater(magma[0], magma[2] + 80)                      # glowing orange-red
        self.assertGreater(magma.sum(), scoria.sum() + 150)
        white, red = tiles["stucco_white"].reshape(-1, 3).mean(axis=0), tiles["stucco_red"].reshape(-1, 3).mean(axis=0)
        self.assertGreater(white.sum(), red.sum() + 150)
        self.assertGreater(red[0], red[1] + 50)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("volcanic/rock", "basalt_columns"), ("volcanic/peak", "stratovolcano"),
                       ("stepped/monument", "temple_pyramid"), ("stepped/tree", "silk_cotton")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)

    def test_ground_tiles_are_eight_metres(self):
        for aid in ("volcanic/ground", "stepped/ground"):
            for v in registry.get(aid).variants:
                m = registry.build(aid, v)
                lo, hi = m.world_mesh().bounds()
                self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=1)
                self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=1)
        lava = registry.build("volcanic/ground", "lava")
        self.assertTrue(lava.meta["lava"])
        self.assertEqual(lava.meta["hazard"], "lava")
        self.assertFalse(registry.build("volcanic/ground", "basalt").meta.get("hazard"))


class VolcanicTests(unittest.TestCase):
    def test_vents_move_and_warn(self):
        a = registry.get("volcanic/vent")
        for v, clip in (("fumarole", "puff"), ("sulfur_vent", "puff"), ("lava_pool", "churn"),
                        ("lava_fall", "flow"), ("geyser", "erupt"), ("mud_pot", "bubble")):
            with self.subTest(variant=v):
                self.assertGreater(len(a.clips(v, 0)[clip]["models"]), 3)
                self.assertIn("hazard", a.build(v, 0).meta)
        pool = a.build("lava_pool", 0)
        self.assertTrue(pool.meta["lava"])
        self.assertIn("light", asm.sockets(pool))
        self.assertIn("magma", materials(pool))

    def test_fissure_runs_its_length(self):
        for L in (4.0, 12.0):
            m = registry.build("volcanic/vent", "fissure", 0, length=L)
            s = asm.sockets(m)
            self.assertAlmostEqual(abs(s["end_b"]["pos"][0] - s["end_a"]["pos"][0]), L, delta=0.05)

    def test_volcanoes_have_craters(self):
        for v in registry.get("volcanic/peak").variants:
            m = registry.build("volcanic/peak", v, 0, height=40.0)
            with self.subTest(variant=v):
                x, z, r, y = m.meta["crater"]
                self.assertGreater(r, 1.0)
                self.assertLess(y, m.meta["height"])
                self.assertIn("summit", asm.sockets(m))
                self.assertTrue(m.meta["backdrop"])
        self.assertIn("smoke", registry.get("volcanic/peak").clips("stratovolcano", 0))
        self.assertIn("magma", materials(registry.build("volcanic/peak", "stratovolcano", 0)))
        self.assertIn("hot_spring", materials(registry.build("volcanic/peak", "caldera", 0)))
        small = registry.build("volcanic/peak", "cinder_cone", 0, height=20.0).meta["footprint"]
        big = registry.build("volcanic/peak", "cinder_cone", 0, height=60.0).meta["footprint"]
        self.assertGreater(big, small * 2)

    def test_lava_tube_and_columns(self):
        tube = registry.build("volcanic/rock", "lava_tube", 0)
        self.assertTrue(tube.meta["tunnel"])
        self.assertIn("entrance", asm.sockets(tube))
        cols = registry.build("volcanic/rock", "basalt_columns", 0, height=6.0)
        self.assertAlmostEqual(asm.sockets(cols)["top"]["pos"][1], cols.meta["top"], places=2)

    def test_structures(self):
        for L in (6.0, 14.0):
            m = registry.build("volcanic/structure", "grate_bridge", 0, length=L)
            s = asm.sockets(m)
            self.assertAlmostEqual(s["end_b"]["pos"][0] - s["end_a"]["pos"][0], L, places=3)
            self.assertTrue(m.meta["walkable"])
        self.assertTrue(registry.build("volcanic/structure", "bunker", 0).meta["shelter"])
        self.assertIn("door", asm.sockets(registry.build("volcanic/structure", "observatory", 0)))
        mast = registry.get("volcanic/structure").clips("sensor_mast", 0)
        self.assertGreater(len(mast["blink"]["models"]), 3)


class SteppedTests(unittest.TestCase):
    def test_monuments_are_walkable_with_stairs_and_summit(self):
        for v in registry.get("stepped/monument").variants:
            m = registry.build("stepped/monument", v, 0)
            with self.subTest(variant=v):
                self.assertTrue(m.meta["walkable"])
                self.assertTrue(asm.colliders(m))
                if v == "ball_court":
                    self.assertIn("centre", asm.sockets(m))
                    continue
                s = asm.sockets(m)
                self.assertAlmostEqual(s["summit"]["pos"][1], m.meta["top"], places=2)
                self.assertEqual(s["stairs"]["pos"][1], 0.0)
                self.assertEqual(s["stairs"]["kind"], "path")

    def test_temple_pyramid_size_and_tiers(self):
        small = registry.build("stepped/monument", "temple_pyramid", 0, size=14.0, tiers=4)
        big = registry.build("stepped/monument", "temple_pyramid", 0, size=30.0, tiers=8)
        self.assertEqual(small.meta["tiers"], 4)
        self.assertEqual(big.meta["tiers"], 8)
        self.assertGreater(big.meta["top"], small.meta["top"] * 1.8)
        self.assertLessEqual({"stair_stone", "roof_comb", "serpent_scales"}, materials(big))
        self.assertIn("door", asm.sockets(big))

    def test_ruined_monuments_lose_their_paint(self):
        fresh = materials(registry.build("stepped/monument", "temple_pyramid", 0))
        ruin = registry.build("stepped/monument", "temple_pyramid", 0, ruined=1)
        self.assertTrue(ruin.meta["ruined"])
        self.assertIn("temple_moss", materials(ruin))
        self.assertNotIn("temple_moss", fresh)
        self.assertFalse({m for m in materials(ruin) if m.startswith("stucco")})

    def test_wall_runs_its_length(self):
        for L in (6.0, 20.0):
            m = registry.build("stepped/building", "wall", 0, length=L)
            lo, hi = m.world_mesh().bounds()
            self.assertAlmostEqual(lo[0], 0.0, delta=0.05)
            self.assertAlmostEqual(hi[0], L, delta=0.05)
            s = asm.sockets(m)
            self.assertAlmostEqual(s["end_b"]["pos"][0] - s["end_a"]["pos"][0], L, places=3)

    def test_homes_have_doors(self):
        for v in ("house", "round_house", "sweat_bath"):
            m = registry.build("stepped/building", v, 0)
            with self.subTest(variant=v):
                self.assertIn("door", asm.sockets(m))
                self.assertTrue(asm.colliders(m))
        self.assertIn("gate", asm.sockets(registry.build("stepped/building", "corbel_arch", 0)))

    def test_moving_props(self):
        a = registry.get("stepped/prop")
        self.assertGreater(len(a.clips("brazier", 0)["burn"]["models"]), 4)
        self.assertIn("light", asm.sockets(a.build("brazier", 0)))
        self.assertGreater(len(a.clips("feather_standard", 0)["sway"]["models"]), 3)

    def test_trees_and_crops_sway(self):
        for aid in ("stepped/tree", "stepped/plant", "volcanic/tree"):
            a = registry.get(aid)
            for v in a.variants:
                m = a.build(v, 0)
                with self.subTest(asset=aid, variant=v):
                    if aid != "volcanic/tree":
                        self.assertIn("crown", m.parts)
                        self.assertTrue(a.clips(v, 0)["sway"]["models"])
                    if aid.endswith("tree"):
                        self.assertGreater(m.meta["trunk_radius"], 0.0)
        short = registry.build("stepped/tree", "silk_cotton", 0, height=10.0).meta["height"]
        tall = registry.build("stepped/tree", "silk_cotton", 0, height=25.0).meta["height"]
        self.assertGreater(tall, short + 10.0)


class PatchTests(unittest.TestCase):
    def test_patches_build_for_every_variant(self):
        for aid in ("volcanic/patch", "stepped/patch"):
            a = registry.get(aid)
            for v in a.variants:
                sc = a.build(v, 0, size=40)
                with self.subTest(asset=aid, variant=v):
                    self.assertGreater(len(sc.meta["instances"]), 10)
                    self.assertEqual(sc.meta["footprint"], [40.0, 40.0])
                    lo, hi = sc.world_mesh().bounds()
                    self.assertGreater(lo[1], -0.15)
                    for i in sc.meta["instances"]:
                        x, _, z = i["pos"]
                        self.assertLessEqual(max(abs(x), abs(z)), 20.0, i["name"])

    def test_set_pieces_keep_their_asset_names(self):
        want = {("volcanic/patch", "geyser_basin"): {("vent", "geyser")},
                ("volcanic/patch", "research_station"): {("structure", "observatory")},
                ("stepped/patch", "plaza"): {("monument", "temple_pyramid"), ("prop", "stela"), ("prop", "altar")},
                ("stepped/patch", "ball_game"): {("monument", "ball_court")},
                ("stepped/patch", "farm"): {("building", "granary"), ("plant", "maize")},
                ("stepped/patch", "market"): {("building", "market_stall")},
                ("stepped/patch", "ruins"): {("monument", "temple_pyramid"), ("prop", "guardian")}}
        for (aid, v), need in want.items():
            sc = registry.build(aid, v, 0, size=48)
            got = {(i.get("asset"), i.get("variant")) for i in sc.meta["instances"]}
            self.assertLessEqual(need, got, f"{aid}/{v}")

    def test_density_thins_the_plants(self):
        for aid, v in (("volcanic/patch", "ash_waste"), ("stepped/patch", "farm")):
            full = registry.build(aid, v, 2, size=40, density=1.0)
            thin = registry.build(aid, v, 2, size=40, density=0.2)
            self.assertLess(len(thin.meta["instances"]), len(full.meta["instances"]), aid)


if __name__ == "__main__":
    unittest.main()
