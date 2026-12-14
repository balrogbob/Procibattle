import os
import tempfile
import unittest

from procibattle import assembly as asm
from procibattle import atlas, registry
from procibattle.kits import interiors as kit
from procibattle.mesh import Model, export_glb


def _rect_hits(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _under(tris, x, z, y0, y1):
    """Triangles that cross the vertical segment at (x, z) between y0 and y1."""
    hits = []
    for t in tris:
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t[:3]
        det = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        if abs(det) < 1e-9:
            continue  # on edge from above: a wall
        l1 = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / det
        l2 = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / det
        l3 = 1.0 - l1 - l2
        if min(l1, l2, l3) < -1e-9:
            continue
        y = l1 * ay + l2 * by + l3 * cy
        if y0 < y < y1:
            hits.append((y, t[6]))
    return hits


class PieceTests(unittest.TestCase):
    def test_every_asset_builds_in_the_dungeon_atlas(self):
        slots = set(atlas.layout("dungeon").slots)
        for a in registry.assets("interior"):
            for v in a.variants:
                m = a.build(v, 0)
                self.assertEqual(m.meta["atlas"], "dungeon", (a.id, v))
                used = {t[6] for t in m.world_mesh().tris}
                self.assertTrue(used, (a.id, v))
                self.assertLessEqual(used, slots, (a.id, v))

    def test_walls_fill_the_cell_and_open(self):
        for style in kit.WALLS:
            for opening in kit.OPENINGS:
                m = kit.wall_asset(style, 0, opening=opening)
                lo, hi = m.world_mesh().bounds()
                self.assertAlmostEqual(lo[0], -1.0, 2)
                self.assertAlmostEqual(hi[0], 1.0, 2)
                self.assertAlmostEqual(hi[1], kit.HEIGHT, 1)
                self.assertGreaterEqual(lo[2], -kit.THICK - 0.1)
                # the middle of the wall at head height is open for a door or arch only
                body = m.parts["body"].mesh.tris
                hit = _under([t for t in body if abs(t[0][2] - t[1][2]) + abs(t[1][2] - t[2][2]) < 1e-6
                              and abs(t[0][2]) < 1e-6], 0.0, 0.0, -1.0, 1.0)  # faces on z = 0, looked at along z
                self.assertFalse(hit)
                self.assertEqual("leaf" in m.parts, opening == "door", (style, opening))
        clips = registry.get("interior/wall").clips("plaster", 0, opening="door")
        frames = [f.world_mesh().bounds() for f in clips["open"]["models"]]
        self.assertNotEqual(frames[0], frames[4])

    def test_furniture_stands_on_the_floor(self):
        for name in kit.FURNITURE:
            lo, hi = kit.furniture(name, 0).world_mesh().bounds()
            if kit.FURN_CLASS[name] == "ceiling":
                self.assertAlmostEqual(hi[1], kit.HEIGHT, 2)
                continue
            self.assertGreaterEqual(lo[1], -0.02, name)
            self.assertLess(lo[1], 0.05, name)
            if kit.FURN_CLASS[name] == "wall":
                self.assertGreaterEqual(lo[2], -1e-6, name)
        for v in kit.FIREPLACES:
            m = kit.fireplace(v, 0)
            self.assertIn("light", m.meta["sockets"])
            self.assertGreaterEqual(m.world_mesh().bounds()[0][2], -1e-6)

    def test_stairs_reach_the_storey(self):
        for v in kit.STAIRS:
            m = kit.stairs(v, 0, height=3.0)
            top = m.meta["sockets"]["top"]["pos"][1]
            self.assertAlmostEqual(abs(top), 3.0, 3)
            lo, hi = m.world_mesh().bounds()
            if v == "down":
                self.assertLessEqual(lo[1], -3.0)
            else:
                self.assertGreater(hi[1], 3.0)


class RoomTests(unittest.TestCase):
    def test_rooms_are_furnished_without_overlaps(self):
        for v in kit.ROOM_TYPES:
            for seed in range(2):
                m = kit.room(v, seed)
                w, d = m.meta["size"]
                inst = m.meta["instances"]
                self.assertGreater(len(inst), 4, v)
                rects = []
                for i in inst:
                    name = i["name"]
                    if name.startswith(("rug", "chandelier")):
                        continue
                    sub = Model(name, {})
                    for pn, p in m.parts.items():
                        if pn == name or pn.startswith(name + "/"):
                            sub.parts[pn] = p
                    lo, hi = sub.world_mesh().bounds()
                    self.assertGreaterEqual(lo[0], -w / 2 - 0.05, (v, name))
                    self.assertLessEqual(hi[0], w / 2 + 0.05, (v, name))
                    self.assertGreaterEqual(lo[2], -d / 2 - 0.05, (v, name))
                    self.assertLessEqual(hi[2], d / 2 + 0.05, (v, name))
                    rects.append((name, (lo[0] + 0.02, lo[2] + 0.02, hi[0] - 0.02, hi[2] - 0.02)))
                # the doorway is clear
                dx = m.meta["sockets"]["door"]["pos"][0]
                for name, r in rects:
                    self.assertFalse(_rect_hits(r, (dx - 0.5, d / 2 - 1.2, dx + 0.5, d / 2)), (v, name))
                # floor things don't stand in one another (seats tuck under their own table)
                solid = [(n, r) for n, r in rects if not n.startswith(("stool", "chair", "bench", "candles"))]
                for i, (na, a) in enumerate(solid):
                    for nb, b in solid[i + 1:]:
                        self.assertFalse(_rect_hits(a, b), (v, seed, na, nb))

    def test_spots(self):
        spots = {v: kit.room(v, 0).meta["spots"] for v in kit.ROOM_TYPES}
        for v in ("tavern", "shop", "chapel"):
            self.assertIn("keeper", spots[v], v)
        self.assertGreaterEqual(len(spots["tavern"]["seats"]), 6)
        self.assertGreaterEqual(len(spots["chapel"]["seats"]), 12)
        self.assertTrue(spots["bedroom"]["beds"])
        self.assertTrue(spots["smithy"]["work"])
        self.assertIn("hearth", spots["cottage"])
        for v, s in spots.items():
            w, d = kit.ROOMS[v]["size"]
            for seat in s["seats"]:
                self.assertLess(abs(seat[0]), w * kit.C / 2, v)
                self.assertLess(abs(seat[2]), d * kit.C / 2, v)

    def test_cutaway_and_ceiling(self):
        closed = kit.room("cottage", 0, cutaway="none")
        cut = kit.room("cottage", 0, cutaway="front")
        self.assertIn("ceiling", closed.parts)
        self.assertNotIn("ceiling", cut.parts)
        self.assertIn("door", closed.parts)
        self.assertNotIn("door", cut.parts)  # the doorway of a cut-down wall is just a gap

        def top(m, z):  # the height of the south (z > 0) or north wall, away from the corners
            return max(p[1] for t in m.parts["walls"].mesh.tris for p in t[:3]
                       if all(p[2] * z > 2.0 and abs(p[0]) < 3.0 for p in t[:3]))
        self.assertAlmostEqual(top(cut, 1), kit.CUT_H, 3)
        self.assertAlmostEqual(top(cut, -1), kit.HEIGHT, 3)
        # the door opens
        clips = registry.get("interior/room").clips("cottage", 0, cutaway="none")
        frames = [f.world_matrix("door") for f in clips["open"]["models"]]
        self.assertNotEqual(frames[0], frames[4])

    def test_size_params(self):
        m = kit.room("tavern", 1, width=7, depth=5)
        self.assertEqual(m.meta["size"], [14.0, 10.0])
        self.assertTrue(asm.colliders(m))

    def test_glb(self):
        with tempfile.TemporaryDirectory() as tmp:
            for m in (kit.room("tavern", 0, cutaway="none"), kit.entrance("crypt", 0)):
                path = os.path.join(tmp, m.name + ".glb")
                export_glb(m, path)
                self.assertGreater(os.path.getsize(path), 10000)


class EntranceTests(unittest.TestCase):
    def test_the_way_down_is_clear(self):
        for v in kit.ENTRANCE_TYPES:
            m = kit.entrance(v, 0)
            socks = m.meta["sockets"]
            depth = m.meta["depth"]
            self.assertAlmostEqual(socks["inside"]["pos"][1], -depth, 4)
            self.assertAlmostEqual(socks["mouth"]["pos"][1], 0.0, 4)
            path = m.meta["path"]
            ys = [p[1] for p in path]
            zs = [p[2] for p in path]
            self.assertEqual(ys, sorted(ys, reverse=True), v)
            self.assertEqual(zs, sorted(zs, reverse=True), v)
            # walk the centre line down the flight: a floor under foot, nothing at head height
            sub = Model("open", {})
            sub.parts = {k: part for k, part in m.parts.items() if k not in ("hatch", "gate", "grate")}
            tris = sub.world_mesh().tris
            rise, run = kit.ENTRANCES[v]["step"]
            (_, y0, z0), (_, yb, zb), (_, _, zend) = path[1], path[2], path[3]
            z = z0 - 0.05
            while z > zend + 0.05:
                line = y0 + (yb - y0) * min((z0 - z) / (z0 - zb), 1.0)
                for x in (-0.3, 0.0, 0.3):
                    self.assertTrue(_under(tris, x, z, line - rise - 0.01, line + 0.05), (v, x, z))
                    self.assertFalse(_under(tris, x, z, line + 0.1, line + 1.8), (v, x, z))
                z -= 0.2
            # and the way in from the mouth is open
            self.assertFalse(_under(tris, 0.0, path[0][2], 0.35, 2.0), v)  # a doorstep is fine

    def test_inside_lines_up_with_a_dungeon_start(self):
        m = kit.entrance("cave", 0)
        frame = asm.socket_matrix(m, "inside")
        self.assertAlmostEqual(frame[1][3], -m.meta["depth"], 4)


if __name__ == "__main__":
    unittest.main()
