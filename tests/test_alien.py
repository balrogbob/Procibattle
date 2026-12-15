"""Alien worlds: the body-part library and species sets (procibattle.alien),
the biped and crawler body plans, the prehistoric theme's flora, rocks,
minerals, nests and fossils, and how a themed world is wired into planets,
landings and foes."""

import importlib.util
import unittest

from procibattle import alien, atlas, beast, civ, cybernetic, horror, humanoid, registry, robotic, rpg, space

ALIEN = set(atlas.layout("alien").slots)
HAVE_NUMPY = importlib.util.find_spec("numpy") is not None


def mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


def low(m):
    return m.world_mesh().bounds()[0][1]


class SpeciesTests(unittest.TestCase):
    def test_every_archetype_builds_in_the_alien_atlas(self):
        for arch, a in alien.ARCHETYPES.items():
            with self.subTest(archetype=arch):
                sp = alien.make_species("prehistoric", arch, 3)
                self.assertEqual((sp["plan"], sp["role"]), (a["plan"], a["role"]))
                m = alien.build(sp)
                self.assertEqual(m.meta["atlas"], "alien")
                self.assertLessEqual(mats(m), ALIEN)
                self.assertGreater(m.triangle_count(), 150)
                if sp["plan"] == "flyer":
                    self.assertGreater(low(m), 0.3)
                else:
                    self.assertAlmostEqual(low(m), 0.0, delta=0.03)
                st = sp["stats"]
                self.assertTrue(10 <= st["health"] <= 900, st)
                self.assertGreater(st["damage"], 0)
                self.assertGreater(st["run_speed"], st["walk_speed"])

    def test_species_are_repeatable_and_vary(self):
        one, again = alien.make_species("prehistoric", "tyrant", 5), alien.make_species("prehistoric", "tyrant", 5)
        self.assertEqual(one, again)
        self.assertEqual(alien.build(one).world_mesh().tris, alien.build(again).world_mesh().tris)
        looks = {(sp["name"], round(sp["size"], 3), sp["spec"].get("coat"))
                 for sp in (alien.make_species("prehistoric", "tyrant", s) for s in range(6))}
        self.assertEqual(len(looks), 6)

    def test_worlds_have_their_own_rosters(self):
        a, b = alien.roster("prehistoric", 0), alien.roster("prehistoric", 5)
        self.assertEqual(len(a), alien.THEMES["prehistoric"]["count"])
        self.assertEqual(a, alien.roster("prehistoric", 0))
        self.assertNotEqual([s["name"] for s in a], [s["name"] for s in b])
        self.assertEqual(len({s["id"] for s in a}), len(a))
        self.assertTrue({"grazer", "apex"} <= {s["role"] for s in a})
        self.assertEqual(alien.species("prehistoric", 0, 2)["id"], a[2]["id"])
        self.assertEqual(len(alien.roster("prehistoric", 1, 3)), 3)

    def test_parts_attach(self):
        self.assertTrue({"frill", "plates", "sail", "tail_club", "tail_sting", "extra_eyes"} <= set(alien.PARTS))
        sp = alien.make_species("prehistoric", "plated", 2)
        sp["parts"] = [{"part": "plates", "count": 7}, {"part": "tail_spikes"}]
        plain = dict(sp, parts=[])
        m, bare = alien.build(sp), alien.build(plain)
        self.assertGreater(m.triangle_count(), bare.triangle_count())
        # plates sit along the back, not stacked into a tower
        self.assertLess(m.meta["height"], bare.meta["height"] * 1.8)

    def test_clips_stay_on_the_ground(self):
        for arch in ("tyrant", "raptor", "longneck", "spider", "centipede", "skywing"):
            with self.subTest(archetype=arch):
                m = alien.build(alien.make_species("prehistoric", arch, 1))
                clips = alien.clips(m)
                self.assertEqual(list(clips), beast.CLIPS)
                for kind, clip in clips.items():
                    lows = [beast.lowest(f) for f in clip["models"]]
                    self.assertGreater(min(lows), -1e-3, kind)
                    if kind != "die" and m.meta["plan"] != "flyer":
                        self.assertLess(max(lows), 1e-3, kind)

    def test_voices_name_real_sounds(self):
        from procibattle import foley, sfx
        known = set(foley.SOUNDS) | set(sfx.SOUNDS)
        for arch in alien.ARCHETYPES:
            voice = alien.build(alien.make_species("prehistoric", arch, 0)).meta["voice"]
            self.assertEqual(set(voice), {"alert", "attack", "hurt", "die"})
            for name, pitch in voice.values():
                self.assertIn(name, known)


