"""The frost kit (snowy trees, ice, snow shapes, an Arctic camp, Arctic
animals, ground tiles, patches), the Norse kit that shares its atlas
(buildings, walls, props, boats, settlements) and the frost atlas layout."""

import math
import unittest

from procibattle import assembly as asm
from procibattle import atlas, registry, texgen


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_their_layouts(self):
        seen = 0
        for kit in ("frost", "norse"):
            for a in registry.assets(kit=kit):
                self.assertEqual(a.layout, "folk" if a.id == "frost/animal" else "frost", a.id)
                if a.name == "patch":
                    continue
                slots = set(atlas.layout(a.layout).slots)
                for v in a.variants:
                    for seed in (0, 1):
                        m = a.build(v, seed)
                        with self.subTest(asset=a.id, variant=v, seed=seed):
                            self.assertGreater(m.triangle_count(), 0)
                            self.assertLessEqual(materials(m) - slots, set())
                            lo, hi = m.world_mesh().bounds()
                            self.assertGreater(lo[1], -0.06)         # planted, not sunk
                            self.assertLess(hi[1], 25.0)
                            if "height" in m.meta and a.id != "frost/animal":
                                self.assertAlmostEqual(m.meta["height"], hi[1], delta=0.05)
                    seen += 1
        self.assertGreater(seen, 60)

    def test_every_frost_material_has_a_painter(self):
        tiles = texgen.layout_tiles("frost", tile=32)
        lay = atlas.layout("frost")
        self.assertEqual(set(tiles), set(lay.slots))
        for name, img in tiles.items():
            self.assertEqual(img.shape, (32, 32, 3), name)
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual({"glow", "fire"}, set(lay.unlit))

    def test_roof_sod_is_not_the_sports_pitch(self):
        # the frost layout's own sod painter, not a stadium's astroturf
        sod = texgen.layout_tiles("frost", tile=32)["sod"].reshape(-1, 3).mean(axis=0)
        self.assertLess(sod[1] - sod[0], 60)

    def test_seeds_vary_and_repeat(self):
        a = registry.build("frost/tree", "snowy_pine", 3)
        b = registry.build("frost/tree", "snowy_pine", 3)
        self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
        heights = {registry.build("frost/tree", "snowy_spruce", s).meta["height"] for s in range(6)}
        self.assertGreater(len(heights), 3)

    def test_ground_tiles_are_eight_metres(self):
        for v in registry.get("frost/ground").variants:
            lo, hi = registry.build("frost/ground", v).world_mesh().bounds()
            self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=3)
            self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=3)


class FrostTests(unittest.TestCase):
    def test_conifers_carry_snow_but_stay_green(self):
        for v in ("snowy_pine", "snowy_spruce"):
            mats = [t[6] for t in registry.build("frost/tree", v, 0).world_mesh().tris]
            snow = sum(1 for m in mats if m == "snow")
            self.assertGreater(snow, 0, v)
            self.assertLess(snow, len(mats) * 0.6, v)

    def test_trees_sway(self):
        for v in registry.get("frost/tree").variants:
            frames = registry.get("frost/tree").clips(v, 0)["sway"]["models"]
            rots = {round(f.parts["crown"].rot[0], 4) for f in frames}
            self.assertGreater(len(rots), 3, v)

    def test_snow_walls_chain_along_x(self):
        m = registry.build("frost/snow", "snow_wall", 0, length=7.0)
        socks = asm.sockets(m)
        self.assertAlmostEqual(socks["end_b"]["pos"][0] - socks["end_a"]["pos"][0], 7.0, places=4)

    def test_camp_clips(self):
        clips = registry.get("frost/camp").clips("campfire", 0)
        self.assertIn("burn", clips)
        self.assertIn("light", asm.sockets(registry.build("frost/camp", "campfire", 0)))
        fish = registry.get("frost/camp").clips("ice_hole", 0)["fish"]["models"]
        self.assertGreater(len({round(f.parts["rod"].rot[2], 4) for f in fish}), 3)
        self.assertIn("door", asm.sockets(registry.build("frost/camp", "igloo", 0)))

    def test_animals_walk_and_speak(self):
        from procibattle import foley
        for v in registry.get("frost/animal").variants:
            m = registry.build("frost/animal", v, 0)
            self.assertEqual(m.meta["kind"], "animal")
            self.assertLess(m.meta["walk_speed"], m.meta["run_speed"])
            clips = registry.get("frost/animal").clips(v, 0)
            self.assertLessEqual({"idle", "walk", "run", "attack", "hit", "die"}, set(clips), v)
            for call, _ in m.meta["voice"].values():
                self.assertIn(call, foley.SOUNDS, (v, call))

    def test_polar_bear_is_big_and_white(self):
        bear = registry.build("frost/animal", "polar_bear", 0)
        hare = registry.build("frost/animal", "snow_hare", 0)
        self.assertGreater(bear.meta["footprint"], hare.meta["footprint"] * 2)
        self.assertIn("fur_white", materials(bear))


