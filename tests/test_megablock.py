import unittest
from collections import Counter

from procibattle import assembly as asm
from procibattle import atlas, megaplan as MP, nav, registry
from procibattle.kits import megablock as MB
from procibattle.kits import walkable as W

ASSET = "walkable/megablock"


class PlanTest(unittest.TestCase):
    def test_plans_are_whole_and_repeatable(self):
        for variant in MP.KINDS:
            for seed in range(2):
                p = MP.generate(variant, seed)
                n = p.meta["storeys"]
                lo, hi = MP.VARIANTS[variant]["floors"]
                self.assertTrue(lo <= n <= hi, (variant, seed, n))
                self.assertEqual(len(p.floors), n + 1)
                self.assertTrue(p.all_reachable(), (variant, seed))
                kinds = p.meta["kinds"]
                self.assertEqual(kinds, MP.kinds_of(variant, seed))
                self.assertEqual(kinds[0], "street")
                self.assertTrue(set(kinds) <= set(MP.STOREY_KINDS), set(kinds))
                self.assertEqual([kinds[f] for f in p.meta["sky_lobbies"]], ["sky_lobby"] * len(p.meta["sky_lobbies"]))
                self.assertTrue(p.is_deck(n) and not any(p.is_deck(f) for f in range(n)))
                for f in range(0, n + 1, 7):   # rooms tile each storey
                    cells = [c for r in p.rooms_on(f) for c in r.cells]
                    self.assertEqual(len(cells), len(set(cells)), (variant, seed, f))
                    self.assertEqual(len(cells), MP.N * MP.N, (variant, seed, f))
            self.assertEqual(MP.generate(variant, 0).to_dict(), MP.generate(variant, 0).to_dict())
        self.assertEqual(MP.generate("hab_stack", 3, floors=12).meta["storeys"], 12)
        with self.assertRaises(ValueError):
            MP.generate("pyramid")

    def test_cores_stairs_and_atriums(self):
        p = MP.generate("arcology", 1)
        n = p.meta["storeys"]
        for f in range(n):
            stairs = [r.rect for r in p.rooms_on(f) if r.kind == "stairwell"]
            self.assertEqual(stairs, [(s, MP.CORE[0], s + 2, MP.CORE[1]) for s in MP.STAIRS])
            core = [p.room_at(f, (c, MP.CORE[0])).kind for c in MP.EXPRESS + MP.LOCAL]
            self.assertTrue(set(core) <= {"lift", "shaft", "utility"}, core)
            self.assertEqual(core[:2].count("lift") + core[:2].count("shaft"), 2)
        self.assertEqual(Counter(k.kind for k in p.links)["switchback"], 2 * n)
        for f in p.meta["escalators"]:   # escalators only up the street and mall
            self.assertIn(p.meta["kinds"][f], ("street", "mall"))
            self.assertEqual(p.meta["kinds"][f + 1], "mall")
        self.assertTrue(p.meta["escalators"])
        self.assertTrue(p.meta["atriums"])
        for a, b in p.meta["atriums"]:
            self.assertFalse(any(c in p.voids[a] for c in [(10, 13)]))      # the bottom of a well has a floor
            for f in range(a + 1, b + 1):
                self.assertIn((9 if f not in p.meta["bridges"] else 8, 13), p.voids[f])
        self.assertEqual(len(p.meta["skybridges"]), 4 * len(p.meta["sky_lobbies"]))

    def test_lift_runs(self):
        p = MP.generate("corp_spire", 0)
        n = p.meta["storeys"]
        runs = W._lift_runs(p)
        express = [r for r in runs if r[0][0] in MP.EXPRESS]
        self.assertEqual(len(express), 2)
        for cell, f0, f1, stops in express:
            self.assertEqual((f0, f1), (0, n - 1))
            self.assertEqual(stops, p.meta["express_stops"])
        local = [r for r in runs if r[0][0] == MP.LOCAL[0]]
        zones = [z for z in p.meta["zones"] if z[1] > z[0]]
        self.assertEqual([[r[1], r[2]] for r in local], zones)
        for cell, f0, f1, stops in local:
            self.assertEqual(stops, list(range(f0, f1 + 1)))


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.street = registry.build(ASSET, "arcology", 1, level=0, span=2)
        p = MB.plan_for("arcology", 1)
        cls.plan = p
        cls.hab = next(f for f, k in enumerate(p.meta["kinds"]) if k == "hab" and f > 3)
        cls.top = p.meta["storeys"]
        cls.roof = registry.build(ASSET, "arcology", 1, level=cls.top)

    def test_storeys_parts_and_meta(self):
        m = self.street
        self.assertEqual(m.meta["built"], [0, 1])
        prefixes = {n.split("_")[0] for n in m.parts if n[0] == "f" and n[1].isdigit()}
        self.assertEqual(prefixes, {"f0", "f1"})
        self.assertIn("outside", m.parts)
        self.assertTrue(m.meta["spots"]["entrance"])
        floors = {r["floor"] for r in m.meta["plan"]["rooms"]}
        self.assertTrue(floors <= {0, 1, 2})
        self.assertEqual(m.meta["megablock"]["kinds"][:2], ["street", "mall"])
        lay = atlas.layout("mega")
        mats = {t[6] for t in m.world_mesh().tris}
        self.assertTrue(mats <= set(lay.slots), mats - set(lay.slots))
        stairs = [n for n in m.parts if "stairs" in n]
        self.assertGreaterEqual(len(stairs), 5)   # two switchbacks a storey and an escalator
        g = nav.from_model(m)    # the escalator is walkable (not too steep), straight up
        k = next(k for k in m.meta["links"] if k["kind"] == "straight" and k["floor"] == 0)
        got = g.path(k["bottom"][0], k["top"][0])
        self.assertIsNotNone(got)
        self.assertLess(sum(((a[0] - b[0]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5 for a, b in zip(got, got[1:])), 12.0)
        rooms = Counter(r["kind"] for r in m.meta["rooms"])
        for kind in ("entrance_hall", "loading_dock", "concourse", "mall_gallery"):
            self.assertIn(kind, rooms)

    def test_lifts(self):
        m = self.street
        lifts = m.meta["lifts"]
        self.assertEqual(len(lifts), 5)
        for L in lifts:
            self.assertIn(L["car"], m.parts)
            self.assertIn("0", L["doors"])
            self.assertEqual(L["base"], 0.0)
            self.assertEqual(L["stops"][0], 0.0)
        express = [L for L in lifts if len(L["floors"]) == len(self.plan.meta["express_stops"])]
        self.assertEqual(len(express), 2)
        car = lifts[0]["car"]
        asm.pose(m, {car: lifts[0]["stops"][1] - lifts[0]["base"]})
        self.assertAlmostEqual(m.parts[car].offset[1], lifts[0]["stops"][1])
        asm.pose(m, {car: 0.0})
        # a storey high up: its cars wait there, and move down to their zone's bottom
        hab = registry.build(ASSET, "arcology", 1, level=self.hab)
        y = self.plan.floors[self.hab]["y"]
        self.assertEqual(len(hab.meta["lifts"]), 5)
        for L in hab.meta["lifts"]:
            if self.hab in L["floors"]:   # the local lifts stop here and wait here
                self.assertAlmostEqual(L["base"], y)
                self.assertIn(str(self.hab), L["doors"])
            else:                         # the express lifts pass by
                self.assertNotIn(str(self.hab), L["doors"])
            j = next(j for j in hab.meta["joints"] if j["part"] == L["car"])
            self.assertAlmostEqual(j["range"][0], min(L["stops"]) - L["base"])
            self.assertAlmostEqual(j["range"][1], max(L["stops"]) - L["base"])
            self.assertIn(L["base"], L["stops"])

    def test_roof(self):
        m = self.roof
        self.assertEqual(m.meta["built"], [self.top])
        self.assertIn("pad", m.parts)
        self.assertTrue(m.meta["spots"]["pad"])
        kinds = Counter(r["kind"] for r in m.meta["rooms"])
        self.assertEqual(kinds["stair_head"], 2)
        self.assertEqual(kinds["helipad"], 1)

    def test_walk_a_hab_storey(self):
        m = registry.build(ASSET, "arcology", 1, level=self.hab)
        g = nav.from_model(m)
        y = self.plan.floors[self.hab]["y"]
        start = (self.plan.x(MP.STAIRS[0]), y, self.plan.z(MP.CORE[1] + 1))
        homes = [r for r in m.meta["rooms"] if r["kind"] in ("hab", "hab_bed", "capsule_dorm", "laundry")]
        self.assertTrue(homes)
        for r in homes:
            x0, z0, x1, z1 = r["rect"]
            got = g.path(start, ((x0 + x1) / 2, y, (z0 + z1) / 2))
            self.assertIsNotNone(got, r)
            end = got[-1]
            self.assertTrue(x0 <= end[0] <= x1 and z0 <= end[2] <= z1, (r, end))
        seats = [s for s in m.meta["spots"].get("seats", []) if abs(s[1] - y) < 0.1]
        reached = sum(1 for s in seats if g.path(start, s[:3]) is not None)
        self.assertGreaterEqual(reached, len(seats) * 0.9)

    def test_repeatable_and_variants(self):
        a = registry.build(ASSET, "vertical_slum", 2, level=3)
        b = registry.build(ASSET, "vertical_slum", 2, level=3)
        self.assertEqual(len(a.world_mesh().tris), len(b.world_mesh().tris))
        self.assertEqual(a.meta["rooms"], b.meta["rooms"])
        for v in ("hab_stack", "corp_spire"):
            m = registry.build(ASSET, v, 0, level=MB.plan_for(v, 0).meta["sky_lobbies"][0], furnished=False)
            self.assertTrue(any(n.endswith("skybridges") for n in m.parts), v)
        self.assertEqual(MB.storey_at("arcology", 1, self.plan.floors[30]["y"] + 1.0), 30)


class ShellTest(unittest.TestCase):
    def test_shell(self):
        for v in MP.KINDS:
            s = registry.build("megablock/shell", v, 0)
            p = MB.plan_for(v, 0)
            n = p.meta["storeys"]
            covered = [f for r in s.meta["runs"] for f in range(r["first"], r["last"] + 1)]
            self.assertEqual(covered, list(range(n)))
            self.assertAlmostEqual(s.meta["height"], p.floors[n]["y"], 2)
            tris = s.world_mesh().tris
            self.assertLess(len(tris), 12000)
            mats = {t[6] for t in tris}
            neon = set(atlas.layout("neon").slots)
            self.assertTrue(mats <= neon, mats - neon)
            self.assertTrue(mats <= set(atlas.layout("mega").slots))
            ys = [v_[1] for t in tris for v_ in t[:3]]
            self.assertGreaterEqual(max(ys), s.meta["height"])
            for r in s.meta["runs"]:
                self.assertIn(r["part"], s.parts)


class FurnitureTest(unittest.TestCase):
    def test_pieces(self):
        lay = set(atlas.layout("mega").slots)
        for name in MB.PIECES:
            m = registry.build("megablock/furniture", name, 0)
            tris = m.world_mesh().tris
            self.assertTrue(tris, name)
            self.assertTrue({t[6] for t in tris} <= lay, (name, {t[6] for t in tris} - lay))
            top = max(v[1] for t in tris for v in t[:3])
            if name not in ("mast", "escalator"):
                self.assertLess(top, 2.8, name)

    def test_walls(self):
        for style in ("streaked_concrete", "panel_cyber", "curtain", "hab_panel", "clinic_tile",
                      ("panel_dark", "graffiti")):
            for opening in ("none", "window", "door", "glass_door", "lift"):
                mesh, leaf = MB.mega_wall(style, opening, 3.0)
                self.assertTrue(mesh.tris, (style, opening))
                lay = set(atlas.layout("mega").slots)
                self.assertTrue({t[6] for t in mesh.tris} <= lay, (style, opening))


if __name__ == "__main__":
    unittest.main()
