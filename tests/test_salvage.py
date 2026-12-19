"""The wasteland and steampunk kits (wrecks, scrap buildings, barricades,
props, plants, mutated animals; airships, machines, steam-age buildings,
props and vehicles; ground tiles and patches) and the salvage atlas layout
they share."""

import math
import unittest

from procibattle import assembly as asm
from procibattle import atlas, registry, texgen


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_their_layouts(self):
        seen = 0
        slots = {k: set(atlas.layout(k).slots) for k in ("salvage", "folk")}
        for kit in ("wasteland", "steampunk"):
            for a in registry.assets(kit=kit):
                want = "folk" if a.name == "animal" else "salvage"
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
        self.assertGreater(seen, 90)

    def test_every_salvage_material_has_a_painter(self):
        tiles = texgen.layout_tiles("salvage", tile=32)
        lay = atlas.layout("salvage")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual({"rad_glow", "furnace_glow", "tesla_arc", "fire"}, set(lay.unlit))
        self.assertEqual(tiles["barbed_wire"].shape[-1], 4)                 # cut out

    def test_new_names_are_the_salvage_painters(self):
        # a name another module also paints would silently use that one
        from procibattle import salvagetex
        lay = atlas.layout("salvage")
        self.assertEqual(set(salvagetex.PAINTERS), set(atlas.SALVAGE_COLOURS))
        self.assertLessEqual(set(salvagetex.PAINTERS), set(lay.slots))
        import importlib
        import pkgutil
        import procibattle
        for info in pkgutil.iter_modules(procibattle.__path__):
            if info.name.endswith("tex") and info.name != "salvagetex":
                other = importlib.import_module("procibattle." + info.name)
                self.assertFalse(set(salvagetex.PAINTERS) & set(getattr(other, "PAINTERS", {})), info.name)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("wasteland/wreck", "sedan"), ("wasteland/prop", "scrap_pile"), ("steampunk/prop", "luggage")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)

    def test_ground_tiles_are_eight_metres(self):
        for aid in ("wasteland/ground", "steampunk/ground"):
            for v in registry.get(aid).variants:
                m = registry.build(aid, v)
                lo, hi = m.world_mesh().bounds()
                self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=1)
                self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=1)
        self.assertTrue(registry.build("wasteland/ground", "rad_pool").meta["water"])
        self.assertFalse(registry.build("wasteland/ground", "cracked_road").meta["water"])

    def test_patches_build(self):
        for kit in ("wasteland", "steampunk"):
            a = registry.get(f"{kit}/patch")
            for v in a.variants:
                m = a.build(v, 1)
                with self.subTest(kit=kit, variant=v):
                    self.assertGreater(len(m.parts), 4)
                    self.assertEqual(m.meta["footprint"], [32.0, 32.0])


