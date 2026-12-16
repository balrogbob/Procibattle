"""Tests procibattle.factory: belts, machines, the grid, and the factory kit's models."""
import unittest

from procibattle import factory as F
from procibattle import registry


def run(f, seconds, dt=1 / 30):
    for _ in range(int(seconds / dt)):
        f.step(dt)


class GridTests(unittest.TestCase):
    def test_place_and_fit(self):
        f = F.Factory()
        d = f.place("drill", 0, 0)
        self.assertEqual(sorted(d.tiles()), [(0, 0), (0, 1), (1, 0), (1, 1)])
        self.assertIsNone(f.place("belt", 1, 1))
        self.assertEqual(sorted(d.front()), [(0, 2), (1, 2)])
        e = f.place("assembler", 5, 5, F.EAST)
        self.assertEqual(sorted(e.front()), [(7, 5), (7, 6)])
        self.assertIs(f.at(6, 6), e)
        self.assertEqual(F.dir_of(90), F.EAST)
        self.assertEqual(F.dir_of(-90), F.WEST)

    def test_belt_carries_to_a_crate(self):
        f = F.Factory()
        line = f.belt_line("belt", 0, 0, F.NORTH, 5)
        crate = f.place("crate", 0, 5)
        self.assertEqual(len(line), 5)
        line[0].take("stone")
        run(f, 2.0)
        self.assertTrue(f.items())
        run(f, 4.0)
        self.assertEqual(crate.store, {"stone": 1})
        self.assertFalse(f.items())

    def test_gaps_and_blocking(self):
        f = F.Factory()
        line = f.belt_line("belt", 0, 0, F.EAST, 3)       # nothing at the end: items stop and queue
        for _ in range(12):
            line[0].take("coal")
            run(f, 0.4)
        run(f, 5.0)
        on = sorted((p.x, s) for _, p, s in f.items())
        self.assertLessEqual(len(on), 3 * (int(1 / F.GAP) + 1))
        for p in line:
            ss = [it[1] for it in p.items]
            self.assertTrue(all(a - b >= F.GAP - 1e-6 for a, b in zip(ss, ss[1:])), ss)
        self.assertEqual(line[-1].items[0][1], 1.0)

    def test_fast_belt_is_faster(self):
        times = {}
        for kind in ("belt", "fast_belt"):
            f = F.Factory()
            line = f.belt_line(kind, 0, 0, F.NORTH, 6)
            crate = f.place("crate", 0, 6)
            line[0].take("stone")
            t = 0.0
            while not crate.store and t < 20:
                f.step(0.05)
                t += 0.05
            times[kind] = t
        self.assertLess(times["fast_belt"], times["belt"] * 0.7)

    def test_corners(self):
        f = F.Factory()
        a = f.place("belt", 0, 0, F.EAST)
        b = f.place("belt", 1, 0, F.NORTH)       # fed from its west (-x): its right
        self.assertEqual(f.shape(a), "straight")
        self.assertEqual(f.shape(b), "right")
        c = f.place("belt", 3, 1, F.WEST)
        d = f.place("belt", 2, 1, F.NORTH)       # fed from its east (+x): its left
        self.assertEqual(f.shape(d), "left")
        self.assertEqual(f.shape(c), "straight")
        self.assertEqual(F.path_point("left", 0.0), (0.5, 0.0))
        x, z = F.path_point("left", 1.0)
        self.assertAlmostEqual(x, 0.0)
        self.assertAlmostEqual(z, 0.5)
        self.assertEqual(F.path_point("right", 0.0), (-0.5, 0.0))
        f.place("crate", 2, 2)
        a.take("stone")
        run(f, 5.0)
        self.assertEqual(f.items(), [("stone", b, 1.0)])   # round the corner, and waits at b's end (nothing ahead)

    def test_remove_gives_back(self):
        f = F.Factory()
        b = f.place("belt", 0, 0)
        b.take("coal")
        self.assertEqual(f.remove(0, 0), {"coal": 1})
        self.assertIsNone(f.at(0, 0))
        self.assertIsNone(f.remove(0, 0))


