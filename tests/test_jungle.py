"""The jungle and swamp kits (trees, plants, temple ruins, camp gear,
animals and critters, swamp buildings and props, ground tiles, patches)
and the jungle atlas layout they share."""

import math
import unittest

from procibattle import assembly as asm
from procibattle import atlas, registry, texgen


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_their_layouts(self):
        seen = 0
        slots = {k: set(atlas.layout(k).slots) for k in ("jungle", "folk")}
        for kit in ("jungle", "swamp"):
            for a in registry.assets(kit=kit):
                want = "folk" if a.name == "animal" else "jungle"
                self.assertEqual(a.layout, want, a.id)
                if a.name == "patch":
                    continue
                for v in a.variants:
                    for seed in (0, 1):
                        m = a.build(v, seed)
                        with self.subTest(asset=a.id, variant=v, seed=seed):
                            self.assertGreater(m.triangle_count(), 0)
                            self.assertLessEqual(materials(m) - slots[want], set())
                            lo, hi = m.world_mesh().bounds()
                            self.assertGreater(lo[1], -0.06)
                            self.assertLess(hi[1], 40.0)
                    seen += 1
        self.assertGreater(seen, 80)

    def test_every_jungle_material_has_a_painter(self):
        tiles = texgen.layout_tiles("jungle", tile=32)
        lay = atlas.layout("jungle")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual({"wisp", "glow", "fire"}, set(lay.unlit))

    def test_new_names_are_the_jungle_painters(self):
        # a name another module also paints would silently use that one
        from procibattle import jungletex
        lay = atlas.layout("jungle")
        self.assertLessEqual(set(jungletex.PAINTERS), set(lay.slots))
        tiles = texgen.layout_tiles("jungle", tile=32)
        orchid = tiles["orchid"].reshape(-1, 3)
        self.assertGreater(orchid.max(axis=0).sum() - orchid.min(axis=0).sum(), 150)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("jungle/tree", "kapok"), ("swamp/tree", "cypress"), ("jungle/ruin", "carved_head")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)

    def test_ground_tiles_are_eight_metres(self):
        for aid in ("jungle/ground", "swamp/ground"):
            for v in registry.get(aid).variants:
                m = registry.build(aid, v)
                lo, hi = m.world_mesh().bounds()
                self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=1)
                self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=1)
        self.assertTrue(registry.build("jungle/ground", "shallows").meta["water"])
        self.assertTrue(registry.build("swamp/ground", "swamp_water").meta["water"])
        self.assertFalse(registry.build("swamp/ground", "peat").meta["water"])


class VegetationTests(unittest.TestCase):
    def test_trees_sway_and_have_trunks(self):
        for aid in ("jungle/tree", "swamp/tree"):
            a = registry.get(aid)
            for v in a.variants:
                m = a.build(v, 0)
                with self.subTest(asset=aid, variant=v):
                    self.assertIn("crown", m.parts)
                    self.assertGreater(m.meta["trunk_radius"], 0.0)
                    self.assertIn("sway", a.clips(v, 0))

    def test_height_param(self):
        short = registry.build("jungle/tree", "kapok", 0, height=10.0)
        tall = registry.build("jungle/tree", "kapok", 0, height=25.0)
        self.assertGreater(tall.world_mesh().bounds()[1][1], short.world_mesh().bounds()[1][1] + 8.0)

    def test_cypress_has_knees_and_moss(self):
        m = registry.build("swamp/tree", "cypress", 0)
        self.assertLessEqual({"cypress_bark", "spanish_moss"}, materials(m))
        lo, hi = m.parts["body"].mesh.bounds()
        self.assertGreater(hi[0] - lo[0], 3.0)                  # knees stand well out from the trunk

    def test_mangrove_stands_on_its_roots(self):
        m = registry.build("swamp/tree", "mangrove", 0)
        lo, hi = m.parts["body"].mesh.bounds()
        self.assertGreater(hi[0] - lo[0], 2.0)
        self.assertIn("mangrove_bark", materials(m))

    def test_plants_sway(self):
        for aid in ("jungle/plant", "swamp/plant"):
            a = registry.get(aid)
            for v in a.variants:
                self.assertIn("sway", a.clips(v, 0), f"{aid}/{v}")


class RuinTests(unittest.TestCase):
    def test_ruins_are_overgrown_and_solid(self):
        a = registry.get("jungle/ruin")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertIn("temple_moss", materials(m))
                self.assertTrue(m.meta.get("colliders"))

    def test_shrine_has_a_summit_up_its_stairs(self):
        m = registry.build("jungle/ruin", "stepped_shrine", 0)
        s = asm.sockets(m)
        self.assertAlmostEqual(s["summit"]["pos"][1], m.meta["top"], places=3)
        self.assertGreater(m.meta["top"], 3.0)
        self.assertAlmostEqual(s["stairs"]["pos"][1], 0.0, places=3)
        self.assertTrue(m.meta["walkable"])

    def test_walls_run_their_length(self):
        for length in (4.0, 10.0):
            m = registry.build("jungle/ruin", "wall", 0, length=length)
            s = asm.sockets(m)
            self.assertAlmostEqual(math.dist(s["end_a"]["pos"], s["end_b"]["pos"]), length, places=3)


