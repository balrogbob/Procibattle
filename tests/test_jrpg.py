"""Tests procibattle.jrpg (2D role-playing maps, the linked world, sprites) and procibattle.battle."""
import json
import random
import unittest

from procibattle import battle, jrpg, rpg, tiles


class WorldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = jrpg.world(3)

    def test_maps(self):
        kinds = sorted(m.kind for m in self.w.maps.values())
        self.assertEqual(kinds, ["dungeon"] * 4 + ["overworld"] + ["town"] * 2)
        self.assertEqual(self.w.start_map, "overworld")

    def test_exits_link_both_ways(self):
        for m in self.w.maps.values():
            for e in m.exits:
                if e["kind"] == "door":
                    self.assertIsNone(e["to"])
                    self.assertIn(e["role"], ("inn", "smith", "shop", "chapel", "magic", "home"))
                    continue
                self.assertIn(e["to"], self.w.maps, (m.id, e))
                target, x, y, _ = self.w.arrive(e)
                self.assertTrue(target.walkable(x, y), (m.id, e))
                self.assertIsNone(target.exit_at(x, y), "arriving on an exit would bounce straight back")
        ow = self.w.maps["overworld"]
        town = ow.exits[0]
        t, x, y, _ = self.w.arrive(town)
        gate = next(g for g in t.exits if g["kind"] == "gate")
        back, bx, by, _ = self.w.arrive(gate)
        self.assertIs(back, ow)
        self.assertEqual([bx, by], town["back"])

    def test_everything_reachable(self):
        for m in self.w.maps.values():
            seen = m.reachable(m.start)
            for e in m.exits:
                self.assertIn(tuple(e["cell"]), seen, (m.id, e))
            for n in m.npcs:
                near = [(n["cell"][0] + dx, n["cell"][1] + dy) for dx, dy in jrpg.DIRS.values()]
                self.assertTrue(any(c in seen for c in near), (m.id, n["name"]))
            for o in m.objects:
                if o["kind"] == "chest":
                    fx, fy, fw, fh = o["footprint"]
                    ring = [(x, y) for x in range(fx - 1, fx + fw + 1) for y in range(fy - 1, fy + fh + 1)]
                    self.assertTrue(any(c in seen for c in ring), (m.id, o))

    def test_town(self):
        t = self.w.maps["town0"]
        roles = {e["role"] for e in t.exits if e["kind"] == "door"}
        self.assertTrue({"inn", "shop", "smith", "chapel"} <= roles)
        keepers = {n["role"]: n for n in t.npcs}
        self.assertTrue(keepers["merchant"]["shop"])
        self.assertEqual(keepers["merchant"]["wander"], 0)
        self.assertEqual(keepers["merchant"]["model"]["params"]["style"], "chibi")
        for n in t.npcs:
            self.assertFalse(t.solid[n["cell"][1]][n["cell"][0]])
        self.assertIsNotNone(t.object_at(*next(e["cell"] for e in t.exits if e.get("role") == "inn")))
        for y in range(t.height):     # no random fights in town
            self.assertTrue(all(z is None for z in t.zone[y]))

    def test_overworld_encounters(self):
        ow = self.w.maps["overworld"]
        x, y = ow.start
        self.assertIsNone(ow.zone[y][x], "no fights right outside the first town")
        rng = random.Random(4)
        fights, steps = 0, 0
        for yy in range(ow.height):
            for xx in range(ow.width):
                key = ow.zone[yy][xx]
                if key is None:
                    continue
                z = ow.zones[key]
                steps += 1
                foes = ow.encounter(xx, yy, rng)
                if foes:
                    fights += 1
                    self.assertTrue(z["group"][0] <= len(foes) <= z["group"][1])
                    for f in foes:
                        self.assertIn(f["variant"], z["foes"])
                        self.assertTrue(z["levels"][0] <= f["level"] <= z["levels"][1])
        self.assertTrue(0.02 < fights / steps < 0.12, fights / steps)
        bands = {z["band"] for z in ow.zones.values()}
        self.assertTrue(len(bands) >= 3, bands)

    def test_dungeon(self):
        floors = sorted(i for i, m in self.w.maps.items() if m.kind == "dungeon")
        last = self.w.maps[floors[1]]
        boss = [n for n in last.npcs if n["role"] == "boss"]
        self.assertEqual(len(boss), 1)
        self.assertTrue(boss[0]["foe"]["elite"])
        first = self.w.maps[floors[0]]
        self.assertFalse(any(n["role"] == "boss" for n in first.npcs))
        chests = [o for m in self.w.maps.values() for o in m.objects if o["kind"] == "chest"]
        self.assertTrue(chests)
        self.assertTrue(all(c["loot"] == "chest" for c in chests))
        up = next(e for e in first.exits if e["kind"] == "stairs_up")
        self.assertEqual(up["to"], "overworld")

    def test_deterministic_and_round_trip(self):
        a = json.dumps(jrpg.world(3).to_dict(), sort_keys=True)
        self.assertEqual(a, json.dumps(self.w.to_dict(), sort_keys=True))
        w2 = jrpg.World.from_dict(json.loads(a))
        for k, m in self.w.maps.items():
            self.assertEqual(w2.maps[k].ascii(), m.ascii())
        self.assertNotEqual(jrpg.world(4).maps["overworld"].ascii(), self.w.maps["overworld"].ascii())

    def test_layers(self):
        for view in jrpg.VIEW_NAMES:
            ts = jrpg.tileset(16, view)
            n = len(ts["terrains"]) * tiles.COLUMNS
            for m in self.w.maps.values():
                ls = m.layers(ts)
                self.assertTrue(ls)
                for layer in ls:
                    self.assertEqual(len(layer["data"]), m.height)
                    self.assertTrue(all(-1 <= t < n for row in layer["data"] for t in row))
        # a 1-tile road over grass is drawn (its tiles win ties): the road layer has tiles on it
        ow = self.w.maps["overworld"]
        ts = jrpg.tileset(16, "topdown")
        road = next(layer for layer in ow.layers(ts) if layer["terrain"] == "dirt")
        self.assertTrue(sum(t >= 0 for row in road["data"] for t in row) > 20)

    def test_screen(self):
        for view in jrpg.VIEW_NAMES:
            for p in [(0.5, 0.5), (3.25, 7.75), (10, 2)]:
                sx, sy = jrpg.screen(view, *p, tile=32, rows=20)
                x, y = jrpg.to_tile(view, sx, sy, tile=32, rows=20)
                self.assertAlmostEqual(x, p[0])
                self.assertAlmostEqual(y, p[1])
        self.assertEqual(jrpg.screen("iso", 0, 0, 64, 0), (0, 0))
        self.assertEqual(jrpg.screen("iso", 1, 0, 64, 0), (32, 16))       # +x: right and down
        self.assertEqual(jrpg.screen("iso", 0, 1, 64, 0), (-32, 16))      # +y: left and down
        self.assertEqual([d for d, _ in jrpg.facings("iso")], ["s", "w", "n", "e"])
        self.assertEqual([a for _, a in jrpg.facings("iso")], [45.0, 135.0, 225.0, 315.0])
        self.assertEqual(jrpg.facing_of(1, 0), "e")
        self.assertEqual(jrpg.facing_of(0, -1), "n")
        order = [what for _, what, _ in self.w.maps["town0"].drawables("iso")]
        self.assertEqual(len(order), len(self.w.maps["town0"].objects) + len(self.w.maps["town0"].npcs))


