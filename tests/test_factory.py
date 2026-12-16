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


class MirrorBelts:
    """A belt engine in Python that keeps the items itself, for testing the engine hook."""

    def attach(self, f):
        self.f, self.store = f, {}

    def changed(self):
        live = {id(p) for p in self.f.pieces}
        self.store = {k: v for k, v in self.store.items() if k in live}

    def items(self, b):
        return self.store.setdefault(id(b), [])

    def set_items(self, b, items):
        self.store[id(b)] = [list(it) for it in items]

    def wants(self, b):
        its = self.items(b)
        return not its or its[-1][1] >= F.GAP

    def add(self, b, name, s=0.0):
        if not self.wants(b):
            return False
        self.items(b).append([name, s])
        return True

    def step(self, dt):
        for b in self.f.belt_order():
            if not b.belt:
                continue
            b._items = self.items(b)
            eng, self.f.belts = self.f.belts, None    # step it the Python way
            try:
                b._step_belt(dt)
            finally:
                self.f.belts = eng
            self.store[id(b)] = b._items


def snapshot(f):
    return ([(p.kind, p.x, p.z, [list(it) for it in p.items], dict(p.inbox), list(p.outbox), dict(p.store))
             for p in f.pieces], dict(f.made))


class EngineTests(unittest.TestCase):
    def test_an_engine_works_the_same(self):
        a, b = F.demo(3, 9), F.demo(3, 9, belts=MirrorBelts())
        for k in range(900):
            a.step(0.05)
            b.step(0.05)
            if k % 100 == 0:
                self.assertEqual(snapshot(a), snapshot(b), k)
        self.assertEqual(snapshot(a), snapshot(b))
        self.assertGreater(a.made.get("copper_bar", 0), 0)

    def test_order_and_changes(self):
        f = F.Factory(belts=MirrorBelts())
        line = f.belt_line("belt", 0, 0, F.EAST, 4)
        order = [p for p in f.belt_order() if p.belt]
        self.assertEqual(order, line[::-1])               # the front first
        line[0].take("stone")
        self.assertEqual(line[0].items, [["stone", 0.0]])
        f.place("crate", 4, 0)
        run(f, 5.0)
        self.assertEqual(f.at(4, 0).store, {"stone": 1})
        line[3].take("coal")
        self.assertEqual(f.remove(3, 0), {"coal": 1})


def shuttle(auto=True):
    """A drill at one end of a line of rail, a crate by the other."""
    f = F.Factory()
    for x in (10, 11):
        for z in (1, 2):
            f.deposits[(x, z)] = "copper_vein"
    f.place("drill", 10, 1, F.SOUTH)          # its front is the rail at z 0
    for x in range(4, 12):
        f.place("rail", x, 0)
    f.place("rail", 4, 1)                     # the line turns north at x 4
    f.place("crate", 4, 2)                    # beside the end
    return f, f.add_cart(11, 0, F.WEST, auto)


class CartTests(unittest.TestCase):
    def test_rail_shapes(self):
        f, _ = shuttle()
        self.assertEqual(f.rail_shape(f.at(7, 0)), ("straight", F.EAST % 2))
        self.assertEqual(f.rail_shape(f.at(4, 0)), ("corner", 3))     # joins east and north
        self.assertEqual(f.rail_shape(f.at(4, 1)), ("straight", 0))
        self.assertEqual(f.rail_links(4, 0), [F.NORTH, F.EAST])
        self.assertIsNone(f.add_cart(0, 0))
        self.assertIsNone(f.add_cart(11, 0))      # one's there already

    def test_path(self):
        f, c = shuttle(False)
        x, z, yaw = c.position()
        self.assertAlmostEqual(x, 11.5)
        self.assertAlmostEqual(yaw, 270.0)
        self.assertTrue(c.push())
        seen = []
        for _ in range(300):
            f.step(0.02)
            seen.append(c.position())
            if not c.moving:
                break
        self.assertFalse(c.moving)
        self.assertEqual((c.x, c.z), (4, 1))      # at the end, by the crate
        x, z, yaw = c.position()
        self.assertAlmostEqual(x, 4.5)
        self.assertAlmostEqual(z, 1.5)
        self.assertAlmostEqual(yaw % 360, 0.0, 3)
        steps = [((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 for a, b in zip(seen, seen[1:])]
        self.assertLess(max(steps), F.CART_SPEED * 0.02 * 1.05)      # smooth, through the corner too
        self.assertTrue(any(200 < p[2] < 340 for p in seen))       # it turned
        self.assertTrue(c.push())                 # back the way it came
        run(f, 6.0)
        self.assertEqual((c.x, c.z, c.moving), (11, 0, False))

    def test_shuttle(self):
        f, c = shuttle()
        run(f, 120.0, 0.05)
        crate = f.at(4, 2)
        self.assertGreaterEqual(crate.store.get("copper_ore", 0), 8)
        trips = sum(crate.store.values()) + c.load_count()
        self.assertEqual(trips, f.made.get("copper_ore", 0) + f.made.get("stone", 0) - len(f.at(10, 1).outbox))

    def test_empty_cart_goes_back(self):
        f, c = shuttle()
        c.push()
        for _ in range(200):                    # it reaches the crate's end empty
            f.step(0.05)
            if not c.moving:
                break
        self.assertEqual((c.x, c.z), (4, 1))
        self.assertFalse(c.feeders())
        run(f, 2.0)
        self.assertTrue(c.moving)               # and goes back for a load
        run(f, 6.0)
        self.assertEqual((c.x, c.z), (11, 0))
        self.assertTrue(c.feeders())

    def test_rider_waits(self):
        f, c = shuttle()
        c.rider = True
        c.load("coal", 16)                      # full, but someone's aboard
        run(f, 3.0)
        self.assertFalse(c.moving)
        c.push()
        run(f, 0.5)
        self.assertTrue(c.moving)

    def test_remove_and_save(self):
        f, c = shuttle(False)
        c.load("coal", 3)
        d = f.to_dict()
        g = F.Factory.from_dict(d)
        self.assertEqual(len(g.carts), 1)
        self.assertEqual(g.carts[0].cargo, {"coal": 3})
        self.assertEqual(f.remove(11, 0), {"coal": 3})
        self.assertFalse(f.carts)

    def test_models(self):
        for shape in ("straight", "corner"):
            m = registry.build("factory/rail", "rail", shape=shape)
            self.assertTrue(m.meta["walkable"])
            fx, fz = m.meta["footprint"]
            self.assertLess(max(fx, fz), 1.15)
        m = registry.build("factory/cart", "cart")
        self.assertIn("seat", m.meta)
        self.assertNotIn("load", m.parts)
        self.assertIn("load", registry.build("factory/cart", "cart", load=0.5).parts)
        self.assertEqual(set(registry.get("factory/cart").clips("cart", 0)), {"idle", "work"})


if __name__ == "__main__":
    unittest.main()
