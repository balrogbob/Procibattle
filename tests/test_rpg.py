"""RPG content: items, enemies, loot, quests and NPC dialogue tie to real assets and stay consistent."""

import json
import unittest

from procibattle import registry, rpg


def variants(asset_id):
    return set(registry.get(asset_id).variants)


class RpgTests(unittest.TestCase):
    def test_every_item_names_a_real_model(self):
        for v in rpg.item_variants():
            with self.subTest(item=v):
                it = rpg.item(v, 3, seed=1)
                self.assertIn(v, variants(it["asset"]))
                self.assertGreaterEqual(it["value"], 0)
                self.assertIn(it["rarity"], rpg.RARITIES)
                json.dumps(it)

    def test_rarity_adds_affixes_and_value(self):
        common, legendary = rpg.item("longsword", 5, "common", 2), rpg.item("longsword", 5, "legendary", 2)
        self.assertEqual(common["affixes"], [])
        self.assertEqual(len(legendary["affixes"]), rpg.RARITIES["legendary"]["affixes"])
        self.assertGreater(legendary["value"], common["value"] * 3)
        for a in legendary["affixes"]:
            self.assertEqual(legendary["stats"][a["stat"]], a["value"])
        self.assertEqual(rpg.item("health_potion", 5, "epic")["rarity"], "common")  # consumables stay plain

    def test_consumables_are_priced_by_what_they_do(self):
        price = {v: rpg.item(v)["value"] for v in rpg.CONSUMABLES}
        # an elixir restores everything: dearer than a health and a mana potion together
        self.assertGreater(price["elixir"], price["health_potion"] + price["mana_potion"])
        self.assertGreater(price["scroll"], price["bread"])
        self.assertGreater(price["stim"], price["apple"])

    def test_level_scales_items_and_enemies(self):
        lo, hi = rpg.item("axe", 1, "common"), rpg.item("axe", 10, "common")
        self.assertGreater(hi["stats"]["damage"][0], lo["stats"]["damage"][0])
        self.assertGreater(rpg.enemy("orc", 8)["health"], rpg.enemy("orc", 2)["health"])
        elite = rpg.enemy("orc", 4, elite=True, seed=3)
        plain = rpg.enemy("orc", 4)
        self.assertGreater(elite["health"], plain["health"] * 2)
        self.assertNotEqual(elite["name"], plain["name"])
        self.assertEqual(elite["loot"], "elite")

    def test_every_creature_has_stats(self):
        creatures = {v for a in registry.assets(kit="creatures") for v in a.variants}
        self.assertEqual(set(rpg.ENEMIES), creatures)
        for v in rpg.ENEMIES:
            with self.subTest(enemy=v):
                e = rpg.enemy(v)
                self.assertIn(v, variants(e["asset"]))
                self.assertIn(e["loot"], rpg.LOOT_TABLES)
                self.assertLessEqual(e["damage"][0], e["damage"][1])
        for level in range(1, 21):
            self.assertTrue(rpg.enemy_variants(level=level), level)

    def test_loot_tables_roll(self):
        for table in rpg.LOOT_TABLES:
            with self.subTest(table=table):
                drops = [rpg.loot(table, 4, seed) for seed in range(30)]
                for d in drops:
                    for it in d["items"]:
                        self.assertIn(it["variant"], variants(it["asset"]))
                if table not in ("vermin", "barrel", "crate", "beast", "bug", "golem"):
                    self.assertTrue(any(d["gold"] or d["items"] for d in drops))
        self.assertEqual(rpg.loot("chest", 3, 9), rpg.loot("chest", 3, 9))

    def test_quests(self):
        for kind in rpg.QUEST_TYPES:
            for seed in range(5):
                with self.subTest(kind=kind, seed=seed):
                    q = rpg.quest(seed, 3, kind)
                    self.assertEqual(q["type"], kind)
                    self.assertTrue(q["objectives"])
                    self.assertGreater(q["rewards"]["gold"], 0)
                    for text in [q["title"], q["summary"], *q["lines"].values()]:
                        self.assertNotIn("{", text)
                        self.assertNotIn("  ", text)
                        self.assertTrue(text[0].isupper(), text)
                    for o in q["objectives"]:
                        if "asset" in o:
                            self.assertIn(o["target"], variants(o["asset"]))
                    json.dumps(q)
        self.assertEqual(rpg.quest(7, 2), rpg.quest(7, 2))

    def test_dialogue_trees_are_closed(self):
        v = rpg.village(3, level=2, quests=4)
        self.assertEqual(len(v["quests"]), 4)
        self.assertEqual(sum(1 for n in v["npcs"] if n["quest"]), 4)
        for n in v["npcs"]:
            with self.subTest(npc=n["role"]):
                self.assertIn(n["variant"], variants(n["asset"]))
                tree = n["tree"]
                for node in tree.values():
                    self.assertNotIn("{", node["text"])
                    for o in node["options"]:
                        self.assertTrue(o["next"] is None or o["next"] in tree)
                actions = {o.get("action") for node in tree.values() for o in node["options"]}
                self.assertEqual("open_shop" in actions, bool(n["shop"]))
                if n["quest"]:
                    self.assertIn(f"accept_quest:{n['quest']}", actions)
                    self.assertEqual(n["name"], next(q["giver"] for q in v["quests"] if q["id"] == n["quest"]))
                for entry in n["shop"]:
                    self.assertGreaterEqual(entry["price"], entry["value"])
        json.dumps(v)

    def test_names(self):
        for culture in rpg.CULTURES:
            names = {rpg.person(s, culture) for s in range(40)}
            self.assertGreater(len(names), 30)
            for name in names:
                first, last = name.split(" ")
                self.assertTrue(first[0].isupper() and last[0].isupper())
        self.assertEqual(rpg.town(4), rpg.town(4))
        self.assertTrue(rpg.tavern(1).startswith("The "))

    def test_heroes(self):
        for cls in rpg.CLASSES:
            h = rpg.hero(cls, 5)
            self.assertIn(cls, variants(h["asset"]))
            self.assertTrue(h["kit"])
        self.assertLess(rpg.xp_to_next(2), rpg.xp_to_next(3))


if __name__ == "__main__":
    unittest.main()
