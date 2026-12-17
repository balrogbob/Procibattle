"""Ship designs (procibattle.shipyard): slots and parts, stats that match
procibattle.fleet's, refits, models, and voxel designs with their cap."""

import json
import os
import tempfile
import unittest

from procibattle import atlas, fleet, registry, voxel
from procibattle import shipyard as sy

ALIEN = set(atlas.layout("alien").slots)


def mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


class PartTests(unittest.TestCase):
    def test_catalogue(self):
        for pid, p in sy.PARTS.items():
            with self.subTest(part=pid):
                self.assertEqual(pid, sy.part_id(p["family"], p["size"], p["tier"]))
                self.assertIn(p["slot"], sy.SLOT_TYPES)
                self.assertGreater(p["cost"], 0)
                self.assertGreaterEqual(p["power"], 0)
        self.assertNotIn("lance_s1", sy.PARTS)          # some families have no small parts
        self.assertEqual(sy.part("thruster_m3")["era"], "space")
        with self.assertRaises(KeyError):
            sy.part("warp_core_s1")

    def test_bigger_and_better(self):
        s, m, t3 = sy.part("thruster_s1"), sy.part("thruster_m1"), sy.part("thruster_s3")
        self.assertGreater(m["stats"]["thrust"], s["stats"]["thrust"])
        self.assertGreater(m["mass"], s["mass"])
        self.assertGreater(t3["stats"]["thrust"], s["stats"]["thrust"])
        self.assertGreater(t3["cost"], s["cost"] * 3)
        self.assertEqual(sy.upgrade("thruster_s1"), "thruster_s2")
        self.assertIsNone(sy.upgrade("thruster_s3"))

    def test_part_models(self):
        for fam in sy.FAMILY_NAMES:
            with self.subTest(family=fam):
                m = registry.build("shipyard/part", fam, 0, size="L", tier=2)
                self.assertGreater(m.triangle_count(), 0)
                self.assertTrue(mats(m) <= ALIEN, mats(m) - ALIEN)


