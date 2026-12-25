import math
import unittest

from procibattle import assembly as asm
from procibattle import atlas, encounters, levelpack, nav, people, plan as P, registry, seabaseplan as BP, texgen
from procibattle.kits import characters, farming, undersea, walkable as W

from test_ship import mats, unreached

SKIP = {"farming/patch", "undersea/patch", "undersea/base"}


def assets(kit):
    return registry.assets(kit)


class KitsTest(unittest.TestCase):
    def test_every_variant_builds_in_its_atlas(self):
        for kit, layout in (("farming", "farm"), ("undersea", "undersea"), ("seabase", "seabase")):
            slots = set(atlas.layout(layout).slots)
            for a in assets(kit):
                for v in a.variants if a.id not in SKIP else a.variants[:2]:
                    m = a.build(v, 1)
                    self.assertTrue(mats(m) <= slots, (a.id, v, mats(m) - slots))
                    lo, hi = m.world_mesh().bounds()
                    self.assertGreater(lo[1], -0.4, (a.id, v))
                    self.assertLess(sum(len(p.mesh.tris) for p in m.parts.values()), 90000, (a.id, v))
                    for j in m.meta.get("joints", []):
                        self.assertIn(j["part"], m.parts, (a.id, v))

    def test_every_tile_is_painted(self):
        for name in ("farm", "undersea", "seabase"):
            img = texgen.atlas_image(layout=name, tile=32)
            lay = atlas.layout(name)
            self.assertEqual(img.shape[:2], (lay.rows * 32, lay.cols * 32), name)
            for k, s in enumerate(lay.slots):
                r, c = divmod(k, lay.cols)
                tile = img[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32]
                self.assertGreater(int(tile.max()), 0, (name, s))

    def test_same_seed_same_model(self):
        for aid, v in (("farming/tractor", "utility"), ("undersea/base", "research"), ("undersea/vent", "chimneys")):
            a, b = registry.build(aid, v, 3).world_mesh(), registry.build(aid, v, 3).world_mesh()
            self.assertEqual(a.tris, b.tris, aid)


class FarmTest(unittest.TestCase):
    def test_rigs_hitch(self):
        for v in farming.TRAILERS:
            m = farming.rig("utility", "farming/trailer:" + v, 1)
            lo, hi = m.world_mesh().bounds()
            self.assertGreater(hi[2] - lo[2], 6.0, v)
            self.assertGreater(lo[1], -0.3, v)

    def test_wheels_roll_and_steer(self):
        for v in ("classic", "articulated", "loader"):
            c = registry.get("farming/tractor").clips(v, 0)
            self.assertTrue({"idle", "drive", "left", "right"} <= set(c), v)
            m = registry.build("farming/tractor", v, 0)
            self.assertIn("rider", asm.sockets(m), v)
            self.assertIn("hitch", asm.sockets(m), v)


class UnderseaTest(unittest.TestCase):
    def test_modules_snap_together(self):
        for v in undersea.MODULES:
            m = registry.build("undersea/module", v, 0)
            doors = {n: s for n, s in asm.sockets(m).items() if s.get("kind") == "tunnel"}
            self.assertTrue(doors, v)
            for n, s in doors.items():
                self.assertAlmostEqual(s["pos"][1], undersea.TUBE_Y, 5, (v, n))
                if v not in ("tunnel", "corner"):
                    self.assertAlmostEqual(math.hypot(s["pos"][0], s["pos"][2]), undersea.PLOT / 2, 5, (v, n))
        lab = registry.build("undersea/module", "lab", 0, open_doors="n")
        asm.attach(lab, "n", registry.build("undersea/module", "tunnel", 0), "a", prefix="t/")
        self.assertGreater(lab.world_mesh().bounds()[1][2], 7.9)

    def test_layouts_are_joined_up(self):
        for v in undersea.BASES:
            for seed in range(6):
                p = undersea.base_layout(v, seed)
                cells = [q["cell"] for q in p["modules"]]
                self.assertEqual(len(cells), len(set(cells)), (v, seed))
                self.assertEqual(len(cells), undersea.BASES[v][3], (v, seed))
                seen, todo = {cells[0]}, [cells[0]]
                while todo:
                    c = todo.pop()
                    for a, b in p["tunnels"]:
                        for x, y in ((a, b), (b, a)):
                            if x == c and y not in seen:
                                seen.add(y)
                                todo.append(y)
                self.assertEqual(seen, set(cells), (v, seed))

    def test_subs_move(self):
        for v in undersea.SUBS:
            m = registry.build("undersea/sub", v, 0)
            self.assertGreater(m.meta["max_depth"], 0, v)
            if v != "bell":
                self.assertTrue(any(j.get("spin") for j in m.meta["joints"]) or v == "crawler", v)
            if v not in ("scooter", "rov"):
                self.assertIn("rider", asm.sockets(m), v)
        c = registry.get("undersea/sub").clips("deep_diver", 0)
        self.assertTrue({"drive", "left", "right", "reach"} <= set(c), set(c))

    def test_pipelines_have_a_length(self):
        for n in (4.0, 16.0):
            m = registry.build("undersea/equipment", "pipeline", 0, length=n)
            self.assertAlmostEqual(asm.sockets(m)["end_b"]["pos"][0], n, 5)


