"""Race fleets (procibattle.fleet): ships and orbitals in every style,
factions of each race, their encounters and NPCs, and a galaxy's
factions with what flies in their systems."""

import unittest

from procibattle import atlas, fleet, galaxy, registry

ALIEN = set(atlas.layout("alien").slots)


def mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


class ShipTests(unittest.TestCase):
    def test_every_class_in_every_style(self):
        for style in fleet.STYLE_NAMES:
            for cls in fleet.SHIP_CLASSES:
                with self.subTest(style=style, ship=cls):
                    m = fleet.ship(cls, 2, style)
                    self.assertEqual(m.meta["atlas"], "alien")
                    self.assertLessEqual(mats(m), ALIEN)
                    info = m.meta["ship"]
                    self.assertEqual((info["class"], info["style"]), (cls, style))
                    # long along z, roughly its class's length
                    sx, sy, sz = m.meta["size"]
                    self.assertGreater(sz, fleet.SHIPS[cls]["L"] * 0.8)
                    self.assertEqual(len(info["engines"]), fleet.SHIPS[cls]["engines"])
                    self.assertIn("dock", m.meta["sockets"])

    def test_styles_look_different(self):
        looks = {style: mats(fleet.ship("frigate", 1, style)) for style in fleet.STYLE_NAMES}
        self.assertIn("ichor_green", looks["grown"])
        self.assertIn("ribbed_tube", looks["augmented"])
        self.assertIn("solar_panel", looks["lattice"])
        self.assertNotEqual(looks["plated"], looks["grown"])

    def test_trim_and_glow(self):
        m = fleet.ship("gunship", 1, "plated", trim="gold", glow="energy_violet")
        self.assertTrue({"gold", "energy_violet"} <= mats(m))
        self.assertNotIn("gold", mats(fleet.ship("gunship", 1, "plated", trim=None)))

    def test_stats(self):
        small, big = fleet.ship_stats("fighter"), fleet.ship_stats("cruiser")
        self.assertGreater(small["speed"], big["speed"])
        self.assertGreater(big["threat"], small["threat"])
        self.assertEqual(fleet.ship_stats("frigate", "grown")["shield"], 0)  # they heal instead
        self.assertGreater(fleet.ship_stats("frigate", "grown")["regen"], 0)
        self.assertEqual(fleet.ship_stats("fighter", "lattice")["weapon"], "ion")

    def test_colony_ring_spins(self):
        m = fleet.ship("colony", 1)
        self.assertEqual(m.parts["ring"].parent, "body")
        self.assertEqual(m.meta["spin"]["part"], "ring")


class OrbitalTests(unittest.TestCase):
    def test_every_orbital_in_every_style(self):
        for style in fleet.STYLE_NAMES:
            for kind in fleet.ORBITALS:
                with self.subTest(style=style, orbital=kind):
                    m = fleet.orbital(kind, 3, style)
                    self.assertLessEqual(mats(m), ALIEN)
                    self.assertEqual(m.meta["orbital"]["kind"], kind)
                    self.assertGreaterEqual(m.meta["orbital"]["docks"], 1)
                    self.assertGreater(max(m.meta["size"]), 30.0)
                    self.assertLess(len(m.world_mesh()), 12000)

    def test_rings_spin(self):
        for kind in ("station", "habitat"):
            m = fleet.orbital(kind, 1)
            self.assertIn("ring", m.parts)
            self.assertGreater(m.meta["spin"]["rpm"], 0)
        self.assertNotIn("spin", fleet.orbital("depot", 1).meta)


