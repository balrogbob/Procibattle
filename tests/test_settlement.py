import unittest

from procibattle import atlas, registry, settlement as ST


def mats(m):
    return {t[6] for t in m.world_mesh().tris}


class KitTests(unittest.TestCase):
    def test_every_building_fits_its_footprint_and_atlas(self):
        slots = set(atlas.ALIEN_SLOTS)
        for race in ST.RACES:
            for era in ST.ERAS:
                for kind in ST.kinds(race, era):
                    for floors in (0, 40):
                        with self.subTest(race=race, era=era, kind=kind, floors=floors):
                            m = registry.build("settlement/building", kind, 3, race=race, era=era, floors=floors)
                            lo, hi = m.world_mesh().bounds()
                            fp = ST.footprint(kind, {"race": race, "era": era, "floors": floors})
                            self.assertGreaterEqual(lo[0], fp[0] - 1e-6)
                            self.assertGreaterEqual(lo[2], fp[1] - 1e-6)
                            self.assertLessEqual(hi[0], fp[2] + 1e-6)
                            self.assertLessEqual(hi[2], fp[3] + 1e-6)
                            self.assertGreaterEqual(lo[1], -1e-6)
                            self.assertLessEqual(mats(m), slots)
                            info = m.meta["settlement"]
                            self.assertEqual((info["race"], info["era"], info["kind"]), (race, era, kind))
                            self.assertTrue(m.meta["colliders"])
                            self.assertIn("door", m.meta["spots"])

    def test_floors_and_ports(self):
        lo = registry.build("settlement/building", "tower", 0, race="robotic", era="space", floors=1)
        hi = registry.build("settlement/building", "tower", 0, race="robotic", era="space", floors=40)
        self.assertEqual(lo.meta["settlement"]["floors"], ST.recipe("robotic", "space", "tower")["lo"])
        self.assertGreater(hi.meta["settlement"]["height"], lo.meta["settlement"]["height"] * 1.5)
        self.assertNotIn("port", ST.kinds("furrian", "tribal"))
        self.assertNotIn("port", ST.kinds("horror", "modern"))
        pad = registry.build("settlement/building", "port", 0, race="horror", era="scifi")
        self.assertIn("pad", pad.meta["spots"])
        early = registry.build("settlement/building", "port", 0, race="horror", era="tribal")
        self.assertEqual(early.meta["settlement"]["era"], "scifi")   # the first era that has one

    def test_races_build_differently(self):
        looks = {race: mats(registry.build("settlement/building", "dwelling", 0, race=race, era="tribal"))
                 for race in ST.RACES}
        self.assertEqual(len({frozenset(v) for v in looks.values()}), len(ST.RACES))
        self.assertIn("hide_brown", looks["furrian"])
        self.assertIn("membrane_dark", looks["horror"])
        eras = {era: ST.recipe("humanoid", era, "dwelling")["shape"] for era in ST.ERAS}
        self.assertEqual(eras["tribal"], "hut")
        self.assertEqual(eras["space"], "dome")

    def test_props(self):
        slots = set(atlas.ALIEN_SLOTS)
        for race in ST.RACES:
            for era in ST.ERAS:
                for v in ST.PROPS:
                    m = registry.build("settlement/prop", v, 1, race=race, era=era)
                    self.assertLessEqual(mats(m), slots, (race, era, v))
                    lo, hi = m.world_mesh().bounds()
                    self.assertTrue(-2.0 <= lo[0] and hi[0] <= 2.0 and -2.0 <= lo[2] and hi[2] <= 2.0, (race, era, v))


class RegionTests(unittest.TestCase):
    def test_race_region(self):
        from procibattle import region
        r = region.generate("horror", era="scifi", race="horror", seed=2, size=128)
        self.assertEqual(r.race, ("horror", "scifi"))
        self.assertEqual(r.era, "cyber")
        self.assertTrue(r.settlements)
        self.assertEqual(r.data()["race"], ["horror", "scifi"])
        items = r.instances()
        assets = {p["asset"] for p in items}
        self.assertIn("settlement/building", assets)
        self.assertIn("settlement/prop", assets)
        for bad in ("suburbs/house", "town/building", "cyber/tower", "megablock/shell", "city/car", "castle/castle"):
            self.assertNotIn(bad, assets)
        self.assertIn("horror/plant", assets)
        for p in items:
            if p["asset"].startswith("settlement/"):
                self.assertEqual((p["params"]["race"], p["params"]["era"]), ("horror", "scifi"))
        town = next(s for s in r.settlements if s.kind in ("town", "city"))
        self.assertIn("temple", [p["variant"] for p in town.landmarks])
        folk = ST.residents(r, world=1)
        self.assertTrue(folk)
        self.assertEqual({f["model"]["asset"] for f in folk}, {"alien/species"})
        self.assertIn("guard", {f["role"] for f in folk})
        self.assertEqual(ST.residents(region.generate("temperate", seed=2, size=64)), [])

    def test_tribal_villages(self):
        from procibattle import region
        r = region.generate("temperate", era="tribal", race="furrian", seed=1, size=128)
        self.assertEqual(r.era, "medieval")
        self.assertFalse([s for s in r.settlements if s.kind == "city"])
        self.assertTrue([s for s in r.settlements if s.kind == "village"])
        variants = {p["variant"] for p in r.instances() if p["asset"] == "settlement/building"}
        self.assertIn("dwelling", variants)


class LevelTests(unittest.TestCase):
    def test_region_alien_is_a_level(self):
        from procibattle import levelpack
        m = registry.build("region/alien", "cybernetic", 1, era="tribal", world=3)
        self.assertEqual(m.meta["region"]["race"], ["cybernetic", "tribal"])
        self.assertTrue(m.meta["region"]["settlements"])
        spots = m.meta["spots"]
        self.assertTrue(spots.get("resident") and spots.get("start"))
        self.assertTrue(all(f["model"]["asset"] == "alien/species" and f["model"]["seed"] == 3
                            for f in m.meta["residents"]))
        data, grid = levelpack.pack(m, encounters=False)
        self.assertEqual((data["ambient"], data["music"]), ("amb_wind", "exploration"))
        s = spots["start"][0]
        self.assertIsNotNone(grid.nearest(s[0], s[1], s[2], radius=4.0))


class LandingTests(unittest.TestCase):
    def test_race_world_has_their_towns(self):
        from procibattle import landing, space
        site = landing.Landing(space.planet("terran", 1, theme="humanoid", inhabited=True, era="space"), seed=1,
                               size=64)
        self.assertEqual(site.race, "humanoid")
        self.assertEqual(site.style, "humanoid")
        self.assertTrue(site.inhabited)
        self.assertEqual(site.region().race, ("humanoid", "space"))
        self.assertTrue(site.residents())
        self.assertEqual(site.info()["race"], "humanoid")
        wild = landing.Landing(space.planet("terran", 2, theme="furrian", inhabited=False), seed=1, size=64)
        self.assertEqual(wild.era, "tribal")
        self.assertTrue(wild.colony)
        self.assertTrue(wild.region().settlements)


if __name__ == "__main__":
    unittest.main()
