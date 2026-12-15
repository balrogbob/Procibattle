"""Alien worlds: the body-part library and species sets (procibattle.alien),
the biped and crawler body plans, the prehistoric theme's flora, rocks,
minerals, nests and fossils, and how a themed world is wired into planets,
landings and foes."""

import importlib.util
import unittest

from procibattle import alien, atlas, beast, registry, rpg, space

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