class FactionTests(unittest.TestCase):
    def test_races(self):
        for theme in fleet.RACE_THEMES:
            with self.subTest(theme=theme):
                f = fleet.faction(theme, 2, "space", 1)
                self.assertEqual(f["style"], fleet.THEME_STYLES[theme])
                self.assertEqual(sorted(f["ships"]), sorted(fleet.SHIP_CLASSES))
                self.assertEqual(set(f["crew"]), set(fleet.CREW_CASTES))
                if theme == "human":
                    self.assertIsNone(f["race"])
                    self.assertEqual(f["crew"]["marine"]["asset"], "characters/cyber")
                else:
                    self.assertEqual(f["race"]["id"].split("-")[0], theme)
                    self.assertEqual(f["crew"]["marine"]["params"]["caste"], "warrior")
                # model refs build through the registry
                ref = f["ships"]["fighter"]
                m = registry.build(ref["asset"], ref["variant"], ref["seed"], **ref["params"])
                self.assertEqual(m.meta["ship"]["style"], f["style"])
                crew = f["crew"]["captain"]
                registry.build(crew["asset"], crew["variant"], crew["seed"], **crew["params"])

    def test_eras(self):
        sci = fleet.faction("furrian", 1, "scifi", 0)
        self.assertNotIn("carrier", sci["ships"])
        self.assertNotIn("shipyard", sci["orbitals"])
        with self.assertRaises(ValueError):
            fleet.faction("furrian", 1, "tribal", 0)
        for e in ("fleet", "flagship"):  # big ships they lack are stood in for
            classes = {s["class"] for s in fleet.encounter(sci, e, 1)["ships"]}
            self.assertLessEqual(classes, set(sci["ships"]))

    def test_encounters(self):
        f = fleet.faction("horror", 4, "space", 2)
        for kind in fleet.ENCOUNTERS:
            with self.subTest(kind=kind):
                e = fleet.encounter(f, kind, 3, player="Ana")
                self.assertTrue(e["ships"])
                self.assertTrue(e["hail"])
                self.assertEqual(e["ships"][0]["offset"], [0.0, 0.0, 0.0])
                self.assertEqual(e["ships"][0]["pilot"]["role"], "captain")
                self.assertGreater(e["threat"], 0)
        self.assertEqual(fleet.encounter(f, "raid", 1)["attitude"], "hostile")
        self.assertEqual(fleet.encounter(f, "trader", 1)["attitude"], "friendly")
        self.assertEqual(fleet.encounter(f, "patrol", 5), fleet.encounter(f, "patrol", 5))

    def test_npcs(self):
        f = fleet.faction("human", 0, "space", 3, temperament="predatory")
        for role in fleet.NPC_ROLES:
            with self.subTest(role=role):
                n = fleet.npc(f, role, 1)
                self.assertTrue(n["name"] and n["title"] and n["lines"])
        self.assertTrue(fleet.npc(f, "trader", 1)["wares"])
        self.assertNotEqual(fleet.npc(f, "trader", 1)["attitude"], "hostile")
        self.assertIn("ship", fleet.npc(f, "quartermaster", 1)["wares"][-1])
        self.assertGreater(fleet.npc(f, "bounty_hunter", 1)["bounty"]["reward"], 0)
        self.assertGreater(fleet.npc(f, "pirate", 1)["demand"], 0)


class GalaxyTests(unittest.TestCase):
    def test_galaxy_factions_have_races(self):
        g = galaxy.Galaxy(seed=2)
        self.assertTrue(g.factions)
        for k, info in enumerate(g.factions):
            self.assertIn(info["race"]["theme"], fleet.RACE_THEMES)
            f = fleet.galaxy_faction(g, k)
            self.assertEqual(f["name"], info["name"])

    def test_presence(self):
        g = galaxy.Galaxy(seed=2)
        cap = g.factions[0]["capital"]
        p = fleet.presence(g, cap)
        self.assertEqual(p["owner_name"], g.factions[0]["name"])
        self.assertGreaterEqual(len(p["orbitals"]), 3)
        self.assertIn(p["traffic"][-1]["kind"], ("fleet", "flagship"))
        free = [i for i, s in enumerate(g.systems) if s.get("owner") is None]
        if free:
            p = fleet.presence(g, free[0])
            self.assertIsNone(p["owner"])
            self.assertEqual(p["traffic"][0]["kind"], "raid")


class KitTests(unittest.TestCase):
    def test_kit(self):
        names = {a.name for a in registry.assets(kit="fleet")}
        self.assertEqual(names, {"ship", "orbital"})
        m = registry.build("fleet/ship", "scout", 1, style="sleek", trim="none", glow="energy_red")
        self.assertIn("energy_red", mats(m))
        clips = registry.clips("fleet/orbital", "station", 1) if hasattr(registry, "clips") else None
        if clips is not None:
            self.assertIn("spin", clips)


if __name__ == "__main__":
    unittest.main()