class FurrianTests(unittest.TestCase):
    def test_roster_has_folk_then_animals(self):
        rows = alien.roster("furrian", 4)
        roles = [sp["role"] for sp in rows]
        self.assertEqual(roles[:3], ["folk"] * 3)
        self.assertTrue({"grazer", "hunter"} <= set(roles))
        self.assertEqual(len({sp["archetype"] for sp in rows[:3]}), 3)
        for sp in rows[:3]:
            self.assertEqual(set(sp["castes"]), set(civ.CASTES))
            self.assertEqual(sp["era"], "tribal")
            self.assertIn(sp["culture"]["tech"], civ.TECHS)
        self.assertNotEqual([sp["archetype"] for sp in rows[:3]],
                            [sp["archetype"] for sp in alien.roster("furrian", 9)[:3]])

    def test_castes_dress_and_arm(self):
        sp = alien.species("furrian", 4, 0)
        plain = alien.build(sp, 0, "worker")
        for caste in civ.CASTES:
            with self.subTest(caste=caste):
                m = alien.build(sp, 2, caste)
                self.assertEqual(m.meta["caste"], caste)
                self.assertTrue(m.meta["upright"])
                self.assertLessEqual(mats(m), ALIEN)
                self.assertAlmostEqual(low(m), 0.0, delta=0.03)
                held = sp["culture"]["arms"][caste]
                self.assertEqual(m.meta["held"]["right"], held)
                self.assertEqual("held_r" in m.parts, held is not None)
                self.assertIn("hand_r", m.meta["sockets"])
                self.assertIn({"name": "held_r", "parent": "foot_fr"} if held else
                              {"name": "body", "parent": None}, m.meta["rig"]["bones"])
        self.assertGreater(alien.build(sp, 0, "warrior").triangle_count(), plain.triangle_count())
        with self.assertRaises(ValueError):
            alien.build(sp, 0, "king")

    def test_upright_clips_stand_on_the_hind_feet(self):
        m = alien.build(alien.species("furrian", 4, 1), 3, "warrior")
        clips = alien.clips(m)
        self.assertEqual(list(clips), beast.CLIPS + beast.UPRIGHT)
        rest_h = m.meta["height"]
        for kind in beast.UPRIGHT:
            with self.subTest(clip=kind):
                for f in clips[kind]["models"]:
                    self.assertGreater(beast.lowest(f), -1e-3)
                if kind not in ("die_up", "rise", "drop"):
                    f = clips[kind]["models"][0]
                    self.assertLess(beast.lowest(f, ["foot_bl", "foot_br"]), 1e-3)
                    self.assertGreater(f.world_mesh().bounds()[1][1], rest_h * 1.2)  # reared up, taller
        last = clips["die_up"]["models"][-1]
        self.assertLess(last.world_mesh().bounds()[1][1], rest_h * 0.9)

    def test_any_beast_can_rear_up(self):
        wolf = registry.build("creatures/beast", "wolf", 1)
        clips = beast.clips(wolf, ["walk_up", "rise"])
        self.assertEqual(len(clips["walk_up"]["models"]), beast.UPRIGHT_GAIT["walk_up"][0])

    def test_folk_foes_and_bands(self):
        from procibattle import encounters
        rows = alien.roster("furrian", 6)
        ids = alien.register_foes(rows)

        def forget():
            for v in ids:
                for table in (rpg.ENEMIES, rpg.ENEMY_ASSET, rpg.ENEMY_MODEL, rpg.DISPLAY):
                    table.pop(v, None)
            encounters.POOLS.pop("furrian-6", None)
        self.addCleanup(forget)
        folk = rows[0]
        warrior = rpg.enemy(f"{folk['id']}-warrior", 3)
        chief = rpg.enemy(f"{folk['id']}-chief", 3)
        self.assertEqual(warrior["model"]["params"], {"index": 0, "caste": "warrior"})
        self.assertEqual(chief["behaviour"], "boss")
        self.assertGreater(chief["health"], warrior["health"])
        self.assertIn(f"{folk['id']}-hunter", encounters.POOLS["furrian-6"])
        ref = warrior["model"]
        m = registry.build(ref["asset"], ref["variant"], ref["seed"], **ref["params"])
        self.assertEqual(m.meta["caste"], "warrior")

    def test_planets_and_kit(self):
        self.assertIn("furrian", {space.planet("terran", s).theme for s in range(12)})
        m = registry.build("alien/archetype", "pridefolk", 2, caste="elder")
        self.assertEqual(m.meta["caste"], "elder")
        self.assertIn("rise", registry.get("alien/archetype").clips("stagfolk", 1))


