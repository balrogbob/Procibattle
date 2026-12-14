import json
import unittest

from procibattle import encounters as E, nav, registry, rpg


def _area(e, i):
    return e["areas"][i]


def _inside(p, a, dy=1.3):
    x0, z0, x1, z1 = a["rect"]
    return x0 - 1e-6 <= p[0] <= x1 + 1e-6 and z0 - 1e-6 <= p[2] <= z1 + 1e-6 and abs(p[1] - a["y"]) < dy


class MapTest(unittest.TestCase):
    """Dungeon maps: cheap, so most of the rules are checked here."""

    @classmethod
    def setUpClass(cls):
        cls.models = {v: registry.build("dungeon/dungeon", v, 1) for v in ("crypt", "cave", "prison", "mine")}

    def test_shape_and_repeatable(self):
        for v, m in self.models.items():
            e = E.place(m, level=3, seed=2)
            self.assertEqual(e["format"], E.FORMAT)
            self.assertEqual(e["theme"], v)
            json.dumps(e)
            self.assertEqual(json.dumps(e), json.dumps(E.place(m, level=3, seed=2)))
            self.assertNotEqual(json.dumps(e), json.dumps(E.place(m, level=3, seed=3)))
            self.assertIsNotNone(e["boss"])
            self.assertEqual(e["encounters"][e["boss"]]["kind"], "boss")
            self.assertTrue(e["encounters"][e["boss"]]["spawns"][0]["enemy"]["elite"])
            kinds = {o["kind"] for o in e["objectives"]}
            self.assertTrue({"slay", "retrieve", "reach"} <= kinds, kinds)

    def test_danger_rises_with_depth(self):
        e = E.place(self.models["crypt"], level=2, seed=0, spread=4)
        live = sorted([a for a in e["areas"] if a["reachable"]], key=lambda a: a["depth"])
        self.assertEqual([a["danger"] for a in live], sorted(a["danger"] for a in live))
        for a in live:
            self.assertTrue(2 <= a["level"] <= 6, a)
        boss = e["encounters"][e["boss"]]
        self.assertGreaterEqual(_area(e, boss["area"])["depth"], 0.5 * max(a["depth"] for a in live))

    def test_spawns_and_loot_in_their_areas(self):
        for v, m in self.models.items():
            e = E.place(m, level=4, seed=1)
            for enc in e["encounters"]:
                a = _area(e, enc["area"])
                self.assertTrue(a["reachable"])
                self.assertIn(enc["id"], a["encounters"])
                self.assertEqual(enc["xp"], sum(s["enemy"]["xp"] for s in enc["spawns"]))
                for s in enc["spawns"]:
                    self.assertTrue(_inside(s["pos"], a), (v, enc["kind"], s["pos"], a["rect"]))
                    self.assertIn(s["enemy"]["variant"], E.POOLS[e["theme"]])
                    self.assertIn("gold", s["drops"])
                if enc["kind"] == "patrol":
                    self.assertEqual(len(enc["patrol"]), 2)
            for q in e["loot"]:
                self.assertIn(q["table"], rpg.LOOT_TABLES)
                self.assertTrue(_inside(q["pos"], _area(e, q["area"])), q)

    def test_difficulty_and_density(self):
        m = self.models["cave"]
        easy = E.place(m, 4, 0, "easy", density=1.0)
        deadly = E.place(m, 4, 0, "deadly", density=1.0)
        self.assertGreaterEqual(deadly["totals"]["enemies"], easy["totals"]["enemies"])
        none = E.place(m, 4, 0, density=0.0)
        self.assertEqual([x["kind"] for x in none["encounters"]], ["boss"])
        with self.assertRaises(ValueError):
            E.place(m, 4, 0, "nightmare")
        with self.assertRaises(ValueError):
            E.place(m, 4, 0, theme="moon")

    def test_rescue_in_the_cells(self):
        e = E.place(self.models["prison"], 3, 0)
        rescue = [o for o in e["objectives"] if o["kind"] == "rescue"]
        self.assertEqual(len(rescue), 1)
        self.assertEqual(rescue[0]["model"]["asset"], "characters/fantasy")
        self.assertEqual(_area(e, rescue[0]["area"])["kind"], "cells")

    def test_image(self):
        e = E.place(self.models["crypt"], 3, 0)
        img = E.image(e, 4)
        self.assertEqual(img.ndim, 3)
        self.assertEqual(img.shape[2], 3)
        self.assertGreater((img[:, :, 0] > 200).sum(), 0)    # red enemies


