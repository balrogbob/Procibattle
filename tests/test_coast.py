"""The coast kit (fish, sea creatures, corals, weed, the seabed, wrecks,
beach props, piers and lighthouses, ground tiles, patches) and its atlas
layout."""

import math
import unittest

from procibattle import assembly as asm
from procibattle import atlas, registry, texgen


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_the_coast_layout(self):
        slots = set(atlas.layout("coast").slots)
        seen = 0
        for a in registry.assets(kit="coast"):
            self.assertEqual(a.layout, "coast", a.id)
            if a.name == "patch":
                continue
            for v in a.variants:
                for seed in (0, 1):
                    m = a.build(v, seed)
                    with self.subTest(asset=a.id, variant=v, seed=seed):
                        self.assertGreater(m.triangle_count(), 0)
                        self.assertLessEqual(materials(m) - slots, set())
                        lo, hi = m.world_mesh().bounds()
                        self.assertGreater(lo[1], -0.06)             # planted, not sunk
                        self.assertLess(hi[1], 25.0)
                        if "height" in m.meta:
                            self.assertAlmostEqual(m.meta["height"], hi[1], delta=0.05)
                seen += 1
        self.assertGreater(seen, 70)

    def test_every_coast_material_has_a_painter(self):
        tiles = texgen.layout_tiles("coast", tile=32)
        self.assertEqual(set(tiles), set(atlas.layout("coast").slots))
        for name, img in tiles.items():
            self.assertEqual(img.shape, (32, 32, 3), name)
        self.assertEqual(set(atlas.layout("coast").colours), set(atlas.layout("coast").slots))

    def test_seeds_vary_and_repeat(self):
        a = registry.build("coast/coral", "staghorn", 3)
        b = registry.build("coast/coral", "staghorn", 3)
        self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
        heights = {registry.build("coast/seaweed", "kelp", s).meta["height"] for s in range(6)}
        self.assertGreater(len(heights), 3)
        self.assertIn("coral_bleached", materials(registry.build("coast/coral", "branching", 4)))

    def test_ground_tiles_are_eight_metres(self):
        for v in registry.get("coast/ground").variants:
            lo, hi = registry.build("coast/ground", v).world_mesh().bounds()
            self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=3)
            self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=3)


class AnimalTests(unittest.TestCase):
    def test_fish_face_forward_with_pale_bellies(self):
        for v in ("tuna", "cod", "salmon"):
            m = registry.build("coast/fish", v, 0)
            mats = materials(m)
            self.assertIn("fish_belly", mats, v)
            self.assertIn("fish_eye", mats, v)
            eyes = [t for t in m.world_mesh().tris if t[6] == "fish_eye"]
            self.assertGreater(min(p[2] for t in eyes for p in t[:3]), 0.0)     # eyes at the front (+z)

    def test_tails_beat_in_the_swim_clip(self):
        for aid, v, part in (("coast/fish", "reef", "tail"), ("coast/fish", "flatfish", "tail"),
                             ("coast/creature", "shark", "tail"), ("coast/creature", "dolphin", "tail"),
                             ("coast/creature", "ray", "wing_l"), ("coast/creature", "sea_turtle", "fore_l"),
                             ("coast/creature", "eel", "seg_3")):
            clips = registry.get(aid).clips(v, 0)
            self.assertIn("swim", clips, (aid, v))
            rots = {tuple(round(r, 3) for r in f.parts[part].rot) for f in clips["swim"]["models"]}
            self.assertGreater(len(rots), 3, (aid, v))

    def test_other_creatures_have_their_own_clips(self):
        for v, clip in (("jellyfish", "pulse"), ("crab", "scuttle"), ("lobster", "scuttle"), ("octopus", "crawl")):
            clips = registry.get("coast/creature").clips(v, 0)
            self.assertIn(clip, clips, v)
            self.assertGreater(len(clips[clip]["models"]), 4)
        self.assertEqual(set(registry.get("coast/creature").clips("starfish", 0)), {"idle"})

    def test_whales_are_big_and_clownfish_small(self):
        whale = registry.build("coast/creature", "whale", 0).meta["footprint"]
        clown = registry.build("coast/fish", "clownfish", 0).meta["footprint"]
        self.assertGreater(whale, 5.0)
        self.assertLess(clown, 0.15)

    def test_odd_jellyfish_glow(self):
        self.assertIn("jelly_glow", materials(registry.build("coast/creature", "jellyfish", 1)))
        self.assertNotIn("jelly_glow", materials(registry.build("coast/creature", "jellyfish", 0)))
        self.assertIn("jelly_glow", atlas.layout("coast").unlit)


