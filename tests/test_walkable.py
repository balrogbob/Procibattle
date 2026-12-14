import math
import unittest
from collections import Counter

from procibattle import nav, registry
from procibattle import plan as P
from procibattle.kits import walkable as W

ASSET = "walkable/medieval"


def _inside_door(m):
    x, y, z, a = m.meta["spots"]["entrance"][0]  # outside the front door, facing in
    return x + math.sin(a) * 2.5, y, z + math.cos(a) * 2.5


def _unreached(m, g):
    """Rooms most of whose open floor the front door can't reach (not counting
    storeys reached by a ladder: climbing isn't walking)."""
    lab = g.regions()
    home = lab[g.nearest(*_inside_door(m))]
    climbed = {k["floor"] + 1 for k in m.meta["links"] if k.get("climb")}
    bad = []
    for r in m.meta["rooms"]:
        if r["floor"] in climbed:
            continue
        x0, z0, x1, z1 = r["rect"]
        inside = [n for n in range(len(g.node_y)) if g.walk[n] and abs(g.node_y[n] - r["y"]) < 0.3
                  and x0 < g.centre(n)[0] < x1 and z0 < g.centre(n)[2] < z1]
        top = Counter(int(lab[n]) for n in inside).most_common(1)
        if not top or top[0][0] != home:
            bad.append((r["floor"], r["kind"]))
    return bad


class PlanTest(unittest.TestCase):
    def test_plans_are_whole_and_repeatable(self):
        for variant, prog in W.PROGRAMS["medieval"].items():
            for seed in range(6):
                p = P.generate(prog, seed, variant)
                self.assertTrue(p.all_reachable(), (variant, seed))
                self.assertEqual(p.to_dict(), P.generate(prog, seed, variant).to_dict())
                self.assertEqual(len(p.links), len(p.floors) - 1)
                outside = [d for d in p.doors if d["rooms"][1] is None]
                self.assertEqual(len(outside), 1, (variant, seed))
                self.assertEqual(outside[0]["floor"], 0)
                for f in range(len(p.floors)):  # rooms tile each storey
                    cells = [c for r in p.rooms_on(f) for c in r.cells]
                    self.assertEqual(len(cells), len(set(cells)))
                    self.assertEqual(len(cells), p.cols * p.rows)
                self.assertIsInstance(p.ascii(0), str)

    def test_links_land_in_passages_not_bedrooms(self):
        for seed in range(6):
            p = W.plan_for("medieval", "tavern", seed)
            k = p.links[0]
            top = p.room_at(1, k.landing[0])
            self.assertIn(top.kind, P.PASSAGES, seed)

    def test_spirals_stack(self):
        p = W.plan_for("medieval", "watch_tower", 0)
        self.assertEqual({k.kind for k in p.links}, {"spiral"})
        self.assertEqual(len({tuple(map(tuple, k.cells)) for k in p.links}), 1)  # one shaft


class WalkableTest(unittest.TestCase):
    def test_every_room_on_every_floor_is_reachable(self):
        for variant in registry.get(ASSET).variants:
            for seed in range(3):
                m = registry.build(ASSET, variant, seed)
                self.assertEqual(_unreached(m, nav.from_model(m)), [], (variant, seed))

    def test_a_route_up_the_stairs(self):
        m = registry.build(ASSET, "tavern", 1)
        g = nav.from_model(m)
        bed = m.meta["spots"]["beds"][0]
        self.assertGreater(bed[1], 2.5)  # upstairs
        route = g.path(_inside_door(m), bed[:3])
        self.assertIsNotNone(route)
        self.assertGreater(max(p[1] for p in route), 2.5)

    def test_doors_are_joints(self):
        m = registry.build(ASSET, "tavern", 0)
        joints = {j["part"]: j for j in m.meta["joints"]}
        self.assertGreaterEqual(len(m.meta["doors"]), 4)
        for d in m.meta["doors"]:
            self.assertIn(d["part"], m.parts)
            self.assertEqual(joints[d["part"]]["axis"], "y")
        clips = registry.get(ASSET).clips("tavern", 0)
        self.assertTrue(clips)
        # shut doors block the way, open ones don't: nav skips joints by default
        shut = nav.from_model(m, skip_joints=False)
        self.assertGreater(len(_unreached(m, shut)), 0)

    def test_storeys_and_cutaway(self):
        m = registry.build(ASSET, "townhouse", 0)
        self.assertEqual(len(m.meta["floors"]), 3)
        self.assertEqual([f["y"] for f in m.meta["floors"]], [0.0, 3.0, 6.0])
        cut = registry.build(ASSET, "townhouse", 0, cutaway_floor=1)
        self.assertNotIn("roof", cut.parts)
        self.assertNotIn("f1_ceiling", cut.parts)
        self.assertFalse(any(n.startswith("f2_") for n in cut.parts))
        self.assertIn("f1_walls", cut.parts)
        self.assertIn("f0_ceiling", cut.parts)
        low = cut.world_mesh().bounds()[1][1]
        self.assertLess(low, m.world_mesh().bounds()[1][1])

    def test_spots_and_rooms(self):
        m = registry.build(ASSET, "tavern", 0)
        s = m.meta["spots"]
        self.assertTrue(s["keeper"] and s["hearth"] and len(s["seats"]) >= 8 and len(s["beds"]) >= 3)
        for r in m.meta["rooms"]:
            x0, z0, x1, z1 = r["rect"]
            for name, pts in r["spots"].items():
                for x, y, z, _ in pts:
                    self.assertTrue(x0 - 0.1 <= x <= x1 + 0.1 and z0 - 0.1 <= z <= z1 + 0.1, (r["kind"], name))
                    self.assertAlmostEqual(y, r["y"])
        self.assertTrue(registry.build(ASSET, "smithy", 0).meta["spots"]["work"])

    def test_repeatable_and_unfurnished(self):
        a = registry.build(ASSET, "cottage", 4)
        b = registry.build(ASSET, "cottage", 4)
        self.assertEqual(len(a.world_mesh().tris), len(b.world_mesh().tris))
        bare = registry.build(ASSET, "cottage", 4, furnished=False)
        self.assertLess(len(bare.world_mesh().tris), len(a.world_mesh().tris))
        self.assertFalse(any("_room" in n for n in bare.parts))

    def test_materials_are_in_the_atlas(self):
        from procibattle import atlas
        lay = atlas.layout(registry.build(ASSET, "tavern", 0))
        for v in registry.get(ASSET).variants:
            m = registry.build(ASSET, v, 0)
            for t in m.world_mesh().tris:
                lay.cell(t[6])


if __name__ == "__main__":
    unittest.main()