class DesignTests(unittest.TestCase):
    def test_slots_follow_fleet(self):
        for cls, c in fleet.SHIPS.items():
            types = [s["type"] for s in sy.SLOTS[cls]]
            self.assertEqual(types.count("engine"), c["engines"])
            self.assertEqual(types.count("weapon"), c["guns"])
            self.assertEqual(types.count("turret"), c["turrets"])
            self.assertEqual(types.count("wings"), 1 if c["wings"] else 0)
            self.assertGreaterEqual(types.count("reactor"), 1)
            self.assertTrue(all(s["size"] == sy.CLASS_SIZE[cls] for s in sy.SLOTS[cls]))

    def test_stock_matches_fleet(self):
        for style in fleet.STYLE_NAMES:
            for cls in sy.CLASSES:
                with self.subTest(style=style, cls=cls):
                    d = sy.stock(cls, style)
                    self.assertEqual(sy.validate(d), [])
                    s = sy.stats(d)
                    hull, shield, speed, turn, cargo, crew, _ = fleet.BASE_STATS[cls]
                    mods = fleet.STYLES[style]["mods"]
                    self.assertAlmostEqual(s["hull"], hull * mods.get("hull", 1.0), delta=2)
                    self.assertAlmostEqual(s["shield"], shield * mods.get("shield", 1.0), delta=2)
                    self.assertAlmostEqual(s["speed"], speed * mods.get("speed", 1.0), delta=2)
                    self.assertAlmostEqual(s["turn"], turn * mods.get("turn", 1.0), delta=1)
                    self.assertAlmostEqual(s["cargo"], cargo * mods.get("cargo", 1.0), delta=2)
                    self.assertEqual(s["crew"], crew)
        for cls in sy.CLASSES:  # plated stock ships cost what fleet says (or a little more for tiny ones)
            self.assertGreaterEqual(sy.price(sy.stock(cls)), fleet.BASE_STATS[cls][6] - 10)
            self.assertLessEqual(sy.price(sy.stock(cls)), fleet.BASE_STATS[cls][6] * 1.5)

    def test_fit_rules(self):
        d = sy.stock("frigate")
        with self.assertRaises(ValueError):
            sy.fit(d, "engine1", "plating_m1")      # wrong type
        with self.assertRaises(ValueError):
            sy.fit(d, "engine1", "thruster_l1")     # too big
        with self.assertRaises(KeyError):
            sy.fit(d, "engine9", "thruster_m1")     # no such slot
        small = sy.fit(d, "engine1", "thruster_s1")  # smaller fits
        self.assertEqual(small["parts"]["engine1"], "thruster_s1")
        self.assertEqual(d["parts"]["engine1"], "thruster_m1")   # the original is untouched
        empty = sy.fit(d, "engine1", None)
        self.assertNotIn("engine1", empty["parts"])

    def test_choices(self):
        d = sy.stock("frigate")
        every = sy.choices(d, "turret1")
        self.assertTrue(all(p["slot"] == "turret" and p["size"] in ("S", "M") for p in every))
        self.assertIn("lance_m3", [p["id"] for p in every])
        old = [p["id"] for p in sy.choices(d, "turret1", era="scifi")]
        self.assertNotIn("lance_m1", old)
        self.assertNotIn("turret_m3", old)
        some = sy.choices(d, "turret1", unlocked={"turret_s1", "flak_m2", "thruster_m1"})
        self.assertEqual([p["id"] for p in some], ["flak_m2", "turret_s1"])

    def test_upgrades_change_stats(self):
        d = sy.stock("fighter")
        fast = sy.fit(d, "engine1", "afterburner_s2")
        self.assertGreater(sy.stats(fast)["speed"], sy.stats(d)["speed"])
        tough = sy.fit(sy.fit(d, "armour1", "plating_s3"), "armour2", "plating_s3")
        self.assertGreater(sy.stats(tough)["hull"], sy.stats(d)["hull"])
        light = sy.fit(sy.fit(d, "armour1", "ablative_s1"), "armour2", "ablative_s1")
        self.assertLess(sy.stats(light)["hull"], sy.stats(d)["hull"])
        self.assertGreater(sy.stats(light)["speed"], sy.stats(d)["speed"])  # lighter
        guns = sy.fit(d, "weapon1", "railgun_s1")
        diff = sy.compare(d, guns)
        self.assertIn("dps", diff)
        self.assertEqual(sy.stats(guns)["weapons"][0]["damage_type"], "pierce")
        self.assertEqual(sy.compare(d, d), {})
        no_wings = sy.fit(d, "wings1", None)
        self.assertLess(sy.stats(no_wings)["turn"], sy.stats(d)["turn"])

    def test_problems(self):
        d = sy.stock("fighter")
        hungry = sy.fit(sy.fit(d, "engine1", "afterburner_s3"), "shield1", "regen_shield_s3")
        hungry = sy.fit(hungry, "reactor1", "fusion_s1")
        for sid in ("weapon1", "weapon2"):
            hungry = sy.fit(hungry, sid, "railgun_s3")
        self.assertIn("power", [p["where"] for p in sy.validate(hungry)])
        dead = d
        for s in sy.slots(d):
            if s["type"] == "engine":
                dead = sy.fit(dead, s["id"], None)
        self.assertIn("engine", [p["where"] for p in sy.validate(dead)])
        self.assertIn("engine1", [p["where"] for p in sy.validate(sy.fit(d, "engine1", "afterburner_s3"),
                                                                     era="scifi")])
        locked = sy.validate(d, unlocked={"thruster_s1"})
        self.assertTrue(locked and all(p["problem"].endswith("isn't unlocked") for p in locked))
        bad = dict(d, parts=dict(d["parts"], engine1="plating_s1"))
        self.assertIn("engine1", [p["where"] for p in sy.validate(bad)])
        broke = sy.validate(sy.fit(d, "engine1", "afterburner_s3"), credits=100, base=d)
        self.assertIn("credits", [p["where"] for p in broke])

    def test_refit_cost(self):
        d = sy.stock("frigate")
        self.assertEqual(sy.refit_cost(d, d), 0)
        up = sy.fit(d, "engine1", "thruster_m2")
        cost = sy.refit_cost(d, up)
        self.assertEqual(cost, sy.part("thruster_m2")["cost"] - round(sy.part("thruster_m1")["cost"] * sy.RESALE))
        self.assertLess(sy.refit_cost(d, sy.fit(d, "engine1", None)), 0)    # selling a part pays
        self.assertGreater(sy.refit_cost(d, sy.stock("cruiser")), 0)

    def test_json_and_determinism(self):
        d = sy.stock("carrier", "grown", "gold", "ichor_green", 3, tier=2)
        back = json.loads(json.dumps(d))
        self.assertEqual(sy.stats(back), sy.stats(d))

    def test_build(self):
        for cls in sy.CLASSES:
            with self.subTest(cls=cls):
                d = sy.stock(cls, "plated")
                m = sy.build(d)
                self.assertGreater(m.triangle_count(), 100)
                self.assertTrue(mats(m) <= ALIEN, mats(m) - ALIEN)
                self.assertEqual(set(m.meta["slots"]), {s["id"] for s in sy.SLOTS[cls]})
                self.assertEqual(len(m.meta["ship"]["guns"]), len(sy.stats(d)["weapons"]))
                self.assertEqual(m.meta["ship"]["design"], d)
        bare = sy.build(sy.new("frigate"), show_empty=True)
        full = sy.build(sy.stock("frigate"))
        self.assertLess(bare.triangle_count(), full.triangle_count())
        self.assertIn("spin", sy.build(sy.stock("colony")).meta)

    def test_registry(self):
        m = registry.build("shipyard/ship", "gunship", 2, style="crescent", tier=3)
        self.assertEqual(m.meta["ship"]["design"]["parts"]["engine1"], "thruster_s3")
        v = registry.build("shipyard/ship", "scout", 0, mode="voxel")
        self.assertEqual(v.meta["ship"]["design"]["mode"], "voxel")


