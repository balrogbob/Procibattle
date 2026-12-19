"""The natural caves kit (carved caverns, tunnels, whole systems and mines,
entrances, formations, crystals, fungi, mine gear, props, animals,
critters and ground tiles), the cave atlas layout and the caves core."""

import math
import unittest

from procibattle import atlas, caves, nav, registry, texgen

CARVED = ("cave/cavern", "cave/tunnel", "cave/system", "cave/entrance")


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


def ring(model, socket, reach=3.0):
    """The cross-section of the body's mesh at a socket's opening: (across,
    up) for each point on it, across measured to the right looking out
    through the opening."""
    s = model.meta["sockets"][socket]
    p, n = s["pos"], s["normal"]
    ax = 0 if abs(n[0]) > 0.5 else 2
    out = set()
    for t in model.parts["body"].mesh.tris:
        for q in t[:3]:
            d = [q[i] - p[i] for i in range(3)]
            if abs(q[ax] - p[ax]) < 1e-6 and math.hypot(*d) < reach:
                out.add((round(d[0] * n[2] - d[2] * n[0], 3) + 0.0, round(d[1], 3)))
    return out


def mirror(profile):
    """The profile seen from the other side: what a piece's opening must be
    to join one facing it."""
    return {(-a + 0.0, b) for a, b in profile}


def reachable(model, names=None, **agent):
    """Socket names a walker can't reach from the first one (openings are
    stepped a metre inside first)."""
    g = nav.from_model(model, cell=0.5, **agent)
    pts = []
    for name, s in model.meta["sockets"].items():
        if s.get("kind") == "light" or (names and name not in names):
            continue
        p, n = s["pos"], s["normal"]
        if abs(n[1]) < 0.5:
            p = [p[0] - n[0], p[1] + 0.1, p[2] - n[2]]
        pts.append((name, p))
    return [name for name, p in pts[1:] if g.path(pts[0][1], p) is None]


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_their_layouts(self):
        seen = 0
        slots = {k: set(atlas.layout(k).slots) for k in ("cave", "folk")}
        for a in registry.assets(kit="cave"):
            want = "folk" if a.name == "animal" else "cave"
            self.assertEqual(a.layout, want, a.id)
            for v in a.variants:
                for seed in ((0,) if a.id in CARVED else (0, 1)):
                    m = a.build(v, seed)
                    with self.subTest(asset=a.id, variant=v, seed=seed):
                        self.assertGreater(m.triangle_count(), 0)
                        self.assertLessEqual(materials(m) - slots[want], set())
                        lo, hi = m.world_mesh().bounds()
                        if m.meta.get("hangs"):              # hangs from a roof point at y = 0
                            self.assertLess(hi[1], 0.06)
                        elif m.meta.get("below"):            # a pit or pool beds below the floor
                            self.assertGreater(lo[1], -m.meta["below"] - 0.06)
                        elif not m.meta.get("wall"):
                            self.assertGreater(lo[1], -0.06)
                        self.assertLess(hi[1], 40.0)
                seen += 1
        self.assertGreater(seen, 90)

    def test_every_cave_material_has_a_painter(self):
        tiles = texgen.layout_tiles("cave", tile=32)
        lay = atlas.layout("cave")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual({"lava", "magma", "glowworm", "glowcap_green", "crystal_glow"}, set(lay.unlit))

    def test_new_names_are_the_cave_painters(self):
        # a name another module also paints would silently use that one
        from procibattle import cavetex, frosttex, jungletex, railtex, seatex, tabletex
        lay = atlas.layout("cave")
        self.assertLessEqual(set(cavetex.PAINTERS), set(lay.slots))
        for other in (frosttex, jungletex, railtex, seatex, tabletex):
            self.assertFalse(set(cavetex.PAINTERS) & set(other.PAINTERS), other.__name__)
        tiles = texgen.layout_tiles("cave", tile=32)
        amethyst = tiles["amethyst"].reshape(-1, 3).mean(axis=0)
        self.assertGreater(amethyst[2], amethyst[1])        # purple: more blue than green

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("cave/formation", "stalagmite"), ("cave/crystal", "amethyst"), ("cave/cavern", "grotto")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris)

    def test_ground_tiles_are_eight_metres(self):
        for v in registry.get("cave/ground").variants:
            m = registry.build("cave/ground", v)
            lo, hi = m.world_mesh().bounds()
            self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=1)
            self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=1)
        self.assertTrue(registry.build("cave/ground", "cave_pool").meta["water"])
        self.assertFalse(registry.build("cave/ground", "guano").meta.get("water"))


