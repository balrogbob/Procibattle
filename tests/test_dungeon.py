import json
import os
import subprocess
import sys
import tempfile
import unittest

from procibattle import atlas, dungeon, dungeontex, registry, texgen
from procibattle.kits import dungeon as kit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class LayoutTests(unittest.TestCase):
    def test_every_variant_is_connected_and_furnished(self):
        for variant in dungeon.VARIANTS:
            for seed in range(3):
                d = dungeon.generate(variant, seed, 28)
                walk = {c for c in d.open_cells() if d.walkable(*c)}
                self.assertTrue(d.rooms, (variant, seed))
                # every walkable cell can be reached from the stairs, around the blocking props
                self.assertEqual(d.reachable(d.start, d.blocked()), walk - d.blocked(), (variant, seed))
                self.assertIn(d.exit, walk)
                kinds = {f["kind"] for f in d.features}
                self.assertTrue({"stairs_up", "stairs_down"} <= kinds)
                for y in (0, d.height - 1):  # the border stays rock
                    self.assertEqual(set(d.grid[y]), {dungeon.SOLID})

    def test_doors_sit_between_a_room_and_a_corridor(self):
        for variant in dungeon.DOOR_KINDS:
            d = dungeon.generate(variant, 1, 32)
            self.assertTrue(d.doors, variant)
            blocked = d.blocked()
            for door in d.doors:
                x, y = door["cell"]
                dx, dy = dungeon.DIRS[door["dir"]]
                self.assertEqual(d.region[y][x], -1)  # the corridor's cell, the door on its side toward the room
                self.assertTrue(d.walkable(x, y))
                self.assertEqual(d.region[y + dy][x + dx], door["room"])
                self.assertNotIn((x, y), blocked)
                self.assertNotIn((x + dx, y + dy), blocked)
                self.assertIn(door["kind"], kit.DOORS)

    def test_deterministic_and_seed_dependent(self):
        a = dungeon.generate("crypt", 5, 24).to_dict()
        self.assertEqual(a, dungeon.generate("crypt", 5, 24).to_dict())
        self.assertNotEqual(a["grid"], dungeon.generate("crypt", 6, 24).to_dict()["grid"])
        json.dumps(a)  # plain data
        self.assertEqual(a["format"], "procibattle.dungeon/1")

    def test_ascii_marks(self):
        d = dungeon.generate("dungeon", 2, 24)
        rows = d.ascii().split("\n")
        self.assertEqual((len(rows), len(rows[0])), (24, 24))
        text = d.ascii()
        self.assertIn("<", text)
        self.assertIn(">", text)
        self.assertIn("+", text)

    def test_single_rooms(self):
        for theme in dungeon.ROOM_FEATURES:
            d = dungeon.single_room(theme, 5, 4, 1)
            self.assertEqual(len(d.rooms), 1)
            self.assertEqual((d.width, d.height), (7, 7))
            self.assertTrue(all(f["room"] == 0 for f in d.features), theme)
        with self.assertRaises(ValueError):
            dungeon.single_room("ballroom")
        with self.assertRaises(ValueError):
            dungeon.generate("castle")

    def test_mines_have_rails_and_caves_have_water(self):
        kinds = [f["kind"] for s in range(3) for f in dungeon.generate("mine", s, 28).features]
        self.assertIn("rails", kinds)
        self.assertIn("support", kinds)
        cells = "".join(dungeon.generate("cave", s, 32).ascii() for s in range(3))
        self.assertIn(dungeon.WATER, cells)


class AtlasTests(unittest.TestCase):
    def test_every_slot_is_painted(self):
        lay = atlas.layout("dungeon")
        tiles = texgen.layout_tiles(layout="dungeon", tile=32)  # raises on a slot without a painter
        self.assertEqual(set(tiles), set(lay.slots))
        for name in lay.slots:
            self.assertIn(name, lay.colours)
        for name in dungeontex.PAINTERS:  # every new painter is used by the layout
            self.assertIn(name, lay.slots)

    def test_cutouts_have_holes(self):
        img = texgen.atlas_image(layout="dungeon", tile=32)
        lay = atlas.layout("dungeon")
        self.assertEqual(img.shape[2], 4)
        h, w = img.shape[:2]
        for name in lay.cutout:
            u0, v0, u1, v1 = atlas.tile_rect(name, "dungeon")
            alpha = img[round(v0 * h):round(v1 * h), round(u0 * w):round(u1 * w), 3]
            self.assertTrue((alpha == 0).any() and (alpha == 255).any(), name)


