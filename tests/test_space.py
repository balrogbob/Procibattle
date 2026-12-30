"""Space: noise, skyboxes, planets, stars, systems, galaxies and the space kit."""

import math
import unittest

import numpy as np

from procibattle import atlas, galaxy, registry, space


class NoiseTest(unittest.TestCase):
    def test_noise_is_smooth_and_repeatable(self):
        n = space.Noise3(3)
        d = space.fibonacci(500)
        a, b = n.fbm(d * 2, 4), space.Noise3(3).fbm(d * 2, 4)
        self.assertTrue(np.allclose(a, b))
        self.assertLess(np.abs(a).max(), 1.0)
        near = n.noise(d * 2 + 1e-4) - n.noise(d * 2)
        self.assertLess(np.abs(near).max(), 0.01)

    def test_directions(self):
        d = space.direction(np.array([10.0, -45.0]), np.array([30.0, 170.0]))
        la, lo = space.lat_lon(d)
        self.assertTrue(np.allclose(la, [10, -45]) and np.allclose(lo, [30, 170]))


class SkyTest(unittest.TestCase):
    def test_presets(self):
        for preset in space.SKY_KINDS:
            s = space.sky(preset, 1)
            img = s.panorama(128)
            self.assertEqual(img.shape, (64, 128, 3))
            self.assertGreater(img.max(), 30, preset)  # some stars
            self.assertLess(img.mean(), 90, preset)    # mostly dark
        faces = space.sky("nebula", 2, sun=((0, 0, 1), 5800)).cubemap(32)
        self.assertEqual(sorted(faces), sorted(["px", "nx", "py", "ny", "pz", "nz"]))
        self.assertGreater(faces["pz"].max(), 240)   # the sun
        light = space.sky("deep", 0, sun=((1, 0, 0), 4000)).lighting()
        self.assertAlmostEqual(light["sun_dir"][0], 1.0, 3)


class PlanetTest(unittest.TestCase):
    def test_kinds(self):
        for kind in space.PLANET_KINDS_LIST:
            p = space.planet(kind, 2)
            img = p.texture(64)
            self.assertEqual(img.shape, (32, 64, 3))
            r = p.render(48)
            self.assertEqual(r.shape, (48, 48, 4))
            self.assertGreater(r[24, 24, 3], 200, kind)  # opaque in the middle
            if not p.gas:
                share = p.biome_share(400)
                self.assertAlmostEqual(sum(share.values()), 1.0, 2)
                sea = p.k.get("sea")
                if sea:
                    wet = sum(v for k, v in share.items() if k in ("deep_ocean", "ocean", "ice_sea", "toxic_sea"))
                    self.assertGreater(wet, sea * 0.6, kind)

    def test_landing_info(self):
        p = space.planet("terran", 5)
        name, surface = p.biome_at(0.0, 0.0)
        self.assertIn(name, space.BIOMES)
        self.assertTrue(surface is None or len(surface) == 3)
        self.assertEqual(p.biome_map(64).shape, (32, 64))

    def test_extras(self):
        p = space.planet("gas_giant", 1, rings=True)
        self.assertEqual(p.ring_texture(64).shape, (64, 1, 4))
        self.assertIsNone(space.planet("barren", 1).cloud_texture(32))
        self.assertIsNotNone(space.planet("lava", 1).glow_texture(64))
        pos, nor, uv, idx = space.planet("ocean", 1).arrays(16, relief=0.02)
        self.assertEqual(len(pos), len(uv))
        self.assertLess(idx.max(), len(pos))
        self.assertRaises(ValueError, space.planet, "nowhere")

    def test_stars(self):
        for kind in space.STAR_KINDS:
            st = space.star(kind, 0)
            self.assertEqual(st.render(32).shape, (32, 32, 4))
            lo, hi = st.habitable_zone()
            self.assertLess(lo, hi)


