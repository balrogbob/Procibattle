import unittest
from collections import Counter

import numpy as np

from procibattle import assembly as asm
from procibattle import atlas, encounters, levelpack, nav, registry, schoolplan as SP
from procibattle.kits import city, school as SC

ASSET = "walkable/school"


def unreached(m, g):
    """Rooms (but voids, stairs and lifts) with no floor cell joined to the
    entrance (a room's middle may be under a table, so any cell will do)."""
    lab = g.regions()
    home = lab[g.nearest(*m.meta["spots"]["entrance"][0][:3])]
    xs = g.origin[0] + (g.node_ix + 0.5) * g.cell
    zs = g.origin[1] + (g.node_iz + 0.5) * g.cell
    out = []
    for r in m.meta["rooms"]:
        if r["kind"] in SP.VOID_ROOMS or r["kind"] in ("stairwell", "lift"):
            continue
        x0, z0, x1, z1 = r["rect"]
        inside = (xs > x0) & (xs < x1) & (zs > z0) & (zs < z1) & (np.abs(g.node_y - r["y"]) < 0.4)
        if not np.any(inside & (lab == home)):
            out.append((r["kind"], r["floor"]))
    return out


class PlanTest(unittest.TestCase):
    def test_plans_are_whole_and_repeatable(self):
        for variant in SP.KINDS:
            prog = SP.VARIANTS[variant]
            for seed in range(4):
                p = SP.generate(variant, seed)
                self.assertEqual(len(p.floors), prog["floors"])
                self.assertEqual(p.rows, SP.ROWS)
                self.assertTrue(p.all_reachable(), (variant, seed))
                for f in range(len(p.floors)):   # rooms tile each storey
                    cells = [c for r in p.rooms_on(f) for c in r.cells]
                    self.assertEqual(len(cells), len(set(cells)), (variant, seed, f))
                    self.assertEqual(len(cells), p.cols * p.rows, (variant, seed, f))
                first = p.doors[0]   # the main way in comes first
                self.assertIsNone(first["rooms"][1])
                self.assertEqual(p.rooms[first["rooms"][0]].kind, "entrance_hall")
                self.assertGreaterEqual(len(p.meta["classrooms"]), 6)
                for key in ("gym", "cafeteria"):
                    self.assertIsNotNone(p.meta[key])
            self.assertEqual(SP.generate(variant, 0).to_dict(), SP.generate(variant, 0).to_dict())
        with self.assertRaises(ValueError):
            SP.generate("academy")

    def test_levels(self):
        kinds = {v: Counter(r.kind for r in SP.generate(v, 1).rooms) for v in SP.KINDS}
        self.assertEqual(kinds["elementary"]["multipurpose_hall"], 1)
        self.assertGreater(kinds["elementary"]["kinder_room"], 0)
        self.assertEqual(kinds["elementary"]["stairwell"], 0)
        for v in ("middle", "high", "college"):
            self.assertEqual(kinds[v]["gym"], 1)
            self.assertEqual(kinds[v]["gym_void"], 1)
            self.assertEqual(kinds[v]["locker_room"], 2)
            self.assertEqual(kinds[v]["library"], 1)
            self.assertGreater(kinds[v]["science_lab"], 0)
        self.assertEqual(kinds["high"]["auditorium"], 1)
        self.assertEqual(kinds["high"]["auditorium_void"], 1)
        self.assertEqual(kinds["college"]["lecture_hall"], 1)
        self.assertEqual(kinds["college"]["campus_cafe"], 1)
        self.assertGreater(kinds["college"]["faculty_office"], 0)
        p = SP.generate("college", 1)
        self.assertEqual(Counter(k.kind for k in p.links), {"switchback": 4})
        for r in p.rooms:
            if r.kind in SP.VOID_ROOMS:      # no floor over the tall rooms
                self.assertTrue(set(r.cells) <= p.voids[r.floor])
        self.assertEqual(SP.generate("abandoned", 2).meta["decay"], 0.8)
        self.assertEqual(SP.generate("middle", 2, decay=0.4).meta["decay"], 0.4)


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = {v: registry.build(ASSET, v, 1) for v in ("elementary", "high", "college", "abandoned")}

    def test_parts_materials_and_meta(self):
        lay = set(atlas.layout("school").slots)
        for v, m in self.models.items():
            mats = {t[6] for t in m.world_mesh().tris}
            self.assertTrue(mats <= lay, (v, mats - lay))
            for name in ("roof", "canopy", "grounds", "flagpole", "school_bus", "monument_sign"):
                self.assertIn(name, m.parts, (v, name))
            self.assertTrue(m.meta["spots"]["entrance"])
            self.assertTrue(m.meta["spots"]["seats"])
            self.assertEqual(m.meta["school"]["level"], SP.VARIANTS[v]["level"])
            for t in m.world_mesh().tris[::97]:
                for uv in t[3:6]:
                    self.assertTrue(all(-1e-6 <= c <= 1 + 1e-6 for c in uv), (v, t[6], uv))
            self.assertIn("school_sign", mats)
        names = {v: " ".join(m.parts) for v, m in self.models.items()}
        self.assertIn("climbing_frame", names["elementary"])
        self.assertIn("kid_table", names["elementary"])
        self.assertIn("hoop_west", names["high"])
        self.assertIn("bleachers", names["high"])
        self.assertIn("lockers", names["high"])
        self.assertIn("stage", names["high"])
        self.assertIn("tier_3", names["college"])
        self.assertIn("tree_1", names["college"])
        fresh = {t[6] for t in self.models["high"].world_mesh().tris}
        rotten = {t[6] for t in self.models["abandoned"].world_mesh().tris}
        for mat in ("broken_glass", "dirty_floor", "stained_ceiling", "dead_panel"):
            self.assertIn(mat, rotten)
            self.assertNotIn(mat, fresh)
        for mat in ("gym_floor", "lockers", "chalkboard", "scoreboard"):
            self.assertIn(mat, fresh)
        self.assertTrue(any("toppled_desk" in n or "debris" in n for n in self.models["abandoned"].parts))

    def test_walk_everywhere(self):
        for v in ("elementary", "college"):
            m = self.models[v]
            g = nav.from_model(m)
            self.assertEqual(unreached(m, g), [], v)
            for k in m.meta["links"]:
                self.assertIsNotNone(g.path(k["bottom"][0], k["top"][0]), (v, k))
        m = self.models["college"]   # up the lecture hall's tiers
        hall = next(r for r in m.meta["rooms"] if r["kind"] == "lecture_hall")
        x0, z0, x1, z1 = hall["rect"]
        lab = g.regions()
        home = lab[g.nearest(*m.meta["spots"]["entrance"][0][:3])]
        xs = g.origin[0] + (g.node_ix + 0.5) * g.cell
        zs = g.origin[1] + (g.node_iz + 0.5) * g.cell
        top = (xs > x0) & (xs < x1) & (zs > z0) & (zs < z1) & (g.node_y > 1.3) & (g.node_y < 1.7)
        self.assertTrue(np.any(top & (lab == home)))

    def test_lift(self):
        m = self.models["college"]
        self.assertEqual(len(m.meta["lifts"]), 1)
        lift = m.meta["lifts"][0]
        self.assertEqual(len(lift["stops"]), 3)
        asm.pose(m, {lift["car"]: lift["stops"][2] - lift["base"]})
        self.assertAlmostEqual(m.parts[lift["car"]].offset[1], lift["stops"][2])
        asm.pose(m, {lift["car"]: 0.0})

    def test_repeatable_and_params(self):
        a = registry.build(ASSET, "middle", 2, outside=False)
        b = registry.build(ASSET, "middle", 2, outside=False)
        self.assertEqual(len(a.world_mesh().tris), len(b.world_mesh().tris))
        self.assertEqual(a.meta["rooms"], b.meta["rooms"])
        self.assertNotIn("school_bus", a.parts)
        bare = registry.build(ASSET, "middle", 2, furnished=False, outside=False)
        self.assertLess(len(bare.world_mesh().tris), len(a.world_mesh().tris))
        rotted = registry.build(ASSET, "elementary", 0, decay=0.9, outside=False)
        self.assertEqual(rotted.meta["school"]["decay"], 0.9)
        self.assertIn("broken_glass", {t[6] for t in rotted.world_mesh().tris})

    def test_encounters_and_pack(self):
        live = encounters.place(self.models["high"], level=2, seed=0)
        dead = encounters.place(self.models["abandoned"], level=2, seed=0)
        self.assertEqual(live["theme"], "modern")
        self.assertEqual(dead["theme"], "dead_school")
        foes = {sp["enemy"]["variant"] for e in dead["encounters"] for sp in e["spawns"]}
        self.assertTrue(foes <= set(encounters.POOLS["dead_school"]), foes)
        d, _ = levelpack.pack(self.models["abandoned"], level=2, seed=0)
        self.assertEqual((d["ambient"], d["music"]), ("amb_wind", "dungeon"))


class FurnitureTest(unittest.TestCase):
    def test_pieces(self):
        lay = set(atlas.layout("school").slots)
        for name in SC.PIECES:
            m = registry.build("school/furniture", name, 0)
            tris = m.world_mesh().tris
            self.assertTrue(tris, name)
            self.assertTrue({t[6] for t in tris} <= lay, (name, {t[6] for t in tris} - lay))
            ys = [v[1] for t in tris for v in t[:3]]
            self.assertGreaterEqual(min(ys), -0.01, name)

    def test_school_bus(self):
        bus = city.car("school_bus", 3)
        self.assertEqual(bus.meta["paint"], "car_yellow")
        self.assertGreater(bus.meta["length"], 10.0)


if __name__ == "__main__":
    unittest.main()
