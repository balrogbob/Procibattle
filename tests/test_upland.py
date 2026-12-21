"""The grassland and mountain kits (trees, plants, landmarks, camps, rock,
peaks, huts and bridges, animals, ground tiles, patches) and the upland
atlas layout they share."""

import math
import unittest

from procibattle import assembly as asm
from procibattle import atlas, foley, registry, texgen
from procibattle.kits import grassland


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


KITS = ("grassland", "mountain")


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_the_upland_layout(self):
        seen = 0
        slots = set(atlas.layout("upland").slots)
        for kit in KITS:
            for a in registry.assets(kit=kit):
                self.assertEqual(a.layout, "upland", a.id)
                if a.name == "patch":
                    continue
                for v in a.variants:
                    for seed in (0, 1):
                        m = a.build(v, seed)
                        with self.subTest(asset=a.id, variant=v, seed=seed):
                            self.assertGreater(m.triangle_count(), 0)
                            self.assertLessEqual(materials(m) - slots, set())
                            self.assertEqual(m.meta.get("atlas", "upland"), "upland")
                            lo, hi = m.world_mesh().bounds()
                            self.assertGreater(lo[1], -0.06)
                            self.assertLess(hi[1], 30.0 if a.name != "peak" else 140.0)
                    seen += 1
        self.assertGreater(seen, 80)

    def test_every_upland_material_has_a_painter(self):
        tiles = texgen.layout_tiles("upland", tile=32)
        lay = atlas.layout("upland")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual(len(lay.slots), 128)
        self.assertLessEqual({"glow", "fire"}, set(lay.unlit))

    def test_new_names_are_the_upland_painters(self):
        # a name another module also paints would silently use that one
        from procibattle import uplandtex
        lay = atlas.layout("upland")
        self.assertLessEqual(set(uplandtex.PAINTERS), set(lay.slots))
        tiles = texgen.layout_tiles("upland", tile=32)
        zebra = tiles["coat_zebra"].reshape(-1, 3)
        self.assertGreater(zebra.max(axis=0).sum() - zebra.min(axis=0).sum(), 400)   # black and white stripes
        snow, turf = tiles["snow"].reshape(-1, 3).mean(axis=0), tiles["alpine_turf"].reshape(-1, 3).mean(axis=0)
        self.assertGreater(snow.sum(), turf.sum() + 200)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("grassland/tree", "acacia"), ("grassland/feature", "kopje"), ("mountain/rock", "cliff"),
                       ("mountain/tree", "larch"), ("mountain/peak", "horn")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)

    def test_ground_tiles_are_eight_metres(self):
        for aid in ("grassland/ground", "mountain/ground"):
            for v in registry.get(aid).variants:
                m = registry.build(aid, v)
                lo, hi = m.world_mesh().bounds()
                self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=1)
                self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=1)
        self.assertTrue(registry.build("grassland/ground", "waterhole").meta["water"])
        self.assertFalse(registry.build("grassland/ground", "savanna").meta["water"])
        self.assertTrue(registry.build("mountain/ground", "glacier").meta["ice"])
        self.assertTrue(registry.build("mountain/ground", "snow").meta["snow"])


class VegetationTests(unittest.TestCase):
    def test_trees_sway_and_have_trunks(self):
        for aid in ("grassland/tree", "mountain/tree"):
            a = registry.get(aid)
            for v in a.variants:
                m = a.build(v, 0)
                with self.subTest(asset=aid, variant=v):
                    self.assertIn("crown", m.parts)
                    self.assertGreater(m.meta["trunk_radius"], 0.0)
                    self.assertTrue(asm.colliders(m))
                    self.assertGreater(len(a.clips(v, 0)["sway"]["models"]), 4)

    def test_height_param(self):
        for aid, v in (("grassland/tree", "acacia"), ("mountain/tree", "fir")):
            short = registry.build(aid, v, 0, height=5.0).meta["height"]
            tall = registry.build(aid, v, 0, height=15.0).meta["height"]
            self.assertGreater(tall, short + 6.0)

    def test_acacia_is_flat_topped_and_wider_than_the_fir(self):
        acacia = registry.build("grassland/tree", "acacia", 0, height=8.0).meta
        fir = registry.build("mountain/tree", "fir", 0, height=8.0).meta
        self.assertGreater(acacia["footprint"], fir["footprint"])

    def test_plants_sway(self):
        for aid in ("grassland/plant", "mountain/plant"):
            a = registry.get(aid)
            for v in a.variants:
                with self.subTest(asset=aid, variant=v):
                    self.assertIn("crown", a.build(v, 0).parts)
                    self.assertTrue(a.clips(v, 0)["sway"]["models"])


