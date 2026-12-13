"""Forest and desert kits, their shared nature builders, the wilds atlas
layout and the scatter generator."""

import math
import random
import unittest

from procibattle import assembly as asm
from procibattle import atlas, registry, scatter, texgen, voxel
from procibattle.kits import nature as N

KITS = ("forest", "desert")


def materials(model):
    return {t[6] for p in model.parts.values() for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_the_wilds_layout(self):
        slots = set(atlas.layout("wilds").slots)
        seen = 0
        for kit in KITS:
            for a in registry.assets(kit=kit):
                self.assertEqual(a.layout, "wilds", a.id)
                if a.name == "patch":
                    continue
                for v in a.variants:
                    for seed in (0, 1):
                        m = a.build(v, seed)
                        with self.subTest(asset=a.id, variant=v, seed=seed):
                            self.assertGreater(m.triangle_count(), 0)
                            self.assertLessEqual(materials(m) - slots, set())
                            lo, hi = m.world_mesh().bounds()
                            self.assertGreater(lo[1], -0.06)         # planted, not sunk
                            self.assertLess(hi[1], 40.0)
                            if "height" in m.meta:
                                self.assertAlmostEqual(m.meta["height"], hi[1], delta=0.05)
                    seen += 1
        self.assertGreater(seen, 90)

    def test_every_wilds_material_has_a_painter(self):
        tiles = texgen.layout_tiles("wilds", tile=32)
        self.assertEqual(set(tiles), set(atlas.layout("wilds").slots))
        for name, img in tiles.items():
            self.assertEqual(img.shape, (32, 32, 3), name)

    def test_seeds_vary_and_repeat(self):
        a = registry.build("forest/tree", "oak", 4)
        b = registry.build("forest/tree", "oak", 4)
        self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
        heights = {registry.build("desert/cactus", "saguaro", s).meta["height"] for s in range(6)}
        self.assertGreater(len(heights), 3)

    def test_ground_tiles_are_eight_metres(self):
        for kit in KITS:
            for v in registry.get(f"{kit}/ground").variants:
                lo, hi = registry.build(f"{kit}/ground", v).world_mesh().bounds()
                self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=3)
                self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=3)


class SeasonTests(unittest.TestCase):
    def test_broadleaves_turn_and_drop_their_leaves(self):
        summer = materials(registry.build("forest/tree", "maple", 0, season="summer"))
        autumn = materials(registry.build("forest/tree", "maple", 0, season="autumn"))
        winter = registry.build("forest/tree", "maple", 0, season="winter")
        self.assertIn("leaves_dark", summer)
        self.assertIn("leaves_autumn", autumn)
        self.assertFalse(materials(winter) & {"leaves", "leaves_dark", "leaves_light", "leaves_autumn"})
        self.assertIn("blossom", materials(registry.build("forest/tree", "blossom", 0, season="spring")))

    def test_conifers_and_rocks_carry_snow_in_winter(self):
        for aid, v in (("forest/tree", "spruce"), ("forest/rock", "boulder"), ("forest/bush", "juniper")):
            self.assertNotIn("snow", materials(registry.build(aid, v, 0)))
            self.assertIn("snow", materials(registry.build(aid, v, 0, season="winter")))

    def test_season_must_be_a_known_one(self):
        with self.assertRaises(ValueError):
            registry.build("forest/tree", "oak", 0, season="monsoon")


class MotionTests(unittest.TestCase):
    def test_crowns_sway_about_their_pivot(self):
        for aid, v in (("forest/tree", "oak"), ("forest/tree", "pine"), ("desert/tree", "date_palm"),
                       ("forest/bush", "fern"), ("desert/plant", "joshua")):
            clips = registry.get(aid).clips(v, 0)
            frames = clips["sway"]["models"]
            rots = {round(f.parts["crown"].rot[0], 4) for f in frames}
            with self.subTest(asset=aid, variant=v):
                self.assertGreater(len(rots), 3)
                self.assertLess(max(abs(r) for r in rots), 0.1)       # a breeze, not a gale
                base = frames[0].parts["body"].mesh.bounds()
                self.assertEqual(base, frames[3].parts["body"].mesh.bounds())

    def test_tumbleweed_rolls_and_fires_flicker_in_even_steps(self):
        for aid, v, clip, axis in (("desert/plant", "tumbleweed", "roll", 2), ("forest/camp", "campfire", "burn", 1),
                                   ("desert/camp", "campfire", "burn", 1)):
            frames = registry.get(aid).clips(v, 0)[clip]["models"]
            part = "ball" if v == "tumbleweed" else "flame"
            angles = [f.parts[part].rot[axis] for f in frames]
            steps = {round(b - a, 5) for a, b in zip(angles, angles[1:])}
            self.assertEqual(len(steps), 1, (aid, steps))

    def test_trees_have_a_trunk_collider(self):
        for aid, v in (("forest/tree", "redwood"), ("forest/tree", "birch"), ("desert/tree", "acacia")):
            m = registry.build(aid, v, 0)
            (c,) = asm.colliders(m)
            r = m.meta["trunk_radius"]
            self.assertAlmostEqual(c["size"][0], 2 * r, places=2)
            self.assertLess(c["size"][0], m.meta["footprint"] * 2)


