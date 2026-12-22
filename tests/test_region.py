import json
import os
import tempfile
import unittest
from collections import Counter

import numpy as np

from procibattle import atlas, encounters, region as R, regioneras as E, registry
from procibattle.assembly import FALLBACK

_CACHE = {}


def gen(style="temperate", era="modern", seed=0, size=128, **kw):
    key = (style, era, seed, size, tuple(sorted(kw.items())))
    if key not in _CACHE:
        _CACHE[key] = R.generate(style, era, seed, size=size, **kw)
    return _CACHE[key]


class GenerationTest(unittest.TestCase):
    def test_every_style_and_era_generates(self):
        for style in R.STYLES:
            r = gen(style, "modern", 1)
            self.assertEqual(r.types.shape, (r.size, r.size))
            self.assertEqual(r.heights.shape, (r.size + 1, r.size + 1))
            self.assertTrue(r.name)
            self.assertTrue(np.all(np.isfinite(r.heights)), style)
        for era in R.ERAS:
            r = gen("temperate", era, 2)
            self.assertTrue(r.settlements, era)
            for p in r.placed:
                registry.get(p["asset"])

    def test_bad_names_are_refused(self):
        with self.assertRaises(ValueError):
            R.generate("lava", "modern", 0, size=64)
        with self.assertRaises(ValueError):
            R.generate("temperate", "future", 0, size=64)

    def test_deterministic(self):
        a = R.generate("coast", "medieval", 4, size=128)
        b = R.generate("coast", "medieval", 4, size=128)
        self.assertEqual(a.at, b.at)
        self.assertEqual(json.dumps(a.data()), json.dumps(b.data()))
        self.assertEqual(json.dumps(a.placed), json.dumps(b.placed))

    def test_coast_has_sea_and_land(self):
        r = gen("coast", "modern", 0)
        c = Counter(R.TYPES[t] for t in r.types.ravel())
        self.assertGreater(c["water"], 0)
        self.assertGreater(c["water"], 0.05 * r.size ** 2)
        self.assertLess(c["water"], 0.8 * r.size ** 2)

    def test_settlement_counts(self):
        r = R.generate("temperate", "modern", 3, size=256, settlements={"city": 1, "town": 1, "village": 1, "farm": 2})
        kinds = Counter(s.kind for s in r.settlements)
        self.assertEqual(kinds["city"], 1)
        self.assertGreaterEqual(kinds["town"] + kinds["village"] + kinds["farm"], 2)

    def test_settlements_do_not_overlap(self):
        r = gen("temperate", "modern", 0, 256)
        for k, a in enumerate(r.settlements):
            for b in r.settlements[k + 1:]:
                apart = a.rect[2] <= b.rect[0] or b.rect[2] <= a.rect[0] or \
                    a.rect[3] <= b.rect[1] or b.rect[3] <= a.rect[1]
                self.assertTrue(apart, (a.name, b.name))


class LandmarkTest(unittest.TestCase):
    def test_modern_city_has_big_sites(self):
        r = R.generate("temperate", "modern", 1, size=256, settlements={"city": 1})
        city = next(s for s in r.settlements if s.kind == "city")
        have = Counter(p["asset"] for p in city.landmarks)
        self.assertIn("walkable/hospital", have)
        self.assertIn("walkable/station", have)
        self.assertTrue(have["walkable/school"] or have["sports/field"])
        self.assertIn("walkable/mall", have)
        # the budget leaves room for ordinary blocks
        self.assertGreater(len(city.lots), len(city.landmarks))

    def test_landmarks_do_not_overlap(self):
        r = R.generate("temperate", "modern", 0, size=256, settlements={"city": 1, "town": 1})
        for s in r.settlements:
            boxes = [p["extent"] for p in s.landmarks if "extent" in p]
            for k, a in enumerate(boxes):
                for b in boxes[k + 1:]:
                    apart = a[2] <= b[0] + 0.01 or b[2] <= a[0] + 0.01 or a[3] <= b[1] + 0.01 or b[3] <= a[1] + 0.01
                    self.assertTrue(apart, (s.name, a, b))

    def test_decay_abandons_sites(self):
        r = R.generate("temperate", "modern", 1, size=256, settlements={"city": 1}, decay=1.0)
        vs = {p["variant"] for p in r.landmarks()}
        self.assertTrue(vs & {"abandoned", "dead_strip"}, vs)

    def test_medieval_towns_have_walls_and_castle(self):
        r = R.generate("temperate", "medieval", 1, size=256, settlements={"city": 1})
        assets = Counter(p["asset"] for p in r.placed)
        self.assertIn("castle/castle", assets)
        self.assertTrue(any("wall" in a or "tower" in a or "gate" in a for a in assets), assets)

    def test_landmarks_listed_in_data(self):
        r = R.generate("temperate", "modern", 1, size=256, settlements={"city": 1})
        d = r.data()
        n = sum(len(s["landmarks"]) for s in d["settlements"])
        self.assertEqual(n, len(r.landmarks()))
        self.assertGreater(n, 0)