class PropTests(unittest.TestCase):
    def test_weed_sways_gently(self):
        for v in registry.get("coast/seaweed").variants:
            frames = registry.get("coast/seaweed").clips(v, 0)["sway"]["models"]
            rots = {round(f.parts["crown"].rot[0], 4) for f in frames}
            self.assertGreater(len(rots), 3, v)
            self.assertLess(max(abs(r) for r in rots), 0.1)

    def test_lids_open(self):
        for aid, v in (("coast/wreck", "chest"), ("coast/seabed", "clam")):
            frames = registry.get(aid).clips(v, 0)["open"]["models"]
            angles = [f.parts["lid"].rot[0] for f in frames]
            self.assertGreater(max(angles) - min(angles), 0.5, aid)

    def test_lighthouse_lamp_turns_full_circle_in_even_steps(self):
        frames = registry.get("coast/structure").clips("lighthouse", 0)["beam"]["models"]
        angles = [f.parts["lamp"].rot[1] for f in frames]
        steps = {round(b - a, 5) for a, b in zip(angles, angles[1:])}
        self.assertEqual(len(steps), 1)
        self.assertAlmostEqual(steps.pop() * len(frames), 2 * math.pi, places=4)
        m = registry.build("coast/structure", "lighthouse", 0)
        self.assertIn("light", asm.sockets(m))
        self.assertIn("lighthouse_paint", materials(m))
        self.assertIn("white_paint", materials(m))                   # red and white bands

    def test_buoy_bobs(self):
        frames = registry.get("coast/beach").clips("buoy", 0)["bob"]["models"]
        ys = {round(f.parts["float"].offset[1], 4) for f in frames}
        self.assertGreater(len(ys), 3)


class RunTests(unittest.TestCase):
    def test_piers_and_breakwaters_chain_along_x(self):
        for v, L in (("pier", 15.0), ("jetty", 7.0), ("breakwater", 12.0)):
            m = registry.build("coast/structure", v, 0, length=L)
            socks = asm.sockets(m)
            self.assertAlmostEqual(socks["end_b"]["pos"][0] - socks["end_a"]["pos"][0], L, places=4)
            self.assertGreater(socks["end_a"]["pos"][1], 0.5)            # at deck height
            lo, hi = m.world_mesh().bounds()
            self.assertAlmostEqual(lo[0], 0.0, delta=0.8)
            self.assertAlmostEqual(hi[0], L, delta=0.8)

    def test_piers_join_end_to_end(self):
        a = registry.build("coast/structure", "pier", 0, length=9.0)
        b = registry.build("coast/structure", "pier", 1, length=9.0)
        asm.attach(a, "end_b", b, "end_a", prefix="next/")
        self.assertAlmostEqual(a.world_mesh().bounds()[1][0], 18.0, delta=0.3)


class PatchTests(unittest.TestCase):
    def test_patches_build_for_every_variant(self):
        a = registry.get("coast/patch")
        for v in a.variants:
            sc = a.build(v, 0, size=16)
            with self.subTest(variant=v):
                counts = sc.meta["scatter"]["counts"]
                self.assertGreater(sum(counts.values()), 3)
                self.assertEqual(sc.meta["footprint"], [16.0, 16.0])
                lo, hi = sc.world_mesh().bounds()
                self.assertGreater(lo[1], -0.06)
                self.assertGreater(hi[1], 0.3)

    def test_items_stay_inside_the_patch(self):
        for v in ("reef", "beach", "kelp_forest"):
            sc = registry.build("coast/patch", v, 2, size=24)
            for inst in sc.meta["instances"]:
                x, _, z = inst["pos"]
                self.assertLessEqual(max(abs(x), abs(z)), 12.0, (v, inst["name"]))

    def test_wreck_site_has_its_hull_in_the_middle(self):
        sc = registry.build("coast/patch", "wreck_site", 0, size=32)
        (hull,) = [i for i in sc.meta["instances"] if i["name"] == "feature_0"]
        self.assertLess(max(abs(hull["pos"][0]), abs(hull["pos"][2])), 0.5)
        self.assertIn("wreck_hull", hull["model"])


if __name__ == "__main__":
    unittest.main()
