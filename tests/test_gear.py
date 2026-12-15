"""Procedural weapon loot (procibattle.gear), its models (gear/weapon, fps/gear) and alien traders."""

import json
import unittest

from procibattle import atlas, gear, registry, rpg


class GearTests(unittest.TestCase):
    def test_rarities_never_overlap(self):
        """Every roll lands on its rarity's DPS budget, whatever its parts did: a rarer one is always stronger."""
        for role in gear.ROLES:
            share = gear.ROLE_STATS[role]["share"]
            for era in gear.ERAS:
                lows, highs = [], []
                for rarity in gear.RARITIES:
                    d = [gear.roll(role, era, 10, rarity, s)["dps"] / share for s in range(12)]
                    lows.append(min(d))
                    highs.append(max(d))
                    budget = gear.budget(10, rarity)
                    self.assertGreaterEqual(min(d), budget * (1 - gear.SPREAD) * 0.995, (role, era, rarity))
                    self.assertLessEqual(max(d), budget * (1 + gear.SPREAD) * 1.005, (role, era, rarity))
                for k in range(len(gear.RARITIES) - 1):
                    self.assertLess(highs[k], lows[k + 1], (role, era, gear.RARITIES[k]))

    def test_levels_scale_and_seeds_repeat(self):
        a, b = gear.roll("rifle", "modern", 1, "rare", 5), gear.roll("rifle", "modern", 20, "rare", 5)
        self.assertGreater(b["dps"], a["dps"] * 3)
        self.assertEqual(a["parts"], b["parts"])                 # one seed, one gun, at any level
        self.assertEqual(a["maker"], gear.roll("rifle", "modern", 1, "legendary", 5)["maker"])
        self.assertEqual(json.dumps(gear.roll("shotgun", "western", 7, None, 3)),
                         json.dumps(gear.roll("shotgun", "western", 7, None, 3)))
        seen = {gear.roll("smg", "cyber", 5, "rare", s)["name"] for s in range(30)}
        self.assertGreater(len(seen), 8)

    def test_useful_numbers(self):
        for role in gear.ROLES:
            for era in gear.ERAS:
                for s in range(6):
                    w = gear.roll(role, era, 5, None, s)
                    st = w["stats"]
                    lo, hi = st["damage"]
                    self.assertTrue(0 < lo < hi, w["name"])
                    self.assertGreater(st["rate"], 0.2)
                    self.assertTrue(0 <= st["crit"] <= 0.6)
                    if role == "melee":
                        self.assertTrue(1.0 < st["reach"] < 3.0)
                    else:
                        self.assertGreaterEqual(st["magazine"], 1)
                        self.assertGreater(st["range"], 8)
                        self.assertGreater(st["speed"], 5)
                        self.assertTrue(5 <= st["accuracy"] <= 100)
                    self.assertGreater(w["value"], 0)
                    self.assertNotIn("{", w["manufacturer"])
                    json.dumps(w)

    def test_rarity_brings_elements_effects_and_names(self):
        common = [gear.roll(r, e, 5, "common", s) for r in gear.ROLES for e in gear.ERAS for s in range(4)]
        legend = [gear.roll(r, e, 5, "legendary", s) for r in gear.ROLES for e in gear.ERAS for s in range(4)]
        el = lambda ws: sum(1 for w in ws if w["stats"]["element"])  # noqa: E731
        self.assertGreater(el(legend), el(common) * 2)
        self.assertTrue(all(w["effect"] in gear.EFFECTS and w["flavour"] for w in legend))
        self.assertFalse(any(w["effect"] for w in common))
        self.assertTrue(all(" " not in w["name"] for w in legend))            # a name of its own
        for w in common + legend:
            if w["stats"]["element"] and w["maker"] != "sorrel":
                self.assertIn(w["stats"]["element"]["kind"], gear.ERA_ELEMENTS[w["era"]])
        self.assertTrue(all(gear.roll("pistol", "modern", 3, "common", s)["stats"]["element"]
                            for s in range(40) if gear.roll("pistol", "modern", 3, "common", s)["maker"] == "sorrel"))

    def test_eras_and_cards(self):
        self.assertEqual(gear.era_of("space"), "scifi")
        self.assertEqual(gear.era_of("dungeon/dungeon"), "fantasy")
        self.assertEqual(gear.era_of("megablock"), "cyber")
        self.assertEqual(gear.era_of("western"), "western")
        self.assertEqual(gear.roll("rifle", "tribal", 1, "common", 0)["kind"], "Hunting Bow")
        self.assertEqual(gear.roll("rifle", "scifi", 1, "common", 0)["kind"], "Plasma Rifle")
        with self.assertRaises(ValueError):
            gear.roll("rifle", "modern", 1, "mythic", 0)
        w = gear.roll("shotgun", "western", 8, "legendary", 3)
        lines = gear.card(w)
        self.assertEqual(lines[0], w["name"])
        self.assertTrue(any(w["effect_text"] == line for line in lines))
        self.assertTrue(any("DPS" in line for line in lines))
        self.assertGreater(gear.better(w, gear.roll("shotgun", "western", 8, "common", 3)), 0.5)
        alien = gear.roll("pistol", "scifi", 3, "rare", 4, race="horror")
        self.assertNotEqual(alien["manufacturer"], gear.roll("pistol", "scifi", 3, "rare", 4)["manufacturer"])
        drops = [gear.drop(5, s, era="fantasy") for s in range(40)]
        self.assertTrue(all(d["era"] == "fantasy" for d in drops))
        self.assertGreater(len({d["role"] for d in drops}), 4)
        lucky = [gear.drop(5, s, luck=3.0)["rarity"] for s in range(60)]
        plain = [gear.drop(5, s)["rarity"] for s in range(60)]
        self.assertGreater(sum(r != "common" for r in lucky), sum(r != "common" for r in plain))