class SettingsTest(unittest.TestCase):
    """The settings in regioneras.py: every table is whole and every town is its own."""

    def things(self, e):
        """Every (asset, variant) a table names."""
        out = {x[:2] for v in e["catalogue"].values() for x in v} | set(e["farm"]) | set(e["trees"]) | set(e["yard"])
        out |= {e["road"], e["lamp"], e.get("junction", e["road"]), e["square"]["tile"]}
        for table in (e["landmarks"], e.get("winter", {})):
            for sites in table.values():
                for i in sites:
                    out |= set(i) if isinstance(i, list) else {i}
        for a, vs in e["farm_props"]:
            out |= {(a, v) for v in vs}
        for k in ("square", "park"):
            out |= {e[k]["centre"]} | set(e[k]["ring"])
        if "wall" in e:
            out |= {e["wall"]["run"], e["wall"]["gate"][:2], e["wall"]["corner"][:2]}
        for f in e["fields"] or ():
            a, _, v = f.rpartition("/")
            out.add((a or "town/field", v))
        return out

    def test_tables_name_real_assets_and_known_footprints(self):
        for era, e in E.ERAS.items():
            self.assertIn(e["style"], R.STYLES)
            self.assertIn("house", e["catalogue"])
            for a, v in self.things(e):
                self.assertIn(v, registry.get(a).variants, (era, a))
            sites = {x[:2] for v in e["catalogue"].values() for x in v} | set(e["farm"])
            for t in (e["landmarks"], e.get("winter", {})):
                sites |= {x for v in t.values() for i in v for x in (i if isinstance(i, list) else [i])}
            for a, v in sites:
                self.assertIsNotNone(R.footprint(a, v), (era, a, v))

    def test_every_material_has_a_stand_in(self):
        """A chunk is built into one atlas; nothing may fall back to plain metal for want of a match."""
        for era, e in E.ERAS.items():
            lay = atlas.layout(e["layout"])
            used = {t[6] for a, v in self.things(e) for p in registry.build(a, v, 0).parts.values()
                    for t in p.mesh.tris}
            used |= set(R.GROUND["temperate"].values()) | set(R.GROUND[R.STYLES[e["style"]]["palette"]].values())
            lost = [k for k in used if k not in lay.slots and not any(x in lay.slots for x in FALLBACK.get(k, ()))]
            self.assertEqual(lost, [], era)

    def test_towns_have_their_landmarks_square_and_streets(self):
        for era, e in E.ERAS.items():
            r = R.generate(e["style"], era, 3, size=192, settlements={"town": 1, "farm": 1})
            town = next(s for s in r.settlements if s.kind == "town")
            self.assertTrue(town.landmarks, era)
            self.assertGreater(sum(p["role"] in ("house", "main") for p in town.lots), 15, era)
            self.assertTrue(any(p["asset"] == e["road"][0] for p in r.placed), era)
            boxes = [p["extent"] for p in town.lots + town.landmarks if p.get("extent")]
            for k, a in enumerate(boxes):
                for b in boxes[k + 1:]:
                    self.assertTrue(a[2] <= b[0] + 0.1 or b[2] <= a[0] + 0.1 or a[3] <= b[1] + 0.1
                                    or b[3] <= a[1] + 0.1, (era, a, b))

    def test_walls_leave_a_gate_on_every_road_in(self):
        for era in ("norse", "bazaar", "wasteland"):
            r = R.generate(E.ERAS[era]["style"], era, 3, size=192, settlements={"town": 1, "farm": 2})
            town = next(s for s in r.settlements if s.kind == "town")
            walls = [p for p in town.lots if p["role"] == "wall"]
            gates = [p for p in walls if p["variant"] == "gate"]
            self.assertTrue(gates, era)
            width = E.ERAS[era]["wall"]["gate"][2]
            for g in gates:     # no run of wall crosses a gate's middle
                c, s = np.cos(g["rot"][1]), np.sin(g["rot"][1])
                off = width / 2 if E.ERAS[era]["wall"].get("gate_from_end") else 0.0
                gx, gz = g["pos"][0] + c * off, g["pos"][2] - s * off
                for p in walls:
                    if p["variant"] == "gate" or "length" not in p["params"] or p["rot"] != g["rot"]:
                        continue
                    along = (gx - p["pos"][0]) * c - (gz - p["pos"][2]) * s
                    across = (gx - p["pos"][0]) * s + (gz - p["pos"][2]) * c
                    if abs(across) < 1.0:
                        self.assertFalse(-0.5 < along < p["params"]["length"] + 0.5, (era, g, p))

    def test_snow_follows_the_season(self):
        for style, want in (("arctic", 0.6), ("highlands", 0.0)):
            r = R.generate(style, "norse", 3, size=192, settlements={"town": 1})
            snow = {p["params"]["snow"] for p in r.placed if p["asset"] == "norse/building"}
            self.assertEqual(snow, {want})
        self.assertEqual(R.ground_material("arctic", "norse", "lot"), "snow")
        self.assertEqual(R.ground_material("temperate", "norse", "lot"), "grass")

    def test_the_country_holds_foes_a_boss_and_loot(self):
        """A region level's open land has encounters: away from the way in, on ground that can be walked to."""
        for era, theme in (("jungle", "jungle"), ("medieval", "dungeon")):
            m = registry.build(f"region/{era}", None, 5)
            p = encounters.place(m, seed=5, cell=0.5)
            self.assertEqual(p["theme"], theme)
            self.assertGreaterEqual(p["totals"]["encounters"], 5)
            self.assertLess(p["totals"]["enemies"], 60)
            self.assertIsNotNone(p["boss"])
            self.assertTrue(p["loot"])
            x0, z0, x1, z1 = m.meta["rect"]
            safe = {a["id"] for a in p["areas"] if a["kind"] == "entrance"}
            self.assertTrue(safe)
            for e in p["encounters"]:
                self.assertNotIn(e["area"], safe)
                for s in e["spawns"]:
                    self.assertTrue(x0 <= s["pos"][0] <= x1 and z0 <= s["pos"][2] <= z1)
                    self.assertIn(s["enemy"]["variant"], encounters.POOLS[theme])
        self.assertTrue(registry.build("region/jungle", None, 5).meta["spots"]["entrance"])

    def test_older_eras_are_left_alone(self):
        for era in ("modern", "western", "medieval", "cyber"):
            self.assertNotIn(era, E.ERAS)
            a = registry.get(f"region/{era}")
            self.assertEqual(a.variants[0], "temperate")
        self.assertEqual(registry.get("region/bazaar").variants[0], "desert")