class VoxelTests(unittest.TestCase):
    def test_stock_voxel_ships(self):
        for cls in sy.CLASSES:
            with self.subTest(cls=cls):
                v = sy.VoxelShip.stock(cls, "plated")
                self.assertEqual(v.problems(), [])
                d = v.design()
                self.assertEqual(sy.validate(d), [])
                self.assertLess(v.count() * 2, v.cap)       # room to build
                s = sy.stats(d)
                hull, shield, speed = fleet.BASE_STATS[cls][:3]
                self.assertAlmostEqual(s["hull"], hull, delta=2)
                self.assertAlmostEqual(s["speed"], speed, delta=2)
                m = v.model()
                self.assertTrue(mats(m) <= ALIEN, mats(m) - ALIEN)
                self.assertGreater(m.triangle_count(), 50)

    def test_edit_and_cap(self):
        v = sy.VoxelShip.stock("fighter")
        n0 = v.count()
        top = v.skin("top")
        self.assertTrue(top)
        self.assertEqual(v.place(top[:10], "armour"), 10)
        self.assertEqual(v.count(), n0 + 10)
        self.assertEqual(v.place(top[:10], "armour"), 0)               # already filled
        self.assertEqual(v.paint(top[:5], "glass"), 5)
        self.assertEqual(v.kinds()["glass"], sy.VoxelShip.stock("fighter").kinds()["glass"] + 5)
        self.assertEqual(v.erase(top[:10]), 10)
        self.assertEqual(v.count(), n0)
        self.assertTrue(v.undo())
        self.assertEqual(v.count(), n0 + 10)
        self.assertTrue(v.redo())
        self.assertEqual(v.count(), n0)
        # the cap: place stops there, add_part refuses
        cells = [(i, j, k) for i in range(v.shape[0]) for j in range(v.shape[1]) for k in range(v.shape[2])]
        v.place(cells, "hull")
        self.assertEqual(v.count(), v.cap)
        with self.assertRaises(ValueError):
            v.add_part("cargo_pod_s1", (2, 2, 2))
        with self.assertRaises(ValueError):
            v.place((1, 1, 1), "unobtainium")

    def test_mirror(self):
        v = sy.VoxelShip("fighter")
        c = (3, 5, 7)
        self.assertEqual(v.place(c, "trim", mirror=True), 2)
        self.assertEqual(v.grid[v.mirror_cell(c)], sy.KIND["trim"])

    def test_parts_and_stats(self):
        v = sy.VoxelShip.stock("frigate")
        d0 = v.design()
        cell = v.skin("top")[len(v.skin("top")) // 2]
        k = v.add_part("deflector_m2", cell, "up")
        self.assertEqual(v.part_at(cell), k)
        d1 = v.design()
        self.assertGreater(sy.stats(d1)["shield"], sy.stats(d0)["shield"])
        self.assertGreater(sy.refit_cost(d0, d1), 0)
        v.remove_part(k)
        self.assertEqual(sy.stats(v.design())["shield"], sy.stats(d0)["shield"])
        # armour voxels: tougher and slower
        v.place(v.skin("bottom"), "armour")
        d2 = v.design()
        self.assertGreater(sy.stats(d2)["hull"], sy.stats(d0)["hull"])
        self.assertLess(sy.stats(d2)["speed"], sy.stats(d0)["speed"])
        self.assertGreater(sy.price(d2), sy.price(d0))
        # thruster voxels with room behind them push
        w = sy.VoxelShip.stock("frigate")
        w.place(w.skin("aft")[:12], "thruster")
        self.assertGreater(sy.stats(w.design())["thrust"], sy.stats(d0)["thrust"])

    def test_problems(self):
        v = sy.VoxelShip.stock("scout")
        glass = [tuple(c) for c in zip(*(v.grid == sy.KIND["glass"]).nonzero())]
        v.paint(glass, "hull")
        self.assertIn("no cockpit", " ".join(p["problem"] for p in v.problems()))
        v.undo()
        self.assertEqual(v.problems(), [])
        v.place((0, 0, 0), "hull")                       # a stray voxel
        self.assertIn("more than one piece", " ".join(p["problem"] for p in v.problems()))
        v.undo()
        v.parts.append({"part": "cargo_pod_s1", "at": [0, 0, 0], "facing": "fore"})
        self.assertIn("sticks out", " ".join(p["problem"] for p in v.problems()))
        v.parts.pop()
        v.parts = [p for p in v.parts if sy.part(p["part"])["slot"] != "engine"]
        self.assertIn("engine", [p["where"] for p in sy.validate(v.design())])

    def test_conversions(self):
        d = sy.fit(sy.stock("frigate", "sleek"), "engine1", "afterburner_m2")
        v = sy.VoxelShip.from_design(d)
        self.assertEqual(v.problems(), [])
        self.assertIn("afterburner_m2", [p["part"] for p in v.parts])
        back, left = sy.standard_from(v.design())
        self.assertEqual(left, [])
        self.assertEqual(back["parts"], d["parts"])          # stock plating comes back as plating
        self.assertEqual(sy.stats(back), sy.stats(d))
        v.add_part("cargo_pod_s1", v.skin("port")[30], "port")
        v.add_part("cargo_pod_s1", v.skin("port")[60], "port")
        _, left = sy.standard_from(v.design())
        self.assertEqual(left, ["cargo_pod_s1"] * 2)         # a frigate has one cargo slot, filled already

    def test_ray(self):
        v = sy.VoxelShip.stock("fighter")
        hit = v.ray((0.0, 0.0, 50.0), (0.0, 0.0, -1.0))
        self.assertIsNotNone(hit)
        cell, normal = hit
        self.assertEqual(normal, (0, 0, 1))
        self.assertTrue(v.voxels()[cell])
        self.assertFalse(v.voxels()[tuple(c + n for c, n in zip(cell, normal))])
        cell, normal = v.ray((0.0, 50.0, 0.3), (0.0, -1.0, 0.0))
        self.assertEqual(normal, (0, 1, 0))
        self.assertIsNone(v.ray((0.0, 50.0, 0.0), (0.0, 1.0, 0.0)))
        self.assertIsNone(v.ray((100.0, 100.0, 100.0), (0.0, 0.0, 1.0)))

    def test_design_roundtrip_and_vox(self):
        v = sy.VoxelShip.stock("shuttle", "augmented", "cloth_teal", "energy_green", 4)
        v.place(v.skin("starboard")[:20], "light", mirror=True)
        d = json.loads(json.dumps(v.design()))
        w = sy.VoxelShip.load(d)
        self.assertEqual(w.count(), v.count())
        self.assertEqual(w.parts, v.parts)
        self.assertEqual(sy.stats(d), sy.stats(v.design()))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "shuttle.vox")
            voxel.write_vox(v.vox(), path)
            models, palette, _, _ = voxel.read_vox(path)
            self.assertEqual(sum(len(xyzi) for _, xyzi in models), v.count())
            self.assertEqual(tuple(palette[voxel.RANGES[voxel.GLASS][0]][:3]), sy.kind_colour("glass", "augmented"))


if __name__ == "__main__":
    unittest.main()