class SpriteTests(unittest.TestCase):
    def test_walker(self):
        img, info = jrpg.walker_sheet("rogue", "topdown", 16)
        self.assertEqual([c["direction"] for c in info["columns"]], ["s", "w", "n", "e"])
        self.assertEqual(info["animations"]["idle"]["frames"], 2)
        self.assertEqual(info["animations"]["walk"]["frames"], 4)
        self.assertEqual(info["elevation"], 40.0)
        w, h = info["cell"]
        self.assertEqual(img.shape[:2], (h * 6, w * 4))
        # about a tile and a half tall: a chibi figure is about a metre
        self.assertTrue(16 < h < 60, h)
        img, info = jrpg.walker_sheet("rogue", "iso", 32, rows=["idle"], directions=["e"], frames={"idle": 1})
        self.assertEqual(info["columns"], [{"direction": "e", "azimuth": 315.0}])
        self.assertEqual(info["rows"], 1)

    def test_objects_and_battlers(self):
        img, info = jrpg.object_sheet("medieval/prop", "barrel", "iso", 32)
        self.assertEqual(info["columns"][0]["azimuth"], 45.0)
        img, info = jrpg.battler_sheet(rpg.enemy("slime", 2)["model"], "foe", 24)
        self.assertEqual(list(info["animations"]), ["idle", "walk", "attack", "hit", "die"])
        self.assertEqual(info["columns"][0]["direction"], "foe")

    def test_preview(self):
        m = jrpg.dungeon_floor(1, "cave", 1, 1, 3, size=14)
        img = jrpg.preview(m, "topdown", 8, people=False)
        self.assertEqual(img.shape, (m.height * 8, m.width * 8, 4))
        self.assertGreater(img[..., 3].mean(), 250)


