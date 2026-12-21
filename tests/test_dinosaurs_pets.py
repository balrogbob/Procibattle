import unittest

from procibattle import atlas, beast, figure, foley, pettex, registry, texgen
from procibattle.kits import dinosaurs as D
from procibattle.kits import pets as P

ALIEN = atlas.layout("alien")


def mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


def low(m):
    return m.world_mesh().bounds()[0][1]


class AtlasTest(unittest.TestCase):
    def test_new_tiles_have_painters(self):
        for name in ("dino_mottle", "dino_stripe", "dino_dusk", "dino_crest", "fossil", "fur_golden", "fur_merle",
                     "fur_calico", "fur_chocolate", "fur_points", "fur_silver", "feathers_green", "feathers_yellow",
                     "feathers_blue", "feathers_grey", "tortoise_shell", "pet_fleece", "kibble", "sawdust",
                     "carpet_post", "plastic_teal", "gravel_tank"):
            self.assertIn(name, ALIEN.slots, name)
            self.assertIsNotNone(texgen.painter_for(name), name)
        self.assertTrue(pettex.PAINTERS)

    def test_kit_materials_are_in_the_atlas(self):
        for aid, variants in (("dinosaurs/dino", D.KINDS[::3]), ("dinosaurs/skeleton", ["tyrannosaur"]),
                              ("pets/pet", P.KINDS[::2]), ("pets/gear", P.GEAR)):
            a = registry.get(aid)
            for v in variants:
                missing = mats(a.build(v, 0)) - set(ALIEN.slots)
                self.assertFalse(missing, (aid, v, missing))


class DinosaurTest(unittest.TestCase):
    def test_every_kind_builds_on_the_ground(self):
        for kind in D.KINDS:
            m = registry.get("dinosaurs/dino").build(kind, 0)
            self.assertEqual(m.meta["dino"], kind)
            self.assertGreater(m.meta["length_m"], 0.5, kind)
            if kind not in ("pterosaur", "plesiosaur"):
                self.assertAlmostEqual(low(m), 0.0, delta=0.03, msg=kind)
            for w in ("alert", "attack", "hurt", "die"):
                self.assertIn(w, m.meta["voice"], kind)
        rex = registry.get("dinosaurs/dino").build("tyrannosaur", 0)
        self.assertGreater(rex.meta["length_m"], 8.0)

    def test_ages_shrink(self):
        a = registry.get("dinosaurs/dino")
        h = [a.build("hadrosaur", 0, age=age).meta["height"] for age in ("adult", "juvenile", "hatchling")]
        self.assertGreater(h[0], h[1])
        self.assertGreater(h[1], h[2])

    def test_saddle_only_on_mounts(self):
        a = registry.get("dinosaurs/dino")
        for kind in D.KINDS:
            m = a.build(kind, 0, saddle=True)
            if D.DINOS[kind]["ride"]:
                mount = m.meta["mount"]
                self.assertIn("rider", m.meta["sockets"], kind)
                self.assertEqual(m.meta["sockets"]["rider"]["kind"], "seat")
                self.assertGreater(mount["seat"], 0.5, kind)
                self.assertLess(mount["seat"], m.meta["height"] + 0.5, kind)
            else:
                self.assertNotIn("mount", m.meta, kind)

    def test_clips(self):
        a = registry.get("dinosaurs/dino")
        for kind in ("raptor", "ceratopsian", "plesiosaur"):
            clips = a.clips(kind, 0)
            for name in ("idle", "walk", "run", "swim", "attack", "die"):
                self.assertIn(name, clips, (kind, name))
                self.assertTrue(clips[name]["models"], (kind, name))

    def test_skeletons_stand_on_a_plinth(self):
        a = registry.get("dinosaurs/skeleton")
        for kind in ("tyrannosaur", "compy", "pterosaur", "plesiosaur"):
            for pose in ("stand", "roar"):
                m = a.build(kind, 0, pose=pose)
                self.assertEqual(m.meta["display"], kind)
                ms = mats(m)
                self.assertIn("fossil", ms)
                self.assertNotIn("stone_carved", ms)
                self.assertAlmostEqual(low(m), 0.0, delta=0.02)