class WastelandTests(unittest.TestCase):
    def test_wrecks_are_rusted_city_cars(self):
        for v in registry.get("wasteland/wreck").variants:
            m = registry.build("wasteland/wreck", v, 2)
            car = registry.build("city/car", v, 2)
            mats = materials(m)
            with self.subTest(variant=v):
                self.assertFalse({x for x in mats if x.startswith("car_")})
                self.assertTrue(mats & {"wreck_red", "wreck_blue", "wreck_cream", "wreck_green", "rust_flake"})
                self.assertTrue(m.meta.get("colliders"))
                self.assertAlmostEqual(m.meta["height"], car.world_mesh().bounds()[1][1], delta=0.7)

    def test_a_wreck_missing_wheels_sits_lower(self):
        low = []
        for seed in range(12):
            m = registry.build("wasteland/wreck", "sedan", seed)
            low.append(m.world_mesh().bounds()[1][1])
        self.assertGreater(max(low) - min(low), 0.15)

    def test_walls_and_barricades_chain(self):
        for length in (4.0, 10.0):
            m = registry.build("wasteland/structure", "scrap_wall", 0, length=length)
            s = asm.sockets(m)
            self.assertAlmostEqual(math.dist(s["end_a"]["pos"], s["end_b"]["pos"]), length, places=3)
            for v in registry.get("wasteland/barricade").variants:
                b = registry.build("wasteland/barricade", v, 0, length=length)
                s = asm.sockets(b)
                with self.subTest(variant=v, length=length):
                    self.assertAlmostEqual(math.dist(s["end_a"]["pos"], s["end_b"]["pos"]), length, places=3)
                    lo, hi = b.world_mesh().bounds()
                    self.assertLess(hi[0] - length, 0.5)
        gate = registry.build("wasteland/structure", "gate", 0)
        self.assertEqual({"leaf_l", "leaf_r"}, {j["part"] for j in gate.meta["joints"]})
        self.assertIn("open", registry.get("wasteland/structure").clips("gate", 0))

    def test_watchtower_and_ruins_can_be_climbed(self):
        t = registry.build("wasteland/structure", "watchtower", 0)
        self.assertAlmostEqual(asm.sockets(t)["lookout"]["pos"][1], t.meta["top"], places=3)
        r = registry.build("wasteland/structure", "ruined_block", 0)
        self.assertEqual(r.meta["floors"], [0.0, 3.0])

    def test_turning_and_burning_props(self):
        a = registry.get("wasteland/prop")
        for v, clip in (("generator", "spin"), ("wind_turbine", "spin"), ("burn_barrel", "burn")):
            self.assertIn(clip, a.clips(v, 0))
        self.assertIn("rad_sludge", materials(registry.build("wasteland/prop", "rad_barrel", 0)))
        self.assertEqual(registry.build("wasteland/prop", "rad_barrel", 0).meta["hazard"], "radiation")

    def test_animals_are_beasts(self):
        for v in registry.get("wasteland/animal").variants:
            m = registry.build("wasteland/animal", v, 0)
            with self.subTest(variant=v):
                self.assertEqual(m.meta["animal"], v)
                self.assertIn("walk", registry.get("wasteland/animal").clips(v, 0))


class SteampunkTests(unittest.TestCase):
    def test_airships_turn_their_propellers(self):
        a = registry.get("steampunk/airship")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertIn("fly", a.clips(v, 0))
                self.assertGreater(m.meta["hover"], 0.0)
                self.assertIn("helm", asm.sockets(m))
                spinning = [j["part"] for j in m.meta["joints"] if j.get("spin")]
                self.assertTrue(spinning or v == "ornithopter")
        orni = a.build("ornithopter", 0)
        self.assertEqual({"wing_l", "wing_r"}, {j["part"] for j in orni.meta["joints"]})

    def test_galleon_has_a_deck(self):
        m = registry.build("steampunk/airship", "sky_galleon", 0)
        self.assertTrue(m.meta["walkable"])
        self.assertAlmostEqual(asm.sockets(m)["deck"]["pos"][1], m.meta["deck"], places=3)

    def test_machines_run(self):
        a = registry.get("steampunk/machine")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertTrue(m.meta.get("joints"))
                clip = a.clips(v, 0)["run"]
                self.assertEqual(len(clip["models"]), 8)

    def test_vehicles_drive(self):
        a = registry.get("steampunk/vehicle")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertGreaterEqual(len(m.meta["wheels"]), 2)
                self.assertIn("drive", a.clips(v, 0))
                for w in m.meta["wheels"]:
                    self.assertIn(w, m.parts)

    def test_mast_and_dock_are_climbable(self):
        mast = registry.build("steampunk/structure", "mooring_mast", 0)
        s = asm.sockets(mast)
        self.assertGreater(s["mooring"]["pos"][1], mast.meta["top"])
        dock = registry.build("steampunk/structure", "airship_dock", 0)
        self.assertAlmostEqual(asm.sockets(dock)["deck"]["pos"][1], dock.meta["deck"], places=3)


if __name__ == "__main__":
    unittest.main()
