import math
import unittest

from procibattle import assembly as asm
from procibattle.mesh import apply
from procibattle import atlas, figure, foley, registry, sfx, sportstex, texgen
from procibattle.kits import sportsgear as S

SPORTS = atlas.layout("sports")
NEW = ["ball_orange", "ball_leather", "ball_white", "felt_yellow", "bowling_swirl", "rubber_black", "grip_tape",
       "foam_mat", "string_bed"]


def mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


def low(m):
    return m.world_mesh().bounds()[0][1]


class AtlasTest(unittest.TestCase):
    def test_new_tiles_have_painters(self):
        for name in NEW:
            self.assertIn(name, SPORTS.slots, name)
            self.assertIn(name, sportstex.PAINTERS, name)
            self.assertIsNotNone(texgen.painter_for(name), name)
        self.assertIn("string_bed", SPORTS.cutout)
        self.assertLessEqual(len(SPORTS.slots), SPORTS.cols * SPORTS.rows)

    def test_kit_materials_are_in_the_atlas(self):
        for fam, variants in (("ball", list(S.BALLS)), ("held", S.HELD), ("board", S.BOARDS), ("gym", S.GYM)):
            a = registry.get("sportsgear/" + fam)
            for v in variants:
                missing = mats(a.build(v, 0)) - set(SPORTS.slots)
                self.assertFalse(missing, (fam, v, missing))

    def test_new_materials_have_stand_ins(self):
        for name in NEW:
            self.assertIn(name, asm.FALLBACK, name)
        held = registry.get("sportsgear/held").build("racket", 0)
        folk = asm.retarget(held, "folk")
        self.assertFalse(mats(folk) - set(atlas.layout("folk").slots))


class BallTest(unittest.TestCase):
    def test_every_ball_rests_on_the_ground_with_physics(self):
        a = registry.get("sportsgear/ball")
        for v in S.BALLS:
            m = a.build(v, 0)
            self.assertAlmostEqual(low(m), 0.0, delta=0.002, msg=v)
            b = m.meta["ball"]
            for key in ("radius", "mass", "bounce", "drag", "sound", "sport"):
                self.assertIn(key, b, v)
            self.assertIn(b["sound"], sfx.SOUNDS, v)
            self.assertTrue(0.0 <= b["bounce"] <= 1.0, v)
            self.assertLess(len(m.world_mesh().tris), 2000, v)
        self.assertGreater(a.build("bowling", 0).meta["ball"]["mass"], a.build("football", 0).meta["ball"]["mass"])

    def test_size_scales(self):
        a = registry.get("sportsgear/ball")
        self.assertAlmostEqual(a.build("football", 0, size=2.0).meta["height"],
                               2 * a.build("football", 0).meta["height"], delta=0.01)

    def test_clips(self):
        a = registry.get("sportsgear/ball")
        c = a.clips("basketball", 0)
        self.assertEqual(set(c), {"idle", "spin", "bounce", "roll"})
        hs = [f.parts["body"].offset[1] for f in c["bounce"]["models"]]
        self.assertGreater(max(hs), min(hs) + 0.5)
        self.assertGreater(c["roll"]["speed"], 0)
        puck = a.clips("puck", 0)
        self.assertNotIn("bounce", puck)
        self.assertIn("spin", puck)

    def test_seam_lies_on_the_ball(self):
        for p in S.seam_curve(1.0):
            self.assertAlmostEqual(sum(c * c for c in p) ** 0.5, 1.0, places=6)


class HeldTest(unittest.TestCase):
    def test_grip_and_hold(self):
        a = registry.get("sportsgear/held")
        for v in S.HELD:
            m = a.build(v, 0)
            self.assertIn("grip", asm.sockets(m), v)
            self.assertIn(m.meta["hold"], figure.HOLDS, v)
            self.assertGreater(m.meta["length"], 0.1, v)
        self.assertGreater(a.build("javelin", 0).meta["length"], 2.0)


class BoardTest(unittest.TestCase):
    def test_boards(self):
        a = registry.get("sportsgear/board")
        for v in S.BOARDS:
            m = a.build(v, 0)
            self.assertAlmostEqual(low(m), 0.0, delta=0.035, msg=v)
            self.assertIn("feet", asm.sockets(m), v)
            self.assertIn(m.meta["ride"]["stance"], ("sideways", "forward"), v)
        skate = a.build("skateboard", 0)
        self.assertEqual(len(skate.meta["wheels"]), 4)
        drive = a.clips("skateboard", 0)["drive"]["models"]
        self.assertNotEqual(drive[0].parts["wheel_fl"].rot, drive[1].parts["wheel_fl"].rot)


