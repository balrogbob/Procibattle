import json
import math
import unittest

import numpy as np

from procibattle import assembly as asm
from procibattle import landscape, nav, registry
from procibattle.mesh import Mesh, Model, box


def _socket(model, name):
    return tuple(float(v) for v in np.array(asm.socket_matrix(model, name))[:3, 3])


def _flat(size=8.0):
    m = Mesh()
    h = size / 2
    m.poly([(-h, 0.0, -h), (h, 0.0, -h), (h, 0.0, h), (-h, 0.0, h)], "stone", outward=(0.0, -1.0, 0.0))
    return m


class NavTest(unittest.TestCase):
    def test_a_floor_with_a_wall(self):
        mesh = _flat()
        mesh.merge(box(0.4, 2.5, 6.0, "stone", center=(0.0, 1.25, -1.0)))  # a wall with a way round at +z
        model = Model("yard")
        model.add("body", mesh)
        g = nav.from_model(model)
        self.assertFalse(g.is_walkable(0.0, 0.0, 0.0))  # in the wall
        self.assertFalse(g.is_walkable(0.35, 0.0, 0.0))  # within the walker's radius of it
        self.assertTrue(g.is_walkable(1.5, 0.0, 0.0))
        self.assertFalse(g.is_walkable(3.9, 0.0, 0.0))  # the edge of a drop
        route = g.path((-2.0, 0.0, -2.0), (2.0, 0.0, -2.0))
        self.assertIsNotNone(route)
        self.assertGreater(max(p[2] for p in route), 2.0)  # round the end of the wall
        for a, b in zip(route, route[1:]):  # straight legs never cross the wall
            for t in np.linspace(0.0, 1.0, 20):
                x, z = a[0] + (b[0] - a[0]) * t, a[2] + (b[2] - a[2]) * t
                self.assertFalse(abs(x) < 0.2 and -4.0 < z < 2.0, (a, b))
        self.assertEqual(len({r for r in g.regions() if r >= 0}), 1)

    def test_steps_join_and_tables_do_not(self):
        mesh = _flat()
        for k in range(4):  # a flight up toward -z, 0.25 a step
            y = 0.25 * (k + 1)
            mesh.merge(box(1.6, y, 0.5, "stone", center=(-2.0, y / 2, -0.25 - 0.5 * k)))
        mesh.merge(box(1.6, 1.0, 1.6, "stone", center=(-2.0, 0.5, -2.8)))  # the landing
        mesh.merge(box(1.2, 0.8, 1.2, "wood", center=(2.0, 0.4, 2.0)))  # a table: too high a step
        model = Model("steps")
        model.add("body", mesh)
        g = nav.from_model(model)
        top = g.nearest(-2.0, 1.0, -3.0)
        self.assertAlmostEqual(float(g.node_y[top]), 1.0, 2)
        self.assertIsNotNone(g.path((2.0, 0.0, -1.0), (-2.0, 1.0, -3.0)))
        table = g.node_at(2.0, 0.8, 2.0, walkable=False)
        self.assertIsNotNone(table)
        reg = g.regions()
        self.assertNotEqual(reg[table], reg[top])
        self.assertAlmostEqual(g.height_at(-2.0, -1.2, 1.0), 0.75, 2)

    def test_rooms_reach_their_spots(self):
        for variant in registry.get("interior/room").variants:
            for seed in range(2):
                with self.subTest(variant=variant, seed=seed):
                    m = registry.build("interior/room", variant, seed)
                    g = nav.from_model(m)
                    reg = g.regions()
                    spots = m.meta["spots"]
                    door = g.nearest(*spots["door"][:3])
                    self.assertIsNotNone(door)
                    main = reg[door]
                    self.assertEqual(main, np.bincount(reg[reg >= 0]).argmax())  # the door opens on the main floor
                    for key in ("keeper", "hearth"):
                        if spots.get(key):
                            n = g.nearest(*spots[key][:3], radius=1.5)
                            self.assertIsNotNone(n, key)
                            self.assertEqual(reg[n], main, key)
                    for s in spots["work"]:
                        n = g.nearest(*s[:3], radius=1.5)
                        self.assertTrue(n is not None and reg[n] == main, s)

    def test_entrances_lead_down(self):
        for variant in registry.get("interior/entrance").variants:
            with self.subTest(variant=variant):
                m = registry.build("interior/entrance", variant, 0)
                g = nav.from_model(m)
                route = g.path(_socket(m, "mouth"), _socket(m, "inside"))
                self.assertIsNotNone(route)
                self.assertLess(route[-1][1], route[0][1] - 1.0)

    def test_dungeon_start_to_exit(self):
        for variant in ("crypt", "cave"):
            with self.subTest(variant=variant):
                m = registry.build("dungeon/dungeon", variant, 1, size=20)
                g = nav.from_model(m)
                self.assertIsNotNone(g.path(_socket(m, "start"), _socket(m, "exit")))
                rooms = [k for k in asm.sockets(m) if k.startswith("room_")]
                for a, b in zip(rooms, rooms[1:]):
                    self.assertIsNotNone(g.path(_socket(m, a), _socket(m, b)), (a, b))

    def test_dungeon_wall_tops_are_not_floor(self):
        for variant in ("crypt", "cave"):
            with self.subTest(variant=variant):
                m = registry.build("dungeon/dungeon", variant, 3, size=22)
                self.assertIn("caps", m.meta["not_floor"])
                g = nav.from_model(m)
                y = np.asarray(g.node_y)
                self.assertEqual(int((g.walk & (y > 2.0)).sum()), 0)  # nobody stands on the rock
                bare = nav.from_model(m, skip=["caps"])
                self.assertEqual(int(g.walk.sum()), int(bare.walk.sum()))

    def test_not_floor_still_blocks(self):
        model = Model("shelf")
        model.add("body", _flat())
        model.add("lid", box(2.0, 0.1, 2.0, "stone", center=(0.0, 1.0, 0.0)))  # a low roof
        model.meta["not_floor"] = ["lid"]
        g = nav.from_model(model)
        self.assertFalse(g.is_walkable(0.0, 0.0, 0.0))  # under it: no headroom
        self.assertTrue(all(float(g.node_y[k]) < 0.5 for k in range(len(g.node_y))))  # and not on it

    def test_landscape_slopes(self):
        land = landscape.generate("mountains", 0, size=24)
        g = nav.from_model(land.model(chunks=1, water=False), cell=1.0)
        share = float(g.walk.mean())
        self.assertGreater(share, 0.1)
        self.assertLess(share, 0.98)  # some of a mountain is too steep

    def test_to_dict_and_pictures(self):
        g = nav.for_asset("interior/room", "cottage", 0)
        d = json.loads(json.dumps(g.to_dict()))
        self.assertEqual(d["format"], "procibattle.nav/1")
        self.assertEqual(d["size"], list(g.size))
        self.assertEqual(len(d["regions"]), len(d["layers"]))
        for layer in d["layers"]:
            self.assertEqual(len(layer["height"]), g.size[1])
            self.assertEqual(len(layer["walk"][0]), g.size[0])
        img = g.image(2)
        self.assertEqual(img.shape[:2], (g.size[1] * 2, g.size[0] * 2))
        text = g.ascii()
        self.assertEqual(len(text.splitlines()), g.size[1])
        self.assertIn(".", text)

    def test_doors_are_left_out(self):
        m = registry.build("interior/room", "cottage", 0, cutaway="none")
        door = _socket(m, "door")
        g = nav.from_model(m)
        self.assertIsNotNone(g.path(door, (0.0, 0.0, 0.0)))
        shut = nav.from_model(m, skip_joints=False)
        self.assertLessEqual(int(shut.walk.sum()), int(g.walk.sum()))
        self.assertTrue(math.isfinite(g.height_at(0.0, 0.0)))


if __name__ == "__main__":
    unittest.main()