class ModelTest(unittest.TestCase):
    def test_tomb_boss_traps_and_keys(self):
        m = registry.build("tomb/pyramid", "stepped", 0)
        e = E.place(m, level=5, seed=0)
        boss = e["encounters"][e["boss"]]
        burial = m.meta["chambers"]["burial"]
        self.assertEqual(_area(e, boss["area"])["room"], burial)
        self.assertEqual(boss["spawns"][0]["pos"], m.meta["spots"]["burial"][0][:3])
        self.assertTrue(all(a["reachable"] for a in e["areas"]))
        self.assertEqual(len(e["hazards"]), len(m.meta["traps"]))
        for h in e["hazards"]:
            self.assertLess(h["damage"][0], h["damage"][1])
            self.assertIn(h["kind"], E.TRAP_DAMAGE)
        self.assertTrue(e["loot"])
        hoards = [q for q in e["loot"] if q["source"] == "boss"]
        self.assertEqual(len(hoards), 1)
        for k in e["keys"]:
            self.assertTrue(k["held_by"] is not None or k["pos"] is not None)
            if "loot" in k["opens"]:
                q = e["loot"][k["opens"]["loot"]]
                self.assertTrue(q["locked"])
                self.assertEqual(q["key"], k["id"])

    def test_door_key_outside_the_boss_room(self):
        m = registry.build("walkable/medieval", "tavern", 0)
        e = E.place(m, level=2, seed=0)
        doors = [k for k in e["keys"] if "door" in k["opens"]]
        self.assertEqual(len(doors), 1)
        k = doors[0]
        boss_area = e["encounters"][e["boss"]]["area"]
        if k["held_by"] is not None:
            holder = e["encounters"][k["held_by"]]
            self.assertNotEqual(holder["area"], boss_area)
            self.assertIn(k["id"], [s.get("carries") for s in holder["spawns"]])
        self.assertIn(k["opens"]["door"]["part"], m.parts)
        self.assertEqual(e["theme"], "house")

    def test_settings_pick_their_foes(self):
        m = registry.build("walkable/modern", "office_block", 0)
        e = E.place(m, level=3, seed=0, density=0.4)
        self.assertEqual((e["theme"], e["setting"]), ("modern", "modern"))
        assets = {s["enemy"]["model"]["asset"] for x in e["encounters"] for s in x["spawns"]}
        self.assertTrue(assets <= {"characters/modern", "creatures/beast"}, assets)
        reached = [a for a in e["areas"] if a["reachable"]]
        self.assertGreater(len(reached), len(e["areas"]) // 2)
        self.assertTrue(any(k.get("name") for k in e["keys"]) or not e["keys"])


class FoeTest(unittest.TestCase):
    def test_foes_build(self):
        for v in rpg.FOES:
            e = rpg.enemy(v, 4, elite=True, seed=1)
            self.assertIn(e["model"]["variant"], registry.get(e["model"]["asset"]).variants, v)
            self.assertTrue(e["name"])
            self.assertIn(e["loot"], rpg.LOOT_TABLES)
        for setting in ("western", "modern", "cyber"):
            self.assertTrue(rpg.foe_variants(setting))
            for cat in ("magic", "shield", "melee"):
                self.assertTrue(rpg.random_item(3, 1, cat, setting)["name"])

    def test_modern_entrance_is_open(self):
        m = registry.build("walkable/modern", "office_block", 0)
        g = nav.from_model(m)
        e = m.meta["spots"]["entrance"][0]
        self.assertIsNotNone(g.path(tuple(e[:3]), (e[0], 0.0, e[2] - 4.0)))


if __name__ == "__main__":
    unittest.main()