class CoreTests(unittest.TestCase):
    def test_a_closed_chamber_is_watertight_with_a_flat_floor(self):
        f = caves.Field((-6, -0.5, -6), (6, 7, 6))
        f.carve(caves.chamber((0, 2.5, 0), (4, 3, 4), 0.0, seed=2))
        m = caves.surface(f, "cave_wall")
        edges = {}
        for t in m.tris:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                k = tuple(sorted((tuple(round(c, 5) for c in a), tuple(round(c, 5) for c in b))))
                edges[k] = edges.get(k, 0) + 1
        self.assertEqual({n for n in edges.values()}, {2})
        lo, hi = m.bounds()
        self.assertAlmostEqual(lo[1], 0.0, places=5)
        self.assertTrue(f.air((0, 1, 0)))
        self.assertFalse(f.air((0, -0.3, 0)))

    def test_floors_face_up_and_walls_face_into_the_air(self):
        f = caves.Field((-6, -0.5, -12), (6, 6, 12))
        f.carve(caves.gallery((0, 0, -10), (0, 0, 10), 3.0, 2.6, 1))
        up = down = 0
        for t in caves.surface(f, "mine_wall").tris:
            a, b, c = t[:3]
            if max(abs(p[1]) for p in (a, b, c)) < 1e-6:
                e1 = [b[i] - a[i] for i in range(3)]
                e2 = [c[i] - a[i] for i in range(3)]
                ny = e1[2] * e2[0] - e1[0] * e2[2]
                up += ny > 0
                down += ny < 0
        self.assertGreater(up, 100)
        self.assertEqual(down, 0)

    def test_water_stays_in_its_basin(self):
        m = registry.build("cave/system", "flooded", 1)
        pools = [c for c in m.meta["chambers"] if c["pool"]]
        self.assertTrue(pools)
        for t in m.parts["water"].mesh.tris:
            p = t[0]
            near = min(math.hypot(p[0] - c["centre"][0], p[2] - c["centre"][2]) - c["radius"] for c in pools)
            self.assertLess(near, 0.5)


class JoinTests(unittest.TestCase):
    def test_tunnel_openings_match(self):
        end = ring(registry.build("cave/tunnel", "straight", 1), "end_b")
        self.assertGreater(len(end), 12)
        for v in registry.get("cave/tunnel").variants:
            with self.subTest(variant=v):
                self.assertEqual(ring(registry.build("cave/tunnel", v, 5), "end_a"), mirror(end))
        # every opening facing out matches every other, whichever way it faces
        self.assertEqual(ring(registry.build("cave/tunnel", "bend", 2), "end_b"), end)
        self.assertEqual(ring(registry.build("cave/tunnel", "fork", 2), "end_c"), end)
        self.assertEqual(ring(registry.build("cave/cavern", "grotto", 1), "exit_0"), end)
        self.assertEqual(ring(registry.build("cave/cavern", "hall", 1, exits=4), "exit_3"), end)
        self.assertEqual(ring(registry.build("cave/system", "limestone", 1), "entrance"), end)
        for v in ("cliff_mouth", "hillside", "sinkhole"):
            with self.subTest(entrance=v):
                self.assertEqual(ring(registry.build("cave/entrance", v, 1), "inside"), end)

    def test_mine_galleries_match(self):
        end = ring(registry.build("cave/mine", "gallery", 1), "end_b")
        self.assertGreater(len(end), 12)
        self.assertEqual(ring(registry.build("cave/mine", "gallery", 3), "end_a"), mirror(end))
        self.assertEqual(ring(registry.build("cave/system", "mine", 1), "entrance"), end)
        for v in ("mine_adit", "boarded_adit"):
            self.assertEqual(ring(registry.build("cave/entrance", v, 2), "inside"), end)


