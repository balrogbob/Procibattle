"""The railway kit (track pieces, locomotives, carriages and wagons, whole
trains, station buildings, lineside props, ground tiles, patches) and the
railway atlas layout."""

import math
import unittest

from procibattle import assembly as asm
from procibattle import atlas, registry, texgen
from procibattle.kits import railway as R


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_the_railway_layout(self):
        seen = 0
        slots = set(atlas.layout("railway").slots)
        for a in registry.assets(kit="railway"):
            self.assertEqual(a.layout, "railway", a.id)
            if a.name == "patch":
                continue
            for v in a.variants:
                for seed in (0, 1):
                    m = a.build(v, seed)
                    with self.subTest(asset=a.id, variant=v, seed=seed):
                        self.assertGreater(m.triangle_count(), 0)
                        self.assertLessEqual(materials(m) - slots, set())
                        lo, hi = m.world_mesh().bounds()
                        if "below" in m.meta:                      # bridges stand on the valley floor
                            self.assertGreater(lo[1], -m.meta["below"] - 0.01)
                        elif m.meta.get("kind") == "vehicle":      # flanges hang inside the rails
                            self.assertGreater(lo[1], -0.1)
                        else:
                            self.assertGreater(lo[1], -0.06)
                        self.assertLess(hi[1], 15.0)
                seen += 1
        self.assertGreater(seen, 50)

    def test_every_railway_material_has_a_painter(self):
        tiles = texgen.layout_tiles("railway", tile=32)
        lay = atlas.layout("railway")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual({"lamp_red", "lamp_green", "lamp_white"}, set(lay.unlit))

    def test_new_names_are_the_railway_painters(self):
        # a name another module also paints would silently use that one
        from procibattle import railtex
        lay = atlas.layout("railway")
        self.assertLessEqual(set(railtex.PAINTERS), set(lay.slots))
        tiles = texgen.layout_tiles("railway", tile=32)
        sign = tiles["name_board"].reshape(-1, 3)
        self.assertGreater(sign.max(axis=0).sum() - sign.min(axis=0).sum(), 200)     # dark letters on a light board

    def test_seeds_vary_and_repeat(self):
        a = registry.build("railway/car", "open_wagon", 3)
        b = registry.build("railway/car", "open_wagon", 3)
        self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
        loads = {registry.build("railway/car", "open_wagon", s).meta["load"] for s in range(12)}
        self.assertGreater(len(loads), 3)

    def test_ground_tiles_are_eight_metres(self):
        for v in registry.get("railway/ground").variants:
            lo, hi = registry.build("railway/ground", v).world_mesh().bounds()
            self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=3)
            self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=3)


class TrackTests(unittest.TestCase):
    def test_straights_are_as_long_as_asked(self):
        for length in (4.0, 8.0, 24.0):
            m = registry.build("railway/track", "straight", length=length)
            s = asm.sockets(m)
            self.assertAlmostEqual(math.dist(s["end_a"]["pos"], s["end_b"]["pos"]), length, places=3)
            self.assertEqual(m.meta["length"], length)
            self.assertEqual(m.meta["rail_top"], R.RAIL_TOP)
        lo, hi = registry.build("railway/track", "straight", gauge=1.0).world_mesh().bounds()
        lo2, hi2 = registry.build("railway/track", "straight", gauge=1.6).world_mesh().bounds()
        self.assertLessEqual(hi[0] - lo[0], hi2[0] - lo2[0])

    def test_curves_turn_by_their_angle_either_way(self):
        for hand, sign in (("left", 1), ("right", -1)):
            m = registry.build("railway/track", "curve", radius=30.0, angle=30.0, hand=hand)
            end = asm.sockets(m)["end_b"]
            self.assertAlmostEqual(math.degrees(math.atan2(end["normal"][0], end["normal"][2])), sign * 30.0, places=1)
            self.assertAlmostEqual(end["pos"][0], sign * 30.0 * (1 - math.cos(math.radians(30))), places=1)

    def test_four_quarter_curves_chain_into_a_half_circle(self):
        pieces = [("curve", {"radius": 20.0, "angle": 45.0, "hand": "left"})] * 4
        placed, ((x, _, z), heading) = R.chain(pieces)
        self.assertEqual(len(placed), 4)
        self.assertAlmostEqual(heading, math.pi, places=3)
        self.assertAlmostEqual(x, 40.0, delta=0.05)
        self.assertAlmostEqual(z, 0.0, delta=0.05)
        sc = asm.scene("loop", "railway")
        R.lay(sc, pieces)
        self.assertEqual(len(sc.meta["instances"]), 4)
        self.assertEqual({i["variant"] for i in sc.meta["instances"]}, {"curve"})

    def test_switch_has_three_ends_and_throws(self):
        a = registry.get("railway/track")
        m = a.build("switch", 0)
        self.assertLessEqual({"end_a", "end_b", "end_c"}, set(asm.sockets(m)))
        self.assertGreater(asm.sockets(m)["end_c"]["pos"][0], 0.5)
        self.assertIn("path_diverge", m.meta)
        frames = a.clips("switch", 0)["throw"]["models"]
        self.assertGreater(len({round(f.parts["blades"].rot[1], 4) for f in frames}), 2)

    def test_level_crossing_booms_come_down(self):
        a = registry.get("railway/track")
        m = a.build("level_crossing", 0)
        self.assertLessEqual({"road_a", "road_b"}, set(asm.sockets(m)))
        for boom in ("boom_0", "boom_1"):
            frames = a.clips("level_crossing", 0)["close"]["models"]
            angles = [f.parts[boom].rot[0] for f in frames]
            self.assertGreater(max(angles) - min(angles), 1.0, boom)

    def test_buffer_stop_ends_the_line(self):
        m = registry.build("railway/track", "buffer_stop")
        self.assertEqual(set(asm.sockets(m)), {"end_a"})
        self.assertTrue(asm.colliders(m))