class SeabasePlanTest(unittest.TestCase):
    def test_plans(self):
        for kind in BP.SEABASE_KINDS:
            for seed in range(8):
                p = BP.generate(kind, seed)
                key = (kind, seed)
                self.assertTrue(p.all_reachable(), key)
                cells = [c for r in p.rooms_on(0) for c in r.cells]
                self.assertEqual(len(cells), len(set(cells)), key)
                self.assertEqual(sorted(m["module"] for m in p.meta["modules"]),
                                 sorted(["hub"] + BP.PROGRAMS[kind]), key)
                self.assertTrue(any(h["kind"] == "airlock" for h in p.meta["hatches"]), key)
                for h in p.meta["hatches"]:        # out into the sea, not into another module
                    c = tuple(h["cell"])
                    for _ in range(3):
                        c = p.neighbour(c, h["side"])
                        self.assertIsNone(p.room_at(0, c), key)
                for r in p.rooms:
                    if r.kind == "tunnel":
                        self.assertEqual(len(p.doors_of(r)), 2, key)
                        self.assertEqual(min(r.size), 1, key)
        self.assertEqual(BP.generate("mine", 1).to_dict(), BP.generate("mine", 1).to_dict())
        with self.assertRaises(KeyError):
            BP.generate("atoll", 0)


class SeabaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = {v: registry.build("walkable/seabase", v, 1) for v in ("outpost", "research", "derelict")}

    def test_materials_and_meta(self):
        slots = set(atlas.layout("seabase").slots)
        for v, m in self.m.items():
            self.assertTrue(mats(m) <= slots, (v, mats(m) - slots))
            self.assertTrue({"tunnel_glass", "dome_pane"} <= mats(m), v)
            for c in m.meta["colliders"]:
                self.assertIn(c["part"], m.parts, v)
            info = m.meta["seabase"]
            self.assertAlmostEqual(m.world_mesh().bounds()[0][1], info["ground"], 1, v)
            for h in info["hatches"]:
                self.assertEqual(h["inside"][1], 0.0)
                self.assertLess(h["outside"][1], 1.2)
        self.assertTrue(self.m["research"].meta["spots"]["moon_pool"])
        self.assertIn("base_overgrown", mats(self.m["derelict"]))
        self.assertNotIn("base_overgrown", mats(self.m["research"]))
        teal = registry.build("walkable/seabase", "outpost", 1, hull="teal", furnished=False)
        self.assertEqual(teal.meta["seabase"]["hull"], "teal")

    def test_walk_everywhere(self):
        for v, m in self.m.items():
            g = nav.from_model(m)
            self.assertEqual(unreached(m, g, m.meta["spots"]["entrance"][0][:3]), [], v)
            top = next(r for r in m.meta["rooms"] if r["kind"] == "bridge")
            x0, z0, x1, z1 = top["rect"]
            goal = ((x0 + x1) / 2 - 1.0, top["y"], (z0 + z1) / 2 + 2.0)
            self.assertIsNotNone(g.path(m.meta["spots"]["entrance"][0][:3], goal), v)

    def test_the_hatches_keep_the_sea_out(self):
        for v, m in self.m.items():
            g = nav.from_model(m)
            hatches = m.meta["seabase"]["hatches"]
            self.assertEqual(sum(n.startswith("hatch_") for n in m.parts), len(hatches), v)
            self.assertFalse([j for j in m.meta["joints"] if j["part"].startswith("hatch_")], v)
            for h in hatches:
                x, _, z, yaw = h["inside"]
                self.assertIsNotNone(g.nearest(x, 0.0, z, radius=0.5), v)
                out = [g.node_at(x - d * math.sin(yaw), 0.0, z - d * math.cos(yaw)) for d in (0.8, 0.9)]
                self.assertTrue(any(n is None or not g.walk[n] for n in out), v)

    def test_cutaway_and_levels(self):
        m = self.m["outpost"]
        cut = W.cutaway(m, 0)
        self.assertFalse([n for n in cut.parts if n.startswith(("roof", "f1_"))])
        self.assertIn("hull", cut.parts)
        self.assertEqual(encounters.place(self.m["derelict"], seed=1)["theme"], "derelict")
        data, _ = levelpack.pack(m)
        self.assertEqual(data["ambient"], "amb_cave")
        self.assertTrue(data["nav"]["polygons"])

    def test_plan_sides(self):
        self.assertEqual(set(P.SIDES), {"n", "s", "e", "w"})


class PeopleTest(unittest.TestCase):
    def test_crowds(self):
        for setting in ("farm", "undersea"):
            for p in people.crowd(12, 3, setting):
                self.assertTrue(people.build(p).parts)
                self.assertIn(p["clip"], people.clips(p))

    def test_divers_swim_and_wear_their_gear(self):
        c = registry.get("characters/undersea").clips("diver", 1)
        self.assertTrue({"swim_under", "tread", "walk"} <= set(c))
        m = registry.build("characters/undersea", "diver", 1)
        self.assertTrue([n for n in m.parts if n.startswith("eyewear/")])
        self.assertTrue([n for n in m.parts if n.startswith("back/")])
        self.assertLess(m.world_mesh().bounds()[0][1], 0.03)

    def test_nobody_is_armed(self):
        for kit in ("farm", "undersea"):
            for v in registry.get(f"characters/{kit}").variants:
                self.assertNotIn("arms", characters.ARCHETYPES[kit][v], v)


if __name__ == "__main__":
    unittest.main()
