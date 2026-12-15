"""Planet landing: the cube-sphere surface and its LOD, the landing site's region
laid flat into it, the descent, other-world region styles and the landing kit."""

import math
import os
import tempfile
import unittest

import numpy as np

from procibattle import atlas, landing, region, registry, space, texgen

_SITES = {}


def site(kind, seed=1, size=128):
    key = (kind, seed, size)
    if key not in _SITES:
        _SITES[key] = landing.Landing(kind, seed=seed, size=size)
    return _SITES[key]


class SurfaceTest(unittest.TestCase):
    def test_lod_follows_the_eye(self):
        s = site("barren")
        surf = s.surface
        far = surf.select(s.dir * surf.R * 4)
        near = surf.select(s.origin + s.axes[0] * (s.zone["centre"][1] + 150.0))
        self.assertLessEqual(len(far), 24)
        self.assertGreater(len(near), len(far))
        self.assertEqual(max(k[1] for k in near), surf.max_level)
        # the finest patches are the ones under the eye; past the horizon nothing is drawn
        finest = [k for k in near if k[1] == surf.max_level]
        for k in finest:
            c, _ = surf._bound(k)
            self.assertGreater(float(c @ s.dir), 0.999)
        for k in near:
            c, ang = surf._bound(k)
            self.assertGreater(float(c @ s.dir) + ang, 0.5)

    def test_patch_arrays(self):
        s = site("barren")
        surf = s.surface
        key = surf.select(s.origin + s.axes[0] * 50000.0)[0]
        p = surf.patch(key, n=8)
        n = len(p["positions"])
        self.assertEqual(n, 81 + 32)  # the grid and its skirt
        for k in ("normals", "colours", "biomes", "site"):
            self.assertEqual(len(p[k]), n, k)
        self.assertEqual(p["indices"].max(), n - 1)
        self.assertEqual(p["positions"].dtype, np.float32)
        self.assertTrue(np.allclose(np.linalg.norm(p["normals"], axis=1), 1.0, atol=1e-4))
        world = p["positions"].astype(float) + p["origin"]
        r = np.linalg.norm(world, axis=1)
        self.assertTrue(np.all(np.abs(r - surf.R) < surf.land * 1.5 + 2000))
        tri = world[p["indices"][:128]]
        fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        self.assertTrue(np.all(np.einsum("ij,ij->i", fn, tri.mean(1)) > 0))  # outward
        self.assertIs(surf.patch(key, n=8), p)  # cached

    def test_neighbouring_patches_meet(self):
        surf = site("barren").surface
        a, b = (0, 6, 10, 10), (0, 6, 11, 10)
        pa, pb = surf.patch(a, 8, skirt=False), surf.patch(b, 8, skirt=False)
        ea = (pa["positions"].astype(float) + pa["origin"]).reshape(9, 9, 3)[:, -1]
        eb = (pb["positions"].astype(float) + pb["origin"]).reshape(9, 9, 3)[:, 0]
        self.assertLess(np.abs(ea - eb).max(), 0.5)

    def test_elevations_and_seas(self):
        surf = landing.Surface(space.planet("terran", 2))
        h = surf.elevation(space.fibonacci(3000))
        self.assertLess(h.min(), -1000.0)
        self.assertGreater(h.max(), 1000.0)
        share = float((h < 0).mean())
        self.assertAlmostEqual(share, surf.sea, delta=0.12)
        with self.assertRaises(ValueError):
            landing.Surface(space.planet("gas_giant", 1))


