"""The creatures kit: body plans, materials, clips that stay on the ground, parameters and voices."""

import importlib.util
import unittest

from procibattle import atlas, beast, registry
from procibattle.kits import creatures

FOLK = set(atlas.layout("folk").slots)
ASSETS = registry.assets(kit="creatures")


def low(m):
    return m.world_mesh().bounds()[0][1]


class CreatureTests(unittest.TestCase):
    def test_kit_is_registered(self):
        self.assertEqual({a.name for a in ASSETS}, {"beast", "bug", "flyer", "slime", "undead", "humanoid", "golem"})
        self.assertGreaterEqual(sum(len(a.variants) for a in ASSETS), 30)

    def test_every_creature_builds_in_the_folk_atlas(self):
        for a in ASSETS:
            for v in a.variants:
                with self.subTest(asset=a.id, variant=v):
                    m = a.build(v, 3)
                    self.assertEqual(m.meta["atlas"], "folk")
                    mats = {t[6] for p in m.parts.values() for t in p.mesh.tris}
                    self.assertLessEqual(mats, FOLK)
                    self.assertGreater(m.triangle_count(), 150)
                    self.assertGreater(m.meta["walk_speed"], 0.0)
                    self.assertGreater(m.meta["run_speed"], m.meta["walk_speed"])
                    if a.name == "flyer":
                        self.assertGreater(low(m), 0.5)  # hovering
                    elif v != "ghost":
                        self.assertAlmostEqual(low(m), 0.0, delta=0.03)

    def test_seeds_are_repeatable_and_vary(self):
        a = registry.get("creatures/beast")
        one, again = a.build("wolf", 4), a.build("wolf", 4)
        self.assertEqual(one.world_mesh().tris, again.world_mesh().tris)
        heights = {a.build("wolf", s).meta["height"] for s in range(6)}
        self.assertGreater(len(heights), 1)

    def test_parameters(self):
        a = registry.get("creatures/beast")
        small, big = a.build("bear", 1, size=1.0), a.build("bear", 1, size=2.0)
        self.assertAlmostEqual(big.meta["height"], 2 * small.meta["height"], delta=0.01)
        red = a.build("wolf", 1, coat="scales_red")
        self.assertIn("scales_red", {t[6] for t in red.parts["body"].mesh.tris})
        golem = registry.build("creatures/golem", "ice", 0, size=0.5)
        self.assertLess(golem.meta["height"], registry.build("creatures/golem", "ice", 0).meta["height"] * 0.6)

    def test_clips_stay_on_the_ground(self):
        for a in ASSETS:
            for v in a.variants[:2]:
                with self.subTest(asset=a.id, variant=v):
                    clips = a.clips(v, 2)
                    self.assertEqual(list(clips), beast.CLIPS)
                    for kind, clip in clips.items():
                        self.assertTrue(clip["rigid"])
                        lows = [low(f) for f in clip["models"]]
                        self.assertGreater(min(lows), -0.005, kind)  # nothing sinks into the ground
                        if a.name not in ("flyer", "slime") and kind in ("idle", "walk", "attack"):
                            self.assertLess(max(lows), 0.005, kind)  # and the feet stay down
                    self.assertAlmostEqual(low(clips["die"]["models"][-1]), 0.0, delta=0.06)  # lying on it

    def test_frames_share_the_meshes(self):
        a = registry.get("creatures/bug")
        m = a.build("spider", 0)
        walk = beast.clips(m)["walk"]["models"]
        self.assertIs(walk[3].parts["thorax"].mesh, m.parts["thorax"].mesh)
        moved = [f.parts["coxa_0l"].rot for f in walk]
        self.assertGreater(len(set(moved)), 4)  # the legs move

    def test_voices_name_real_sounds(self):
        from procibattle import foley, sfx
        known = set(foley.SOUNDS) | set(sfx.SOUNDS)
        for a in ASSETS:
            for v in a.variants:
                voice = a.build(v, 0).meta["voice"]
                self.assertEqual(set(voice), {"alert", "attack", "hurt", "die"})
                for name, pitch in voice.values():
                    self.assertIn(name, known)
                    self.assertTrue(0.5 <= pitch <= 2.0)

    def test_body_plan_specs(self):
        with self.assertRaises(TypeError):
            beast.Quad(legs=6)
        q = beast.Quad(length=2.0).scaled(0.5)
        self.assertEqual((q.length, q.chest), (1.0, (0.085, 0.105)))
        self.assertEqual(q.coat, beast.Quad().coat)

    def test_beast_materials_are_painted(self):
        if importlib.util.find_spec("numpy") is None:
            self.skipTest("numpy not installed")
        from procibattle import beasttex, texgen
        self.assertLessEqual(set(atlas.BEAST_SLOTS), FOLK)
        self.assertLessEqual(set(beasttex.PAINTERS), set(atlas.BEAST_SLOTS))
        tiles = texgen.layout_tiles("folk", tile=32)
        for name in atlas.BEAST_SLOTS:
            self.assertEqual(tiles[name].shape[:2], (32, 32), name)

    def test_tables_match_the_registry(self):
        self.assertEqual(registry.get("creatures/beast").variants, list(creatures.BEASTS))
        self.assertEqual(registry.get("creatures/golem").variants, list(creatures.GOLEMS))


if __name__ == "__main__":
    unittest.main()
