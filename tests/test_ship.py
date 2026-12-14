import math
import unittest
from collections import Counter

import numpy as np

from procibattle import atlas, encounters, levelpack, nav, plan as P, registry, shipplan as SP, texgen
from procibattle.kits import ship as S, spaceship as SS, walkable as W

LAY = atlas.layout("ship")


def mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


def unreached(m, g, start):
    """Rooms (but stairwells) with no floor joined to `start`, ladders counting as joins."""
    lab = g.regions()
    parent = {}

    def find(a):
        while parent.get(a, a) != a:
            a = parent[a]
        return a
    for k in m.meta["links"]:
        a, b = find(lab[g.nearest(*k["bottom"][0])]), find(lab[g.nearest(*k["top"][0])])
        if a != b:
            parent[a] = b
    home = find(lab[g.nearest(*start)])
    joined = np.array([find(v) == home for v in lab])
    xs = g.origin[0] + (g.node_ix + 0.5) * g.cell
    zs = g.origin[1] + (g.node_iz + 0.5) * g.cell
    out = []
    for r in m.meta["rooms"]:
        if r["kind"] == "stairwell":
            continue
        x0, z0, x1, z1 = r["rect"]
        inside = (xs > x0) & (xs < x1) & (zs > z0) & (zs < z1) & (np.abs(g.node_y - r["y"]) < 0.4)
        if not np.any(inside & joined):
            out.append((r["kind"], r["floor"]))
    return out