class SiteTest(unittest.TestCase):
    def test_flat_region_inside_the_sphere(self):
        s = site("barren")
        r = s.region()
        pts = [(0.0, 0.0), (300.0, -200.0), (-450.0, 400.0)]
        for x, z in pts:
            p = s.to_planet(np.array([x, 0.0, z]))
            d = p / np.linalg.norm(p)
            pos, w = s.surface.positions(d[None])
            self.assertAlmostEqual(float(w[0]), 1.0, 6)
            local = s.to_local(pos[0])
            self.assertAlmostEqual(float(local[1]), r.height_at(local[0], local[2]), 2)
        far = s.dir + s.axes[1] * 0.2
        _, w = s.surface.positions(space._unit(far)[None])
        self.assertEqual(float(w[0]), 0.0)

    def test_frames_round_trip(self):
        s = site("barren")
        p = np.array([123.0, 45.0, -67.0])
        self.assertTrue(np.allclose(s.to_local(s.to_planet(p)), p, atol=1e-4))
        up, east, south = s.local_axes()
        self.assertTrue(np.allclose(np.cross(east, up), south))  # right-handed, as the region's x, y, z

    def test_styles_follow_life(self):
        for kind, style in (("barren", "barren"), ("lava", "volcanic"), ("ice", "frozen"), ("crystal", "crystal"),
                            ("arid", "rust"), ("desert", "dust"), ("toxic", "toxic")):
            s = site(kind)
            self.assertEqual(s.style, style, kind)
            self.assertFalse(s.inhabited)
            self.assertTrue(s.colony)
            self.assertEqual(region.STYLES[s.style]["flora"] is not None, True)
        t = site("terran", 0)  # a world with life and no theme: the ordinary styles
        self.assertIsNone(t.theme)
        self.assertIn(t.style, region.STYLES)
        self.assertFalse(region.STYLES[t.style].get("flora"))
        self.assertEqual(site("terran", 2).style, "prehistoric")  # a themed world (procibattle.alien)

    def test_landing_zone(self):
        s = site("barren")
        r = s.region()
        z = s.zone
        roles = [p["role"] for p in z["placements"]]
        self.assertEqual(roles, ["landing_zone", "ship"])
        self.assertEqual(z["placements"][0]["variant"], "colony")
        placed = [p for p in r.instances() if p.get("role") in ("landing_zone", "ship")]
        self.assertEqual(len(placed), 2)
        cx, _, cz = z["centre"]
        for p in r.instances():
            if p.get("nature"):
                self.assertGreater(math.hypot(p["pos"][0] - cx, p["pos"][2] - cz), z["radius"])
        hs = [r.height_at(cx + dx, cz + dz) for dx in (-20, 0, 20) for dz in (-20, 0, 20)]
        self.assertLess(max(hs) - min(hs), 0.05)  # flattened
        ci, cj = z["placements"][0]["chunk"]
        c = s.chunk(ci, cj)
        self.assertTrue(any(p.get("role") == "ship" for p in c["instances"]))

    def test_descent(self):
        s = site("barren")
        path = s.descent(7)
        alts = [p["altitude"] for p in path]
        self.assertTrue(all(a > b for a, b in zip(alts, alts[1:])))
        self.assertEqual(path[0]["stage"], "space")
        self.assertEqual(path[-1]["stage"], "ground")
        self.assertLess(alts[-1], 100.0)
        local = path[-1]["local"]
        self.assertLess(math.hypot(local[0] - s.zone["centre"][0], local[2] - s.zone["centre"][2]), 200.0)

    def test_info_and_view(self):
        s = site("barren")
        info = s.info()
        self.assertEqual(info["hazard"], "vacuum")
        self.assertFalse(info["atmosphere"])
        self.assertGreater(info["gravity"], 0.5)
        self.assertLess(info["gravity"], 15.0)
        img = s.view(s.descent(3)[0], 64, 36)
        self.assertEqual(img.shape, (36, 64, 3))
        self.assertGreater(img.std(), 5.0)  # a planet in a starry sky, not a blank frame
        sky = site("terran").sky()
        self.assertEqual(sky.colour(np.array([[0.0, 1.0, 0.0]])).shape, (1, 3))

    def test_sites(self):
        p = space.planet("terran", 3)
        out = landing.sites(p, 5, 1)
        self.assertEqual(len(out), 5)
        for s in out:
            self.assertNotIn(s["biome"], ("ocean", "deep_ocean", "ice_sea"))
            self.assertEqual(p.biome_at(s["lat"], s["lon"])[0], s["biome"])

    def test_write(self):
        s = site("barren")
        with tempfile.TemporaryDirectory() as d:
            s.write(d, chunks=[tuple(s.zone["placements"][0]["chunk"])])
            for f in ("landing.json", "region.json", "map.png", "instances.json"):
                self.assertTrue(os.path.exists(os.path.join(d, f)), f)
            self.assertTrue(os.listdir(os.path.join(d, "chunks")))