class GearModelTests(unittest.TestCase):
    def test_every_role_and_era_builds(self):
        names = set(atlas.FOLK_SLOTS)
        for era in gear.ERAS:
            for role in gear.ROLES:
                with self.subTest(era=era, role=role):
                    m = registry.build("gear/weapon", role, seed=3, era=era, rarity="legendary", level=4)
                    w = m.meta["weapon"]
                    self.assertEqual((w["era"], w["role"]), (era, role))
                    mesh = m.world_mesh()
                    self.assertGreater(len(mesh.tris), 20)
                    used = {t[6] for t in mesh.tris}
                    self.assertTrue(used <= names, used - names)
                    self.assertIn("grip", m.meta["sockets"])
                    lo, hi = mesh.bounds()
                    self.assertLess(max(h - lo_ for lo_, h in zip(lo, hi)), 2.5)   # a thing to carry

    def test_first_person_arms_hold_it(self):
        for era in gear.ERAS:
            for role in gear.ROLES:
                with self.subTest(era=era, role=role):
                    a = registry.get("fps/gear")
                    m = a.build(role, 2, era=era, rarity="rare", level=2)
                    w = m.meta["weapon"]
                    self.assertEqual((m.meta["variant"], m.meta["pose"]), (role, gear.view_as(w)))
                    self.assertIn("weapon", m.parts)
                    clips = a.clips(role, 2, era=era, rarity="rare", level=2)
                    self.assertIn("idle", clips)
                    if m.meta["family"] == "gun":
                        self.assertIn("fire", clips)
                        self.assertEqual(m.meta["fire_rate"], w["stats"]["rate"])


class AlienTraderTests(unittest.TestCase):
    def test_traders_speak_their_race(self):
        human = rpg.npc("merchant", seed=4)
        for race in rpg.ALIEN_RACES:
            with self.subTest(race=race):
                n = rpg.npc("merchant", seed=4, race=race, era="tribal", people="Ossari")
                tree = n["tree"]
                self.assertEqual(n["race"], race)
                self.assertNotEqual(n["name"], human["name"])
                for node in tree.values():
                    self.assertNotIn("{", node["text"])
                    for o in node["options"]:
                        self.assertNotIn("{", o["text"])
                        self.assertTrue(o["next"] is None or o["next"] in tree)
                asks = [o["text"] for o in tree["start"]["options"]]
                self.assertNotIn("Heard any rumours?", asks)
                self.assertTrue(any(o.get("action") == "open_shop" for o in tree["start"]["options"]))
                weapons = [i for i in n["shop"] if i["category"] == "weapon"]
                self.assertEqual(len(weapons), 3)
                self.assertTrue(all(i["era"] == "tribal" for i in weapons))
                goods = [i for i in n["shop"] if i["category"] == "consumable"]
                self.assertEqual([g["name"] for g in goods], [g[0] for g in rpg.ALIEN_FOLK[race]["goods"]])
                for entry in n["shop"]:
                    self.assertGreaterEqual(entry["price"], entry["value"])
                json.dumps(n)
        self.assertNotEqual(rpg.npc("merchant", 4, race="robotic", era="scifi")["shop"][2]["name"],
                            rpg.npc("merchant", 4, race="furrian", era="scifi")["shop"][2]["name"])

    def test_human_smiths_stock_weapons_for_an_era(self):
        plain = rpg.npc("blacksmith", seed=2)
        armed = rpg.npc("blacksmith", seed=2, era="western")
        self.assertEqual(plain["tree"], armed["tree"])
        self.assertEqual(len(armed["shop"]), len(plain["shop"]) + 3)
        self.assertTrue(all(i["era"] == "western" for i in armed["shop"][len(plain["shop"]):]))
        self.assertFalse(any(i["category"] == "weapon" for i in rpg.npc("priest", seed=2, era="western")["shop"]))
        with self.assertRaises(ValueError):
            rpg.npc("merchant", race="martian")


if __name__ == "__main__":
    unittest.main()
