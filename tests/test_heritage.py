"""The classical and gothic kits (temples, columns, civic buildings, galleys,
props and plants of an ancient shore; graves, cemetery buildings, a haunted
manor and a ruined abbey, gloomy props, plants and night animals; ground
tiles and patches) and the heritage atlas layout they share."""

import math
import unittest

from procibattle import assembly as asm
from procibattle import atlas, registry, texgen

BELOW = {("classical/ship", None), ("gothic/grave", "open_grave"), ("gothic/structure", "crypt_entrance")}


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_their_layouts(self):
        seen = 0
        slots = {k: set(atlas.layout(k).slots) for k in ("heritage", "folk")}
        for kit in ("classical", "gothic"):
            for a in registry.assets(kit=kit):
                want = "folk" if a.name == "animal" else "heritage"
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
        self.assertGreater(seen, 80)

    def test_every_heritage_material_has_a_painter(self):
        tiles = texgen.layout_tiles("heritage", tile=32)
        lay = atlas.layout("heritage")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual({"window_glow", "ghost_glow", "jack_lantern", "fire"}, set(lay.unlit))
        self.assertEqual(tiles["iron_bars"].shape[-1], 4)                   # cut out

    def test_new_names_are_the_heritage_painters(self):
        # a name another module also paints would silently use that one
        from procibattle import heritagetex
        lay = atlas.layout("heritage")
        self.assertEqual(set(heritagetex.PAINTERS), set(atlas.HERITAGE_COLOURS))
        self.assertLessEqual(set(heritagetex.PAINTERS), set(lay.slots))
        import importlib
        import pkgutil
        import procibattle
        for info in pkgutil.iter_modules(procibattle.__path__):
            if info.name.endswith("tex") and info.name != "heritagetex":
                other = importlib.import_module("procibattle." + info.name)
                self.assertFalse(set(heritagetex.PAINTERS) & set(getattr(other, "PAINTERS", {})), info.name)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("classical/temple", "ruined"), ("classical/plant", "olive_tree"), ("gothic/grave", "headstone")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)

    def test_ground_tiles_are_eight_metres(self):
        for aid in ("classical/ground", "gothic/ground"):
            for v in registry.get(aid).variants:
                m = registry.build(aid, v)
                lo, hi = m.world_mesh().bounds()
                self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=1)
                self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=1)

    def test_patches_build(self):
        for kit in ("classical", "gothic"):
            a = registry.get(f"{kit}/patch")
            for v in a.variants:
                m = a.build(v, 1)
                with self.subTest(kit=kit, variant=v):
                    self.assertGreater(len(m.parts), 4)
                    self.assertEqual(m.meta["footprint"], [32.0, 32.0])


class ClassicalTests(unittest.TestCase):
    def test_temples_face_front_with_their_order(self):
        for order in ("doric", "ionic", "corinthian"):
            m = registry.build("classical/temple", "peripteral", 0, order=order)
            self.assertEqual(m.meta["order"], order)
            door = asm.sockets(m)["door"]
            self.assertGreater(door["pos"][2], 0.0)
            self.assertAlmostEqual(door["pos"][1], m.meta["floor"], places=3)
        whole = registry.build("classical/temple", "peripteral", 0).triangle_count()
        self.assertLess(registry.build("classical/temple", "ruined", 0).meta["height"],
                        registry.build("classical/temple", "peripteral", 0).meta["height"])
        self.assertGreater(whole, 1000)

    def test_columns_of_each_order_differ(self):
        tris = {v: registry.build("classical/column", v, 0, height=5.0).triangle_count()
                for v in ("doric", "ionic", "corinthian")}
        self.assertEqual(len(set(tris.values())), 3)
        tall = registry.build("classical/column", "doric", 0, height=8.0)
        self.assertAlmostEqual(tall.meta["height"], 8.3, delta=0.05)
        self.assertLess(registry.build("classical/column", "fallen", 0).meta["height"], 1.2)

    def test_aqueduct_chains(self):
        for length in (8.0, 24.0):
            m = registry.build("classical/building", "aqueduct", 0, length=length)
            s = asm.sockets(m)
            self.assertAlmostEqual(math.dist(s["end_a"]["pos"], s["end_b"]["pos"]), length, places=3)
            self.assertIn("water", materials(m))

    def test_galleys_row_and_sail(self):
        a = registry.get("classical/ship")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertLess(m.meta["waterline"], 0.0)
                for name in m.meta["oars"] + m.meta["sails"]:
                    self.assertIn(name, m.parts)
                self.assertIn("row", a.clips(v, 0))
        self.assertEqual(len(a.build("bireme", 0).meta["oars"]), 4)
        self.assertIn("bronze", materials(a.build("war_galley", 0)))

    def test_moving_props(self):
        a = registry.get("classical/prop")
        chariot = a.build("chariot", 0)
        self.assertEqual(len(chariot.meta["wheels"]), 2)
        self.assertIn("drive", a.clips("chariot", 0))
        for v in ("brazier", "fountain", "olive_press"):
            self.assertIn("run", a.clips(v, 0))


class GothicTests(unittest.TestCase):
    def test_graves_have_their_heads_to_the_back(self):
        for v in ("headstone", "cross", "angel", "obelisk"):
            m = registry.build("gothic/grave", v, 0)
            lo, hi = m.world_mesh().bounds()
            with self.subTest(variant=v):
                self.assertLess(lo[2], -0.8)
        pit = registry.build("gothic/grave", "open_grave", 0)
        self.assertLess(pit.meta["pit"][1], -1.0)

    def test_gates_doors_and_lids_open(self):
        s = registry.get("gothic/structure")
        for v, parts in (("cemetery_gate", {"leaf_l", "leaf_r"}), ("mausoleum", {"door"}), ("crypt_entrance", {"door"})):
            m = s.build(v, 0)
            with self.subTest(variant=v):
                self.assertEqual(parts, {j["part"] for j in m.meta["joints"]})
                self.assertIn("open", s.clips(v, 0))
        self.assertIn("open", registry.get("gothic/prop").clips("coffin", 0))
        crypt = s.build("crypt_entrance", 0)
        self.assertEqual(asm.sockets(crypt)["stairs"]["kind"], "dungeon")

    def test_fence_and_gate_chain(self):
        for length in (5.0, 12.0):
            m = registry.build("gothic/structure", "cemetery_fence", 0, length=length)
            s = asm.sockets(m)
            self.assertAlmostEqual(math.dist(s["end_a"]["pos"], s["end_b"]["pos"]), length, places=3)
        g = asm.sockets(registry.build("gothic/structure", "cemetery_gate", 0))
        self.assertAlmostEqual(math.dist(g["end_a"]["pos"], g["end_b"]["pos"]), 4.0, places=3)

    def test_things_that_glow(self):
        for aid, v in (("gothic/structure", "haunted_manor"), ("gothic/prop", "jack_lantern"),
                       ("gothic/prop", "lantern_post"), ("gothic/prop", "ghost")):
            m = registry.build(aid, v, 0)
            with self.subTest(asset=aid, variant=v):
                self.assertTrue(m.meta["glows"])
                self.assertTrue(materials(m) & set(atlas.layout("heritage").unlit))

    def test_animals_are_beasts(self):
        for v in registry.get("gothic/animal").variants:
            m = registry.build("gothic/animal", v, 0)
            with self.subTest(variant=v):
                self.assertEqual(m.meta["animal"], v)
                self.assertIn("idle", registry.get("gothic/animal").clips(v, 0))


if __name__ == "__main__":
    unittest.main()