class FootprintTest(unittest.TestCase):
    def check(self, asset, variant, seed, params=None):
        box = R.footprint(asset, variant, params)
        self.assertIsNotNone(box, (asset, variant))
        lo, hi = registry.build(asset, variant, seed, **(params or {})).world_mesh().bounds()
        tol = 0.6
        self.assertTrue(lo[0] >= box[0] - tol and lo[2] >= box[1] - tol and hi[0] <= box[2] + tol
                        and hi[2] <= box[3] + tol, (asset, variant, seed, lo, hi, box))

    def test_buildings_fit_their_footprints(self):
        for (asset, variant) in list(R.FOOT) + list(E.FOOT):
            if asset.startswith(("walkable/", "sports/", "castle/", "megablock/")):
                continue
            for seed in range(3):
                self.check(asset, variant, seed)

    def test_some_sites_fit_their_footprints(self):
        for asset, variant in [("walkable/mall", "strip"), ("walkable/hospital", "clinic"),
                               ("walkable/station", "fire_station"), ("sports/pool", "public_outdoor"),
                               ("castle/castle", "fort")]:
            self.check(asset, variant, 0)

    def test_turned_box(self):
        b = R._turned((-1.0, -2.0, 3.0, 4.0), np.pi / 2)
        self.assertEqual(tuple(round(v, 6) for v in b), (-2.0, -3.0, 4.0, 1.0))