class PetTest(unittest.TestCase):
    def test_every_pet(self):
        a = registry.get("pets/pet")
        for kind in P.KINDS:
            m = a.build(kind, 1)
            pet = m.meta["pet"]
            self.assertEqual(pet["group"], P.PETS[kind][0])
            self.assertGreater(pet["follow"], 0.0)
            self.assertGreater(pet["walk_speed"], 0.0)
            for s, _ in pet["sounds"].values():
                self.assertIn(s, foley.SOUNDS, (kind, s))
            if pet["group"] != "bird":  # a bird hovers at a shoulder's height
                self.assertLess(m.meta["height"], 1.2, kind)
                self.assertAlmostEqual(low(m), 0.0, delta=0.02, msg=kind)
        self.assertLess(a.build("hamster", 0).meta["height"], a.build("retriever", 0).meta["height"])

    def test_params(self):
        a = registry.get("pets/pet")
        m = a.build("cat_shorthair", 0, coat="fur_calico", collar=False)
        self.assertEqual(m.meta["pet"]["coat"], "fur_calico")
        self.assertIn("fur_calico", mats(m))
        self.assertNotIn("brass", mats(a.build("retriever", 0, collar=False)))
        big = a.build("retriever", 0, size=1.5).meta["height"]
        self.assertGreater(big, a.build("retriever", 0).meta["height"] * 1.3)

    def test_clips(self):
        a = registry.get("pets/pet")
        clips = a.clips("terrier", 0)
        for name in beast.PET + beast.SWIM + ["walk", "run"]:
            self.assertIn(name, clips)
            self.assertTrue(clips[name]["models"])
        self.assertTrue(clips["wag"]["loop"])
        self.assertIn("hide", a.clips("tortoise", 0))
        self.assertIn("walk", a.clips("budgie", 0))

    def test_gear(self):
        a = registry.get("pets/gear")
        for v in P.GEAR:
            m = a.build(v, 0)
            self.assertGreater(m.meta["height"], 0.0, v)
        for v in ("perch", "birdcage"):
            self.assertEqual(a.build(v, 0).meta["sockets"]["bird"]["kind"], "perch")
        self.assertIn("spin", a.clips("hamster_cage", 0))
        self.assertIn("swim", a.clips("aquarium", 0))
        self.assertEqual(len(a.clips("ball", 0)), 1)

    def test_pet_sounds(self):
        for name in ("bark", "whine", "meow", "purr", "chirp", "squawk"):
            self.assertIn(name, foley.SOUNDS)


class MoveClipTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clips = registry.get("characters/fantasy").clips("knight", 0, moves=True, armed=False)

    def test_every_move_clip(self):
        for name in figure.MOVE_CLIPS:
            clip = self.clips[name]
            self.assertGreater(len(clip["models"]), 4, name)
        for name in figure.MOVE_SPEED:
            self.assertGreater(self.clips[name]["speed"], 0.0, name)
        self.assertFalse(self.clips["dive"]["loop"])
        self.assertFalse(self.clips["mantle"]["loop"])
        self.assertTrue(self.clips["ladder_up"]["loop"])

    def test_off_by_default(self):
        self.assertNotIn("swim", registry.get("characters/fantasy").clips("knight", 0))

    def test_swimmers_float_hangers_hang(self):
        swim = self.clips["swim"]["models"][0]
        lo, hi = swim.world_mesh().bounds()
        self.assertLess(hi[1] - lo[1], 0.8)  # lying flat in the water (an empty-handed knight)
        hang = self.clips["hang"]["models"][0]
        self.assertLess(hang.world_mesh().bounds()[1][1], 0.3)  # gripping a ledge at the origin


if __name__ == "__main__":
    unittest.main()