class CarvedTests(unittest.TestCase):
    def test_caverns(self):
        for v in registry.get("cave/cavern").variants:
            m = registry.build("cave/cavern", v, 1, exits=3)
            with self.subTest(variant=v):
                s = m.meta["sockets"]
                self.assertEqual({k for k in s if k.startswith("exit_")}, {"exit_0", "exit_1", "exit_2"})
                self.assertIn("centre", s)
                self.assertEqual(m.meta["faces"], "inward")
                self.assertIn("decor", m.meta["not_floor"])
        self.assertIn("water_level", registry.build("cave/cavern", "lake", 0).meta)
        self.assertIn("lava_level", registry.build("cave/cavern", "lava", 0).meta)
        self.assertNotIn("exit_0", registry.build("cave/cavern", "grotto", 0, exits=0).meta["sockets"])

    def test_tunnels(self):
        ends = {"straight": 2, "bend": 2, "slope": 2, "fork": 3, "crossing": 4, "squeeze": 2, "dead_end": 1,
                "stream": 2}
        for v, n in ends.items():
            m = registry.build("cave/tunnel", v, 0)
            self.assertEqual(m.meta["ends"], n, v)
        m = registry.build("cave/tunnel", "bend", 0, hand="right")
        self.assertLess(m.meta["sockets"]["end_b"]["pos"][0], 0)
        m = registry.build("cave/tunnel", "slope", 0, rise=3.0)
        self.assertAlmostEqual(m.meta["sockets"]["end_b"]["pos"][1], 3.0)
        self.assertIn("crawl", registry.build("cave/tunnel", "squeeze", 0).meta)

    def test_systems(self):
        for v in registry.get("cave/system").variants:
            m = registry.build("cave/system", v, 2)
            with self.subTest(variant=v):
                s = m.meta["sockets"]
                self.assertIn("entrance", s)
                self.assertIn("treasure", s)
                self.assertTrue([k for k in s if k.startswith("spawn_")])
        small = registry.build("cave/system", "limestone", 0, size=24)
        big = registry.build("cave/system", "limestone", 0, size=64)
        self.assertGreater(len(big.meta["chambers"]), len(small.meta["chambers"]))
        self.assertEqual(registry.build("cave/system", "mine", 0).meta["sockets"]["entrance"]["kind"], "mine")

    def test_entrances(self):
        for v in registry.get("cave/entrance").variants:
            m = registry.build("cave/entrance", v, 0)
            with self.subTest(variant=v):
                self.assertIn("inside", m.meta["sockets"])
        self.assertEqual(registry.build("cave/entrance", "sinkhole", 0).meta["below"], 6.0)


class WalkTests(unittest.TestCase):
    def test_caverns_and_tunnels_can_be_walked_through(self):
        for aid, v, params in (("cave/cavern", "grotto", {"exits": 4}), ("cave/cavern", "lake", {"exits": 2}),
                               ("cave/cavern", "lava", {"exits": 4}), ("cave/tunnel", "bend", {}),
                               ("cave/tunnel", "crossing", {}), ("cave/tunnel", "slope", {}),
                               ("cave/entrance", "cliff_mouth", {}), ("cave/entrance", "mine_adit", {})):
            with self.subTest(asset=aid, variant=v):
                self.assertEqual(reachable(registry.build(aid, v, 1, **params)), [])

    def test_the_squeeze_needs_a_crouch(self):
        m = registry.build("cave/tunnel", "squeeze", 1)
        self.assertEqual(reachable(m, agent_height=m.meta["crawl"]), [])
        self.assertNotEqual(reachable(m), [])

    def test_every_chamber_of_a_system_can_be_reached(self):
        for v, seed in (("limestone", 1), ("flooded", 3), ("lava", 3), ("fungal", 1), ("mine", 2)):
            with self.subTest(variant=v):
                self.assertEqual(reachable(registry.build("cave/system", v, seed)), [])


class PropTests(unittest.TestCase):
    def test_mine_gear(self):
        a = registry.get("cave/mine")
        self.assertIn("roll", a.clips("ore_cart", 0))
        self.assertIn("wind", a.clips("headframe", 0))
        self.assertIn("swing", a.clips("lamp", 0))
        self.assertEqual(registry.build("cave/mine", "ore_cart", 0).meta["kind"], "vehicle")
        self.assertEqual(registry.build("cave/mine", "shaft", 0, length=20).meta["depth"], 20.0)
        gold = registry.build("cave/mine", "ore_vein", 0, ore="gold")
        self.assertIn("vein_gold", materials(gold))

    def test_glowing_things_have_lights(self):
        for aid, v in (("cave/fungus", "glowcaps"), ("cave/fungus", "glowworms"), ("cave/crystal", "glowing")):
            m = registry.build(aid, v, 0)
            self.assertTrue(m.meta["glows"], v)
            self.assertIn("light", m.meta["sockets"])
        self.assertFalse(registry.build("cave/fungus", "puffballs", 0).meta["glows"])

    def test_moving_parts(self):
        self.assertIn("open", registry.get("cave/prop").clips("chest", 0))
        self.assertIn("sway", registry.get("cave/fungus").clips("giant_mushroom", 0))

    def test_animals_and_critters(self):
        a = registry.get("cave/animal")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(animal=v):
                self.assertEqual(m.meta["animal"], v)
                self.assertIn("alert", m.meta["voice"])
                self.assertIn("walk", a.clips(v, 0))
        c = registry.get("cave/critter")
        moves = {"olm": "swim", "cave_fish": "swim", "cave_cricket": "hop", "cave_spider": "walk",
                 "crayfish": "walk", "bat_roost": "stir"}
        for v, clip in moves.items():
            self.assertIn(clip, c.clips(v, 0), v)
            self.assertTrue(registry.build("cave/critter", v, 0).meta.get("joints"), v)
        self.assertTrue(registry.build("cave/critter", "cave_spider", 0).meta["venomous"])


if __name__ == "__main__":
    unittest.main()