class PlanTest(unittest.TestCase):
    def check(self, p, key, space):
        h = p.meta["hull"]
        self.assertTrue(p.all_reachable(), key)
        outside = [d for d in p.doors if d["rooms"][1] is None]
        self.assertEqual(len(outside), 1, key)
        for f in range(len(p.floors)):
            cells = [c for r in p.rooms_on(f) for c in r.cells]
            self.assertEqual(len(cells), len(set(cells)), (key, f))
            y0 = p.floors[f]["y"]
            for (i, j) in cells:   # every room inside the hull, with room for its walls
                edge = abs(p.x(i)) + P.C / 2
                for z in (p.z(j) - P.C / 2 + 0.01, p.z(j), p.z(j) + P.C / 2 - 0.01):
                    for y in (y0 + 0.05, y0 + min(p.floors[f]["height"], 2.2)):
                        if space or f < p.base:
                            self.assertLessEqual(edge, SP.half_width(h, z, y) + 1e-6, (key, f, (i, j), z, y))

    def test_sea(self):
        for kind in SP.SHIP_KINDS:
            for seed in range(3):
                p = SP.generate(kind, seed)
                self.check(p, (kind, seed), False)
                self.assertEqual(p.meta["waterline"], -SP.SEA[kind]["draft"])
                self.assertEqual(p.floors[p.base]["y"], 0.0)
                self.assertTrue(any(r.kind == "deck" for r in p.rooms_on(p.base)), kind)
            self.assertEqual(SP.generate(kind, 1).to_dict(), SP.generate(kind, 1).to_dict())
        kinds = Counter(r.kind for r in SP.generate("galleon", 0).rooms)
        for k in ("gun_deck", "great_cabin", "magazine", "hold"):
            self.assertGreater(kinds[k], 0, k)
        kinds = Counter(r.kind for r in SP.generate("freighter", 0).rooms)
        self.assertGreaterEqual(kinds["crew_cabin"], 4)
        self.assertEqual(kinds["bridge"], 1)

    def test_space(self):
        for kind in SP.SPACESHIP_KINDS:
            for seed in range(3):
                p = SP.generate(kind, seed, space=True)
                self.check(p, (kind, seed), True)
                self.assertEqual(p.floors[0]["y"], 0.0)
                self.assertLess(p.meta["ground"], p.meta["hull"]["bottom"])
                self.assertFalse(any(r.kind == "deck" for r in p.rooms))
        self.assertEqual(len(SP.generate("corvette", 0, space=True).floors), 3)
        cargo = SP.generate("freighter", 0, space=True)
        door = next(d for d in cargo.doors if d["rooms"][1] is None)
        self.assertEqual((cargo.rooms[door["rooms"][0]].kind, door["side"]), ("cargo_bay", "n"))
        with self.assertRaises((KeyError, ValueError)):
            SP.generate("ark", 0)


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sea = {v: registry.build("walkable/ship", v, 1) for v in SP.SHIP_KINDS}
        cls.space = {v: registry.build("walkable/spaceship", v, 1) for v in SP.SPACESHIP_KINDS}

    def test_materials_and_meta(self):
        lay = set(LAY.slots)
        for v, m in list(self.sea.items()) + list(self.space.items()):
            self.assertTrue(mats(m) <= lay, (v, mats(m) - lay))
            self.assertIn("hull", m.parts)
            self.assertTrue(m.meta["spots"]["entrance"])
            for t in m.world_mesh().tris[::97]:
                for uv in t[3:6]:
                    self.assertTrue(all(-1e-6 <= c <= 1 + 1e-6 for c in uv), (v, t[6], uv))
            parts = set(m.parts)
            for c in m.meta.get("colliders", []):
                self.assertIn(c["part"], parts, (v, c["part"]))
        for v, m in self.sea.items():
            info = m.meta["ship"]
            self.assertEqual(info["waterline"], -SP.SEA[v]["draft"])
            lo, hi = m.world_mesh().bounds()
            self.assertLess(lo[1], info["waterline"])                 # the keel under the water
            self.assertAlmostEqual(hi[2], SP.SEA[v]["L"] / 2, delta=SP.SEA[v]["L"] * 0.3 + 0.5)
        g = self.sea["galleon"]
        self.assertEqual(len(g.meta["ship"]["masts"]), 3)
        names = " ".join(g.parts)
        for piece in ("cannon", "hammock", "ships_wheel", "rigging", "bulwark", "chart_table"):
            self.assertIn(piece, names, piece)
        self.assertIn("sailcloth", mats(g))
        self.assertNotIn("sailcloth", mats(registry.build("walkable/ship", "galleon", 1, sails=False)))
        names = " ".join(self.sea["freighter"].parts)
        for piece in ("containers", "cranes", "helm_console", "engine_block", "ship_bunk", "radar_mast"):
            self.assertIn(piece, names, piece)
        self.assertIn("deck_gun", " ".join(self.sea["patrol"].parts))
        for v, m in self.space.items():
            s = m.meta["spaceship"]
            self.assertLess(s["ground"], 0)
            self.assertAlmostEqual(min(v_[1] for t in m.world_mesh().tris for v_ in t[:3]), s["ground"], 2)
            for part in ("landing_gear", "engines", "boarding", "roof_hull"):
                self.assertIn(part, m.parts, (v, part))
        names = " ".join(self.space["corvette"].parts)
        for piece in ("flight_console", "holo_table", "reactor_core", "bunk_pod", "weapon_locker"):
            self.assertIn(piece, names, piece)
        self.assertEqual(self.space["freighter"].meta["spaceship"]["door"], "n")
        rotten, fresh = mats(self.space["derelict"]), mats(self.space["freighter"])
        for mat in ("rust", "dirty_floor", "dead_panel"):
            self.assertIn(mat, rotten)
            self.assertNotIn(mat, fresh)
        self.assertIn("engine_glow", fresh)
        self.assertNotIn("engine_glow", rotten)

    def test_walk_everywhere(self):
        for v, m in list(self.sea.items()) + list(self.space.items()):
            key = "gangway" if "ship" in m.meta else "hatch"
            g = nav.from_model(m)
            self.assertEqual(unreached(m, g, m.meta["spots"][key][0][:3]), [], v)
            for k in m.meta["links"]:
                if not k["climb"]:
                    self.assertIsNotNone(g.path(k["bottom"][0], k["top"][0]), (v, k))

    def test_cutaway(self):
        g = self.sea["galleon"]
        cut = W.cutaway(g, -1)
        self.assertFalse(any("rigging" in n or "bulwark" in n for n in cut.parts))
        self.assertIn("hull", cut.parts)
        c = W.cutaway(self.space["corvette"], 0)
        self.assertNotIn("roof_hull", c.parts)
        self.assertNotIn("f1_hull", c.parts)
        self.assertIn("f0_hull", c.parts)

    def test_repeatable_and_params(self):
        a = registry.build("walkable/ship", "cog", 2)
        b = registry.build("walkable/ship", "cog", 2)
        self.assertEqual(len(a.world_mesh().tris), len(b.world_mesh().tris))
        self.assertEqual(a.meta["rooms"], b.meta["rooms"])
        bare = registry.build("walkable/spaceship", "shuttle", 2, furnished=False)
        full = registry.build("walkable/spaceship", "shuttle", 2)
        self.assertLess(len(bare.world_mesh().tris), len(full.world_mesh().tris))
        rotted = registry.build("walkable/spaceship", "explorer", 0, decay=0.9)
        self.assertEqual(rotted.meta["spaceship"]["decay"], 0.9)
        self.assertIn("rust", mats(rotted))

    def test_encounters_and_pack(self):
        e = encounters.place(self.sea["galleon"], level=2, seed=0)
        self.assertEqual(e["theme"], "ship")
        self.assertGreater(len(e["encounters"]), 3)
        foes = {sp["enemy"]["variant"] for x in e["encounters"] for sp in x["spawns"]}
        self.assertTrue(foes <= set(encounters.POOLS["ship"]), foes)
        self.assertEqual(encounters.place(self.sea["freighter"], level=2, seed=0)["theme"], "modern")
        self.assertEqual(encounters.place(self.space["corvette"], level=2, seed=0)["theme"], "cyber")
        dead = encounters.place(self.space["derelict"], level=2, seed=0)
        self.assertEqual(dead["theme"], "derelict")
        foes = {sp["enemy"]["variant"] for x in dead["encounters"] for sp in x["spawns"]}
        self.assertTrue(foes <= set(encounters.POOLS["derelict"]), foes)
        d, _ = levelpack.pack(self.sea["cog"], level=2, seed=0)
        self.assertEqual(d["ambient"], "amb_river")
        d, _ = levelpack.pack(self.space["derelict"], level=2, seed=0)
        self.assertEqual((d["ambient"], d["music"]), ("amb_wind", "dungeon"))


