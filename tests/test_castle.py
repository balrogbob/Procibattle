import unittest
from collections import Counter

from procibattle import nav, registry
from procibattle.kits import castle as K

ASSET = "castle/castle"


def _unreached(m, g):
    """Rooms (and guard posts on the walls) the way in at the gate can't reach on foot."""
    lab = g.regions()
    home = lab[g.nearest(*m.meta["spots"]["entrance"][0][:3])]
    bad = []
    for r in m.meta["rooms"]:
        if r["climb"]:
            continue
        x0, z0, x1, z1 = r["rect"]
        inside = [n for n in range(len(g.node_y)) if g.walk[n] and abs(g.node_y[n] - r["y"]) < 0.3
                  and x0 < g.centre(n)[0] < x1 and z0 < g.centre(n)[2] < z1]
        top = Counter(int(lab[n]) for n in inside).most_common(1)
        if not top or top[0][0] != home:
            bad.append((r["component"], r["level"], r["kind"]))
    for x, y, z, _ in m.meta["spots"]["guard"]:
        n = g.nearest(x, y, z)
        if lab[n] != home or abs(g.node_y[n] - y) > 0.3:
            bad.append(("guard", x, z))
    return bad


class LayoutTest(unittest.TestCase):
    def test_sites(self):
        for variant in K.VARIANTS:
            for seed in range(4):
                lay = K.layout(variant, seed)
                site = lay["site"]
                names = Counter(site.taken.values())
                towers = 4 + len(K.VARIANTS[variant]["mid"])
                self.assertEqual(sum(1 for n in names if n.startswith("tower")), towers)
                self.assertIn("keep", names)
                self.assertEqual(names["gate"], 24)
                self.assertTrue(lay["walk"] and not set(lay["walk"]) & set(site.taken))
                self.assertGreaterEqual(sum(1 for c in lay["components"] if c["name"].startswith("yard")), 2)
                free = site.free_yard()  # the gate reaches every door in the bailey
                seen = site.reach(free & lay["must"], free)
                self.assertTrue({c for c in lay["must"] if c in free} <= seen, (variant, seed))
                self.assertTrue(lay["tunnel"], (variant, seed))
                self.assertFalse(site.bailey(lay["tunnel"][-1]))  # it comes up outside

    def test_component_plans(self):
        for seed in range(4):
            t = K.tower_plan(seed, ((1, 3), "s"), [((0, 2), "w"), ((3, 2), "e")])
            self.assertTrue(t.is_deck(3) and t.all_reachable())
            self.assertEqual(sorted(d["floor"] for d in t.doors if d["rooms"][1] is None), [0, 2, 2])
            g = K.gatehouse_plan(seed)
            self.assertEqual(Counter(d.get("kind") for d in g.doors if d["rooms"][1] is None),
                             {"gate": 2, "open": 4})
            k = K.keep_plan("keep", seed)
            self.assertEqual(k.base, 2)
            kinds = {r.kind for r in k.rooms}
            self.assertTrue({"great_hall", "treasury", "cell", "interrogation", "deck"} <= kinds)
            self.assertTrue(any(d.get("kind") == "bars" for d in k.doors))
            treasury = next(r for r in k.rooms if r.kind == "treasury")
            self.assertTrue(all(d.get("kind") == "secret" for d in k.doors_of(treasury)))
            self.assertTrue(any(d.get("kind") == "secret" and d["rooms"][1] is None and d["floor"] == k.base - 1
                                for d in k.doors))
            self.assertTrue(k.all_reachable())


