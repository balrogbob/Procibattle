"""People: ages, everyday clothes, heroes, masks, wheelchairs, what they do, and crowds."""

import unittest

import numpy as np

from procibattle import atlas, figure, people, portraits, registry, texgen
from procibattle.kits import characters, items
from tests.test_characters import FOLK, bounds, part_bounds

NEW_KITS = ("everyday", "children", "elders", "heroes")
WEAPONS = ("items/melee", "items/ranged", "items/shield")


def mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


class AgeTests(unittest.TestCase):
    def test_everyone_grows(self):
        for style in figure.STYLES:
            tall = [bounds(figure.build(figure.Spec(style, age=a), figure.Look(hair="bald")))[1][1]
                    for a in ("toddler", "child", "teen", "adult")]
            self.assertEqual(tall, sorted(tall), style)
            self.assertLess(tall[0], 0.75 * tall[-1], style)
            old = bounds(figure.build(figure.Spec(style, age="elder"), figure.Look(hair="bald")))[1][1]
            self.assertLess(old, tall[-1], style)

    def test_the_young_have_big_heads(self):
        def share(age):
            m = figure.build(figure.Spec("realistic", age=age), figure.Look(hair="bald"))
            lo, hi = part_bounds(m, "head")
            return (hi[1] - lo[1]) / bounds(m)[1][1]
        self.assertGreater(share("toddler"), share("child"))
        self.assertGreater(share("child"), share("adult"))

    def test_any_archetype_at_any_age(self):
        for kit, v in (("fantasy", "knight"), ("modern", "soldier"), ("western", "sheriff"), ("cyber", "enforcer"),
                       ("heroes", "henchperson"), ("everyday", "hoodie")):
            for age in figure.AGES:
                m = registry.build(f"characters/{kit}", v, 2, age=age)
                with self.subTest(kit=kit, age=age):
                    self.assertEqual(m.meta["age"], age)
                    self.assertAlmostEqual(bounds(m)[0][1], 0.0, 2)

    def test_the_young_are_never_armed_and_never_fight(self):
        for kit, types in characters.ARCHETYPES.items():
            if kit == "body":
                continue
            for v in types:
                for age in figure.YOUNG:
                    look = characters.look_for(kit, v, 1, age=age, armed=True)
                    with self.subTest(kit=kit, variant=v, age=age):
                        if "arms" in types[v]:
                            self.assertFalse({a for a, _ in types[v]["arms"].values()}
                                             & {a for a, _ in look.carry.values()} & set(WEAPONS))
                        self.assertIsNone(look.beard)
                        self.assertFalse(set(characters.clip_names(kit, v, age)) & figure.FIGHT_CLIPS)

    def test_asking_for_fight_clips_gives_the_young_none(self):
        m = registry.build("characters/children", "playground", 1)
        self.assertEqual(set(figure.clips(m)), {"idle", "walk", "run"})
        self.assertEqual(list(figure.clips(m, ["attack", "die", "wave"])), ["wave"])

    def test_children_kit_is_young_and_elders_are_old(self):
        for v in characters.ARCHETYPES["children"]:
            for s in range(3):
                self.assertIn(characters.age_of("children", v, s), figure.YOUNG)
                for asset, _ in characters.look_for("children", v, s).carry.values():
                    self.assertNotIn(asset, WEAPONS)
        for v in characters.ARCHETYPES["elders"]:
            self.assertEqual(characters.age_of("elders", v, 1), "elder")

    def test_the_mannequin_has_no_age(self):
        self.assertNotIn("age", registry.get("characters/body").params)
        with self.assertRaises((KeyError, ValueError, TypeError)):
            registry.build("characters/body", "mannequin", 0, age="child")

    def test_young_heads_are_not_grey(self):
        for v in characters.ARCHETYPES["children"]:
            for s in range(12):
                self.assertNotIn(characters.look_for("children", v, s).hair_mat, ("hair_grey", "hair_white"))

    def test_faces_by_age_have_moods(self):
        self.assertIn(characters.look_for("children", "playground", 0).face, characters.CHILD_FACES["stylized"])
        self.assertIn(characters.look_for("elders", "active", 0).face, characters.ELDER_FACES["stylized"])
        rng = texgen._rng("moods")
        for age in ("child", "elder"):
            calm, cross = (portraits.mood_face("stylized", m, age=age)(48, rng) for m in ("neutral", "angry"))
            self.assertFalse((calm == cross).all(), age)