class GrasslandTests(unittest.TestCase):
    def test_landmark_sockets(self):
        kopje = registry.build("grassland/feature", "kopje", 0)
        s = asm.sockets(kopje)["lookout"]
        self.assertAlmostEqual(s["pos"][1], kopje.meta["top"], places=2)
        hole = registry.build("grassland/feature", "waterhole", 0)
        self.assertTrue(hole.meta["water"])
        self.assertIn("drink", asm.sockets(hole))
        self.assertIn("waterhole", materials(hole))

    def test_camp_doors_and_gate(self):
        for v in ("canvas_lodge", "round_hut"):
            m = registry.build("grassland/camp", v, 0)
            self.assertAlmostEqual(asm.sockets(m)["door"]["pos"][1], m.meta["floor"], places=3)
        kraal = registry.build("grassland/camp", "kraal", 0, radius=8.0)
        self.assertEqual(kraal.meta["radius"], 8.0)
        gate = asm.sockets(kraal)["gate"]["pos"]
        self.assertAlmostEqual(gate[2], 8.0, places=2)
        lo, hi = kraal.world_mesh().bounds()
        self.assertGreater(hi[0] - lo[0], 16.0)
        small = registry.build("grassland/camp", "kraal", 0, radius=4.0).world_mesh().bounds()
        self.assertLess(small[1][0] - small[0][0], 10.0)
        look = registry.build("grassland/camp", "lookout", 0)
        self.assertAlmostEqual(asm.sockets(look)["lookout"]["pos"][1], look.meta["floor"], places=3)

    def test_moving_camp(self):
        pump = registry.get("grassland/camp").clips("wind_pump", 0)["spin"]["models"]
        self.assertGreater(len(pump), 4)
        turns = {round(f.parts["wheel"].rot[2], 3) for f in pump}
        self.assertGreater(len(turns), 3)
        self.assertGreater(len(registry.get("grassland/camp").clips("campfire", 0)["burn"]["models"]), 4)
        self.assertIn("light", asm.sockets(registry.build("grassland/camp", "campfire", 0)))
        self.assertIn("water_point", registry.build("grassland/camp", "wind_pump", 0).meta)


class MountainTests(unittest.TestCase):
    def test_cliffs_run_their_length_and_chain(self):
        for L in (6.0, 20.0):
            m = registry.build("mountain/rock", "cliff", 0, length=L, height=8.0)
            lo, hi = m.world_mesh().bounds()
            self.assertAlmostEqual(lo[0], 0.0, delta=0.4)
            self.assertAlmostEqual(hi[0], L, delta=0.4)
            self.assertAlmostEqual(m.meta["top"], 8.0, places=2)
            s = asm.sockets(m)
            self.assertAlmostEqual(s["end_b"]["pos"][0] - s["end_a"]["pos"][0], L, places=3)
            self.assertTrue(m.meta["climbable"])
        snowy = [registry.build("mountain/rock", "cliff", seed) for seed in range(6)]
        self.assertTrue(any({"snow", "alpine_turf"} & materials(m) for m in snowy))

    def test_ledge_and_spire_tops(self):
        ledge = registry.build("mountain/rock", "ledge", 0, height=2.0)
        self.assertAlmostEqual(asm.sockets(ledge)["stand"]["pos"][1], ledge.meta["floor"], places=3)
        self.assertAlmostEqual(ledge.meta["floor"], 2.02, places=2)
        spire = registry.build("mountain/rock", "spire", 0, height=12.0)
        self.assertGreater(asm.sockets(spire)["top"]["pos"][1], 11.0)

    def test_peaks_have_snow_on_top_and_rock_below(self):
        for v in registry.get("mountain/peak").variants:
            m = registry.build("mountain/peak", v, 0, height=40.0)
            with self.subTest(variant=v):
                summit = asm.sockets(m)["summit"]["pos"]
                self.assertAlmostEqual(summit[1], m.meta["height"], places=1)
                self.assertGreater(m.meta["height"], 30.0)
                self.assertLess(m.meta["snowline"], m.meta["height"])
                tris = m.world_mesh().tris
                high = {t[6] for t in tris if min(p[1] for p in t[:3]) > m.meta["snowline"] * 1.15}
                low = {t[6] for t in tris if max(p[1] for p in t[:3]) < m.meta["snowline"] * 0.4}
                self.assertIn("snow", high)
                self.assertNotIn("snow", low)
        small = registry.build("mountain/peak", "horn", 0, height=20.0).meta["footprint"]
        big = registry.build("mountain/peak", "horn", 0, height=60.0).meta["footprint"]
        self.assertGreater(big, small * 2)

    def test_bridge_and_walkway_run_their_length(self):
        for v, L in (("rope_bridge", 16.0), ("walkway", 6.0)):
            m = registry.build("mountain/structure", v, 0, length=L, height=3.0)
            s = asm.sockets(m)
            with self.subTest(variant=v):
                self.assertAlmostEqual(s["end_b"]["pos"][0] - s["end_a"]["pos"][0], L, places=3)
                self.assertAlmostEqual(s["end_a"]["pos"][1], m.meta["deck"], places=3)
                self.assertTrue(m.meta["walkable"])
                self.assertGreater(m.meta["deck"], 2.9)
        flat = registry.build("mountain/structure", "rope_bridge", 0, length=10.0)
        self.assertLess(flat.meta["deck"], 0.5)
        self.assertAlmostEqual(flat.meta["sag"], 0.5, places=2)

    def test_hut_and_shelters(self):
        hut = registry.build("mountain/structure", "hut", 0)
        self.assertAlmostEqual(asm.sockets(hut)["door"]["pos"][1], hut.meta["floor"], places=3)
        self.assertLessEqual({"shingles", "hut_timber", "drystone"}, materials(hut))
        self.assertTrue(asm.colliders(hut))
        self.assertTrue(registry.build("mountain/structure", "bivouac", 0).meta["shelter"])
        self.assertIn("trail_marker", materials(registry.build("mountain/structure", "signpost", 0)))

    def test_moving_structures(self):
        flap = registry.get("mountain/structure").clips("summit_marker", 0)["flap"]["models"]
        self.assertGreater(len(flap), 4)
        self.assertGreater(len(registry.get("mountain/structure").clips("campfire", 0)["burn"]["models"]), 4)
        self.assertIn("light", asm.sockets(registry.build("mountain/structure", "campfire", 0)))


