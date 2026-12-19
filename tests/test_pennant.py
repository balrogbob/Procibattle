"""The age of sail and carnival kits (sailing ships, harbour buildings,
deck and quay props, shore plants and animals; rides, midway stalls,
circus tents and wagons, fair props; ground tiles and patches) and the
pennant atlas layout they share."""

import importlib
import math
import pkgutil
import unittest

import procibattle
from procibattle import assembly as asm
from procibattle import atlas, registry, texgen

BELOW = {("sail/ship", None), ("sail/building", "pier")}


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_their_layouts(self):
        seen = 0
        slots = {k: set(atlas.layout(k).slots) for k in ("pennant", "folk")}
        for kit in ("sail", "carnival"):
            for a in registry.assets(kit=kit):
                want = "folk" if a.name == "animal" else "pennant"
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
                            if (a.id, None) not in BELOW and (a.id, v) not in BELOW:
                                self.assertGreater(lo[1], -0.06)
                            self.assertLess(hi[1], 40.0)
                    seen += 1
        self.assertGreater(seen, 70)

    def test_every_pennant_material_has_a_painter(self):
        tiles = texgen.layout_tiles("pennant", tile=32)
        lay = atlas.layout("pennant")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual(len(lay.slots), 128)
        self.assertLessEqual({"bulb_string", "marquee_lights", "fortune_glow", "fire"}, set(lay.unlit))
        self.assertEqual(tiles["bunting"].shape[-1], 4)                     # cut out

    def test_new_names_are_the_pennant_painters(self):
        # a name another module also paints would silently use that one
        from procibattle import pennanttex
        lay = atlas.layout("pennant")
        self.assertEqual(set(pennanttex.PAINTERS), set(atlas.PENNANT_COLOURS))
        self.assertLessEqual(set(pennanttex.PAINTERS), set(lay.slots))
        for info in pkgutil.iter_modules(procibattle.__path__):
            if info.name.endswith("tex") and info.name != "pennanttex":
                other = importlib.import_module("procibattle." + info.name)
                self.assertFalse(set(pennanttex.PAINTERS) & set(getattr(other, "PAINTERS", {})), info.name)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("sail/plant", "palm"), ("sail/prop", "powder_keg"), ("carnival/prop", "balloons")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)

    def test_ground_tiles_are_eight_metres(self):
        for aid in ("sail/ground", "carnival/ground"):
            for v in registry.get(aid).variants:
                m = registry.build(aid, v)
                lo, hi = m.world_mesh().bounds()
                self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=1)
                self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=1)
        self.assertTrue(registry.build("sail/ground", "shallows").meta["water"])

    def test_patches_build(self):
        for kit in ("sail", "carnival"):
            a = registry.get(f"{kit}/patch")
            for v in a.variants:
                m = a.build(v, 1)
                with self.subTest(kit=kit, variant=v):
                    self.assertGreater(len(m.parts), 4)
                    self.assertEqual(m.meta["footprint"], [32.0, 32.0])

    def test_ships_float_in_the_harbour(self):
        m = registry.build("sail/patch", "harbour", 0)
        ship = next(i for i in m.meta["instances"] if i.get("variant") == "sloop")
        sloop = registry.build("sail/ship", "sloop", 0)
        self.assertAlmostEqual(m.parts[ship["name"]].offset[1], 0.05 - sloop.meta["waterline"], places=4)