class RunTests(unittest.TestCase):
    def test_runs_chain_along_x(self):
        for aid, v, L in (("forest/camp", "log_bridge", 9.0), ("forest/water", "stream", 12.0),
                          ("desert/ruin", "wall", 10.0)):
            m = registry.build(aid, v, 0, length=L)
            socks = asm.sockets(m)
            self.assertAlmostEqual(socks["end_b"]["pos"][0] - socks["end_a"]["pos"][0], L, places=4)
            lo, hi = m.world_mesh().bounds()
            self.assertAlmostEqual(lo[0], 0.0, delta=0.4)
            self.assertAlmostEqual(hi[0], L, delta=0.4)

    def test_streams_join_end_to_end(self):
        a = registry.build("forest/water", "stream", 0, length=8.0)
        b = registry.build("forest/water", "stream", 1, length=8.0)
        asm.attach(a, "end_b", b, "end_a", prefix="next/")
        self.assertAlmostEqual(a.world_mesh().bounds()[1][0], 16.0, places=3)


class NatureBuilderTests(unittest.TestCase):
    def test_limbs_are_closed_tubes_that_taper(self):
        m = N.limb([(0, 0, 0), (0.5, 1, 0), (1, 2, 0.5)], [0.3, 0.2, 0.1], "bark", 6)
        edges = {}
        for t in m.tris:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                key = tuple(sorted((tuple(round(c, 5) for c in a), tuple(round(c, 5) for c in b))))
                edges[key] = edges.get(key, 0) + 1
        self.assertTrue(all(n == 2 for n in edges.values()))         # watertight
        lo, hi = m.bounds()
        self.assertLess(hi[1], 2.2)

    def test_heightfields_meet_the_ground(self):
        m = N.heightfield(10.0, 8.0, 10, 8, lambda x, z: max(0.0, 2.0 - (x * x + z * z) / 8), "dune")
        lo, hi = m.bounds()
        self.assertAlmostEqual(lo[1], 0.0, places=6)
        self.assertAlmostEqual(hi[1], 2.0, places=6)
        for t in m.tris:                                              # every face looks up
            a, b, c = t[0], t[1], t[2]
            ny = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2])
            self.assertGreater(ny, -1e-9)

    def test_strips_show_from_both_sides(self):
        m = N.strip([(0, 0, 0), (1, 0.5, 0), (2, 0.2, 0)], [0.4, 0.3, 0.0], "palm")
        ups = sum(1 for t in m.tris if ((t[1][2] - t[0][2]) * (t[2][0] - t[0][0])
                                         - (t[1][0] - t[0][0]) * (t[2][2] - t[0][2])) > 0)
        self.assertEqual(ups * 2, len(m.tris))


