import unittest
from collections import Counter

from procibattle import assembly as asm
from procibattle import atlas, encounters, mallplan as MP, nav, registry
from procibattle.kits import mall as ML

ASSET = "walkable/mall"


class PlanTest(unittest.TestCase):
    def test_plans_are_whole_and_repeatable(self):
        for variant in MP.KINDS:
            for seed in range(4):
                p = MP.generate(variant, seed)
                strip = MP.VARIANTS[variant]["kind"] == "strip"
                self.assertEqual(len(p.floors), 1 if strip else 2)
                self.assertTrue(p.all_reachable(), (variant, seed))
                for f in range(len(p.floors)):   # rooms tile each storey
                    cells = [c for r in p.rooms_on(f) for c in r.cells]
                    self.assertEqual(len(cells), len(set(cells)), (variant, seed, f))
                    self.assertEqual(len(cells), p.cols * p.rows, (variant, seed, f))
                first = p.doors[0]   # the main way in comes first
                self.assertIsNone(first["rooms"][1])
                self.assertIn(p.rooms[first["rooms"][0]].kind, MP.PUBLIC)
                kinds = {r.kind for r in p.rooms}
                self.assertTrue(kinds & MP.ANCHOR_KINDS, (variant, seed))
                self.assertGreaterEqual(len(p.meta["shops"]), 5)
            self.assertEqual(MP.generate(variant, 0).to_dict(), MP.generate(variant, 0).to_dict())
        with self.assertRaises(ValueError):
            MP.generate("bazaar")

    def test_indoor_bones(self):
        p = MP.generate("indoor", 2)
        kinds = [Counter(r.kind for r in p.rooms_on(f)) for f in range(2)]
        self.assertEqual(kinds[0]["centre_court"], 1)
        self.assertEqual(kinds[0]["mall_entrance"], 1)
        self.assertEqual(kinds[1]["court_gallery"], 1)
        self.assertEqual(kinds[1]["food_court"], 1)
        self.assertEqual(kinds[0]["stairwell"], 2)
        self.assertEqual(kinds[0]["lift"] + kinds[1]["lift"], 4)
        self.assertEqual(Counter(k.kind for k in p.links), {"switchback": 2, "straight": 2})
        i0, j0, i1, j1 = p.meta["void"]
        self.assertTrue({(i, j) for i in range(i0, i1) for j in range(j0, j1)} <= p.voids[1])
        self.assertFalse(any(c in p.voids[0] for c in [(i0, j0)]))
        self.assertTrue(any(k == "cinema_lobby" for _, k, _ in p.meta["anchors"]) or
                        sum(1 for _, k, f in p.meta["anchors"] if f == 1) == 2)

    def test_decay(self):
        fresh = MP.generate("indoor", 1)
        dead = MP.generate("abandoned", 1)
        self.assertEqual(fresh.meta["decay"], 0.0)
        self.assertGreater(dead.meta["decay"], 0.5)
        closed = sum(1 for _, k, _ in dead.meta["shops"] if k in ("vacant", "shuttered"))
        self.assertGreater(closed, len(dead.meta["shops"]) / 2)
        self.assertFalse(any(k in ("vacant", "shuttered") for _, k, _ in fresh.meta["shops"]))
        self.assertTrue(any(r.kind == "dead_anchor" for r in dead.rooms))
        self.assertEqual(MP.generate("strip", 3, decay=0.9).meta["decay"], 0.9)
        boarded = MP.generate("dead_strip", 2)
        self.assertTrue(any(k == "boarded" for _, k, _ in boarded.meta["shops"]))


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.indoor = registry.build(ASSET, "indoor", 1)
        cls.strip = registry.build(ASSET, "strip", 1)
        cls.dead = registry.build(ASSET, "abandoned", 1)

    def test_parts_materials_and_meta(self):
        lay = set(atlas.layout("mall").slots)
        for m in (self.indoor, self.strip, self.dead):
            mats = {t[6] for t in m.world_mesh().tris}
            self.assertTrue(mats <= lay, mats - lay)
            for name in ("roof", "car_park", "pylon_sign", "signs"):
                self.assertIn(name, m.parts, (m.name, name))
            self.assertTrue(m.meta["spots"]["entrance"])
            self.assertIn("mall", m.meta)
            for t in m.world_mesh().tris[::97]:
                for uv in t[3:6]:
                    self.assertTrue(all(-1e-6 <= c <= 1 + 1e-6 for c in uv), (m.name, t[6], uv))
        self.assertIn("fascia", self.strip.parts)
        self.assertIn("canopy", self.indoor.parts)
        fresh = {t[6] for t in self.indoor.world_mesh().tris}
        rotten = {t[6] for t in self.dead.world_mesh().tris}
        for mat in ("broken_glass", "dirty_floor", "stained_ceiling"):
            self.assertIn(mat, rotten)
            self.assertNotIn(mat, fresh)
        self.assertIn("skylight", fresh)
        self.assertIn("fountain", " ".join(self.indoor.parts))
        self.assertTrue(any("debris" in n or "fallen_tiles" in n for n in self.dead.parts))

    def test_lifts_and_escalators(self):
        m = self.indoor
        self.assertEqual(len(m.meta["lifts"]), 2)
        for L in m.meta["lifts"]:
            self.assertEqual(len(L["stops"]), 2)
            asm.pose(m, {L["car"]: L["stops"][1] - L["base"]})
            self.assertAlmostEqual(m.parts[L["car"]].offset[1], L["stops"][1])
            asm.pose(m, {L["car"]: 0.0})
        stairs = [n for n in m.parts if "stairs" in n and n.count("/") == 0]
        self.assertEqual(len(stairs), 4)
        g = nav.from_model(m)
        for k in m.meta["links"]:   # every way up is walkable, the escalators straight up
            got = g.path(k["bottom"][0], k["top"][0])
            self.assertIsNotNone(got, k)
            if k["kind"] == "straight":
                run = sum(((a[0] - b[0]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5 for a, b in zip(got, got[1:]))
                self.assertLess(run, 12.0, k)

    def test_walk_to_every_shop(self):
        for m in (self.indoor, self.strip):
            g = nav.from_model(m)
            start = m.meta["spots"]["entrance"][0][:3]
            shops = [r for r in m.meta["rooms"] if r["kind"] in MP.SHOP_KINDS | MP.ANCHOR_KINDS]
            self.assertTrue(shops)
            for r in shops:
                x0, z0, x1, z1 = r["rect"]
                got = g.path(start, ((x0 + x1) / 2, r["y"], (z0 + z1) / 2))
                self.assertIsNotNone(got, (m.name, r))
                end = got[-1]
                self.assertTrue(x0 <= end[0] <= x1 and z0 <= end[2] <= z1, (m.name, r, end))
                self.assertAlmostEqual(end[1], r["y"], delta=0.6)

    def test_repeatable_and_params(self):
        a = registry.build(ASSET, "dead_strip", 2, outside=False)
        b = registry.build(ASSET, "dead_strip", 2, outside=False)
        self.assertEqual(len(a.world_mesh().tris), len(b.world_mesh().tris))
        self.assertEqual(a.meta["rooms"], b.meta["rooms"])
        self.assertNotIn("car_park", a.parts)
        bare = registry.build(ASSET, "strip", 0, furnished=False, outside=False)
        self.assertLess(len(bare.world_mesh().tris), len(registry.build(ASSET, "strip", 0).world_mesh().tris))
        rotted = registry.build(ASSET, "strip", 0, decay=0.9, outside=False)
        self.assertEqual(rotted.meta["mall"]["decay"], 0.9)
        self.assertIn("broken_glass", {t[6] for t in rotted.world_mesh().tris})

    def test_encounters_theme(self):
        live = encounters.place(self.indoor, level=2, seed=0)
        dead = encounters.place(self.dead, level=2, seed=0)
        self.assertEqual(live["theme"], "modern")
        self.assertEqual(dead["theme"], "dead_mall")
        self.assertTrue(live["encounters"] and dead["encounters"])
        foes = {sp["enemy"]["variant"] for e in dead["encounters"] for sp in e["spawns"]}
        self.assertTrue(foes <= set(encounters.POOLS["dead_mall"]), foes)


class WallTest(unittest.TestCase):
    def test_storefronts_and_shutters(self):
        glass, leaf = ML.mall_wall(("mall_public", "paint_sage"), "glass_door", 4.3, "glass")
        self.assertIsNotNone(leaf)
        self.assertIn("glass", {t[6] for t in glass.tris})
        shut, _ = ML.mall_wall(("shutter", "mall_public"), "arch", 4.3)
        self.assertIn("roll_shutter", {t[6] for t in shut.tris})
        inside, _ = ML.mall_wall(("shutter", "paint_sage"), "none", 4.3)   # a shut shop's party wall
        self.assertNotIn("roll_shutter", {t[6] for t in inside.tris})
        plain, _ = ML.mall_wall(("mall_public", "bath_tile"), "door", 4.3)
        self.assertNotIn("chrome", {t[6] for t in plain.tris})


class FurnitureTest(unittest.TestCase):
    def test_pieces(self):
        lay = set(atlas.layout("mall").slots)
        for name in ML.PIECES:
            m = registry.build("mall/furniture", name, 0)
            tris = m.world_mesh().tris
            self.assertTrue(tris, name)
            self.assertTrue({t[6] for t in tris} <= lay, (name, {t[6] for t in tris} - lay))
            ys = [v[1] for t in tris for v in t[:3]]
            self.assertGreaterEqual(min(ys), -0.01, name)
        self.assertTrue(ML.piece("escalator").world_mesh().tris)


if __name__ == "__main__":
    unittest.main()
