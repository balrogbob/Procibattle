"""Suburbs, town, western and medieval kits, their shared house pieces, the
rustic atlas layout and the name-board sign tiles."""

import math
import unittest

import numpy as np

from procibattle import assembly as asm
from procibattle import atlas, mesh, registry, signs, texgen
from procibattle.kits import houses as H

KITS = ("suburbs", "town", "western", "medieval")


def bounds(model):
    return model.world_mesh().bounds()


def materials(model):
    return {t[6] for p in model.parts.values() for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_their_layout(self):
        seen = 0
        for kit in KITS:
            for a in registry.assets(kit=kit):
                self.assertEqual(a.layout, "urban" if kit in ("suburbs", "town") else "rustic", a.id)
                slots = set(atlas.layout(a.layout).slots)
                for v in a.variants:
                    m = a.build(v, 0)
                    with self.subTest(asset=a.id, variant=v):
                        self.assertEqual(m.meta["atlas"], a.layout)
                        self.assertGreater(m.triangle_count(), 0)
                        self.assertLessEqual(materials(m) - slots, set())
                        (lo, hi) = bounds(m)
                        if (a.id, v) != ("suburbs/yard_prop", "pool"):   # an inground pool is dug in
                            self.assertGreater(lo[1], -0.05)    # nothing else sinks into the ground
                        self.assertLess(hi[1], 40.0)
                    seen += 1
        self.assertGreater(seen, 150)

    def test_seeds_vary_and_repeat(self):
        a = registry.build("suburbs/house", "two_storey", 3)
        b = registry.build("suburbs/house", "two_storey", 3)
        self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
        looks = {frozenset(materials(registry.build("suburbs/house", "ranch", s))) for s in range(8)}
        self.assertGreater(len(looks), 2)

    def test_buildings_describe_themselves(self):
        for aid in ("suburbs/house", "town/building", "western/building", "medieval/building"):
            a = registry.get(aid)
            for v in a.variants:
                m = a.build(v, 1)
                with self.subTest(asset=aid, variant=v):
                    meta = m.meta
                    lo, hi = bounds(m)
                    self.assertAlmostEqual(meta["height"], hi[1], places=1)
                    self.assertAlmostEqual(meta["footprint"][0], hi[0] - lo[0], places=1)
                    ex, ey, ez = meta["entrance"]
                    self.assertTrue(lo[0] - 0.1 <= ex <= hi[0] + 0.1 and lo[2] - 0.1 <= ez <= hi[2] + 0.1)
                    self.assertTrue(0.0 <= ey < 2.0)

    def test_ground_tiles_are_eight_metres(self):
        for aid in ("suburbs/lot", "town/field", "western/street", "medieval/ground"):
            a = registry.get(aid)
            for v in a.variants:
                lo, hi = bounds(a.build(v, 0))
                with self.subTest(asset=aid, variant=v):
                    self.assertAlmostEqual(lo[0], -4.0, places=2)
                    self.assertAlmostEqual(hi[0], 4.0, places=2)
                    self.assertAlmostEqual(lo[2], -4.0, places=2)
                    self.assertAlmostEqual(hi[2], 4.0, places=2)
                    self.assertGreaterEqual(lo[1], -0.03)


class RunTests(unittest.TestCase):
    RUNS = ("suburbs/fence", "town/farm_fence", "western/fence", "western/boardwalk", "medieval/fence",
            "medieval/town_wall")

    def test_runs_chain_along_x(self):
        for aid in self.RUNS:
            a = registry.get(aid)
            for v in a.variants:
                m = a.build(v, 0)
                s = asm.sockets(m)
                with self.subTest(asset=aid, variant=v):
                    L = m.meta["length"]
                    self.assertEqual(s["end_a"]["pos"], [0.0, 0.0, 0.0])
                    self.assertEqual(s["end_b"]["pos"], [L, 0.0, 0.0])
                    self.assertEqual(s["end_a"]["normal"], [-1.0, 0.0, 0.0])
                    lo, hi = bounds(m)
                    self.assertGreater(lo[0], -0.6)
                    self.assertLess(hi[0], L + 0.6)

    def test_length_param(self):
        for aid, v in (("suburbs/fence", "picket"), ("town/farm_fence", "barbed"), ("western/fence", "split_rail"),
                       ("western/boardwalk", "roofed"), ("medieval/fence", "palisade"),
                       ("medieval/town_wall", "straight")):
            m = registry.build(aid, v, 0, length=11.0)
            self.assertEqual(asm.sockets(m)["end_b"]["pos"][0], 11.0, aid)
            self.assertGreater(bounds(m)[1][0], 10.5, aid)

    def test_attached_fences_line_up(self):
        a = registry.build("western/fence", "corral", 0)
        b = registry.build("western/fence", "corral_gate", 0)
        asm.attach(a, "end_b", b, "end_a", prefix="gate/")
        lo, hi = bounds(a)
        self.assertAlmostEqual(hi[0], 6.0 + 3.4, delta=0.2)
        self.assertLess(hi[2] - lo[2], 1.0)                   # still one straight run

    def test_townhouses_terrace(self):
        a = registry.build("suburbs/house", "townhouse", 0)
        b = registry.build("suburbs/house", "townhouse", 1)
        asm.attach(a, "party_b", b, "party_a", prefix="next/")
        lo, hi = bounds(a)
        self.assertAlmostEqual(hi[0] - lo[0], 12.0, delta=0.6)


class MovingPartTests(unittest.TestCase):
    def test_gates_swing_open(self):
        for aid, v in (("suburbs/fence", "picket_gate"), ("town/farm_fence", "cattle_gate"),
                       ("western/fence", "corral_gate"), ("medieval/fence", "hurdle_gate")):
            clips = registry.get(aid).clips(v, 0)
            frames = clips["open"]["models"]
            angles = {round(f.parts["leaf"].rot[1], 3) for f in frames}
            with self.subTest(asset=aid):
                self.assertGreater(len(angles), 3)
                self.assertLess(min(angles), -1.0)

    def test_portcullis_rises(self):
        frames = registry.get("medieval/town_wall").clips("gate", 0)["open"]["models"]
        ys = [f.parts["portcullis"].offset[1] for f in frames]
        self.assertGreater(max(ys) - min(ys), 3.0)
        self.assertGreaterEqual(min(ys), 0.2)

    def test_spinners_loop(self):
        for aid, v, part, axis in (("town/farm", "windpump", "rotor", 2), ("medieval/building", "windmill", "sails", 2),
                                   ("medieval/building", "watermill", "wheel", 0),
                                   ("town/farm_prop", "pump_jack", "crank", 0)):
            clip = next(c for k, c in registry.get(aid).clips(v, 0).items() if k != "idle")
            turns = [f.parts[part].rot[axis] for f in clip["models"]]
            with self.subTest(asset=aid, variant=v):
                self.assertTrue(clip["loop"])
                steps = np.diff(turns)
                self.assertTrue(np.allclose(steps, steps[0]))   # even steps, so the loop has no hitch

    def test_wheels_drive(self):
        for aid in ("town/vehicle", "western/wagon", "medieval/cart"):
            a = registry.get(aid)
            for v in a.variants:
                clips = a.clips(v, 0)
                with self.subTest(asset=aid, variant=v):
                    frames = clips["drive"]["models"]
                    wheels = frames[0].meta["wheels"]
                    self.assertGreaterEqual(len(wheels), 2)
                    self.assertEqual(len({f.parts[wheels[0]].rot[0] for f in frames}), 4)
                    lo, _ = bounds(frames[0])
                    self.assertGreater(lo[1], -0.05)                # wheels stand on the ground

    def test_siege_engines_fire(self):
        a = registry.get("medieval/siege")
        self.assertEqual(set(a.variants), {"catapult", "ballista", "ram"})
        for v in a.variants:
            for seed in range(3):
                clips = a.clips(v, seed)
                lo, hi = bounds(clips["idle"]["models"][0])
                with self.subTest(variant=v, seed=seed):
                    self.assertLess(abs(lo[1]), 0.05)               # stands on the ground
                    self.assertTrue(0.8 < hi[1] < 3 and hi[2] - lo[2] < 4)
                    if v == "ballista":
                        continue
                    frames = clips["fire"]["models"]
                    arm = [f.parts["arm"] for f in frames]
                    moved = np.ptp([p.rot[0] for p in arm]) + np.ptp([p.offset[2] for p in arm])
                    self.assertGreater(moved, 0.2)

    def test_swings_and_beam(self):
        for aid, v, clip, part in (("suburbs/yard_prop", "playset", "swing", "swing_0"),
                                   ("town/farm_prop", "pump_jack", "work", "beam")):
            frames = registry.get(aid).clips(v, 0)[clip]["models"]
            self.assertGreater(len({round(f.parts[part].rot[0], 3) for f in frames}), 3, aid)


class SignTests(unittest.TestCase):
    def test_sign_slots(self):
        for words, base, lay in ((signs.TOWN_SIGNS, "town_sign", "urban"),
                                 (signs.WESTERN_SIGNS, "sign_western", "rustic")):
            slots = atlas.layout(lay).slots
            for i, w in enumerate(words):
                mat, uv = signs.sign_slot(w, words, base)
                self.assertIn(mat, slots)
                self.assertEqual(mat, base if i < 4 else base + "_2")
                self.assertEqual(uv, signs.SIGN_ROWS[i % 4])
        self.assertEqual(signs.medieval_cell("tankard"), (0.0, 0.0, 0.25, 0.5))

    def test_words_are_drawn_big_enough_to_read(self):
        # each word's row carries lettering in the foreground colour at least 7 px tall
        # (the 5 x 7 font at full size or more) on a 64 px tile
        tiles = texgen.layout_tiles(layout="rustic", tile=64)
        tiles.update(texgen.layout_tiles(layout="urban", tile=64))
        for name in ("town_sign", "town_sign_2", "sign_western", "sign_western_2"):
            img = tiles[name][..., :3].astype(float)
            for (u0, v0, u1, v1) in signs.SIGN_ROWS:
                rows = img[int(v0 * 64) + 2:int(v1 * 64) - 2, 3:-3]
                bg = np.median(rows.reshape(-1, 3), axis=0)
                ink = np.abs(rows - bg).sum(axis=2) > 120
                lit = np.where(ink.any(axis=1))[0]
                with self.subTest(tile=name, row=v0):
                    self.assertGreater(ink.sum(), 40)
                    self.assertGreaterEqual(lit[-1] - lit[0] + 1, 7)

    def test_signs_used_by_buildings(self):
        mats = materials(registry.build("town/building", "post_office", 0))
        self.assertIn("town_sign_2", mats)
        mats = materials(registry.build("western/building", "saloon", 0))
        self.assertIn("sign_western", mats)
        self.assertIn("sign_medieval", materials(registry.build("medieval/building", "tavern", 0)))


class HousePieceTests(unittest.TestCase):
    def test_roofs_are_closed(self):
        for build in (lambda m: H.gable_roof(m, -3, -2, 3, 2, 3.0, 1.5, "shingle", "siding"),
                      lambda m: H.hip_roof(m, -3, -2, 3, 2, 3.0, 1.5, "shingle"),
                      lambda m: H.gambrel_roof(m, -3, -2, 3, 2, 3.0, 2.5, "shingle", "siding"),
                      lambda m: H.shed_roof(m, -3, -2, 3, 2, 3.0, 1.0, "shingle", "siding")):
            m = build(mesh.Mesh())
            # a closed, outward-facing solid has a positive signed volume (tiling cells
            # split its faces with T-junctions, so edges do not pair up one to one)
            vol = 0.0
            for t in m.tris:
                a, b, c = t[:3]
                vol += np.dot(a, np.cross(b, c)) / 6.0
            self.assertGreater(vol, 0.5)

    def test_roof_slopes_face_up_and_out(self):
        m = H.gable_roof(mesh.Mesh(), -3, -2, 3, 2, 3.0, 1.5, "shingle", "siding")
        for t in m.tris:
            if t[6] != "shingle":
                continue
            n = np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0]))
            self.assertGreater(n[1], 0)
            centre = np.mean(t[:3], axis=0)
            self.assertGreaterEqual(n[2] * centre[2], -1e-9)

    def test_wheel_axle_and_spokes(self):
        w = H.wheel(0.6, 0.1, hub="dark_wood", spokes=8, rim="iron")
        lo, hi = w.bounds()
        self.assertAlmostEqual(hi[1], 0.6, delta=0.02)
        self.assertAlmostEqual(lo[2], -0.6, delta=0.02)
        self.assertLess(hi[0] - lo[0], 0.2)                   # axle along x
        self.assertEqual({t[6] for t in w.tris}, {"dark_wood", "iron"})


class VoxelTownTests(unittest.TestCase):
    def test_a_cottage_voxelises_with_its_textures(self):
        from procibattle import voxel

        m = registry.build("medieval/building", "cottage", 0)
        img = texgen.atlas_image(layout="rustic", tile=32)
        vox = voxel.voxelize(m, img, vpm=4)
        self.assertGreater(vox.count(), 1000)
        lo, hi = bounds(m)
        vlo, vhi = vox.bounds()
        self.assertLessEqual(vhi[1] - vlo[1] + 1, math.ceil((hi[1] - lo[1]) * 4) + 2)
        self.assertGreater(len({tuple(c) for c in vox.palette[1:224]}), 8)   # its textures, not one colour
