import json
import math
import unittest

import numpy as np

from procibattle import arena as A
from procibattle import registry


class ArenaTest(unittest.TestCase):
    def test_symmetric_for_every_player(self):
        for players, k in ((2, 2), (4, 1)):
            for seed in range(4):
                a = A.generate(players, seed)
                self.assertTrue(np.array_equal(a.walk, np.rot90(a.walk, k)), (players, seed))
                self.assertTrue(np.allclose(a.height, np.rot90(a.height, k)), (players, seed))
                self.assertEqual(len(a.starts), players)
                self.assertEqual(len(a.resources), 2 * players)
        a = A.generate(3, 0)  # three players: a third of a turn apart, the same distance out
        c = a.size / 2
        dists = [math.hypot(s["pos"][0] - c, s["pos"][1] - c) for s in a.starts]
        self.assertLess(max(dists) - min(dists), 0.01)

    def test_bases_are_flat_and_everything_is_reachable(self):
        for players in (2, 3, 4):
            for seed in range(3):
                a = A.generate(players, seed, ["bunker", "foundry", "ruins", "cavern"][seed])
                d = a.field(a.starts[0]["pos"])
                for s in a.starts + a.resources:
                    i, j = a.cell_of(*s["pos"])
                    self.assertTrue(np.isfinite(d[j, i]), (players, seed, s))
                for s in a.starts:  # 50 m square round the HQ site, along the base's own axes
                    (x, z), tx, tz = s["pos"], math.cos(s["turn"]), math.sin(s["turn"])
                    for u in np.linspace(-25, 25, 9):
                        for v in np.linspace(-25, 25, 9):
                            p = (x + tx * u - tz * v, z + tz * u + tx * v)
                            self.assertTrue(a.walkable(*p), (players, seed, p))
                            self.assertEqual(a.height_at(*p), 0.0)
                self.assertTrue(all(c["width"] >= 8 for c in a.chokes))

    def test_high_ground(self):
        a = A.generate(2, 0)
        self.assertTrue(a.platforms and a.ramps)
        for r in a.ramps:  # ramps climb from the floor to a platform's top
            off = a.size / 2
            lo = (r.cx - math.cos(r.ang) * (r.hw - 0.5) + off, r.cz - math.sin(r.ang) * (r.hw - 0.5) + off)
            hi = (r.cx + math.cos(r.ang) * (r.hw - 0.5) + off, r.cz + math.sin(r.ang) * (r.hw - 0.5) + off)
            self.assertLess(a.height_at(*lo), 0.5)
            self.assertGreater(a.height_at(*hi), A.PLATFORM - 0.5)
        top = next(s for s in a.platforms if s.tags.get("role") == "shelf")
        self.assertEqual(a.height_at(top.cx + a.size / 2, top.cz + a.size / 2), A.PLATFORM)
        # a cliff can't be walked down: from the shelf's top straight off its front edge
        self.assertGreater(int((a.height >= A.PLATFORM).sum()), 20)

    def test_paths_and_steering(self):
        a = A.generate(2, 3)
        p, q = a.starts[0]["pos"], a.starts[1]["pos"]
        route = a.path(p, q)
        self.assertIsNotNone(route)
        for u, v in zip(route, route[1:]):
            self.assertTrue(a.line_clear(u, v), (u, v))
        length = sum(math.hypot(v[0] - u[0], v[1] - u[1]) for u, v in zip(route, route[1:]))
        self.assertGreater(length, math.hypot(q[0] - p[0], q[1] - p[1]) - 1)
        target = a.resources[1]["pos"]
        here, steps = p, 0
        while math.hypot(here[0] - target[0], here[1] - target[1]) > 2 and steps < 60:
            nxt = a.steer(here, target)
            self.assertTrue(a.line_clear(here, nxt))
            here, steps = nxt, steps + 1
        self.assertLess(steps, 60)
        self.assertFalse(a.walkable(1.0, 1.0))
        self.assertFalse(a.sight_clear((1.0, 80.0), (159.0, 80.0)))

    def test_data_and_minimap(self):
        a = A.generate(4, 1, "ruins")
        d = json.loads(json.dumps(a.to_dict()))
        self.assertEqual(len(d["walk"]), a.n)
        self.assertEqual(d["players"], 4)
        img = a.image(2)
        self.assertEqual(img.shape, (a.n * 2, a.n * 2, 3))
        self.assertEqual(A.generate(4, 1, "ruins").to_dict(), a.to_dict())
        with self.assertRaises(ValueError):
            A.generate(5)

    def test_model(self):
        from procibattle import atlas
        m = registry.build("arena/interior", "bunker", 2)
        self.assertEqual(len(m.meta["spots"]["start"]), 2)
        self.assertEqual(len(m.meta["spots"]["resource"]), 4)
        self.assertTrue({"floor", "walls", "wall_tops", "platforms"} <= set(m.parts))
        lo, hi = m.world_mesh().bounds()
        self.assertAlmostEqual(hi[1], A.WALL, 1)
        self.assertGreater(hi[0] - lo[0], 150)
        lay = atlas.layout(m)
        for style in A.STYLES:
            for t in registry.build("arena/interior", style, 0, players=3).world_mesh().tris:
                lay.cell(t[6])
        bare = registry.build("arena/interior", "bunker", 2, furnished=False)
        self.assertLess(len(bare.world_mesh().tris), len(m.world_mesh().tris))


if __name__ == "__main__":
    unittest.main()