class PartsTest(unittest.TestCase):
    def test_atlas(self):
        self.assertEqual(len(LAY.slots), len(set(LAY.slots)))
        self.assertLessEqual(len(LAY.slots), 128)
        tiles = texgen.layout_tiles("ship", tile=32)
        self.assertEqual(set(tiles), set(LAY.slots))

    def test_furniture_and_craft(self):
        lay = set(LAY.slots)
        for aid, names in (("ship/furniture", S.PIECES), ("spaceship/furniture", SS.PIECES),
                           ("ship/boat", S.BOATS), ("spaceship/craft", SS.CRAFT)):
            for name in names:
                m = registry.build(aid, name, 0)
                tris = m.world_mesh().tris
                self.assertTrue(tris, name)
                self.assertTrue({t[6] for t in tris} <= lay, (name, {t[6] for t in tris} - lay))
                if aid.endswith("furniture"):
                    ys = [v[1] for t in tris for v in t[:3]]
                    self.assertGreaterEqual(min(ys), -0.01, name)
                lo, hi = m.world_mesh().bounds()
                self.assertTrue(all(math.isfinite(c) and abs(c) < 30 for c in lo + hi), (name, lo, hi))
        boat = registry.build("ship/boat", "rowboat", 0)
        self.assertLess(boat.meta["waterline"], 0)

    def test_names(self):
        from procibattle import shiptex
        names = {shiptex.ship_name(np.random.default_rng(k)) for k in range(12)}
        self.assertGreater(len(names), 6)
        self.assertTrue(all(2 < len(n) <= 9 for n in names), names)

if __name__ == "__main__":
    unittest.main()