class KitTests(unittest.TestCase):
    def test_wall_props_hang_on_the_wall(self):
        for name in kit.PROPS:
            lo, hi = kit.prop(name, 0).world_mesh().bounds()
            self.assertGreaterEqual(lo[1], -0.6, name)  # spikes wait under the floor
            if kit.PROP_CLASS[name] == "wall":
                self.assertGreaterEqual(lo[2], -1e-6, name)
                self.assertGreater(hi[1], 1.5, name)

    def test_dungeon_prefab(self):
        m = registry.build("dungeon/dungeon", "dungeon", 3, size=24)
        lay = m.meta["map"]
        self.assertEqual(lay["width"], 24)
        socks = m.meta["sockets"]
        self.assertIn("start", socks)
        self.assertIn("exit", socks)
        self.assertTrue(any(k.startswith("room_") for k in socks))
        self.assertTrue(any(i["model"].startswith("door_") for i in m.meta["instances"]))
        # centred: the map spans -size .. +size metres
        lo, hi = m.world_mesh().bounds()
        self.assertGreaterEqual(lo[0], -24.0 - 1e-6)
        self.assertLessEqual(hi[0], 24.0 + 1e-6)
        # one floor tile per open cell that is not a stairwell or sunk
        floors = len(m.parts["floors"].mesh.tris) // 2
        d = dungeon.generate("dungeon", 3, 24)
        stairwells = sum(f["kind"] == "stairs_down" for f in d.features)
        flat = sum(1 for c in d.open_cells() if d.at(*c) == dungeon.FLOOR) - stairwells
        self.assertEqual(floors, flat)
        # sockets move with their parts: the start socket sits on the start cell of the centred map
        world = m.world_matrix(socks["start"]["part"])
        pos = [sum(world[r][c] * v for c, v in enumerate([*socks["start"]["pos"], 1.0])) for r in range(3)]
        sx, sz = d.world(*d.start)
        self.assertAlmostEqual(pos[0], sx - 24.0, places=4)
        self.assertAlmostEqual(pos[2], sz - 24.0, places=4)

    def test_cutaway(self):
        def wall_top(cutaway):
            m = registry.build("dungeon/room", "guard", 0, cutaway=cutaway)
            return max(p[1] for t in m.parts["walls"].mesh.tris for p in t[:3])
        # within 1 cm: overlapping wall tops are lifted 3 mm apart (audit.resolve), twice where
        # three meet
        self.assertAlmostEqual(wall_top("low"), kit.CUT_H, delta=0.01)
        guard = dungeon.single_room("guard").variant
        self.assertAlmostEqual(wall_top("none"), kit.STYLES[guard]["height"], delta=0.01)
        # front: the north and west walls stay up, the south and east come down
        m = registry.build("dungeon/room", "guard", 0, width=6, depth=5, cutaway="front")
        north, south = 1 * kit.C, 6 * kit.C  # the room's cells are 1..6 down from the map's north edge

        def faces(z, nz):  # wall faces on the line z, facing nz, reaching above the cut (not the
            # ends of the corridor's walls, which meet the room's wall there and keep their height)
            return [t for t in m.parts["walls"].mesh.tris if max(p[1] for p in t[:3]) > kit.CUT_H + 0.01
                    and all(abs(p[2] - z) < 1e-6 for p in t[:3]) and kit._tri_normal(t)[2] * nz > 0.9
                    and max(p[0] for p in t[:3]) - min(p[0] for p in t[:3]) > kit.THICK + 0.01]
        self.assertTrue(faces(north, 1))
        self.assertFalse(faces(south, -1))

    def test_every_style_and_cutaway_builds(self):
        for variant in dungeon.VARIANTS:
            for cut in kit.CUTAWAYS:
                m = registry.build("dungeon/dungeon", variant, 1, size=16, cutaway=cut, caps=cut != "low")
                self.assertGreater(m.triangle_count(), 500, (variant, cut))

    def test_seed_changes_parts(self):
        a = registry.build("dungeon/prop", "bookshelf", 0).world_mesh().tris
        b = registry.build("dungeon/prop", "bookshelf", 1).world_mesh().tris
        self.assertNotEqual(a, b)

    def test_clips_move(self):
        for aid, variant in (("dungeon/door", "portcullis"), ("dungeon/door", "wood"), ("dungeon/prop", "chest"),
                             ("dungeon/prop", "spikes")):
            clips = registry.get(aid).clips(variant, 0)
            frames = [f.world_mesh().bounds() for f in list(clips.values())[1]["models"]]
            self.assertNotEqual(frames[0], frames[len(frames) // 2], (aid, variant))
        clips = registry.get("dungeon/room").clips("prison", 0, width=4, depth=4)
        self.assertEqual(len(clips["open"]["models"]), 8)


class CliTests(unittest.TestCase):
    def test_dungeon_command(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run([sys.executable, "-m", "procibattle", "dungeon", "--variants", "crypt,mine", "--seeds", "0-1",
                            "--size", "20", "--out", out], check=True, cwd=ROOT, capture_output=True)
            files = sorted(os.listdir(os.path.join(out, "dungeons")))
            self.assertEqual(len(files), 8)
            with open(os.path.join(out, "dungeons", "crypt_0.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f)["variant"], "crypt")


if __name__ == "__main__":
    unittest.main()


def test_a_lever_keeps_out_of_its_wall():
    """It's on a wall behind it (z 0): from up to down, its knob goes round on this side of that."""
    import math
    m = registry.build("dungeon/prop", "lever", 0)
    (joint,), arm = m.meta["joints"], m.world_matrix("arm")
    lo, hi = joint["range"]
    ys = []
    for k in range(9):
        a = lo + (hi - lo) * k / 8
        y, z = 0.47 * math.cos(a), 0.47 * math.sin(a)
        ys.append(sum(arm[1][i] * v for i, v in enumerate((0.0, y, z, 1.0))))
        assert sum(arm[2][i] * v for i, v in enumerate((0.0, y, z, 1.0))) > 0.1
    assert ys[0] > 1.6 and ys[-1] < 0.9