class NorseTests(unittest.TestCase):
    def test_buildings_have_doors_and_snow_on_the_roof(self):
        for v in registry.get("norse/building").variants:
            m = registry.build("norse/building", v, 0)
            with self.subTest(variant=v):
                self.assertTrue(asm.colliders(m))
                if v in ("longhouse", "great_hall", "hut", "storehouse"):
                    door = asm.sockets(m)["door"]
                    self.assertGreater(door["normal"][2], 0.9)        # the door faces +z
                self.assertIn("snow", materials(m))
        bare = registry.build("norse/building", "longhouse", 0, snow=0.0)
        self.assertNotIn("snow", materials(bare))
        self.assertIn("sod", materials(bare))

    def test_great_hall_is_bigger_than_a_longhouse(self):
        hall = registry.build("norse/building", "great_hall", 0)
        house = registry.build("norse/building", "longhouse", 0)
        self.assertGreater(hall.meta["footprint"], house.meta["footprint"])
        self.assertIn("knotwork", materials(hall))

    def test_palisades_and_fences_chain_along_x(self):
        for v, L in (("palisade", 9.0), ("wattle_fence", 5.0)):
            m = registry.build("norse/wall", v, 0, length=L)
            socks = asm.sockets(m)
            self.assertAlmostEqual(socks["end_b"]["pos"][0] - socks["end_a"]["pos"][0], L, places=4)
            lo, hi = m.world_mesh().bounds()
            self.assertAlmostEqual(lo[0], 0.0, delta=0.3)
            self.assertAlmostEqual(hi[0], L, delta=0.3)
        a = registry.build("norse/wall", "palisade", 0, length=6.0)
        b = registry.build("norse/wall", "palisade", 1, length=6.0)
        asm.attach(a, "end_b", b, "end_a", prefix="next/")
        self.assertAlmostEqual(a.world_mesh().bounds()[1][0], 12.0, delta=0.3)

    def test_gate_swings_open(self):
        frames = registry.get("norse/wall").clips("gate", 0)["open"]["models"]
        for leaf in ("leaf_l", "leaf_r"):
            angles = [f.parts[leaf].rot[1] for f in frames]
            self.assertGreater(max(angles) - min(angles), 1.0, leaf)

    def test_props_clips(self):
        burn = registry.get("norse/prop").clips("fire_pit", 0)["burn"]["models"]
        self.assertGreater(len({round(f.parts["flame"].rot[1], 4) for f in burn}), 3)
        wave = registry.get("norse/prop").clips("banner", 0)["wave"]["models"]
        self.assertGreater(len({round(f.parts["cloth"].rot[1], 4) for f in wave}), 3)

    def test_shields_are_painted_in_quarters(self):
        mats = materials(registry.build("norse/prop", "shield_rack", 0))
        self.assertTrue(mats & {"shield_red", "shield_blue", "shield_yellow"})
        self.assertIn("iron", mats)                                  # bosses and rims

    def test_longship_is_long_and_on_rollers(self):
        m = registry.build("norse/boat", "longship", 0)
        lo, hi = m.world_mesh().bounds()
        self.assertGreater(hi[2] - lo[2], 15.0)
        self.assertLess(hi[0] - lo[0], 6.0)
        mats = materials(m)
        self.assertLessEqual({"logs", "sail_stripes", "tarred"}, mats)


class PatchTests(unittest.TestCase):
    def test_patches_build_for_every_variant(self):
        for aid, size in (("frost/patch", 16), ("norse/patch", 32)):
            a = registry.get(aid)
            for v in a.variants:
                sc = a.build(v, 0, size=size)
                with self.subTest(asset=aid, variant=v):
                    self.assertGreater(len(sc.meta["instances"]), 3)
                    self.assertEqual(sc.meta["footprint"], [float(size)] * 2)
                    lo, hi = sc.world_mesh().bounds()
                    self.assertGreater(lo[1], -0.06)
                    self.assertGreater(hi[1], 0.3)

    def test_items_stay_inside_the_patch(self):
        for aid, v in (("frost/patch", "snow_forest"), ("frost/patch", "glacier"), ("norse/patch", "farmstead")):
            sc = registry.build(aid, v, 2, size=32)
            for inst in sc.meta["instances"]:
                x, _, z = inst["pos"]
                self.assertLessEqual(max(abs(x), abs(z)), 16.0, (aid, inst["name"]))

    def test_frozen_lake_has_a_snowy_shore(self):
        sc = registry.build("frost/patch", "frozen_lake", 0, size=32)
        tiles = {i["variant"] for i in sc.meta["instances"] if i["name"].startswith("ground_")}
        self.assertEqual(tiles, {"snow", "frozen_lake"})

    def test_village_is_walled_with_a_gate_and_a_hall(self):
        sc = registry.build("norse/patch", "village", 0, size=48)
        assets = [(i.get("asset"), i.get("variant")) for i in sc.meta["instances"]]
        self.assertIn(("wall", "gate"), assets)
        self.assertIn(("building", "great_hall"), assets)
        self.assertGreater(assets.count(("wall", "palisade")), 8)
        # nothing scattered inside blocks the hall
        hall = next(i for i in sc.meta["instances"] if i.get("variant") == "great_hall")
        for i in sc.meta["instances"]:
            if i.get("asset") == "prop":
                self.assertGreater(math.dist(i["pos"][::2], hall["pos"][::2]), 5.0)

    def test_harbour_has_a_frozen_fjord_and_a_longship(self):
        sc = registry.build("norse/patch", "harbour", 0, size=48)
        tiles = {i["variant"] for i in sc.meta["instances"] if i["name"].startswith("ground_")}
        self.assertIn("frozen_lake", tiles)
        self.assertIn("longship", {i.get("variant") for i in sc.meta["instances"]})


if __name__ == "__main__":
    unittest.main()
