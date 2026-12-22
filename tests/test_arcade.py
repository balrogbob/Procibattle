"""The tower defence and shoot-em-up kits (towers at three levels, creeps,
path tiles, props, projectiles and whole maps with waves; player ships,
enemies, bosses, bullets, pickups, backdrops and scrolling stages) and the
arcade atlas layout they share."""

import importlib
import math
import pkgutil
import unittest

import procibattle
from procibattle import assembly as asm
from procibattle import atlas, registry, texgen

# centred on their own origin: they fly
FLYING = {"towerdefence/projectile", "shmup/ship", "shmup/enemy", "shmup/boss", "shmup/bullet"}


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_in_their_layouts(self):
        seen = 0
        slots = {k: set(atlas.layout(k).slots) for k in ("arcade", "folk")}
        for kit in ("towerdefence", "shmup"):
            for a in registry.assets(kit=kit):
                want = "folk" if a.name == "creep" else "arcade"
                self.assertEqual(a.layout, want, a.id)
                if a.name in ("map", "stage"):
                    continue
                for v in a.variants:
                    for seed in (0, 1):
                        m = a.build(v, seed)
                        with self.subTest(asset=a.id, variant=v, seed=seed):
                            self.assertGreater(m.triangle_count(), 0)
                            self.assertLessEqual(materials(m) - slots[want], set())
                            lo, hi = m.world_mesh().bounds()
                            if a.id not in FLYING:
                                self.assertGreater(lo[1], -0.11)
                            self.assertLess(hi[1], 30.0)
                    seen += 1
        self.assertGreater(seen, 75)

    def test_every_arcade_material_has_a_painter(self):
        tiles = texgen.layout_tiles("arcade", tile=32)
        lay = atlas.layout("arcade")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual(len(lay.slots), 128)
        self.assertLessEqual({"crystal_core", "spawn_swirl", "shot_yellow", "laser_cyan", "boss_eye", "starfield"},
                             set(lay.unlit))
        self.assertEqual(tiles["range_ring"].shape[-1], 4)                  # cut out

    def test_new_names_are_the_arcade_painters(self):
        from procibattle import arcadetex
        lay = atlas.layout("arcade")
        self.assertEqual(set(arcadetex.PAINTERS), set(atlas.ARCADE_COLOURS))
        self.assertLessEqual(set(arcadetex.PAINTERS), set(lay.slots))
        for info in pkgutil.iter_modules(procibattle.__path__):
            if info.name.endswith("tex") and info.name != "arcadetex":
                other = importlib.import_module("procibattle." + info.name)
                self.assertFalse(set(arcadetex.PAINTERS) & set(getattr(other, "PAINTERS", {})), info.name)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("towerdefence/tile", "rocks"), ("towerdefence/prop", "crates"), ("shmup/backdrop", "city")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)