class EraTests(unittest.TestCase):
    def test_every_era_dresses_every_caste(self):
        for era in civ.ERAS:
            sp = alien.species("furrian", 4, 0, era)
            self.assertEqual(sp["era"], era)
            self.assertEqual(sp["culture"]["era"], era)
            for caste in civ.CASTES:
                with self.subTest(era=era, caste=caste):
                    m = alien.build(sp, 2, caste)
                    self.assertEqual(m.meta["era"], era)
                    self.assertEqual(m.meta["title"], civ.title(era, caste))
                    self.assertLessEqual(mats(m), ALIEN)
                    self.assertAlmostEqual(low(m), 0.0, delta=0.03)
                    held = m.meta["held"]["right"]
                    self.assertEqual(held, sp["culture"]["arms"][caste])
                    self.assertEqual(m.meta["ranged"], held in civ.RANGED)
                    if held:
                        self.assertIn(held, civ.DAMAGE)
        # the same people: the body does not change with the era
        a, b = alien.species("furrian", 4, 0), alien.species("furrian", 4, 0, "space")
        self.assertEqual((a["name"], a["archetype"], a["spec"]), (b["name"], b["archetype"], b["spec"]))
        self.assertIn(b["culture"]["arms"]["hunter"], civ.RANGED)  # spacefaring hunters shoot

    def test_shoot_up_aims_the_held_item(self):
        m = alien.build(alien.species("furrian", 4, 0, "modern"), 1, "warrior")
        clips = alien.clips(m, ["shoot_up", "walk_up"])
        self.assertIn("shoot_up", beast.UPRIGHT)

        aim = clips["shoot_up"]["models"][4]
        carry = clips["walk_up"]["models"][0]
        for f, forward in ((aim, True), (carry, False)):
            lo, hi = _bounds(f, "held_r")
            span = [hi[i] - lo[i] for i in range(3)]
            self.assertEqual(span[2] > span[1], forward)

    def test_later_eras_are_harder_foes(self):
        from procibattle import encounters
        rows = alien.roster("furrian", 7, era="space")
        ids = alien.register_foes(rows)

        def forget():
            for v in ids:
                for table in (rpg.ENEMIES, rpg.ENEMY_ASSET, rpg.ENEMY_MODEL, rpg.DISPLAY):
                    table.pop(v, None)
            encounters.POOLS.pop("furrian-7", None)
        self.addCleanup(forget)
        folk = rows[0]
        v = f"{folk['id']}-space-warrior"
        self.assertIn(v, ids)
        e = rpg.enemy(v, 3)
        self.assertEqual(e["model"]["params"], {"index": 0, "era": "space", "caste": "warrior"})
        self.assertIn("marine", rpg.DISPLAY[v])
        m = registry.build(e["model"]["asset"], e["model"]["variant"], e["model"]["seed"], **e["model"]["params"])
        self.assertEqual((m.meta["era"], m.meta["caste"]), ("space", "warrior"))

    def test_settled_worlds_can_be_races(self):
        self.assertEqual(space.ERAS, civ.ERAS)
        seen = {(p.theme, p.era) for p in (space.planet("terran", s) for s in range(40)) if p.inhabited}
        self.assertIn((None, None), seen)
        self.assertTrue({e for t, e in seen if t == "furrian"} & {"modern", "scifi", "space"})
        p = space.planet("terran", 3, theme="furrian", inhabited=True, era="scifi")
        self.assertEqual(p.info()["era"], "scifi")
        self.assertEqual(space.planet("terran", 3, theme="furrian", inhabited=False).era, "tribal")
        self.assertIsNone(space.planet("terran", 3, theme="prehistoric").era)
        with self.assertRaises(ValueError):
            space.planet("terran", 3, theme="furrian", era="stone")