class AlienRegionTest(unittest.TestCase):
    def test_other_world_styles(self):
        for style in region.ALIEN:
            r = region.generate(style, "modern", 3, size=64)
            self.assertEqual(r.settlements, [])
            spec = region.STYLES[style]
            if not spec["liquid"]:
                self.assertTrue(np.isnan(r.water).all(), style)
            for p in r.instances():
                self.assertIn(p["asset"].split("/")[0],
                              ("landing", "prehistoric", "horror", "cybernetic", "robotic", "humanoid"), style)
                registry.get(p["asset"])
            for kind in region.TYPES:
                mat = region.ground_material(spec["palette"], "medieval", kind)
                self.assertIn(mat, atlas.layout("wilds").slots, (style, kind))

    def test_liquids_draw_in_their_material(self):
        r = region.generate("volcanic", "modern", 2, size=64)
        self.assertEqual(r.data()["liquid"], "lava")
        wet = [(ci, cj) for cj in range(4) for ci in range(4)
               if np.isfinite(r.water[cj * 16:(cj + 1) * 16, ci * 16:(ci + 1) * 16]).any()]
        if wet:
            g = region.chunk_ground(r, *wet[0], sub=1)
            self.assertTrue(all(t[6] == "lava" for t in g.parts["water"].mesh.tris))


class KitTest(unittest.TestCase):
    def test_everything_builds(self):
        slots = set(atlas.layout("space").slots)
        for aid in ("landing/formation", "landing/flora", "landing/outpost"):
            a = registry.get(aid)
            for v in a.variants:
                m = registry.build(aid, v, 2)
                mats = {t[6] for t in m.world_mesh().tris}
                self.assertTrue(mats <= slots, (aid, v, mats - slots))
                lo, hi = m.world_mesh().bounds()
                self.assertGreater(hi[1], 0.3, (aid, v))
                self.assertGreater(lo[1], -2.0, (aid, v))

    def test_pad_and_colony(self):
        pad = registry.build("landing/outpost", "landing_pad", 0, radius=15.0)
        self.assertEqual(pad.meta["pad"]["radius"], 15.0)
        c = registry.build("landing/outpost", "colony", 4)
        kinds = [p["kind"] for p in c.meta["colony"]["pieces"]]
        self.assertIn("hab_dome", kinds)
        for p in c.meta["colony"]["pieces"]:
            self.assertGreater(math.hypot(p["pos"][0], p["pos"][2]), 12.0)  # clear of the pad

    def test_glowing_things_light(self):
        self.assertIn("light", registry.build("landing/flora", "glowcap", 1).meta)
        self.assertIn("light", registry.build("landing/formation", "vent", 1).meta)
        self.assertNotIn("light", registry.build("landing/flora", "fan", 1).meta)

    def test_site_prefab(self):
        m = registry.build("landing/site", "barren", 1, size=128)
        self.assertEqual(m.meta["landing"]["region_style"], "barren")
        self.assertTrue(m.parts)

    def test_new_tiles_paint(self):
        tiles = texgen.layout_tiles("space", tile=32)
        for name in ("alien_skin", "alien_frond", "alien_cap", "bio_glow", "pad_concrete", "pad_marking",
                     "dome_glass"):
            self.assertIn(name, tiles)
        tiles = texgen.layout_tiles("wilds", tile=32)
        for name in ("lava", "basalt", "crater_dust", "rust_dust", "toxic_land", "toxic_sea"):
            self.assertIn(name, tiles)


if __name__ == "__main__":
    unittest.main()