class MachineTests(unittest.TestCase):
    def test_drill_furnace_crate(self):
        f = F.Factory()
        for t in [(0, 0), (1, 0), (0, 1), (1, 1)]:
            f.deposits[t] = "copper_vein"
        drill = f.place("drill", 0, 0, F.NORTH)
        f.belt_line("belt", 0, 2, F.NORTH, 2)
        furnace = f.place("furnace", 0, 4, F.NORTH)
        f.belt_line("belt", 0, 6, F.NORTH, 2)
        crate = f.place("crate", 0, 8)
        hopper = f.place("hopper", 3, 4, F.WEST)          # coal from the side
        f.place("belt", 2, 4, F.WEST)
        for _ in range(6):
            hopper.take("coal")
        run(f, 60.0)
        self.assertTrue(drill.busy or len(drill.outbox) >= F.BUFFER)
        self.assertGreater(f.made.get("copper_ore", 0), 3)
        self.assertGreaterEqual(crate.store.get("copper_bar", 0), 1, (furnace.inbox, furnace.why, crate.store))
        self.assertIn("smelt_copper", f.crafted)
        self.assertNotIn("copper_ore", crate.store)

    def test_drill_without_ore(self):
        f = F.Factory()
        d = f.place("drill", 0, 0)
        run(f, 5.0)
        self.assertFalse(d.busy)
        self.assertIn("ore", d.why)

    def test_assembler_needs_a_recipe(self):
        f = F.Factory()
        a = f.place("assembler", 0, 0, F.NORTH)
        self.assertFalse(a.wants("wheat"))
        a.recipe = "mill_flour"
        self.assertTrue(a.wants("wheat"))
        self.assertTrue(a.wants("coal"))            # what it can't use, it passes on
        a.take("coal")
        self.assertEqual(a.inbox, {})
        for _ in range(6):
            a.take("wheat")
        self.assertFalse(a.wants("wheat"))          # holds two batches
        crate = f.place("crate", 0, 2)
        run(f, 12.0)
        self.assertEqual(crate.store.get("flour"), 2)
        self.assertEqual(crate.store.get("coal"), 1)
        self.assertIn("mill_flour", F.recipes_for("assembler"))
        self.assertIn("smelt_iron", F.recipes_for("furnace"))

    def test_splitter_takes_turns(self):
        f = F.Factory()
        s = f.place("splitter", 0, 0, F.NORTH)
        crates = [f.place("crate", 0, 1), f.place("crate", 1, 0), f.place("crate", -1, 0)]
        for _ in range(9):
            s.take("stone")
            run(f, 0.1)
        self.assertEqual([c.store.get("stone", 0) for c in crates], [3, 3, 3])

    def test_save_and_load(self):
        f = F.Factory()
        f.deposits[(0, 0)] = "coal_seam"
        f.place("assembler", 0, 0, F.EAST, recipe="mill_feed")
        f.place("belt", 4, 4).take("stone")
        g = F.Factory.from_dict(f.to_dict())
        self.assertEqual(g.at(1, 1).recipe, "mill_feed")
        self.assertEqual(g.at(4, 4).items, [["stone", 0.0]])
        self.assertEqual(g.deposits, {(0, 0): "coal_seam"})

    def test_costs(self):
        for name, (label, size, cost, what) in F.PIECES.items():
            self.assertTrue(cost and label and what)
            self.assertIn(size, [(1, 1), (2, 2)])


class KitTests(unittest.TestCase):
    def test_belts(self):
        for v in F.BELTS:
            for shape in ("straight", "left", "right"):
                m = registry.build("factory/belt", v, shape=shape)
                self.assertEqual(m.meta["piece"], v)
                self.assertEqual(m.meta["speed"], F.BELTS[v])
                self.assertLess(m.meta["height"], 0.3)          # low enough to walk over
                self.assertTrue(m.meta["walkable"])
                self.assertIn("track", m.parts)
                j = m.meta["joints"][0]
                self.assertEqual(j["part"], "track")
                self.assertAlmostEqual(j["range"][1], m.meta["slat"])
                fx, fz = m.meta["footprint"]
                self.assertLess(max(fx, fz), 1.15)
        left, right = (registry.build("factory/belt", "belt", shape=s).meta["slat"] for s in ("left", "right"))
        self.assertGreater(left, 0)
        self.assertLess(right, 0)

    def test_machines(self):
        for v in F.MACHINES:
            m = registry.build("factory/machine", v)
            self.assertEqual(m.meta["piece"], v)
            w, d = F.PIECES[v][1]
            fx, fz = m.meta["footprint"]
            self.assertLess(fx, w * 1.15, v)                     # fits its tiles
            self.assertLess(fz, d * 1.2, v)
            self.assertIn("out", m.meta["sockets"])
            self.assertGreater(m.meta["sockets"]["out"]["pos"][2], 0)   # out of the front (+Z)
            self.assertEqual(m.meta["cost"], F.cost(v))
        for v, part in (("drill", "bit"), ("assembler", "gear_0"), ("splitter", "paddle")):
            m = registry.build("factory/machine", v)
            self.assertTrue(any(j["part"] == part and j.get("spin") for j in m.meta["joints"]), v)
        self.assertIn("fire", registry.build("factory/machine", "furnace").parts)
        self.assertNotIn("fire", registry.build("factory/machine", "furnace", lit=False).parts)
        self.assertIn("smelt_copper", registry.build("factory/machine", "furnace").meta["recipes"])
        self.assertEqual(set(registry.get("factory/machine").clips("assembler", 0)), {"idle", "work"})


if __name__ == "__main__":
    unittest.main()
