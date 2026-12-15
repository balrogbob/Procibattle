import math
import unittest

from procibattle import atlas, encounters, fleet, levelpack, nav, orbitalplan as OP, plan as P, registry
from procibattle.kits import orbital as O, walkable as W

from test_ship import mats, unreached

LAY = atlas.layout("ship")


class PlanTest(unittest.TestCase):
    def test_plans(self):
        for kind in OP.ORBITAL_KINDS:
            prog = OP.PROGRAMS[kind]
            mask = OP.footprint(prog)
            for seed in range(3):
                p = OP.generate(kind, seed)
                key = (kind, seed)
                self.assertTrue(p.all_reachable(), key)
                for f in range(len(p.floors)):
                    cells = [c for r in p.rooms_on(f) for c in r.cells]
                    self.assertEqual(len(cells), len(set(cells)), (key, f))
                    self.assertEqual(set(cells), mask, (key, f))        # the octagon, no holes
                hg = p.meta["hangar"]
                i0, j0, i1, j1 = hg["rect"]
                self.assertEqual(j1, p.rows)                               # at the front
                self.assertEqual((i0, i1), (prog["chamfer"], prog["cols"] - prog["chamfer"]))
                self.assertGreaterEqual(len(hg["decks"]), 2, key)          # two decks tall at least
                mouth = [d for d in p.doors if d["rooms"][1] is None and d["side"] == "s"]
                self.assertEqual(len(mouth), (i1 - i0) * len(hg["decks"]), key)
                self.assertTrue(all(d.get("kind") == "open" for d in mouth))
                for f in hg["decks"][1:]:
                    self.assertEqual(len(p.voids[f]), (i1 - i0) * (j1 - j0 - 1), (key, f))
                self.assertEqual(len(p.meta["docks"]), 2, key)
                self.assertEqual({d["side"] for d in p.meta["docks"]}, {"e", "w"})
            self.assertEqual(OP.generate(kind, 1).to_dict(), OP.generate(kind, 1).to_dict())
        with self.assertRaises(KeyError):
            OP.generate("ringworld", 0)

    def test_outline(self):
        prog = OP.PROGRAMS["station"]
        pts = OP.outline(prog, 0.3)
        self.assertEqual(len(pts), 8)
        for (i, j) in OP.footprint(prog):     # every cell's corners inside the octagon
            x, z = (i - prog["cols"] / 2) * P.C, (j - prog["rows"] / 2) * P.C
            for cx in (x, x + P.C):
                for cz in (z, z + P.C):
                    for a, b in zip(pts, pts[1:] + pts[:1]):
                        cross = (b[0] - a[0]) * (cz - a[1]) - (b[1] - a[1]) * (cx - a[0])
                        self.assertLessEqual(cross, 1e-9)


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = {v: registry.build("walkable/orbital", v, 1) for v in OP.ORBITAL_KINDS}

    def test_materials_and_meta(self):
        lay = set(LAY.slots)
        for v, m in self.m.items():
            self.assertTrue(mats(m) <= lay, (v, mats(m) - lay))
            parts = set(m.parts)
            for part in ("hull", "roof_hull", "bay_frame", "bay_field", "f0_pads", "collars", "solar_arrays"):
                self.assertIn(part, parts, (v, part))
            for c in m.meta.get("colliders", []):
                self.assertIn(c["part"], parts, (v, c["part"]))
            for t in m.world_mesh().tris[::97]:
                for uv in t[3:6]:
                    self.assertTrue(all(-1e-6 <= c <= 1 + 1e-6 for c in uv), (v, t[6], uv))
            o = m.meta["orbital"]
            spots = m.meta["spots"]
            for k in ("entrance", "approach", "hatch", "dock_0", "dock_1", "pad_0"):
                self.assertTrue(spots[k], (v, k))
            x0, z0, x1, z1 = o["hangar"]["rect"]
            for pad in o["pads"]:            # each pad on the hangar floor, inside it
                px, py, pz = pad["pos"]
                w, d = pad["size"]
                self.assertEqual(py, 0.0)
                self.assertTrue(x0 - 1e-6 <= px - w / 2 and px + w / 2 <= x1 + 1e-6, (v, pad))
                self.assertTrue(z0 - 1e-6 <= pz - d / 2 and pz + d / 2 <= z1 + 1e-6, (v, pad))
            # the mouth has no collider across it
            mo = o["hangar"]["mouth"]
            for c in m.meta.get("colliders", []):
                lo = [c["center"][i] - c["size"][i] / 2 for i in range(3)]
                hi = [c["center"][i] + c["size"][i] / 2 for i in range(3)]
                across = lo[0] < mo["x0"] + 1 and hi[0] > mo["x1"] - 1 and lo[2] < mo["z"] < hi[2] + 0.5
                self.assertFalse(across and lo[1] > 0.0 and lo[1] < mo["y1"] - 1, (v, c))
        self.assertEqual(len(self.m["depot"].meta["orbital"]["pads"]), 4)
        self.assertEqual(self.m["station"].meta["orbital"]["pads"][0]["class"], "large")
        names = " ".join(self.m["habitat"].parts)
        for piece in ("grow_rack", "planter_tree", "market_stall", "bunk_pod"):
            self.assertIn(piece, names, piece)
        rotten, fresh = mats(self.m["derelict"]), mats(self.m["station"])
        for mat in ("rust", "dead_panel"):
            self.assertIn(mat, rotten)
            self.assertNotIn(mat, fresh)
        self.assertIn("holo", fresh)

    def test_a_shuttle_lands(self):
        pad = self.m["station"].meta["orbital"]["pads"][0]
        lo, hi = registry.build("walkable/spaceship", "shuttle", 0, furnished=False).world_mesh().bounds()
        self.assertLessEqual(hi[0] - lo[0], pad["size"][0])
        self.assertLessEqual(hi[2] - lo[2], pad["size"][1])
        self.assertLessEqual(hi[1] - lo[1], pad["clear"])
        mouth = self.m["station"].meta["orbital"]["hangar"]["mouth"]
        self.assertLessEqual(hi[0] - lo[0], mouth["x1"] - mouth["x0"])
        fighter = registry.build("spaceship/craft", "fighter", 0).world_mesh().bounds()
        for v in ("outpost", "habitat", "depot"):
            for pad in self.m[v].meta["orbital"]["pads"]:
                self.assertLessEqual(fighter[1][1] - fighter[0][1], pad["clear"], v)
                self.assertLessEqual(fighter[1][2] - fighter[0][2], pad["size"][1] + 0.5, v)

    def test_walk_everywhere(self):
        for v, m in self.m.items():
            g = nav.from_model(m)
            self.assertEqual(unreached(m, g, m.meta["spots"]["entrance"][0][:3]), [], v)
            for h in m.meta["spots"]["hatch"]:
                self.assertIsNotNone(g.path(m.meta["spots"]["entrance"][0][:3], h[:3]), (v, h))
            for k in m.meta["links"]:
                if not k["climb"]:
                    self.assertIsNotNone(g.path(k["bottom"][0], k["top"][0]), (v, k))

    def test_cutaway(self):
        c = W.cutaway(self.m["station"], 0)
        for part in ("roof_hull", "roof_beacons", "f1_walls", "f2_walls"):
            self.assertNotIn(part, c.parts)
        for part in ("hull", "f0_walls", "f0_pads", "bay_frame"):
            self.assertIn(part, c.parts)

    def test_looks_and_params(self):
        a = registry.build("walkable/orbital", "outpost", 2)
        b = registry.build("walkable/orbital", "outpost", 2)
        self.assertEqual(len(a.world_mesh().tris), len(b.world_mesh().tris))
        self.assertEqual(a.meta["rooms"], b.meta["rooms"])
        bare = registry.build("walkable/orbital", "outpost", 2, furnished=False)
        self.assertLess(len(bare.world_mesh().tris), len(a.world_mesh().tris))
        for look in O.LOOKS:
            m = registry.build("walkable/orbital", "outpost", 0, look=look, furnished=False)
            self.assertIn(O.LOOKS[look]["hull"], mats(m), look)
            self.assertEqual(m.meta["orbital"]["look"], look)
        with self.assertRaises(ValueError):
            registry.build("walkable/orbital", "outpost", 0, look="gilded")
        rotted = registry.build("walkable/orbital", "habitat", 0, decay=0.9)
        self.assertEqual(rotted.meta["orbital"]["decay"], 0.9)
        self.assertIn("rust", mats(rotted))

    def test_factions_and_encounters(self):
        f = fleet.faction("humanoid", 0, "space", 1)
        self.assertEqual(set(f["interiors"]), set(fleet.WALKABLE_ORBITALS))
        ref = f["interiors"]["outpost"]
        self.assertEqual(ref["params"]["look"], f["style"])
        self.assertEqual(ref["seed"], f["orbitals"]["outpost"]["seed"])
        scifi = fleet.faction("human", 0, "scifi", 0)
        self.assertEqual(set(scifi["interiors"]), {"station", "depot", "outpost"})
        e = encounters.place(self.m["station"], level=2, seed=0)
        self.assertEqual(e["theme"], "cyber")
        self.assertGreater(len(e["encounters"]), 3)
        self.assertEqual(encounters.place(self.m["derelict"], level=2, seed=0)["theme"], "derelict")
        d, _ = levelpack.pack(self.m["derelict"], level=2, seed=0)
        self.assertEqual((d["ambient"], d["music"]), ("amb_wind", "dungeon"))

    def test_furniture(self):
        lay = set(LAY.slots)
        for name in O.PIECES:
            m = registry.build("orbital/furniture", name, 0)
            tris = m.world_mesh().tris
            self.assertTrue(tris, name)
            self.assertTrue({t[6] for t in tris} <= lay, (name, {t[6] for t in tris} - lay))
            self.assertGreaterEqual(min(v[1] for t in tris for v in t[:3]), -0.01, name)
            lo, hi = m.world_mesh().bounds()
            self.assertTrue(all(math.isfinite(c) and abs(c) < 10 for c in lo + hi), name)


if __name__ == "__main__":
    unittest.main()