class ScatterTests(unittest.TestCase):
    def test_poisson_points_keep_their_distance(self):
        pts = scatter.poisson(30.0, 20.0, 2.0, random.Random(3))
        self.assertGreater(len(pts), 60)
        for i, p in enumerate(pts):
            self.assertTrue(-15 <= p[0] < 15 and -10 <= p[1] < 10)
            for q in pts[i + 1:]:
                self.assertGreaterEqual(math.hypot(p[0] - q[0], p[1] - q[1]), 2.0 - 1e-9)

    def test_layers_keep_clear_of_each_other_paths_and_keep_outs(self):
        layers = [scatter.Layer("forest/tree", {"oak": 1}, 5.0, radius=1.0),
                  scatter.Layer("forest/bush", {"round": 1}, 2.0, radius=0.5)]
        keep = [(5.0, 5.0, 4.0)]
        path = ([(-20.0, -8.0), (20.0, -8.0)], 3.0)
        items = scatter.plan(layers, 40.0, 7, keep, [path])
        self.assertGreater(len(items), 40)
        radius = {"forest/tree": 1.0, "forest/bush": 0.5}
        for i, a in enumerate(items):
            pa = a["pos"]
            self.assertGreaterEqual(math.hypot(pa[0] - 5.0, pa[1] - 5.0), 4.0 + radius[a["asset"]] - 1e-6)
            self.assertGreaterEqual(abs(pa[1] + 8.0), 1.5 + radius[a["asset"]] - 1e-6)
            for b in items[i + 1:]:
                gap = math.hypot(pa[0] - b["pos"][0], pa[1] - b["pos"][1])
                self.assertGreaterEqual(gap, radius[a["asset"]] + radius[b["asset"]] - 1e-6)

    def test_plans_repeat_and_seeds_differ(self):
        layers = [scatter.Layer("desert/cactus", spacing=3.0)]
        self.assertEqual(scatter.plan(layers, 24, 1), scatter.plan(layers, 24, 1))
        self.assertNotEqual(scatter.plan(layers, 24, 1), scatter.plan(layers, 24, 2))

    def test_clustering_gathers_items_where_the_noise_is_high(self):
        even = scatter.Layer("forest/plant", {"grass": 1}, 1.5, cluster=0.0)
        clumped = scatter.Layer("forest/plant", {"grass": 1}, 1.5, cluster=1.0)
        glades = scatter.Layer("forest/plant", {"grass": 1}, 1.5, cluster=-1.0)
        field = random.Random("scatter-5").randrange(1 << 20)

        def mean_noise(layer):
            items = scatter.plan([layer], 48, 5)
            return sum(scatter.clumps(i["pos"][0], i["pos"][1], field) for i in items) / len(items), len(items)

        n_even, c_even = mean_noise(even)
        n_clump, c_clump = mean_noise(clumped)
        n_glade, _ = mean_noise(glades)
        self.assertGreater(n_clump, n_even + 0.1)
        self.assertLess(n_glade, n_even - 0.1)
        self.assertLess(c_clump, c_even)

    def test_a_scene_pools_its_models_and_lists_its_instances(self):
        layers = [scatter.Layer("forest/tree", {"birch": 1}, 4.0, radius=0.6, seeds=2),
                  scatter.Layer("forest/plant", {"grass": 2, "mushrooms": 1}, 1.5, seeds=2)]
        sc = scatter.scatter(layers, 16, 3, ground=("forest/ground", "moss"))
        meta = sc.meta
        trees = [i for i in meta["instances"] if i["asset"] == "tree"]
        self.assertEqual(len(trees), meta["scatter"]["counts"]["forest/tree"])
        self.assertLessEqual(meta["scatter"]["unique_models"], 2 + 4)
        self.assertEqual(sum(1 for i in meta["instances"] if i["asset"] == "ground"), 4)
        for i in trees:
            self.assertAlmostEqual(i["pos"][1], scatter.TILE_TOP)     # stood on the tiles
        self.assertEqual(sum(1 for c in meta["colliders"] if c["part"].endswith("/body") and "birch" in c["part"]),
                         len(trees))
        sway = [j for j in meta["joints"] if j["part"].endswith("/crown")]
        self.assertEqual(len(sway), len(trees))

    def test_items_stay_inside_the_patch(self):
        for aid, v in (("forest/patch", "woodland"), ("desert/patch", "cactus_flats"), ("desert/patch", "dunes")):
            sc = registry.build(aid, v, 2, size=24)
            for inst in sc.meta["instances"]:
                x, _, z = inst["pos"]
                self.assertLessEqual(max(abs(x), abs(z)), 12.0, (aid, inst["name"]))

    def test_patches_build_for_every_variant(self):
        for aid in ("forest/patch", "desert/patch"):
            a = registry.get(aid)
            for v in a.variants:
                sc = a.build(v, 0, size=16)
                with self.subTest(patch=aid, variant=v):
                    counts = sc.meta["scatter"]["counts"]
                    self.assertGreater(sum(counts.values()), 3)
                    self.assertEqual(sc.meta["footprint"], [16.0, 16.0])
                    lo, hi = sc.world_mesh().bounds()
                    self.assertGreater(hi[1], 0.5)

    def test_patch_size_snaps_to_tiles_and_density_thins(self):
        a = registry.build("forest/patch", "woodland", 0, size=30)
        self.assertEqual(a.meta["footprint"], [32.0, 32.0])
        thin = registry.build("forest/patch", "woodland", 0, size=32, density=0.3)
        self.assertLess(len(thin.meta["instances"]), len(a.meta["instances"]))

    def test_winter_patches_lie_under_snow(self):
        sc = registry.build("forest/patch", "pine_forest", 0, size=16, season="winter")
        self.assertIn("snow", materials(sc))
        self.assertEqual(sc.meta["season"], "winter")


class VoxelTests(unittest.TestCase):
    def test_a_tree_voxelises_with_many_colours(self):
        m = registry.build("forest/tree", "maple", 0, season="autumn")
        img = texgen.atlas_image(layout="wilds", tile=32)
        v = voxel.voxelize(m, img, 4)
        self.assertGreater(v.count(), 200)
        self.assertGreater(len(v.palette), 8)


if __name__ == "__main__":
    unittest.main()