class CastleTest(unittest.TestCase):
    def test_everything_is_reachable_from_the_gate(self):
        for variant, seed in (("fort", 0), ("castle", 1)):
            m = registry.build(ASSET, variant, seed)
            self.assertEqual(_unreached(m, nav.from_model(m)), [], (variant, seed))
            g = nav.from_model(m)  # a route from outside the gate to the prisoner below the keep
            cell = m.meta["spots"]["prisoner"][0]
            route = g.path(m.meta["spots"]["entrance"][0][:3], cell[:3])
            self.assertIsNotNone(route)
            self.assertGreater(max(p[1] for p in route), -0.1)
            self.assertLess(min(p[1] for p in route), -3.0)

    def test_gate_doors_and_secrets(self):
        m = registry.build(ASSET, "fort", 1)
        joints = {j["part"]: j for j in m.meta["joints"]}
        gate = m.meta["gate"]
        self.assertEqual(joints["gate/" + gate["portcullis"]]["type"], "slide")
        for part in gate["gates"]:
            self.assertEqual(joints["gate/" + part]["axis"], "y")
        sec = m.meta["secret"]
        self.assertGreaterEqual(len(sec["doors"]), 2)  # the treasury's and the way out
        for d in sec["doors"]:
            self.assertIn(d["part"], m.parts)
            self.assertIn(d["part"], joints)
        self.assertIn(sec["hatch"], joints)
        self.assertLess(sec["ladder"]["bottom"][1], -3.0)
        clips = registry.get(ASSET).clips("fort", 1)
        self.assertIn("open", clips)

    def test_cutaway_levels(self):
        m = registry.build(ASSET, "fort", 0)
        self.assertEqual([f["level"] for f in m.meta["floors"]], [-1, 0, 1, 2, 3])
        down = registry.build(ASSET, "fort", 0, cutaway_floor=-1)
        self.assertFalse([n for n in down.parts if n.split("/")[-1][:3] in ("f0_", "f1_", "f2_", "f3_")])
        self.assertNotIn("f0_ground", down.parts)
        self.assertIn("walls", down.parts)
        self.assertIn("b1_tunnel", down.parts)
        self.assertIn("keep/b1_walls", down.parts)
        one = registry.build(ASSET, "fort", 0, cutaway_floor=1)
        self.assertTrue(any(n.startswith("tower0/f1_") for n in one.parts))
        self.assertFalse(any(n.startswith("tower0/f2_") for n in one.parts))

    def test_spots_and_rooms_are_in_castle_space(self):
        m = registry.build(ASSET, "castle", 0)
        s = m.meta["spots"]
        for name in ("keeper", "loot", "prisoner", "guard", "beds", "entrance"):
            self.assertTrue(s.get(name), name)
        site = m.meta["site"]
        half_w, half_d = site["cols"] + 6, site["rows"] + 6  # the site, its towers and its apron
        for pts in s.values():
            for x, y, z, _ in pts:
                self.assertTrue(abs(x) < half_w and abs(z) < half_d)
        for r in m.meta["rooms"]:  # each room's spots are inside its castle-space rect
            x0, z0, x1, z1 = r["rect"]
            self.assertLess(x0, x1)
            self.assertLess(z0, z1)
        loot = s["loot"][0]
        treasury = [r for r in m.meta["rooms"] if r["kind"] == "treasury"]
        self.assertTrue(any(r["rect"][0] - 0.1 <= loot[0] <= r["rect"][2] + 0.1 and
                            r["rect"][1] - 0.1 <= loot[2] <= r["rect"][3] + 0.1 for r in treasury))

    def test_parts_alone(self):
        for aid, variant in (("castle/keep", "hall"), ("castle/keep", "tower"), ("castle/tower", "square"),
                             ("castle/gatehouse", "gate")):
            m = registry.build(aid, variant, 0)
            g = nav.from_model(m)
            lab = g.regions()
            home = lab[g.nearest(*m.meta["spots"]["entrance"][0][:3])]
            for r in m.meta["rooms"]:
                x0, z0, x1, z1 = r["rect"]
                inside = [n for n in range(len(g.node_y)) if g.walk[n] and abs(g.node_y[n] - r["y"]) < 0.3
                          and x0 < g.centre(n)[0] < x1 and z0 < g.centre(n)[2] < z1]
                top = Counter(int(lab[n]) for n in inside).most_common(1)
                self.assertTrue(top and top[0][0] == home, (aid, variant, r["level"], r["kind"]))
        cut = registry.build("castle/keep", "hall", 0, cutaway_floor=-2)
        self.assertTrue(any(n.startswith("b2_") for n in cut.parts))
        self.assertFalse([n for n in cut.parts if n.startswith(("b1_", "f"))])

    def test_repeatable_and_in_the_atlas(self):
        from procibattle import atlas
        a = registry.build(ASSET, "fort", 2, furnished=False)
        b = registry.build(ASSET, "fort", 2, furnished=False)
        self.assertEqual(len(a.world_mesh().tris), len(b.world_mesh().tris))
        lay = atlas.layout(a)
        for t in a.world_mesh().tris:
            lay.cell(t[6])


if __name__ == "__main__":
    unittest.main()
