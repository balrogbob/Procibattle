import math
import unittest
from collections import Counter

from procibattle import assembly as asm
from procibattle import atlas, floorplan as FP, nav, registry
from procibattle.kits import modern as Mo
from procibattle.kits import walkable as W

ASSET = "walkable/modern"
FLATS = {"studio", "living_kitchen", "living"}


def _inside_door(m):
    x, y, z, a = m.meta["spots"]["entrance"][0]
    return x + math.sin(a) * 2.5, y, z + math.cos(a) * 2.5


def _flat_of(p, f, room, seen=None):
    """The rooms joined to `room` by inside doors without passing the corridor."""
    seen = seen or {room.id}
    for d in p.doors:
        if d["floor"] != f or room.id not in d["rooms"] or d["rooms"][1] is None:
            continue
        other = p.rooms[d["rooms"][1] if d["rooms"][0] == room.id else d["rooms"][0]]
        if other.id not in seen and other.kind != "corridor":
            seen.add(other.id)
            _flat_of(p, f, other, seen)
    return seen


class PlanTest(unittest.TestCase):
    def test_plans_are_whole_and_repeatable(self):
        for kind in FP.KINDS:
            for seed in range(5):
                p = FP.generate(kind, seed)
                self.assertTrue(p.all_reachable(), (kind, seed))
                self.assertEqual(p.to_dict(), FP.generate(kind, seed).to_dict())
                for f in range(len(p.floors)):  # rooms tile each storey
                    cells = [c for r in p.rooms_on(f) for c in r.cells]
                    self.assertEqual(len(cells), len(set(cells)), (kind, seed, f))
                    self.assertEqual(len(cells), p.cols * p.rows, (kind, seed, f))
                n = p.meta["storeys"]
                self.assertEqual(len(p.floors), n + 1)
                lo, hi = FP.PROGRAMS[kind]["floors"]
                self.assertTrue(lo <= n <= hi)
                self.assertEqual([k.kind for k in p.links], ["switchback"] * n)
                self.assertTrue(p.is_deck(n) and not any(p.is_deck(f) for f in range(n)))
                self.assertEqual(Counter(r.kind for r in p.rooms_on(n))["stair_head"], 1)
                fronts = [d for d in p.doors if d["rooms"][1] is None and d["floor"] == 0]
                self.assertTrue(any(p.rooms[d["rooms"][0]].kind == "lobby" for d in fronts), (kind, seed))
        self.assertEqual(FP.generate("walkup", 0, floors=6).meta["storeys"], 6)
        with self.assertRaises(ValueError):
            FP.generate("castle")

    def test_cores_stack(self):
        for kind in FP.KINDS:
            p = FP.generate(kind, 1)
            n = p.meta["storeys"]
            lifts = FP.PROGRAMS[kind]["lifts"]
            for f in range(n):
                kinds = Counter(r.kind for r in p.rooms_on(f))
                self.assertEqual(kinds["lift"], lifts, (kind, f))
                self.assertEqual(kinds["stairwell"], 1)
                self.assertEqual(kinds["corridor"], 1)
                self.assertEqual(kinds["toilets"], 1 if FP.PROGRAMS[kind]["toilets"] else 0)
                lift_doors = [d for d in p.doors if d["floor"] == f and d.get("kind") == "lift"]
                self.assertEqual(len(lift_doors), lifts)
                if f:  # above the ground floor a shaft has no floor
                    for r in p.rooms_on(f):
                        if r.kind == "lift":
                            self.assertFalse(set(r.cells) & p.floor_cells(f))
            k0, k1 = p.links[0], p.links[-1]
            self.assertEqual(k0.cells, k1.cells)

    def test_floors_have_their_rooms(self):
        p = FP.generate("office_tower", 2)
        for f in range(1, p.meta["storeys"]):
            kinds = {r.kind for r in p.rooms_on(f)}
            self.assertIn("open_office", kinds)
            self.assertTrue(kinds & {"meeting", "private_office", "break_room"})
            office = next(r for r in p.rooms_on(f) if r.kind == "open_office")
            opened = [d for d in p.doors if d["floor"] == f and office.id in d["rooms"] and d.get("kind") == "open"]
            self.assertGreater(len(opened), 3)  # open to the corridor
        for kind in ("apartment_block", "walkup", "mixed_use"):
            p = FP.generate(kind, 0)
            for f in range(1, p.meta["storeys"]):
                livings = [r for r in p.rooms_on(f) if r.kind in FLATS]
                self.assertGreaterEqual(len(livings), 3, (kind, f))
                for lv in livings:  # each flat: its own door off the corridor, a bathroom inside
                    corridor = [d for d in p.doors if d["floor"] == f and lv.id in d["rooms"]
                                and d["rooms"][1] is not None and "corridor" in
                                (p.rooms[d["rooms"][0]].kind, p.rooms[d["rooms"][1]].kind)]
                    self.assertEqual(len(corridor), 1, (kind, f, lv.kind))
                    flat = {p.rooms[i].kind for i in _flat_of(p, f, lv)}
                    self.assertIn("bathroom", flat)
                    self.assertNotIn("lobby", flat)
                    if lv.kind == "living_kitchen":
                        self.assertIn("flat_bedroom", flat)
        shops = FP.generate("mixed_use", 3)
        kinds = Counter(r.kind for r in shops.rooms_on(0))
        self.assertTrue(kinds["shop"] + kinds["cafe"] >= 2)
        outside = [d for d in shops.doors if d["floor"] == 0 and d["rooms"][1] is None]
        self.assertGreaterEqual(len(outside), 3)


class BuildingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.office = registry.build(ASSET, "office_block", 0)
        cls.flats = registry.build(ASSET, "walkup", 0)

    def test_parts_materials_and_meta(self):
        for m in (self.office, self.flats):
            lay = atlas.layout("modern")
            mats = {t[6] for p in m.parts.values() for t in p.mesh.tris}
            self.assertTrue(mats <= set(lay.slots), mats - set(lay.slots))
            n = m.meta["building"]["storeys"]
            for f in range(n + 1):
                self.assertIn(f"f{f}_walls", m.parts)
                self.assertIn(f"f{f}_floor", m.parts)
            for f in range(n):
                self.assertIn(f"f{f}_stairs", m.parts)
            self.assertTrue(any(k.startswith("f0_room") for k in m.parts))
            self.assertEqual(len(m.meta["floors"]), n + 1)
            self.assertTrue(m.meta["floors"][-1]["deck"])
            self.assertTrue(m.meta["spots"]["entrance"])
            self.assertTrue(m.meta["spots"]["seats"])
        self.assertTrue(len(self.office.meta["spots"]["work"]) >= 8)
        self.assertTrue(self.flats.meta["spots"]["beds"])
        self.assertIn("keeper", self.office.meta["spots"])

    def test_lifts(self):
        m = self.office
        lifts = m.meta["lifts"]
        self.assertEqual(len(lifts), FP.PROGRAMS["office_block"]["lifts"])
        n = m.meta["building"]["storeys"]
        for L in lifts:
            self.assertEqual(L["stops"], [fl["y"] for fl in m.meta["floors"][:n]])
            j = next(j for j in m.meta["joints"] if j["part"] == L["car"])
            self.assertEqual(j["type"], "slide")
            self.assertAlmostEqual(j["range"][1], L["stops"][-1])
            self.assertEqual(sorted(L["doors"]), [str(f) for f in range(n)])
            for parts in L["doors"].values():
                self.assertEqual(len(parts), 2)
                ways = [next(j for j in m.meta["joints"] if j["part"] == q)["range"][1] for q in parts]
                self.assertAlmostEqual(ways[0], -ways[1])  # the two leaves part
            asm.pose(m, {L["car"]: L["stops"][-1]})
            self.assertAlmostEqual(m.parts[L["car"]].offset[1], L["stops"][-1])
            asm.pose(m, {L["car"]: 0.0})
        self.assertEqual(self.flats.meta["lifts"], [])

    def test_cutaway(self):
        cut = W.cutaway(self.office, 1)
        self.assertIn("f1_walls", cut.parts)
        self.assertNotIn("f1_ceiling", cut.parts)
        self.assertFalse(any(k.startswith("f2_") or k.startswith("roof") for k in cut.parts))
        cut = registry.build(ASSET, "apartment_block", 0, cutaway_floor=1)
        self.assertFalse(any(k.startswith("f2_") for k in cut.parts))
        self.assertTrue(any("balconies" in k for k in cut.parts) or not cut.meta["building"]["balconies"])

    def test_walk_to_every_storey(self):
        m = self.flats
        g = nav.from_model(m)
        start = _inside_door(m)
        for fl in m.meta["floors"]:
            room = next(r for r in m.meta["rooms"] if r["floor"] == fl["index"] and r["kind"] in
                        ("corridor", "roof", "lobby"))
            x0, z0, x1, z1 = room["rect"]
            goal = ((x0 + x1) / 2, fl["y"], z1 - 1.0)
            route = g.path(start, goal)
            self.assertIsNotNone(route, fl)
            self.assertAlmostEqual(route[-1][1], fl["y"], delta=0.2)
        lab = g.regions()
        home = lab[g.nearest(*start)]
        bad = []
        for r in m.meta["rooms"]:
            if r["kind"] in ("lift", "plant", "stairwell", "stair_head"):
                continue
            x0, z0, x1, z1 = r["rect"]
            inside = [k for k in range(len(g.node_y)) if g.walk[k] and abs(g.node_y[k] - r["y"]) < 0.3
                      and x0 < g.centre(k)[0] < x1 and z0 < g.centre(k)[2] < z1]
            top = Counter(int(lab[k]) for k in inside).most_common(1)
            if not top or top[0][0] != home:
                bad.append((r["floor"], r["kind"]))
        self.assertEqual(bad, [])

    def test_repeatable_and_other_kinds(self):
        again = registry.build(ASSET, "walkup", 0)
        self.assertEqual(again.meta["plan"], self.flats.meta["plan"])
        self.assertEqual(sum(len(p.mesh.tris) for p in again.parts.values()),
                         sum(len(p.mesh.tris) for p in self.flats.parts.values()))
        bare = registry.build(ASSET, "walkup", 0, furnished=False)
        self.assertLess(sum(len(p.mesh.tris) for p in bare.parts.values()),
                        sum(len(p.mesh.tris) for p in self.flats.parts.values()))
        tall = registry.build(ASSET, "office_tower", 0, floors=3, furnished=False)
        self.assertEqual(tall.meta["building"]["storeys"], 3)
        self.assertEqual(len(tall.meta["lifts"][0]["stops"]), 3)