def _bounds(f, part):
    """The bounds of one part of a posed model, in the world."""
    from procibattle.mesh import Mesh
    out = Mesh()
    out.merge(f.parts[part].mesh, f.world_matrix(part))
    return out.bounds()


class HorrorTests(unittest.TestCase):
    def test_roster_has_races_then_horrors(self):
        rows = alien.roster("horror", 3)
        self.assertEqual(len(rows), horror.THEME["count"])
        self.assertEqual([sp["role"] for sp in rows[:3]], ["folk"] * 3)
        self.assertTrue({"grazer", "hunter", "apex", "critter", "flyer"} <= {sp["role"] for sp in rows})
        self.assertEqual(rows, alien.roster("horror", 3))
        self.assertNotEqual([sp["name"] for sp in rows], [sp["name"] for sp in alien.roster("horror", 4)])

    def test_bodies_are_mismatched(self):
        borrowed = []
        for arch, a in horror.ARCHETYPES.items():
            for seed in range(4):
                sp = alien.make_species("horror", arch, seed)
                for group, donor in sp.get("mismatch", {}).items():
                    self.assertIn(group, horror.MISMATCH[sp["plan"]])
                    self.assertEqual(alien.ARCHETYPES[donor]["plan"], sp["plan"])
                    self.assertNotEqual(donor, arch)
                    borrowed.append(donor)
        self.assertGreater(len(borrowed), 20)
        self.assertGreater(len(set(borrowed)), 8)  # from many creatures, across themes
        self.assertTrue(set(borrowed) & set(alien.THEMES["prehistoric"]["archetypes"]))
        sp = alien.make_species("horror", "wrongfolk", 2)
        self.assertTrue(sp["mismatch"])  # wrongfolk always borrow
        self.assertTrue(sp["spec"]["hands"])  # and keep their hands

    def test_horror_parts_and_clips(self):
        parts = {p["part"] for arch in horror.ARCHETYPES for s in range(3)
                 for p in alien.make_species("horror", arch, s)["parts"]}
        self.assertTrue({"eye_cluster", "body_eyes", "stalk_eyes", "face_tentacles", "back_tentacles", "pipes",
                         "ribs", "crown", "pustules", "mandibles", "odd_limb"} <= parts)
        for arch in ("watcher", "stalker", "weaver", "crawlmaw", "drifter", "lurcher"):
            with self.subTest(archetype=arch):
                m = alien.build(alien.make_species("horror", arch, 1))
                self.assertLessEqual(mats(m), ALIEN)
                for kind, clip in alien.clips(m).items():
                    self.assertGreater(min(beast.lowest(f) for f in clip["models"]), -1e-3, kind)
        eyes = {t[6] for t in alien.build(alien.make_species("horror", "seerfolk", 1)).parts["head"].mesh.tris}
        self.assertGreaterEqual(len(eyes & set(alien.HORROR_EYES + horror.EYES)), 2)  # many kinds of eye

    def test_races_have_eras(self):
        for era in civ.ERAS:
            sp = alien.species("horror", 5, 0, era)
            m = alien.build(sp, 1, "warrior")
            self.assertEqual((m.meta["era"], m.meta["caste"]), (era, "warrior"))
            self.assertTrue(m.meta["upright"])
            self.assertLessEqual(mats(m), ALIEN)
            self.assertAlmostEqual(low(m), 0.0, delta=0.03)
        self.assertIn("shoot_up", alien.clips(m))

    def test_kit_and_world(self):
        for a in registry.assets(kit="horror"):
            for v in a.variants:
                with self.subTest(asset=a.id, variant=v):
                    m = a.build(v, 2)
                    self.assertLessEqual(mats(m), ALIEN)
                    self.assertLess(low(m), 0.06)
                    self.assertGreater(m.meta["height"], 0.1)
        self.assertIn("sway", registry.get("horror/plant").clips("vein_tree", 1))
        from procibattle import landing, region
        self.assertEqual(region.STYLES["horror"]["flora"], "horror")
        self.assertIn("horror", {space.planet("terran", s).theme for s in range(40)})
        site = landing.Landing(space.planet("terran", 1, theme="horror"), seed=1, size=64)
        self.assertEqual(site.style, "horror")
        self.assertTrue(site.wildlife())
        town = landing.Landing(space.planet("terran", 1, theme="horror", inhabited=True, era="scifi"), seed=1, size=64)
        self.assertEqual(town.style, "horror")  # their towns stand on their own ground (procibattle.settlement)
        self.assertEqual((town.era, town.region().era), ("scifi", "cyber"))