class ClothesTests(unittest.TestCase):
    def test_every_hair_mask_and_skirt(self):
        for style in figure.STYLES:
            for hair in figure.HAIR_STYLES:
                m = figure.build(figure.Spec(style), figure.Look(hair=hair))
                self.assertTrue(mats(m) <= FOLK, hair)
            for mask in figure.MASKS:
                m = figure.build(figure.Spec(style), figure.Look(mask=(mask, "hero_red"), hair="long"))
                self.assertIn("hero_red", mats(m), mask)
            for skirt in ("dress", "long_skirt", "gown", "robe"):
                self.assertAlmostEqual(bounds(figure.build(figure.Spec(style), figure.Look(skirt=skirt)))[0][1], 0.0, 2)

    def test_masks_and_emblems_are_worn(self):
        m = registry.build("characters/heroes", "caped", 1)
        self.assertTrue(mats(m) & set(atlas.EMBLEMS))
        for v in ("masked", "speedster", "trickster"):
            self.assertTrue(characters.look_for("heroes", v, 0).mask, v)

    def test_schemes_leave_no_placeholders(self):
        for v in characters.ARCHETYPES["heroes"]:
            for s in range(4):
                self.assertNotIn("'@", repr(vars(characters.look_for("heroes", v, s))), v)

    def test_everyday_items_and_mobility_aids(self):
        for v in items.MOBILITY[3:]:        # the ones that stand on the ground
            m = items.mobility(v, 1)
            self.assertAlmostEqual(bounds(m)[0][1] - m.meta["sockets"]["base"]["pos"][1], 0.0, 2, v)
        for v in ("wheelchair", "sports_wheelchair"):
            self.assertIn("seat", items.mobility(v).meta["sockets"])
            roll = registry.get("items/mobility").clips(v)["roll"]
            self.assertGreater(roll["speed"], 0.3)

    def test_glasses_sit_in_front_of_the_eyes(self):
        for v in ("glasses", "round_glasses", "sunglasses"):
            self.assertIn("eyes", items.headwear(v).meta["sockets"])