class SailTests(unittest.TestCase):
    def test_ships_have_masts_sails_and_a_helm(self):
        a = registry.get("sail/ship")
        masts = {"sloop": 1, "schooner": 2, "brig": 2, "frigate": 3, "ship_of_the_line": 3, "merchantman": 3}
        for v, n in masts.items():
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertEqual(len(m.meta["masts"]), n)
                self.assertEqual(len(m.meta["sails"]), n)
                for name in m.meta["sails"]:
                    self.assertIn(name, m.parts)
                self.assertLess(m.meta["waterline"], 0.0)
                self.assertIn("helm", asm.sockets(m))
                self.assertIn("sail", a.clips(v, 0))
        self.assertIn("row", a.clips("longboat", 0))
        self.assertEqual(set(a.build("longboat", 0).meta["oars"]), {"oars_l", "oars_r"})

    def test_warships_carry_more_guns(self):
        guns = {v: len(registry.build("sail/ship", v, 0).meta["guns"]) for v in ("brig", "frigate", "ship_of_the_line")}
        self.assertLess(guns["brig"], guns["frigate"])
        self.assertLess(guns["frigate"], guns["ship_of_the_line"])
        self.assertEqual(registry.build("sail/ship", "merchantman", 0).meta["guns"], [])
        for g in registry.build("sail/ship", "frigate", 0).meta["guns"]:
            self.assertIn(g[3], (-1, 1))
            self.assertEqual(math.copysign(1, g[0]), g[3])

    def test_colours_flown(self):
        for flag in ("ensign", "black_flag", "signal_flags"):
            m = registry.build("sail/ship", "brig", 0, flag=flag)
            self.assertEqual(m.meta["flag"], flag)
            self.assertIn(flag, materials(m))
        self.assertIn("copper_sheathing", materials(registry.build("sail/ship", "frigate", 0)))

    def test_pier_chains_and_crane_turns(self):
        for length in (9.0, 30.0):
            m = registry.build("sail/building", "pier", 0, length=length)
            s = asm.sockets(m)
            self.assertAlmostEqual(math.dist(s["end_a"]["pos"], s["end_b"]["pos"]), length, places=3)
        self.assertIn("run", registry.get("sail/building").clips("treadwheel_crane", 0))

    def test_moving_props(self):
        a = registry.get("sail/prop")
        self.assertIn("aim", a.clips("cannon", 0))
        for v in ("capstan", "ships_wheel"):
            self.assertIn("run", a.clips(v, 0))
        for v in ("sea_chest", "treasure_chest"):
            self.assertIn("open", a.clips(v, 0))
        self.assertEqual(a.build("treasure_chest", 0).meta["loot"], "treasure")
        self.assertTrue(a.build("lantern", 0).meta["glows"])

    def test_animals_are_beasts(self):
        for v in registry.get("sail/animal").variants:
            m = registry.build("sail/animal", v, 0)
            with self.subTest(variant=v):
                self.assertEqual(m.meta["animal"], v)
                self.assertIn("idle", registry.get("sail/animal").clips(v, 0))


class CarnivalTests(unittest.TestCase):
    def test_rides_turn(self):
        a = registry.get("carnival/ride")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertGreater(m.meta["seats"], 0)
                self.assertIn("board", asm.sockets(m))
                self.assertIn("run", a.clips(v, 0))

    def test_ferris_cabins_hang_level(self):
        m = registry.build("carnival/ride", "ferris_wheel", 0)
        spin = {j["part"]: j.get("spin", 0.0) for j in m.meta["joints"]}
        cabins = [p for p in spin if p.startswith("cabin_")]
        self.assertEqual(len(cabins), 12)
        for c in cabins:
            self.assertEqual(m.parts[c].parent, "wheel")
            self.assertAlmostEqual(spin[c], -spin["wheel"])

    def test_carousel_horses_ride_the_deck(self):
        m = registry.build("carnival/ride", "carousel", 0)
        horses = [p for p in m.parts if p.startswith("horse_")]
        self.assertEqual(len(horses), 16)
        self.assertTrue(all(m.parts[h].parent == "deck" for h in horses))
        slides = {j["part"] for j in m.meta["joints"] if j["type"] == "slide"}
        self.assertEqual(slides, set(horses))

    def test_stalls_have_somewhere_to_play(self):
        a = registry.get("carnival/stall")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertIn("play", asm.sockets(m))
                self.assertTrue(m.meta.get("game") or m.meta.get("food"))
        for v in ("shooting_gallery", "strength_tester"):
            self.assertIn("run", a.clips(v, 0))

    def test_tents_and_wagon(self):
        top = registry.build("carnival/tent", "big_top", 0)
        s = asm.sockets(top)
        self.assertGreater(s["door"]["pos"][2], 10.0)
        self.assertIn("sawdust", materials(top))
        self.assertIn("drive", registry.get("carnival/tent").clips("wagon", 0))
        self.assertEqual(len(registry.build("carnival/tent", "wagon", 0).meta["wheels"]), 4)

    def test_bunting_chains(self):
        for length in (5.0, 14.0):
            m = registry.build("carnival/prop", "bunting_line", 0, length=length)
            s = asm.sockets(m)
            self.assertAlmostEqual(math.dist(s["end_a"]["pos"], s["end_b"]["pos"]), length, places=3)
            self.assertIn("bunting", materials(m))

    def test_things_that_glow(self):
        unlit = set(atlas.layout("pennant").unlit)
        for aid, v in (("carnival/prop", "lamp_post"), ("carnival/stall", "fortune_teller"),
                       ("carnival/prop", "fire_hoop")):
            m = registry.build(aid, v, 0)
            with self.subTest(asset=aid, variant=v):
                self.assertTrue(m.meta["glows"])
                self.assertTrue(materials(m) & unlit)
        self.assertTrue(materials(registry.build("carnival/ride", "carousel", 0)) & unlit)


if __name__ == "__main__":
    unittest.main()