class CampAndStructureTests(unittest.TestCase):
    def test_bridges_and_boardwalks_run_their_length(self):
        for aid, v in (("jungle/camp", "rope_bridge"), ("swamp/structure", "boardwalk"),
                       ("swamp/structure", "plank_bridge")):
            for length in (6.0, 14.0):
                m = registry.build(aid, v, 0, length=length)
                s = asm.sockets(m)
                with self.subTest(asset=aid, variant=v, length=length):
                    self.assertAlmostEqual(math.dist(s["end_a"]["pos"], s["end_b"]["pos"]), length, places=3)
                    self.assertAlmostEqual(s["end_a"]["pos"][1], m.meta["deck"], places=3)
                    self.assertTrue(m.meta["walkable"])

    def test_rope_bridge_sags(self):
        m = registry.build("jungle/camp", "rope_bridge", 0, length=16.0)
        self.assertGreater(m.meta["sag"], 0.2)

    def test_dock_has_a_mooring(self):
        m = registry.build("swamp/structure", "dock", 0, length=8.0)
        s = asm.sockets(m)
        self.assertGreater(s["mooring"]["pos"][2], 8.0)
        self.assertEqual(m.meta["length"], 8.0)

    def test_houses_on_stilts_have_doors_off_the_ground(self):
        for aid, v in (("jungle/camp", "stilt_hut"), ("swamp/structure", "stilt_shack")):
            m = registry.build(aid, v, 0)
            s = asm.sockets(m)
            self.assertGreater(s["door"]["pos"][1], 1.0, v)
            self.assertAlmostEqual(s["door"]["pos"][1], m.meta["floor"], places=3)
        self.assertIn("corrugated_rust", materials(registry.build("swamp/structure", "stilt_shack", 0)))

    def test_moving_camp_and_props(self):
        want = {("jungle/camp", "hammock"): "swing", ("jungle/camp", "campfire"): "burn",
                ("swamp/prop", "lantern_post"): "swing", ("swamp/prop", "rocking_chair"): "rock",
                ("swamp/prop", "wisp"): "float"}
        for (aid, v), clip in want.items():
            frames = registry.get(aid).clips(v, 0)[clip]["models"]
            self.assertGreater(len(frames), 4, v)
        orb = registry.get("swamp/prop").clips("wisp", 0)["float"]["models"]
        ys = [f.parts["orb"].offset[1] for f in orb]
        self.assertGreater(max(ys) - min(ys), 0.2)

    def test_lights_and_seats(self):
        self.assertIn("light", asm.sockets(registry.build("jungle/camp", "campfire", 0)))
        self.assertIn("light", asm.sockets(registry.build("swamp/prop", "lantern_post", 0)))
        self.assertIn("light", asm.sockets(registry.build("swamp/prop", "wisp", 0)))
        self.assertIn("seat", asm.sockets(registry.build("jungle/camp", "hammock", 0)))
        self.assertIn("wisp", materials(registry.build("swamp/prop", "wisp", 0)))


class AnimalTests(unittest.TestCase):
    def test_animals_have_voices_and_clips(self):
        for aid in ("jungle/animal", "swamp/animal"):
            a = registry.get(aid)
            for v in a.variants:
                m = a.build(v, 0)
                with self.subTest(asset=aid, variant=v):
                    self.assertEqual(m.meta["animal"], v)
                    self.assertIn("alert", m.meta["voice"])
                    self.assertTrue(a.clips(v, 0))

    def test_critters_move(self):
        a = registry.get("jungle/critter")
        for v in a.variants:
            clips = a.clips(v, 0)
            with self.subTest(variant=v):
                self.assertTrue({"slither", "hop", "flap", "walk"} & set(clips))
                self.assertTrue(registry.build("jungle/critter", v, 0).meta.get("joints"))
        self.assertTrue(registry.build("jungle/critter", "poison_frog", 0).meta["venomous"])
        self.assertFalse(registry.build("jungle/critter", "tree_frog", 0).meta["venomous"])
        self.assertTrue(registry.build("jungle/critter", "butterfly", 0).meta["flies"])


class PatchTests(unittest.TestCase):
    def test_patches_build_for_every_variant(self):
        for aid in ("jungle/patch", "swamp/patch"):
            a = registry.get(aid)
            for v in a.variants:
                sc = a.build(v, 0, size=40)
                with self.subTest(asset=aid, variant=v):
                    self.assertGreater(len(sc.meta["instances"]), 10)
                    self.assertEqual(sc.meta["footprint"], [40.0, 40.0])
                    lo, hi = sc.world_mesh().bounds()
                    self.assertGreater(lo[1], -0.15)
                    for i in sc.meta["instances"]:                 # crowns may overhang, roots may not
                        x, _, z = i["pos"]
                        self.assertLessEqual(max(abs(x), abs(z)), 20.0, i["name"])

    def test_set_pieces_keep_their_asset_names(self):
        want = {("jungle/patch", "temple"): {("ruin", "stepped_shrine")},
                ("jungle/patch", "river"): {("camp", "rope_bridge"), ("camp", "dugout")},
                ("swamp/patch", "bayou"): {("structure", "stilt_shack"), ("structure", "dock"), ("prop", "punt")},
                ("swamp/patch", "bog"): {("structure", "boardwalk")},
                ("swamp/patch", "boardwalk"): {("structure", "boardwalk"), ("prop", "lantern_post")},
                ("swamp/patch", "haunted"): {("structure", "ruined_shack"), ("prop", "wisp")}}
        for (aid, v), need in want.items():
            sc = registry.build(aid, v, 0, size=40)
            got = {(i.get("asset"), i.get("variant")) for i in sc.meta["instances"]}
            self.assertLessEqual(need, got, f"{aid}/{v}")

    def test_density_thins_the_plants(self):
        full = registry.build("swamp/patch", "bog", 2, size=40, density=1.0)
        thin = registry.build("swamp/patch", "bog", 2, size=40, density=0.2)
        self.assertLess(len(thin.meta["instances"]), len(full.meta["instances"]))


if __name__ == "__main__":
    unittest.main()