class CyberneticTests(unittest.TestCase):
    def test_roster_has_races_then_beasts(self):
        rows = alien.roster("cybernetic", 3)
        self.assertEqual(len(rows), cybernetic.THEME["count"])
        self.assertEqual([sp["role"] for sp in rows[:3]], ["folk"] * 3)
        self.assertTrue({"grazer", "hunter", "apex", "critter", "flyer"} <= {sp["role"] for sp in rows})
        self.assertEqual(rows, alien.roster("cybernetic", 3))
        self.assertTrue(all(sp["glow"] in cybernetic.GLOWS for sp in rows))

    def test_machine_parts_and_clips(self):
        parts = {p["part"] for arch in cybernetic.ARCHETYPES for s in range(4)
                 for p in alien.make_species("cybernetic", arch, s)["parts"]}
        self.assertTrue({"cyber_eye", "jaw_plate", "plating", "spine_rail", "back_arm", "vents", "cables",
                         "leg_braces", "antenna_array", "tail_blade", "muscle_graft"} <= parts)
        for arch in cybernetic.ARCHETYPES:
            with self.subTest(archetype=arch):
                sp = alien.make_species("cybernetic", arch, 1)
                m = alien.build(sp)
                self.assertLessEqual(mats(m), ALIEN)
                metal = mats(m) & {"cyber_plate", "gunmetal", "chrome", "carbon", "cable", "steel", "optic"}
                self.assertTrue(metal, "every one of them has machine in it")
                for kind, clip in alien.clips(m).items():
                    self.assertGreater(min(beast.lowest(f) for f in clip["models"]), -1e-3, kind)
        # the optic glows in the species' colour
        sp = next(sp for sp in alien.roster("cybernetic", 2) if any(p["part"] == "cyber_eye" for p in sp["parts"]))
        self.assertIn(sp["glow"], mats(alien.build(sp)))
        # the parts work on other themes' bodies too
        m = alien.build(dict(alien.make_species("prehistoric", "raptor", 1),
                             parts=[{"part": n} for n in ("cyber_eye", "plating", "vents", "leg_braces")]))
        self.assertTrue({"cyber_plate", "optic", "chrome"} <= mats(m))

    def test_races_have_eras_and_fleets(self):
        for era in civ.ERAS:
            m = alien.build(alien.species("cybernetic", 5, 0, era), 1, "warrior")
            self.assertEqual((m.meta["era"], m.meta["caste"]), (era, "warrior"))
            self.assertAlmostEqual(low(m), 0.0, delta=0.03)
        from procibattle import fleet
        f = fleet.faction("cybernetic", 5, "space", 0)
        self.assertEqual(f["style"], "augmented")
        self.assertEqual(f["race"]["id"].split("-")[0], "cybernetic")

    def test_kit_and_world(self):
        for a in registry.assets(kit="cybernetic"):
            for v in a.variants:
                with self.subTest(asset=a.id, variant=v):
                    m = a.build(v, 2)
                    self.assertLessEqual(mats(m), ALIEN)
                    self.assertLess(low(m), 0.06)
                    self.assertGreater(m.meta["height"], 0.1)
        self.assertIn("sway", registry.get("cybernetic/plant").clips("wire_tree", 1))
        from procibattle import landing, region
        self.assertEqual(region.STYLES["cybernetic"]["flora"], "cybernetic")
        self.assertIn("cybernetic", {space.planet("terran", s).theme for s in range(80)})
        site = landing.Landing(space.planet("terran", 1, theme="cybernetic"), seed=1, size=64)
        self.assertEqual(site.style, "cybernetic")
        self.assertTrue(site.wildlife())