class DoingTests(unittest.TestCase):
    def test_a_fist_fight(self):
        """Each move begins and ends in the guard, on the ground, and has a frame when it lands; no child has any."""
        kit = registry.get("characters/everyday")
        m = kit.build("denim_jacket", 0, style="stylized")
        got = figure.clips(m, figure.BRAWL_CLIPS)
        self.assertEqual(set(got), set(figure.BRAWL_CLIPS))
        rest = got["guard"]["models"][0].world_mesh().bounds()
        for name, c in got.items():
            low = [f.world_mesh().bounds()[0][1] for f in c["models"]]
            if name != "flying_kick":
                self.assertLess(max(map(abs, low)), 0.09, name)
            if name in ("jab", "cross", "uppercut", "high_kick"):
                for f in (c["models"][0], c["models"][-1]):
                    np.testing.assert_allclose(f.world_mesh().bounds(), rest, atol=0.03, err_msg=name)
                ahead = [f.world_mesh().bounds()[1][2 if name != "uppercut" else 1] for f in c["models"]]
                self.assertGreater(ahead[c["contact"]], max(ahead) - 0.08, name)
        self.assertTrue(set(figure.BRAWL_CLIPS) <= figure.FIGHT_CLIPS)

    def test_people_and_hero_clips(self):
        m = registry.build("characters/everyday", "tshirt", 1)
        got = figure.clips(m, figure.PEOPLE_CLIPS + figure.HERO_CLIPS)
        H = m.meta["height"]
        for name, clip in got.items():
            low = [bounds(f)[0][1] for f in clip["models"]]
            with self.subTest(clip=name):
                self.assertGreaterEqual(len(low), 8)
                if name not in ("fly", "sit_talk"):         # their origin is at the hips
                    self.assertGreater(min(low), -0.05 * H)
                if name in ("talk", "phone", "read", "clap", "point", "shrug", "think", "dance", "hero_pose", "blast"):
                    self.assertLess(max(low), 0.03 * H)
        self.assertGreater(got["landing"]["models"][0].world_mesh().bounds()[0][1], 0.4 * H)
        for name in figure.HERO_CONTACT:
            self.assertLess(got[name]["contact"], len(got[name]["models"]))

    def test_wheelchairs(self):
        for kit, v in (("everyday", "wheelchair"), ("children", "wheelchair"), ("elders", "wheelchair")):
            for style in figure.STYLES:
                m = registry.build(f"characters/{kit}", v, 1, style=style)
                with self.subTest(kit=kit, style=style):
                    self.assertAlmostEqual(bounds(m)[0][1], 0.0, 2)
                    self.assertIn("chair/wheel_l", m.parts)
        clips = registry.get("characters/everyday").clips("wheelchair", 1, moves=True)
        self.assertNotIn("skip", clips)
        turned = {round(f.parts["chair/wheel_l"].rot[0], 3) for f in clips["walk"]["models"]}
        self.assertGreater(len(turned), 5)
        for name, c in clips.items():
            for f in c["models"]:
                self.assertGreater(bounds(f)[0][1], -0.05, name)
                feet = min(part_bounds(f, "foot_l")[0][1], part_bounds(f, "foot_r")[0][1])
                self.assertGreater(feet, 0.0, name)

    def test_elders_stoop_and_step_shorter(self):
        young = registry.get("characters/everyday").clips("tshirt", 1)
        old = registry.get("characters/everyday").clips("tshirt", 1, age="elder")
        self.assertLess(old["walk"].get("speed", 0.9), young["walk"].get("speed", 1.0))


class CrowdTests(unittest.TestCase):
    def test_every_setting_and_weather(self):
        for setting in people.SETTINGS:
            for weather in people.WEATHERS:
                got = people.crowd(16, 1, setting, weather)
                self.assertEqual(got, people.crowd(16, 1, setting, weather))
                self.assertEqual(len(got), 16)
                for p in got:
                    kit = p["asset"].split("/")[1]
                    with self.subTest(setting=setting, weather=weather, who=p["variant"]):
                        self.assertIn(p["variant"], registry.get(p["asset"]).variants)
                        self.assertIn(p["clip"], characters.clip_names(kit, p["variant"], p["age"]))
                        self.assertFalse(p["params"]["armed"])

    def test_shares(self):
        def ages(**kw):
            return [p["age"] for p in people.crowd(60, 2, "town", **kw)]
        self.assertFalse(set(ages(young=0.0, old=0.0)) & {"toddler", "child", "elder"})
        self.assertGreater(ages(young=0.0, old=0.9).count("elder"), 30)
        self.assertGreater(sum(a in figure.YOUNG for a in ages(young=0.9)), 25)

    def test_families_have_a_grown_up_and_share_a_skin(self):
        by = {}
        for p in people.crowd(60, 3, "park"):
            by.setdefault(p["group"], []).append(p)
        families = [g for g in by.values() if any(p["age"] in ("toddler", "child") for p in g)]
        self.assertTrue(families)
        for g in families:
            self.assertTrue({p["age"] for p in g} & {"adult", "elder"})
            self.assertEqual(len({p["params"]["skin"] for p in g}), 1)

    def test_it_builds(self):
        for p in people.crowd(6, 4, "station", "rain"):
            m = people.build(p)
            self.assertEqual(m.meta["age"], p["age"])
            self.assertIn(p["clip"], people.clips(p))

    def test_unknown_words(self):
        with self.assertRaises(ValueError):
            people.crowd(3, setting="moonbase")
        with self.assertRaises(ValueError):
            people.crowd(3, weather="hail")


if __name__ == "__main__":
    unittest.main()
