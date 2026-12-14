import unittest

import numpy as np

from procibattle import assembly as asm
from procibattle import atlas, nav, registry, sportstex, texgen
from procibattle.mesh import Mesh
from procibattle.kits import sports as S

FIELD, POOL = "sports/field", "sports/pool"
LAY = atlas.layout("sports")


def mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


def rows_reached(st):
    """Which rows of a stand (on a ground slab) can be walked to from the
    ground in front of it."""
    g = Mesh()
    S._rect(g, -20.0, -st.meta["depth"] - 4.0, 20.0, 8.0, 0.0, "concrete")
    st.add("ground", g)
    grid = nav.from_model(st)
    lab = grid.regions()
    home = lab[grid.nearest(0.0, 0.0, 5.0)]
    zs = grid.origin[1] + (grid.node_iz + 0.5) * grid.cell
    out = []
    for k in range(st.meta["rows"]):
        y = st.meta["base"] + (k + 1) * st.meta["rise"]
        on = (np.abs(grid.node_y - y) < 0.1) & (zs < -k * st.meta["tread"]) & (zs > -(k + 1) * st.meta["tread"])
        out.append(bool(np.any(on & (lab == home))))
    return out


class AtlasTest(unittest.TestCase):
    def test_layout(self):
        self.assertLessEqual(len(LAY.slots), 128)
        own = LAY.slots[LAY.slots.index("turf"):]
        self.assertEqual(set(own), set(sportstex.PAINTERS))
        tiles = texgen.layout_tiles("sports", tile=32)
        self.assertEqual(set(tiles), set(LAY.slots))
        for name in ("crowd", "net_white", "yard_numbers"):
            self.assertIn(name, LAY.cutout)
            self.assertEqual(tiles[name].shape[-1], 4)


class FieldTest(unittest.TestCase):
    def test_every_field_and_size(self):
        for v in S.FIELDS:
            for size in S.SIZES:
                m = registry.build(FIELD, v, 0, size=size)
                self.assertLessEqual(mats(m), set(LAY.slots), (v, size))
                self.assertEqual(m.meta["size"], size)
                x0, z0, x1, z1 = m.meta["extent"]
                self.assertTrue(x1 - x0 > 30 and z1 - z0 > 30, (v, size))
                self.assertIn("ground", m.parts)
                self.assertTrue(asm.colliders(m))
        with self.assertRaises(ValueError):
            registry.build(FIELD, "soccer", 0, size="olympic")

    def test_markings_and_goals(self):
        def names(m):
            return set(m.parts)

        fb = registry.build(FIELD, "american_football", 1)
        self.assertTrue({"goal_posts_e", "goal_posts_w", "lines", "pitch"} <= names(fb))
        sc = registry.build(FIELD, "soccer", 1, size="major_league")
        self.assertTrue({"goal_e", "goal_w", "corner_flag_en", "stand_s", "upper_n", "roof_s", "ad_boards",
                         "big_screen_1", "name_board"} <= names(sc))
        # the school's field: a track round football, soccer goals under the goal posts
        sf = registry.build(FIELD, "school_field", 1)
        self.assertTrue({"track", "track_lines", "infield", "goal_posts_e", "goal_e", "soccer_lines", "long_jump",
                         "high_jump", "stand_s", "stand_n", "press_box", "scoreboard", "fence"} <= names(sf))
        ge, pe = sf.world_matrix("goal_e"), sf.world_matrix("goal_posts_e")
        self.assertAlmostEqual(ge[0][3], pe[0][3], 3)
        self.assertAlmostEqual(ge[2][3], pe[2][3], 3)
        bb = registry.build(FIELD, "baseball", 1, size="small_league")
        self.assertTrue({"mound", "first_base", "second_base", "third_base", "foul_pole_l", "dugout_1b",
                         "stand_home"} <= names(bb))
        tn = registry.build(FIELD, "tennis", 0)
        self.assertTrue({"net_1", "net_2", "umpire_chair", "court_fence"} <= names(tn))
        for v in ("volleyball", "basketball"):
            self.assertTrue(any(k.startswith(("net", "hoop")) for k in names(registry.build(FIELD, v, 0))))

    def test_indoor_and_crowd(self):
        rink = registry.build(FIELD, "hockey", 0)
        self.assertFalse(rink.meta["indoor"])
        self.assertNotIn("roof", rink.parts)
        arena = registry.build(FIELD, "hockey", 0, size="small_league")
        self.assertTrue(arena.meta["indoor"])
        self.assertTrue({"hall", "roof", "boards", "ice"} <= set(arena.parts))
        out = registry.build(FIELD, "basketball", 0, size="major_league", cover="outdoor")
        self.assertNotIn("roof", out.parts)
        self.assertIn("roof", registry.build(FIELD, "tennis", 0, cover="indoor").parts)
        empty = registry.build(FIELD, "soccer", 2, size="small_league")
        full = registry.build(FIELD, "soccer", 2, size="small_league", crowd=0.8)
        self.assertNotIn("crowd", mats(empty))
        self.assertIn("crowd", mats(full))

    def test_repeatable(self):
        a = registry.build(FIELD, "baseball", 4, size="school")
        b = registry.build(FIELD, "baseball", 4, size="school")
        self.assertEqual(a.triangle_count(), b.triangle_count())
        self.assertEqual(a.meta["extent"], b.meta["extent"])

    def test_stands_are_walkable(self):
        for kw in (dict(bleacher=True, tread=0.75), dict(base=0.4), dict(base=1.0)):
            st = S.stand(24.0, 6, **kw)
            self.assertEqual(rows_reached(st), [True] * 6, kw)

    def test_court_walkable(self):
        m = registry.build(FIELD, "basketball", 0)
        grid = nav.from_model(m)
        self.assertIsNotNone(grid.path((-10.0, 0.0, -4.0), (10.0, 0.0, 4.0)))


