import unittest

import numpy as np

from procibattle import atlas, audit, registry, retile
from procibattle.mesh import Model, box

LAYOUT = "urban"
MAT = "concrete"


def wall_model(mat=MAT):
    """A 24 m slab beside small blocks whose texture is the right size (2 m a tile)."""
    m = Model("t", {"atlas": LAYOUT})
    m.add("wall", box(24.0, 12.0, 0.4, mat, center=(0.0, 6.0, 0.0)))
    for i in range(6):
        m.add(f"block{i}", box(2.0, 2.0, 2.0, mat, center=(-8.0 + 3.0 * i, 1.0, 4.0)))
    return m


def arrays(m):
    P, UV, M = audit._arrays(m)
    return P, UV, M


def wall_area(m):
    P, _, _ = arrays(m)
    return float(np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).sum() / 2)


class RetileTest(unittest.TestCase):
    def setUp(self):
        self.assertNotIn(MAT, atlas.layout(LAYOUT).graphic)

    def test_cell_is_the_well_mapped_tile_size(self):
        self.assertAlmostEqual(retile.cells(wall_model())[MAT], 2.0, places=3)

    def test_big_face_repeats_at_the_cell(self):
        m = wall_model()
        before = audit.check(m, LAYOUT)
        area0, n0 = wall_area(m), m.triangle_count()
        self.assertGreater(retile.retile(m, LAYOUT), 0)
        after = audit.check(m, LAYOUT)
        self.assertGreater(m.triangle_count(), n0)
        self.assertAlmostEqual(wall_area(m), area0, places=3)       # same surface, cut up
        self.assertLess(after["coarse_frac"], before["coarse_frac"])
        self.assertLess(after["spread"], before["spread"])
        self.assertGreater(after["score"], before["score"])
        P, UV, M = arrays(m)
        self.assertTrue(((UV >= 0) & (UV <= 1)).all())
        area, mpt, an, good = audit.texture(P, UV, M)
        big = good & (area > 0.05)
        self.assertLessEqual(float(np.percentile(mpt[big], 90)), 2.0 * 1.6)
        self.assertLessEqual(float(an[big].max()), 1.01)                 # square tiles

    def test_pieces_face_the_way_the_face_did(self):
        m = wall_model()
        wall = m.parts["wall"].mesh

        def facing():
            out = {}
            for t in wall.tris:
                n = np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0]))
                n = n / np.linalg.norm(n)
                out.setdefault(tuple(np.round(n, 3)), 0.0)
                out[tuple(np.round(n, 3))] += 1
            return set(out)

        sides = facing()
        retile.retile(m, LAYOUT)
        self.assertEqual(facing(), sides)

    def test_second_run_changes_nothing(self):
        m = wall_model()
        retile.retile(m, LAYOUT)
        n = m.triangle_count()
        for part in m.parts.values():
            part.mesh._retiled = False
        self.assertEqual(retile.retile(m, LAYOUT), 0)
        self.assertEqual(m.triangle_count(), n)

    def test_graphic_and_kept_materials_stay_whole(self):
        graphic = sorted(atlas.layout(LAYOUT).graphic)[0]
        m = wall_model(graphic)
        n = m.triangle_count()
        self.assertEqual(retile.retile(m, LAYOUT), 0)
        self.assertEqual(m.triangle_count(), n)
        retile.KEEP.add(MAT)
        try:
            m = wall_model()
            self.assertEqual(retile.retile(m, LAYOUT), 0)
        finally:
            retile.KEEP.discard(MAT)

    def test_budget_bounds_the_growth(self):
        old = retile.MIN_BUDGET
        retile.MIN_BUDGET = 40
        try:
            m = wall_model()
            n = m.triangle_count()
            retile.retile(m, LAYOUT, budget=0.1)
            self.assertLessEqual(m.triangle_count() - n, 40 * 1.5)
        finally:
            retile.MIN_BUDGET = old

    def test_a_model_can_raise_its_budget(self):
        old = retile.MIN_BUDGET
        retile.MIN_BUDGET = 40
        try:
            small, big = wall_model(), wall_model()
            big.meta["retile_budget"] = 4000
            retile.retile(small, LAYOUT, budget=0.1)
            retile.retile(big, LAYOUT, budget=0.1)
            self.assertGreater(big.triangle_count(), small.triangle_count())
        finally:
            retile.MIN_BUDGET = old
        titan = registry.get("titan/colossus").build("seraph", 1)
        self.assertEqual(titan.meta["retile_budget"], 48000)
        self.assertGreater(titan.triangle_count(), 20000)

    def test_never_makes_a_model_worse(self):
        old = registry.RETILE
        registry.RETILE = False
        try:
            for aid, v in (("city/car", "bus"), ("titan/colossus", "bastion"), ("racing/track", "rally")):
                a = registry.get(aid)
                m = a.build(v, 1)
                before = audit.check(m, a.layout)["score"]
                retile.retile(m, a.layout)
                self.assertGreaterEqual(audit.check(m, a.layout)["score"], before, aid)
        finally:
            registry.RETILE = old

    def test_builds_are_retiled(self):
        a = registry.get("city/car")
        m = a.build("bus", 1)
        self.assertGreaterEqual(audit.check(m, a.layout)["score"], 90)
        old = registry.RETILE
        registry.RETILE = False
        try:
            raw = a.build("bus", 1)
        finally:
            registry.RETILE = old
        self.assertGreater(m.triangle_count(), raw.triangle_count())

    def test_clip_frames_share_their_retiled_meshes(self):
        a = registry.get("city/car")
        clips = a.clips("bus", 1)
        for c in clips.values():
            for frame in c["models"]:
                for part in frame.parts.values():
                    if part.mesh.tris:
                        self.assertTrue(getattr(part.mesh, "_retiled", False))

    def test_penalty_matches_the_audit_score(self):
        a = registry.get("city/car")
        m = a.build("bus", 1)
        r = audit.check(m, a.layout)
        P, UV, M = arrays(m)
        L = atlas.layout(a.layout)
        pen = audit.texture_penalty(P, UV, M, set(L.graphic) | set(L.unlit))
        zf = min(40.0, 400.0 * r["zfight_frac"] + 2.0 * min(r["zpairs"], 10))
        self.assertAlmostEqual(100 - zf - pen, r["score"], delta=0.06)


if __name__ == "__main__":
    unittest.main()


def test_rigid_clips_are_tidied_once(monkeypatch):
    """A rigid clip's frames share their meshes, so one frame's clean-up does for them all."""
    from procibattle import registry
    n, tidy = [0], registry._tidy

    def counted(model, layout=None):
        n[0] += 1
        return tidy(model, layout)
    monkeypatch.setattr(registry, "_tidy", counted)
    asset = registry.get("mech/walker")
    built = asset.build("assault", 1)
    n[0] = 0
    clips = asset.clips("assault", 1)
    frames = [m for c in clips.values() for m in c["models"]]
    assert len(frames) > 50 and n[0] < 5
    assert {m.triangle_count() for m in frames} == {built.triangle_count()}      # and every frame got it