class RoboticTests(unittest.TestCase):
    def test_roster_has_races_then_machines(self):
        rows = alien.roster("robotic", 3)
        self.assertEqual(len(rows), robotic.THEME["count"])
        self.assertEqual([sp["role"] for sp in rows[:3]], ["folk"] * 3)
        self.assertTrue({"grazer", "hunter", "apex", "critter", "flyer"} <= {sp["role"] for sp in rows})
        self.assertEqual(rows, alien.roster("robotic", 3))

    def test_machines_all_through(self):
        parts = {p["part"] for arch in robotic.ARCHETYPES for s in range(4)
                 for p in alien.make_species("robotic", arch, s)["parts"]}
        self.assertTrue({"head_box", "chassis", "joint_caps", "power_core", "sensor_dish"} <= parts)
        flesh = {"maw", "flesh_red", "flesh_pale", "membrane", "membrane_pale", "fur_grey", "belly_cream"}
        for arch in robotic.ARCHETYPES:
            with self.subTest(archetype=arch):
                m = alien.build(alien.make_species("robotic", arch, 1))
                self.assertLessEqual(mats(m), ALIEN)
                self.assertFalse(mats(m) & flesh, "nothing here was ever flesh")
                for kind, clip in alien.clips(m).items():
                    self.assertGreater(min(beast.lowest(f) for f in clip["models"]), -1e-3, kind)
        sp = alien.make_species("robotic", "boltfolk", 1)
        head = {t[6] for t in alien.build(sp).parts["head"].mesh.tris}
        self.assertTrue(head & {"screen", sp["glow"]})  # a face of light

    def test_races_have_eras_and_fleets(self):
        for era in civ.ERAS:
            m = alien.build(alien.species("robotic", 5, 0, era), 1, "warrior")
            self.assertEqual((m.meta["era"], m.meta["caste"]), (era, "warrior"))
            self.assertAlmostEqual(low(m), 0.0, delta=0.03)
        from procibattle import fleet
        self.assertEqual(fleet.faction("robotic", 5, "space", 0)["style"], "lattice")

    def test_kit_and_world(self):
        for a in registry.assets(kit="robotic"):
            for v in a.variants:
                with self.subTest(asset=a.id, variant=v):
                    m = a.build(v, 2)
                    self.assertLessEqual(mats(m), ALIEN)
                    self.assertLess(low(m), 0.06)
                    self.assertGreater(m.meta["height"], 0.1)
        self.assertIn("sway", registry.get("robotic/plant").clips("solar_tree", 1))
        from procibattle import landing, region
        self.assertEqual(region.STYLES["robotic"]["flora"], "robotic")
        self.assertIn("robotic", {space.planet("terran", s).theme for s in range(120)})
        site = landing.Landing(space.planet("terran", 1, theme="robotic"), seed=1, size=64)
        self.assertEqual(site.style, "robotic")
        self.assertTrue(site.wildlife())