class PoolTest(unittest.TestCase):
    def test_pools(self):
        for v in S.POOLS:
            m = registry.build(POOL, v, 0)
            self.assertLessEqual(mats(m), set(LAY.slots), v)
            water = m.meta["water"]
            self.assertEqual(len(water), 2 if v.startswith("public") else 1)
            for w in water:
                self.assertLess(w["floor"], w["surface"])
                self.assertLess(w["surface"], 0.0)
                self.assertIn(w["part"], m.parts)
            self.assertEqual("roof" in m.parts, v.endswith("indoor"))
        school = registry.build(POOL, "school_indoor", 0)
        self.assertEqual(sum(k.startswith("block_") and "/" not in k for k in school.parts), 8)
        self.assertEqual(water_floor(school), -2.0)
        public = registry.build(POOL, "public_outdoor", 0)
        self.assertTrue({"diving_tower", "springboard", "water_slide", "toddler_pool"} <= set(public.parts))
        self.assertEqual(water_floor(public), -3.5)


def water_floor(m):
    return m.meta["water"][0]["floor"]


class FurnitureTest(unittest.TestCase):
    def test_pieces(self):
        for name in S.PIECES:
            m = registry.build("sports/furniture", name, 0)
            self.assertTrue(m.triangle_count() > 0, name)
            self.assertLessEqual(mats(m), set(LAY.slots), name)
            lo, hi = m.parts["body"].mesh.bounds()
            if name not in ("pool_ladder", "lane_rope"):
                self.assertGreaterEqual(lo[1], -1e-6, name)

    def test_stand_asset(self):
        st = registry.build("sports/stand", "concrete", 0, rows=10, length=30.0)
        self.assertEqual(st.meta["rows"], 10)
        self.assertAlmostEqual(st.meta["top"], 0.4 + 10 * 0.4)


class SchoolFieldTest(unittest.TestCase):
    def test_school_has_its_field(self):
        m = registry.build("walkable/school", "high", 0)
        f = m.meta["school"]["field"]
        self.assertIsNotNone(f)
        self.assertLess(f[3], 0.0)          # behind the building
        self.assertTrue(any(k.startswith("field/") and "goal_posts" in k for k in m.parts))
        self.assertLessEqual(mats(m), set(atlas.layout("school").slots))
        bare = registry.build("walkable/school", "high", 0, fields=False)
        self.assertIsNone(bare.meta["school"]["field"])
        self.assertIsNone(registry.build("walkable/school", "elementary", 0).meta["school"]["field"])


if __name__ == "__main__":
    unittest.main()