class GroundTest(unittest.TestCase):
    def test_height_and_queries(self):
        r = gen()
        x, z = 10.0, -20.0
        h = r.height_at(x, z)
        self.assertIsInstance(h, float)
        arr = r.height_at(np.array([x, 0.0]), np.array([z, 0.0]))
        self.assertAlmostEqual(arr[0], h, places=5)
        self.assertIn(r.type_at(x, z), R.TYPES)
        s = r.settlements[0]
        cx, cz = r.cell_xz(*s.centre)
        self.assertIs(r.settlement_at(cx, cz), s)

    def test_settlements_are_flat(self):
        r = gen("highlands", "modern", 0, 256)
        for s in r.settlements:
            if s.kind == "farm":
                continue
            i0, j0, i1, j1 = s.rect
            x0, z0 = r.cell_xz(i0 + 1, j0 + 1)
            x1, z1 = r.cell_xz(i1 - 2, j1 - 2)
            X, Z = np.meshgrid(np.linspace(x0, x1, 9), np.linspace(z0, z1, 9))
            H = r.height_at(X, Z)
            self.assertLess(float(H.max() - H.min()), 1.5, s.name)

    def test_water_below_the_banks(self):
        for style in ("temperate", "coast", "swamp"):
            r = gen(style, "modern", 0, 256)
            js, is_ = np.nonzero(~np.isnan(r.water))
            for j, i in zip(js, is_):
                x, z = r.cell_xz(i, j)
                if r.tiled[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2].any() or min(i, j) == 0 \
                        or max(i, j) == r.size - 1:
                    continue  # road embankments by bridges, and the world's own edge
                self.assertLessEqual(r.height_at(x, z), r.water[j, i] + 0.05, (style, i, j))

    def test_neighbouring_regions_meet(self):
        a = R.generate("temperate", "modern", 6, size=128, at=(0, 0), settlements={})
        b = R.generate("temperate", "modern", 6, size=128, at=(1, 0), settlements={})
        zs = np.linspace(-a.half + 1, a.half - 1, 64)
        ha = a.height_at(np.full_like(zs, a.half - 1e-6), zs)
        hb = b.height_at(np.full_like(zs, -b.half), zs)
        self.assertLess(float(np.abs(ha - hb).max()), 0.05)

    def test_chunk_ground_mesh(self):
        r = gen()
        c = r.chunk(1, 1)
        m = c["ground"]
        self.assertEqual(m.meta["atlas"], "wilds")
        lo, hi = m.world_mesh().bounds()
        x0, z0, x1, z1 = c["rect"]
        self.assertAlmostEqual(lo[0], x0, delta=1.0)
        self.assertAlmostEqual(hi[2], z1, delta=1.0)
        for p in m.parts.values():
            for t in p.mesh.tris:
                for uv in t[3:6]:
                    self.assertTrue(-0.001 <= uv[0] <= 1.001 and -0.001 <= uv[1] <= 1.001)


class OutputTest(unittest.TestCase):
    def test_instances_by_chunk(self):
        r = gen()
        n = r.size // R.CHUNK
        total = sum(len(r.instances((ci, cj), nature=False)) for cj in range(n) for ci in range(n))
        self.assertEqual(total, len(r.placed))
        for p in r.placed:
            i, j = r.cell_of(p["pos"][0], p["pos"][2])
            self.assertEqual(p["chunk"], [min(max(i, 0), r.size - 1) // R.CHUNK,
                                          min(max(j, 0), r.size - 1) // R.CHUNK])
        self.assertGreater(len(r.instances()), len(r.placed))

    def test_map_image(self):
        r = gen()
        img = r.map_image(px=2)
        self.assertEqual(img.shape[:2], (r.size * 2, r.size * 2))

    def test_write_godot(self):
        r = gen("temperate", "western", 0)
        s = r.settlements[0]
        c = (s.centre[0] // R.CHUNK, s.centre[1] // R.CHUNK)
        with tempfile.TemporaryDirectory() as d:
            R.write(r, d, chunks=[c], engine="godot", tile=32)
            for f in ("region.json", "map.png", "heightmap16.png", "instances.json", "region.tscn",
                      "region.gd", "README.txt", f"chunks/{c[0]}_{c[1]}.glb"):
                self.assertTrue(os.path.exists(os.path.join(d, f)), f)
            with open(os.path.join(d, "instances.json")) as f:
                inst = json.load(f)
            here = inst["chunks"][f"{c[0]}_{c[1]}"]
            assets = os.listdir(os.path.join(d, "assets"))
            for p in here:
                self.assertIn(p["file"], assets)
            with open(os.path.join(d, "region.tscn")) as f:
                scene = f.read()
            self.assertIn("region.gd", scene)
            self.assertIn(f"{c[0]}_{c[1]}.glb", scene)


class KitTest(unittest.TestCase):
    def test_registered_per_era(self):
        for era in R.ERAS:
            a = registry.get(f"region/{era}")
            self.assertEqual(sorted(a.variants), sorted(R.STYLES))

    def test_kit_builds_a_chunk(self):
        m = registry.build("region/western", "desert", 0, size=64)
        meta = m.meta["region"]
        self.assertEqual(meta["era"], "western")
        self.assertEqual(meta["chunks"], 4)
        self.assertTrue(m.parts)


if __name__ == "__main__":
    unittest.main()