class RollingStockTests(unittest.TestCase):
    def test_every_vehicle_couples_at_buffer_height_and_rolls(self):
        for aid in ("railway/loco", "railway/car"):
            a = registry.get(aid)
            for v in a.variants:
                m = a.build(v, 0)
                with self.subTest(asset=aid, variant=v):
                    s = asm.sockets(m)
                    self.assertEqual(s["front"]["kind"], "coupling")
                    if v != "handcar":                              # a trolley, low on its frame
                        self.assertAlmostEqual(s["front"]["pos"][1], R.BUFFER_Y, places=3)
                    self.assertAlmostEqual(s["front"]["pos"][2] - s["rear"]["pos"][2], m.meta["length"], delta=0.01)
                    self.assertGreaterEqual(len(m.meta["axles"]), 2)
                    roll = a.clips(v, 0)["roll"]["models"]
                    spins = {round(f.parts["axle_0"].rot[0], 4) for f in roll}
                    self.assertGreater(len(spins), 3)

    def test_engines_have_lamps_and_steam_engines_smoke(self):
        for v in R.LOCOS:
            s = asm.sockets(registry.build("railway/loco", v))
            if v.startswith("steam"):
                self.assertEqual(s["smoke"]["kind"], "smoke")
            if v not in ("tender", "handcar"):
                self.assertIn("light", s, v)

    def test_moving_parts(self):
        door = registry.get("railway/car").clips("boxcar", 0)["open"]["models"]
        self.assertGreater(max(f.parts["door"].offset[2] for f in door) -
                           min(f.parts["door"].offset[2] for f in door), 2.0)
        joints = {j["part"] for j in registry.build("railway/loco", "electric").meta["joints"]}
        self.assertIn("pantograph", joints)

    def test_liveries(self):
        m = registry.build("railway/loco", "steam_express", 0, livery="loco_blue")
        self.assertEqual(m.meta["livery"], "loco_blue")
        self.assertIn("loco_blue", materials(m))

    def test_loads(self):
        empty = registry.build("railway/car", "open_wagon", 0, load=0.0)
        full = registry.build("railway/car", "open_wagon", 0, load=1.0)
        self.assertGreater(full.triangle_count(), empty.triangle_count())
        self.assertTrue(full.meta["cargo"])