class TowerDefenceTests(unittest.TestCase):
    def test_towers_level_up(self):
        a = registry.get("towerdefence/tower")
        for v in a.variants:
            ms = [a.build(v, 0, level=lv) for lv in (1, 2, 3)]
            with self.subTest(variant=v):
                for lo, hi in zip(ms, ms[1:]):
                    self.assertGreater(hi.meta["height"], lo.meta["height"])
                    self.assertGreaterEqual(hi.meta["range"], lo.meta["range"])
                    self.assertGreater(hi.meta["damage"], lo.meta["damage"])
                self.assertIsNotNone(ms[0].meta["upgrade"])
                self.assertIsNone(ms[2].meta["upgrade"])
                self.assertIn("muzzle", asm.sockets(ms[0]))
                self.assertIn(ms[0].meta["targets"], ("ground", "air", "both"))
                self.assertEqual(ms[0].meta["cell"], [4.0, 4.0])
                self.assertIn("aim", a.clips(v, 0))
        self.assertGreater(registry.build("towerdefence/tower", "frost", 0).meta["slow"], 0)
        self.assertGreater(registry.build("towerdefence/tower", "tesla", 0).meta["chain"], 0)
        self.assertEqual(registry.build("towerdefence/tower", "missile", 0).meta["targets"], "air")

    def test_creeps_carry_their_stats(self):
        a = registry.get("towerdefence/creep")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                for key in ("hp", "speed", "armour", "bounty", "lives"):
                    self.assertIn(key, m.meta)
                self.assertIn("walk", a.clips(v, 0))
        self.assertTrue(a.build("bat", 0).meta["flying"])
        self.assertGreater(a.build("boss", 0).meta["hp"], a.build("brute", 0).meta["hp"])

    def test_path_tiles_link(self):
        links = {"straight": {"n", "s"}, "corner": {"n", "e"}, "tee": {"n", "e", "s"}, "cross": set("nesw")}
        for v, want in links.items():
            for theme in ("meadow", "volcano"):
                m = registry.build("towerdefence/tile", v, 0, theme=theme)
                lo, hi = m.world_mesh().bounds()
                with self.subTest(variant=v, theme=theme):
                    self.assertEqual(set(m.meta["links"]), want)
                    self.assertAlmostEqual(hi[0] - lo[0], 4.0, places=1)
                    self.assertTrue(m.meta["blocked"])
        self.assertTrue(registry.build("towerdefence/tile", "pad", 0).meta["buildable"])

    def test_maps_lead_from_portal_to_core(self):
        a = registry.get("towerdefence/map")
        for v in a.variants:
            m = a.build(v, 2)
            with self.subTest(variant=v):
                path = m.meta["path"]
                self.assertEqual(path[0], m.meta["spawn"])
                self.assertEqual(path[-1], m.meta["goal"])
                for (x0, z0), (x1, z1) in zip(path, path[1:]):     # turns at right angles
                    self.assertTrue(math.isclose(x0, x1) or math.isclose(z0, z1))
                half = m.meta["footprint"][0] / 2
                self.assertAlmostEqual(path[0][0], -half + 2.0)
                self.assertAlmostEqual(path[-1][0], half - 2.0)
                self.assertGreater(len(m.meta["pads"]), 3)
                grid = m.meta["grid"]
                for x, z in m.meta["pads"]:
                    c, r = int((x + half) // 4), int((z + half) // 4)
                    self.assertEqual(grid[r][c], "pad")
                self.assertIn("core", m.parts)
                self.assertIn("portal", m.parts)
        waves = a.build("meadow", 0, waves=12).meta["waves"]
        self.assertEqual(len(waves), 12)
        self.assertIn("boss", waves[5]["creeps"])
        for w in waves:
            for c in w["creeps"]:
                self.assertIn(c, registry.get("towerdefence/creep").variants)

    def test_maps_laid_out_by_hand(self):
        from procibattle.kits import towerdefence as td
        path = [(2, 0), (2, 1), (2, 2), (3, 2), (4, 2), (4, 1)]
        p = td.plan("desert", 3, 28.0, path=path, ground={(3, 1): "pad", (0, 0): "water", (6, 6): "pad"})
        self.assertEqual([t[2] for t in p["tiles"][:6]], ["spawn", "straight", "corner", "straight", "corner", "goal"])
        self.assertEqual((p["kinds"][1][3], p["kinds"][0][0], p["kinds"][0][2]), ("pad", "water", "path"))
        self.assertIn([12.0, 12.0], p["meta"]["pads"])
        self.assertEqual(p["meta"]["grid"][0][0], "blocked")
        other = td.plan("desert", 3, 28.0, path=path[:3] + [(1, 2)])     # the far side stays as it was
        self.assertEqual(p["kinds"][5][:5], other["kinds"][5][:5])
        m = td.map_("desert", 3, 28.0, path=path)
        self.assertEqual(m.meta["spawn"], [-4.0, -12.0])
        self.assertEqual(m.parts["portal"].offset[2], -12.0 - 1.2)         # behind the first step, which goes south
        for bad in ([(0, 0), (1, 0)], [(0, 0), (1, 1), (2, 1)], [(0, 0), (1, 0), (0, 0)], [(0, 0), (1, 0), (1, -1)]):
            with self.assertRaises(ValueError):
                td.plan("desert", 3, 28.0, path=bad)
        with self.assertRaises(ValueError):
            td.plan("desert", 3, 28.0, ground={(0, 0): "lava"})

    def test_props_move(self):
        a = registry.get("towerdefence/prop")
        for v in ("crystal_core", "spawn_portal", "spike_trap"):
            self.assertIn("run", a.clips(v, 0))
        self.assertTrue(a.build("crystal_core", 0).meta["goal"])
        lo, hi = a.build("range_ring", 0).world_mesh().bounds()
        self.assertAlmostEqual(hi[0] - lo[0], 1.0, places=3)


class ShmupTests(unittest.TestCase):
    def test_ships_bank_and_shoot(self):
        a = registry.get("shmup/ship")
        for v in a.variants:
            m = a.build(v, 0)
            s = asm.sockets(m)
            with self.subTest(variant=v):
                self.assertIn("muzzle_0", s)
                self.assertIn("engine", s)
                self.assertGreater(s["muzzle_0"]["pos"][2], 0.0)          # forward is +z
                self.assertLess(m.meta["hitbox"], 0.5)
                self.assertIn("bank", a.clips(v, 0))
        self.assertGreater(len([k for k in asm.sockets(a.build("gunship", 0)) if k.startswith("muzzle")]), 3)

    def test_enemies_and_bosses(self):
        for v in registry.get("shmup/enemy").variants:
            m = registry.build("shmup/enemy", v, 0)
            with self.subTest(variant=v):
                self.assertGreater(m.meta["hp"], 0)
                self.assertGreater(m.meta["score"], 0)
        a = registry.get("shmup/boss")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertIn("weak_point", asm.sockets(m))
                self.assertGreater(m.meta["turrets"], 0)
                self.assertIn("boss_eye", materials(m))
                self.assertIn("attack", a.clips(v, 0))
        serpent = a.build("serpent", 0)
        segs = [p for p in serpent.parts if p.startswith("seg_")]
        self.assertEqual(len(segs), 10)
        self.assertEqual(serpent.parts["seg_1"].parent, "seg_0")

    def test_pickups_spin(self):
        a = registry.get("shmup/pickup")
        for v in a.variants:
            self.assertIn("spin", a.clips(v, 0))
        self.assertIn("power_shield", materials(a.build("shield", 0)))

    def test_stages_scroll(self):
        a = registry.get("shmup/stage")
        for v in a.variants:
            m = a.build(v, 0, length=96.0, waves=6)
            with self.subTest(variant=v):
                self.assertEqual(m.meta["footprint"], [24.0, 96.0])
                waves = m.meta["waves"]
                self.assertEqual(len(waves), 7)
                self.assertEqual(waves[-1]["boss"], m.meta["boss"])
                self.assertIn(m.meta["boss"], registry.get("shmup/boss").variants)
                ats = [w["at"] for w in waves]
                self.assertEqual(ats, sorted(ats))
                for w in waves[:-1]:
                    self.assertIn(w["enemy"], registry.get("shmup/enemy").variants)
                    self.assertGreater(len(w["path"]), 1)