class HumanoidTests(unittest.TestCase):
    def test_roster_has_races_then_wild_things(self):
        rows = alien.roster("humanoid", 3)
        self.assertEqual(len(rows), humanoid.THEME["count"])
        self.assertEqual([sp["role"] for sp in rows[:3]], ["folk"] * 3)
        self.assertTrue({"grazer", "hunter", "apex", "critter", "flyer"} <= {sp["role"] for sp in rows})
        self.assertEqual(rows, alien.roster("humanoid", 3))

    def test_upright_on_two_legs(self):
        parts = {p["part"] for arch in humanoid.ARCHETYPES for s in range(10)
                 for p in alien.make_species("humanoid", arch, s)["parts"]}
        self.assertLessEqual(set(humanoid.HEAD_PARTS), parts)
        for arch, a in humanoid.ARCHETYPES.items():
            with self.subTest(archetype=arch):
                sp = alien.make_species("humanoid", arch, 1)
                m = alien.build(sp, 2)
                self.assertLessEqual(mats(m), ALIEN)
                self.assertEqual(m.meta["atlas"], "alien")
                for kind, clip in alien.clips(m).items():
                    self.assertGreater(min(beast.lowest(f) for f in clip["models"]), -0.05, kind)
                if a["plan"] == "humanoid":  # figure's rig: two legs, two arms, a face decal
                    self.assertTrue({"hips", "head", "upper_leg_l", "upper_leg_r", "hand_l", "hand_r"} <= set(m.parts))
                    self.assertIn("mixamo", m.meta["rig"]["bones"][0])
                    self.assertIn(sp["spec"]["face"], mats(m))
                    self.assertGreater(m.meta["height"], 0.9 * sp["spec"]["height"] * sp["size"] * 0.93)

    def test_races_dress_and_arm_by_era(self):
        for era in civ.ERAS:
            for caste in civ.CASTES:
                with self.subTest(era=era, caste=caste):
                    sp = alien.species("humanoid", 5, 0, era)
                    m = alien.build(sp, 1, caste)
                    self.assertEqual((m.meta["era"], m.meta["caste"]), (era, caste))
                    self.assertEqual(m.meta["held"]["right"] is not None, "held_r" in m.parts)
                    self.assertAlmostEqual(low(m), 0.0, delta=0.05)
                    self.assertLessEqual(mats(m), ALIEN)
        m = alien.build(alien.species("humanoid", 5, 0, "space"), 1, "warrior")
        self.assertEqual(m.meta["headgear"], "space")
        self.assertIn("helmet_glass", mats(m))
        self.assertTrue({"wave", "cast", "work"} <= set(alien.clips(m)))
        from procibattle import fleet
        self.assertEqual(fleet.faction("humanoid", 5, "space", 0)["style"], "crescent")
        ship = fleet.ship("frigate", 1, style="crescent")
        self.assertLessEqual(mats(ship), ALIEN)

    def test_guns_point_ahead(self):
        for era, caste in (("modern", "warrior"), ("scifi", "hunter")):
            sp = alien.species("humanoid", 2, 0, era)
            m = alien.build(sp, 3, caste)
            if m.meta["held"]["right"] not in civ.RANGED:
                continue
            (x0, y0, z0), (x1, y1, z1) = m.world_mesh().bounds()
            self.assertGreater(z1, 0.35 * m.meta["height"])  # the barrel out in front, not up in the air

    def test_kit_and_world(self):
        for a in registry.assets(kit="humanoid"):
            for v in a.variants:
                with self.subTest(asset=a.id, variant=v):
                    m = a.build(v, 2)
                    self.assertLessEqual(mats(m), ALIEN)
                    self.assertLess(low(m), 0.06)
                    self.assertGreater(m.meta["height"], 0.1)
        self.assertIn("sway", registry.get("humanoid/plant").clips("parasol_tree", 1))
        from procibattle import landing, region
        self.assertEqual(region.STYLES["humanoid"]["flora"], "humanoid")
        self.assertIn("humanoid", {space.planet("terran", s).theme for s in range(60)})
        site = landing.Landing(space.planet("terran", 1, theme="humanoid"), seed=1, size=64)
        self.assertEqual(site.style, "humanoid")
        self.assertTrue(site.wildlife())


class PlanTests(unittest.TestCase):
    def test_biped_and_crawler(self):
        b = beast.biped(beast.Biped(), "walker")
        self.assertEqual(b.meta["plan"], "biped")
        self.assertTrue({"leg_l", "leg_r", "arm_l", "arm_r", "tail_0", "head"} <= set(b.parts) or
                        {"arm_l", "arm_r", "head"} <= set(b.parts))
        self.assertAlmostEqual(low(b), 0.0, delta=0.03)
        c = beast.crawler(beast.Crawler(segments=6), "crawler")
        self.assertEqual(c.meta["plan"], "crawler")
        self.assertIn("seg_5", c.parts)
        self.assertEqual(len(c.meta["legs"]), 12)
        self.assertIn("biped", beast.FRAMES)
        self.assertIn("crawler", beast.FRAMES)