class AnimalTests(unittest.TestCase):
    def test_animals_have_voices_and_clips(self):
        for aid in ("grassland/animal", "mountain/animal"):
            a = registry.get(aid)
            for v in a.variants:
                m = a.build(v, 0)
                with self.subTest(asset=aid, variant=v):
                    self.assertEqual(m.meta["animal"], v)
                    self.assertEqual(m.meta["atlas"], "upland")
                    for sound, _ in m.meta["voice"].values():
                        self.assertIn(sound, foley.SOUNDS)
                    clips = a.clips(v, 0)
                    self.assertLessEqual({"idle", "attack", "hit", "die"}, set(clips))
                    self.assertTrue({"walk", "fly"} & set(clips))

    def test_herds_are_spread_out(self):
        for v in ("zebra", "wildebeest", "goat", "yak"):
            h = grassland.herd(v, 3)
            table = grassland.ANIMALS if v in grassland.ANIMALS else __import__(
                "procibattle.kits.mountain", fromlist=["ANIMALS"]).ANIMALS
            lo, hi = table[v][5]
            with self.subTest(animal=v):
                self.assertTrue(lo <= len(h) <= hi)
                pts = [p for _, _, p, _ in h]
                close = sum(1 for i, a in enumerate(pts) for b in pts[i + 1:] if math.dist(a, b) < 0.3)
                self.assertLessEqual(close, 1)
        self.assertEqual(len(grassland.herd("bison", 0, count=5, centre=(10.0, 0.0))), 5)

    def test_the_elephant_has_its_trunk_and_tusks(self):
        m = registry.build("grassland/animal", "elephant", 0)
        self.assertIn("bone", materials(m))
        self.assertGreater(m.meta["height"], 2.5)


class PatchTests(unittest.TestCase):
    def test_patches_build_for_every_variant(self):
        for aid in ("grassland/patch", "mountain/patch"):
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
        want = {("grassland/patch", "waterhole"): {("feature", "waterhole"), ("animal", "elephant")},
                ("grassland/patch", "kopje"): {("feature", "kopje"), ("animal", "lion")},
                ("grassland/patch", "prairie"): {("tree", "lone_oak"), ("animal", "bison")},
                ("grassland/patch", "homestead"): {("camp", "round_hut"), ("camp", "wind_pump"), ("camp", "kraal")},
                ("mountain/patch", "alpine_meadow"): {("structure", "hut"), ("animal", "goat")},
                ("mountain/patch", "pass"): {("structure", "signpost"), ("structure", "cairn"), ("animal", "yak")},
                ("mountain/patch", "summit"): {("structure", "summit_marker"), ("animal", "eagle")},
                ("mountain/patch", "gorge"): {("rock", "cliff"), ("structure", "rope_bridge")}}
        for (aid, v), need in want.items():
            sc = registry.build(aid, v, 0, size=40)
            got = {(i.get("asset"), i.get("variant")) for i in sc.meta["instances"]}
            self.assertLessEqual(need, got, f"{aid}/{v}")

    def test_density_thins_the_plants(self):
        for aid, v in (("grassland/patch", "prairie"), ("mountain/patch", "alpine_meadow")):
            full = registry.build(aid, v, 2, size=40, density=1.0)
            thin = registry.build(aid, v, 2, size=40, density=0.2)
            self.assertLess(len(thin.meta["instances"]), len(full.meta["instances"]), aid)


if __name__ == "__main__":
    unittest.main()