class GymTest(unittest.TestCase):
    def test_gym_on_the_ground(self):
        a = registry.get("sportsgear/gym")
        for v in S.GYM:
            m = a.build(v, 0)
            self.assertAlmostEqual(low(m), 0.0, delta=0.006, msg=v)
            self.assertLess(len(m.world_mesh().tris), 8000, v)

    def test_moving_parts(self):
        a = registry.get("sportsgear/gym")
        for v, clip in (("treadmill", "run"), ("exercise_bike", "run"), ("rowing_machine", "row"),
                        ("punch_bag", "swing")):
            c = a.clips(v, 0)
            self.assertIn(clip, c, v)
            part = a.build(v, 0).meta["moving"][0]["part"]
            fr = c[clip]["models"]
            first, mid = fr[0].parts[part], fr[len(fr) // 4].parts[part]
            self.assertTrue(first.rot != mid.rot or first.offset != mid.offset, v)


class CharacterTest(unittest.TestCase):
    def test_sport_clips_stay_on_the_ground(self):
        m = registry.get("characters/modern").build("athlete", 0)
        clips = figure.clips(m, figure.SPORT_CLIPS)
        for k, v in clips.items():
            for f in v["models"]:
                self.assertGreater(low(f), -0.02, k)
        self.assertGreater(max(f.world_mesh().bounds()[0][1] for f in clips["shoot"]["models"]), 0.1)
        for k, frame in figure.SPORT_CONTACT.items():
            self.assertEqual(clips[k]["contact"], frame)
            self.assertLess(frame, len(clips[k]["models"]))

    def test_a_golf_swing(self):
        c = registry.get("characters/modern")
        clips = c.clips("golfer", 1)

        def head(f):                                        # the club's far end
            pts = [apply(f.world_matrix(n), p) for n in f.parts if n.startswith("hand_r/") for t in f.parts[n].mesh.tris
                   for p in t[:3]]
            hand = apply(f.world_matrix("hand_r"), (0.0, 0.0, 0.0))
            return max(pts, key=lambda p: math.dist(p, hand))
        for kind in ("golf_swing", "golf_putt"):
            fr, hit, ball = clips[kind]["models"], clips[kind]["contact"], clips[kind]["ball"]
            xs = [head(f)[0] for f in fr]
            at = head(fr[hit])
            self.assertLess(abs(at[0]), 0.2, kind)          # it meets the ball, low down and out in front
            self.assertLess(at[1], 0.3)
            self.assertLess(abs(at[2] - ball[2]), 0.25)
            self.assertLess(min(xs[:hit]), -0.1)            # from the right, and on to the left where the hole is
            self.assertGreater(xs[hit + 3], 0.1)
            for f in fr:                                    # both hands stay together on the grip
                a, b = (apply(f.world_matrix(h), (0.0, 0.0, 0.0)) for h in ("hand_l", "hand_r"))
                self.assertLess(math.dist(a, b), 0.2, kind)
        self.assertGreater(max(head(f)[1] for f in clips["golf_swing"]["models"]), 1.6)

    def test_players_hold_their_gear(self):
        c = registry.get("characters/modern")
        for v, clip in (("batter", "bat_swing"), ("tennis_player", "forehand"), ("hockey_player", "slapshot"),
                        ("golfer", "golf_swing")):
            m = c.build(v, 0)
            self.assertTrue(any(n.startswith("hand_r/") for n in m.parts), v)
            self.assertFalse(mats(m) - set(atlas.layout("folk").slots), v)
            self.assertIn(clip, c.clips(v, 0))
        for v, clip in (("footballer", "kick"), ("hooper", "shoot"), ("skater", "board"), ("lifter", "lift")):
            self.assertIn(clip, c.clips(v, 0), v)


class SoundTest(unittest.TestCase):
    def test_sport_sounds(self):
        for name in foley.SPORT_SOUNDS:
            x = sfx.make(name, seed=2)
            self.assertGreater(len(x), 1000, name)
            self.assertLessEqual(abs(x).max(), 1.0, name)
        self.assertIn("amb_crowd", sfx.LOOPING)


if __name__ == "__main__":
    unittest.main()