class FurnitureTest(unittest.TestCase):
    def test_pieces(self):
        lay = set(atlas.layout("modern").slots)
        for name in Mo.PIECES:
            m = registry.build("modern/furniture", name, 0)
            mats = {t[6] for p in m.parts.values() for t in p.mesh.tris}
            self.assertTrue(mats <= lay, (name, mats - lay))
            lo, hi = m.world_mesh().bounds()
            self.assertGreater(lo[1], -0.05, name)
            self.assertLess(hi[1], 2.8, name)  # under a 3 m storey's ceiling

    def test_what_opens(self):
        """Desks, cabinets, nightstands and wardrobes are hollow, with drawers and doors apart."""
        for name, parts in (("desk", 1), ("filing_cabinet", 2), ("nightstand", 1), ("wardrobe", 2)):
            m = registry.build("modern/furniture", name, 0)
            moves = [k for k in m.parts if k.startswith(("drawer", "door"))]
            self.assertGreaterEqual(len(moves), parts, (name, list(m.parts)))

    def test_walls(self):
        for style in list(Mo.FACES) + [("brick", "paint_sage")]:
            for opening in ("none", "window", "door", "glass_door", "arch", "lift"):
                piece, leaf = Mo.modern_wall(style, opening, 3.0)
                lo, hi = piece.bounds()
                self.assertGreaterEqual(lo[0], -1.05)
                self.assertLessEqual(hi[0], 1.05)
                self.assertLessEqual(hi[1], 3.0 + 1e-6)
                if opening in ("door", "glass_door"):
                    self.assertIsNotNone(leaf)
                if opening == "lift" and style not in ("curtain", "glass_partition"):
                    self.assertEqual(len(leaf), 2)


if __name__ == "__main__":
    unittest.main()