class SystemTest(unittest.TestCase):
    def test_systems(self):
        for seed in range(12):
            s = galaxy.system(seed)
            kinds = {b["kind"] for b in s.bodies}
            self.assertIn("gate", kinds)
            for b in s.bodies:
                if b["parent"] is not None:
                    self.assertLess(b["parent"], len(s.bodies))
                self.assertIn(b["asset"], ("space/planet", "space/station", "space/warp_gate",
                                           "space/asteroid_field"))
            orbits = [b["orbit"] for b in s.bodies if b["kind"] == "planet"]
            self.assertEqual(orbits, sorted(orbits))
            lay = s.layout()
            gate = max(math.hypot(b["pos"][0], b["pos"][2]) for b in lay if b["kind"] == "gate")
            for b in lay:
                if b["kind"] not in ("belt", "gate"):
                    self.assertLess(math.hypot(b["pos"][0], b["pos"][2]), gate, (seed, b["kind"]))
        a, b = galaxy.system(3).to_dict(), galaxy.system(3).to_dict()
        self.assertEqual(a, b)
        s = galaxy.system(1, "red_dwarf")
        self.assertEqual(s.star.kind, "red_dwarf")
        self.assertEqual(s.map_image(64).shape, (64, 64, 3))
        p0, p1 = s.positions(0), s.positions(30)
        self.assertEqual(set(p0), set(p1))

    def test_galaxy(self):
        for shape in galaxy.SHAPES:
            g = galaxy.generate(shape, 1, 60)
            self.assertEqual(len(g.systems), 60)
            self.assertEqual(len({s["name"] for s in g.systems}), 60)
            for i in range(60):  # every system reaches every other
                self.assertTrue(g.route(0, i), (shape, i))
            r = g.route(0, 59)
            for a, b in zip(r, r[1:]):
                self.assertIn(b, g.neighbours(a))
        g = galaxy.generate("spiral", 2, 80)
        s = g.system(4)
        gates = [b for b in s.bodies if b["kind"] == "gate"]
        self.assertEqual(sorted(b["to"] for b in gates), sorted(g.neighbours(4)))
        self.assertEqual(g.map_image(96).shape, (96, 96, 3))
        self.assertEqual(g.sky(4).panorama(64).shape, (32, 64, 3))
        self.assertTrue(g.factions)


class KitTest(unittest.TestCase):
    def test_atlas(self):
        lay = atlas.layout("space")
        for b in space.BIOMES:
            self.assertIn(b, lay)
        from procibattle import texgen
        img = texgen.atlas_image(layout="space", tile=32)
        self.assertEqual(img.shape[-1], 4)  # cut-outs

    def test_every_asset(self):
        lay = atlas.layout("space")
        for aid in ("space/planet", "space/star", "space/asteroid", "space/asteroid_field", "space/station",
                    "space/warp_gate", "space/prop"):
            for v in registry.get(aid).variants:
                m = registry.build(aid, v, 1)
                self.assertGreater(m.triangle_count(), 10, (aid, v))
                mats = {t[6] for p in m.parts.values() for t in p.mesh.tris}
                self.assertTrue(mats <= set(lay.slots), (aid, v, mats - set(lay.slots)))

    def test_meta(self):
        s = registry.build("space/station", "trade_hub", 2)
        self.assertTrue(s.meta["station"]["docks"])
        self.assertTrue(s.meta["station"]["name"])
        g = registry.build("space/warp_gate", "ring", 0, to="Elsewhere")
        self.assertEqual(g.meta["gate"]["to"], "Elsewhere")
        f = registry.build("space/asteroid_field", "belt", 0, count=20)
        self.assertEqual(len(f.meta["field"]["rocks"]), 20)
        p = registry.build("space/planet", "terran", 0, rings=1)
        self.assertIn("rings", p.parts)
        self.assertIn("surface", p.parts)

    def test_clips(self):
        for aid, v, clip in (("space/station", "ring", "spin"), ("space/warp_gate", "hex", "active"),
                             ("space/planet", "barren", "spin")):
            clips = registry.get(aid).clips(v, 0)
            self.assertIn(clip, clips)
            self.assertTrue(clips[clip]["rigid"])

    def test_system_scene(self):
        m = registry.build("space/system", "yellow", 3, detail=1)
        self.assertIn("star_star", m.parts)
        self.assertTrue(any(n.startswith("planet_") for n in m.parts))
        self.assertEqual(m.meta["system"]["star"]["kind"], "yellow")


if __name__ == "__main__":
    unittest.main()


def test_the_stars_themselves():
    s = space.SpaceSky("deep", 3)
    p, seen, clouds = s.points(512), s.panorama(512).astype(int), s.panorama(512, stars=False).astype(int)
    assert len(p) > 1500 and np.allclose(np.linalg.norm(p[:, :3], axis=1), 1.0, atol=1e-5)
    bright = p[:, 3:].max(1)
    assert (np.diff(bright) <= 0).all() and len(s.points(512, 30.0)) == (bright >= 30.0).sum()
    d = space.equirect_dirs(512)
    for q in p[:150]:                                    # each is where the picture has one
        y, x = divmod(int(np.argmax(d @ q[:3])), 512)
        here = slice(max(0, y - 1), y + 2), slice(max(0, x - 1), x + 2)
        assert seen[here].max() > clouds[y, x].max() + 20 or clouds[y, x].max() > 200