class KitTests(unittest.TestCase):
    def test_kits_are_registered(self):
        self.assertEqual({a.name for a in registry.assets(kit="alien")}, {"species", "archetype"})
        self.assertEqual({a.name for a in registry.assets(kit="prehistoric")},
                         {"plant", "rock", "mineral", "nest", "fossil"})
        self.assertEqual({a.name for a in registry.assets(kit="horror")}, {"plant", "rock"})

    def test_species_asset_follows_the_roster(self):
        sp = alien.roster("prehistoric", 4)[3]
        ref = alien.model_ref(sp)
        m = registry.build(ref["asset"], ref["variant"], ref["seed"], **ref["params"])
        self.assertEqual(m.meta["species"], sp["name"])
        other = registry.build(ref["asset"], ref["variant"], ref["seed"], individual=7, **ref["params"])
        self.assertNotEqual(m.world_mesh().tris, other.world_mesh().tris)
        self.assertEqual(set(registry.get("alien/species").clips("prehistoric", 4, index=3)), set(beast.CLIPS))

    def test_prehistoric_kit_builds_in_the_alien_atlas(self):
        for a in registry.assets(kit="prehistoric"):
            for v in a.variants:
                with self.subTest(asset=a.id, variant=v):
                    m = a.build(v, 2)
                    self.assertEqual(m.meta["atlas"], "alien")
                    self.assertLessEqual(mats(m), ALIEN)
                    self.assertLess(low(m), 0.06)  # on the ground or sunk into it
                    self.assertGreater(m.meta["height"], 0.1)
                    if a.name == "mineral":
                        self.assertGreater(m.meta["amount"], 0)
                        self.assertTrue(m.meta["resource"])

    @unittest.skipUnless(HAVE_NUMPY, "numpy not installed")
    def test_atlas_is_painted(self):
        from procibattle import alientex, texgen
        self.assertLessEqual(set(alientex.PAINTERS), ALIEN)
        tiles = texgen.layout_tiles("alien", tile=32)
        for name in ALIEN:
            self.assertEqual(tiles[name].shape[:2], (32, 32), name)
            self.assertGreater(float(tiles[name].std()), 1.0, name)


class WorldTests(unittest.TestCase):
    def test_planets_get_a_theme(self):
        themed = [space.planet("terran", s).theme for s in range(12)]
        self.assertIn("prehistoric", themed)
        self.assertIn(None, themed)
        self.assertIsNone(space.planet("barren", 1).theme)
        self.assertIsNone(space.planet("terran", 1, inhabited=True).theme)
        self.assertEqual(space.planet("terran", 3, theme="prehistoric").info()["theme"], "prehistoric")
        with self.assertRaises(ValueError):
            space.planet("terran", 3, theme="nonsense")

    def test_foes_and_encounters(self):
        from procibattle import encounters
        rows = alien.roster("prehistoric", 9)
        ids = alien.register_foes(rows)

        def forget():  # leave rpg's tables as the other tests expect them
            for v in ids:
                for table in (rpg.ENEMIES, rpg.ENEMY_ASSET, rpg.ENEMY_MODEL, rpg.DISPLAY):
                    table.pop(v, None)
            encounters.POOLS.pop("prehistoric-9", None)
        self.addCleanup(forget)
        self.assertIn(ids[0], rpg.ENEMIES)
        e = rpg.enemy(ids[0], 3)
        self.assertEqual(e["model"], alien.model_ref(rows[0]))
        self.assertIn(rows[0]["name"], e["name"])
        self.assertEqual(sorted(encounters.POOLS["prehistoric-9"]), sorted(ids))
        boss = alien.enemy(next(s for s in rows if s["role"] == "apex"), 5, elite=True)
        self.assertGreater(boss["health"], e["health"] * 0.5)

    @unittest.skipUnless(HAVE_NUMPY, "numpy not installed")
    def test_landing_has_wildlife(self):
        from procibattle import landing, region
        p = space.planet("terran", 1, theme="prehistoric")
        site = landing.Landing(p, seed=1, size=96)
        self.assertEqual(site.info()["theme"], "prehistoric")
        self.assertEqual(site.style, "prehistoric")
        herds = site.wildlife()
        self.assertGreater(len(herds), 3)
        (cx, _, cz), r = site.zone["centre"], site.zone["radius"]
        reg = site.region()
        for h in herds:
            self.assertIn(h["species"], {s["id"] for s in alien.roster("prehistoric", p.seed)})
            for mem in h["members"]:
                x, y, z = mem["pos"]
                self.assertGreater((x - cx) ** 2 + (z - cz) ** 2, r * r)
                if h["role"] != "flyer":
                    self.assertNotIn(reg.type_at(x, z), ("water", "river"))
        self.assertIn("prehistoric", region.STYLES)


if __name__ == "__main__":
    unittest.main()