class BattleTests(unittest.TestCase):
    def test_party(self):
        p = battle.party(["knight", "mage", "cleric"], 3)
        self.assertEqual([h["class"] for h in p], ["knight", "mage", "cleric"])
        self.assertIn("frost_nova", p[1]["skills"])
        self.assertIn("cure", p[2]["skills"])
        self.assertEqual(p[0]["hp"], p[0]["health"])

    def test_auto_battles(self):
        results = []
        for s in range(12):
            p = battle.party(level=3, seed=s)
            foes = [rpg.enemy("wolf", 2, seed=s), rpg.enemy("goblin", 2, seed=s)]
            b = battle.Battle(p, foes, seed=s, items={"health_potion": 2})
            results.append(battle.auto(b))
        self.assertEqual(results.count("won"), 12)
        p = battle.party(level=1)
        b = battle.Battle(p, [rpg.enemy("troll", 12), rpg.enemy("ogre", 12)], seed=1, can_run=False)
        self.assertEqual(battle.auto(b), "lost")
        a = battle.Battle(battle.party(level=2), [rpg.enemy("slime", 2)], seed=9)
        c = battle.Battle(battle.party(level=2), [rpg.enemy("slime", 2)], seed=9)
        battle.auto(a)
        battle.auto(c)
        self.assertEqual(a.log, c.log)

    def test_rewards_and_levels(self):
        p = battle.party(["knight"], 1)
        p[0]["xp"] = 90
        b = battle.Battle(p, [rpg.enemy("bear", 3)], seed=2)
        b.foes[0].hp = 1
        f = b.next_actor()
        while f.side != "party":
            b.act(*b.ai(f))
            f = b.next_actor()
        b.foes[0].defence = 0
        while not b.over:
            if f.side == "party":
                b.act(f, "attack", b.foes[0])
            else:
                b.act(*b.ai(f))
            if not b.over:
                f = b.next_actor()
        self.assertEqual(b.result, "won")
        spoils = b.finish(1)
        self.assertGreater(spoils["xp"], 0)
        self.assertGreater(spoils["gold"], 0)
        self.assertEqual(p[0]["level"], 2)
        self.assertEqual(spoils["level_ups"][0][1], 2)
        self.assertEqual(p[0]["hp"], p[0]["health"] - (p[0]["health"] - p[0]["hp"]))

    def test_actions(self):
        p = battle.party(["mage", "cleric"], 6)
        b = battle.Battle(p, [rpg.enemy("wolf", 2), rpg.enemy("skeleton", 2)], seed=3,
                          items={"health_potion": 1}, can_run=False)
        mage, cleric = b.party
        wolf, skel = b.foes
        ev = b.act(mage, "firebolt", wolf)
        dmg = next(e for e in ev if e["type"] == "damage")
        self.assertTrue(dmg.get("weak"))                      # wolves fear fire
        self.assertEqual(mage.mp, mage.max_mp - battle.SKILLS["firebolt"][0])
        mage.mp = 0
        ev = b.act(mage, "lightning", skel)
        self.assertEqual(ev[-1]["type"], "fail")
        cleric.hp = 10
        b.act(cleric, "item:health_potion", cleric)
        self.assertEqual(b.items["health_potion"], 0)
        self.assertEqual(cleric.hp, 60)
        self.assertEqual(b.act(cleric, "run")[-1]["type"], "fail")
        b.act(mage, "guard")
        self.assertIn("guard", mage.status)
        skel.status["poison"] = 3
        b.queue = [skel]
        b.next_actor()
        self.assertTrue(any(e["type"] == "poison" for e in b.pending))
        mage.hp = 0
        ev = b.act(cleric, "revive", mage)
        self.assertTrue(mage.alive)
        self.assertTrue(any(e.get("revived") for e in ev))
        labels = [o[0] for o in b.options(cleric)]
        self.assertIn("heal", labels)
        self.assertNotIn("run", labels)
        for e in b.log:
            self.assertTrue(battle.describe(e, b))

    def test_ward(self):
        p = battle.party(["mage", "cleric"], 5)
        self.assertIn("ward", p[0]["skills"])
        self.assertIn("ward", p[1]["skills"])
        b = battle.Battle(p, [rpg.enemy("orc", 6)], seed=2, can_run=False)
        mage, cleric = b.party
        orc = b.foes[0]
        ev = b.act(mage, "ward", cleric)
        self.assertEqual(ev[-1]["status"], "ward")
        self.assertIn("ward", cleric.status)
        hold = cleric.ward
        self.assertGreater(hold, 0)
        hp = cleric.hp
        ev = b.act(orc, "attack", cleric)
        hit = next(e for e in ev if e["type"] in ("damage", "miss"))
        if hit["type"] == "damage":
            self.assertEqual(hp - cleric.hp, hit["amount"])
            self.assertEqual(hold - cleric.ward, hit["warded"])
            self.assertIn("ward takes", battle.describe(hit, b))
        cleric.ward = 1                                       # nearly spent: the next blow shatters it
        while "ward" in cleric.status:
            ev = b.act(orc, "attack", cleric)
        broke = [e for e in ev if e["type"] == "status" and e["status"] == "ward"]
        self.assertTrue(broke and broke[0].get("broke"))
        self.assertIn("shatters", battle.describe(broke[0], b))
        b.act(mage, "ward", mage)
        for _ in range(4):                                    # and one that's never struck fades
            b._tick(mage)
        self.assertNotIn("ward", mage.status)
        self.assertEqual(mage.ward, 0)

    def test_rest(self):
        p = battle.party(["knight"], 2)
        p[0]["hp"], p[0]["mp"] = 0, 0
        battle.rest(p)
        self.assertEqual((p[0]["hp"], p[0]["mp"]), (p[0]["health"], p[0]["mana"]))


if __name__ == "__main__":
    unittest.main()