class TrainTests(unittest.TestCase):
    def test_trains_are_coupled_end_to_end(self):
        a = registry.get("railway/train")
        for v in a.variants:
            m = a.build(v, 1)
            with self.subTest(variant=v):
                consist = m.meta["consist"]
                self.assertIn(consist[0], R.LOCOS)
                self.assertGreater(len(consist), 2)
                s = asm.sockets(m)
                self.assertLessEqual({"front", "rear"}, set(s))
                self.assertAlmostEqual(s["front"]["pos"][2] - s["rear"]["pos"][2], m.meta["length"], delta=0.05)
                lo, hi = m.world_mesh().bounds()
                self.assertGreater(lo[2], -m.meta["length"] - 1.0)
                self.assertLess(hi[2], 1.0)
                self.assertGreater(lo[1], -0.1)
                attached = [i["variant"] for i in m.meta["attached"]]
                self.assertEqual(attached, consist)

    def test_cars_param_and_express_tender_matches(self):
        m = registry.build("railway/train", "express", 0, cars=3)
        self.assertEqual(m.meta["consist"], ["steam_express", "tender", "coach", "coach", "coach"])
        engine, tender = m.meta["attached"][:2]
        a = registry.build("railway/loco", engine["variant"], engine["seed"])
        self.assertTrue(a.meta["livery"])
        mats = materials(m)
        self.assertIn("coal", mats)

    def test_freight_ends_with_a_brake_van(self):
        for seed in range(3):
            self.assertEqual(registry.build("railway/train", "freight", seed).meta["consist"][-1], "brake_van")

    def test_trains_roll(self):
        frames = registry.get("railway/train").clips("local", 0)["roll"]["models"]
        self.assertGreater(len({round(f.parts["00_steam_tank/axle_0"].rot[0], 4) for f in frames}), 3)


class StationTests(unittest.TestCase):
    def test_platform_runs_beside_the_track_at_platform_height(self):
        m = registry.build("railway/station", "platform", length=30.0, width=5.0)
        lo, hi = m.world_mesh().bounds()
        self.assertAlmostEqual(lo[0], R.PLATFORM_EDGE, delta=0.05)
        s = asm.sockets(m)
        self.assertAlmostEqual(math.dist(s["end_a"]["pos"], s["end_b"]["pos"]), 30.0, places=3)
        self.assertLessEqual(hi[2] - lo[2], 36.5)                    # plus a ramp at each end
        self.assertEqual(m.meta["length"], 30.0)

    def test_engine_shed_takes_two_roads(self):
        s = asm.sockets(registry.build("railway/station", "engine_shed"))
        self.assertLessEqual({"road_0", "road_1"}, set(s))

    def test_signals_clear(self):
        a = registry.get("railway/prop")
        frames = a.clips("semaphore", 0)["clear"]["models"]
        self.assertGreater(len({round(f.parts["arm"].rot[2], 4) for f in frames}), 2)
        swing = a.clips("water_crane", 0)["swing"]["models"]
        self.assertGreater(len({round(f.parts["arm"].rot[1], 4) for f in swing}), 2)

    def test_fences_run_their_length(self):
        m = registry.build("railway/prop", "lineside_fence", length=20.0)
        lo, hi = m.world_mesh().bounds()
        self.assertAlmostEqual(hi[2] - lo[2], 20.0, delta=0.3)


class PatchTests(unittest.TestCase):
    def test_patches_build_for_every_variant(self):
        a = registry.get("railway/patch")
        for v in a.variants:
            sc = a.build(v, 0, size=48)
            with self.subTest(variant=v):
                self.assertGreater(len(sc.meta["instances"]), 10)
                self.assertEqual(sc.meta["footprint"], [48.0, 48.0])
                lo, hi = sc.world_mesh().bounds()
                self.assertGreater(lo[1], -0.15)
                for i in sc.meta["instances"]:                     # tree crowns may overhang, roots may not
                    x, _, z = i["pos"]
                    self.assertLessEqual(max(abs(x), abs(z)), 24.0, i["name"])

    def test_set_pieces_keep_their_asset_names(self):
        want = {"station": {("station", "platform"), ("station", "footbridge"), ("train", "local")},
                "yard": {("station", "engine_shed"), ("track", "buffer_stop"), ("station", "water_tower")},
                "junction": {("track", "switch"), ("track", "curve"), ("station", "signal_box")},
                "countryside": {("track", "level_crossing"), ("prop", "telegraph_pole")}}
        for v, need in want.items():
            sc = registry.build("railway/patch", v, 0, size=48)
            got = {(i.get("asset"), i.get("variant")) for i in sc.meta["instances"]}
            self.assertLessEqual(need, got, v)

    def test_trees_stay_off_the_line(self):
        sc = registry.build("railway/patch", "countryside", 1, size=48)
        for i in sc.meta["instances"]:
            if i.get("kit") == "forest":
                self.assertGreater(abs(i["pos"][0]), 3.0, i["name"])


if __name__ == "__main__":
    unittest.main()
