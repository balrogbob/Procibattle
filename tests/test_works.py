"""The works atlas layout and the three kits drawn on it: the industrial
district, sewers and the metro (underground) and the military base."""

import math
import unittest

from procibattle import assembly as asm
from procibattle import atlas, foley, registry, texgen
from procibattle.kits import underground

KITS = ("industrial", "underground", "military")


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


class EveryAssetTests(unittest.TestCase):
    def test_build_on_the_ground_in_the_works_layout(self):
        slots = set(atlas.layout("works").slots)
        for kit in KITS:
            seen = 0
            for a in registry.assets(kit=kit):
                self.assertEqual(a.layout, "works", a.id)
                if a.name == "patch":
                    continue
                for v in a.variants:
                    for seed in (0, 1):
                        m = a.build(v, seed)
                        with self.subTest(asset=a.id, variant=v, seed=seed):
                            self.assertGreater(m.triangle_count(), 0)
                            self.assertLessEqual(materials(m) - slots, set())
                            self.assertEqual(m.meta.get("atlas", "works"), "works")
                            lo, hi = m.world_mesh().bounds()
                            if (a.id, v) != ("underground/metro", "entrance"):     # stairs go down below the street
                                self.assertGreater(lo[1], -0.06)
                            self.assertLess(hi[1], 45.0)
                    seen += 1
            self.assertGreater(seen, 25, kit)

    def test_every_works_material_has_a_painter(self):
        tiles = texgen.layout_tiles("works", tile=32)
        lay = atlas.layout("works")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual(len(lay.slots), 128)
        self.assertLessEqual({"glow", "fire", "molten", "signal_lamp", "radar_screen"}, set(lay.unlit))
        self.assertEqual({"chainlink", "razor_wire"}, set(lay.cutout))
        for name in lay.cutout:
            alpha = tiles[name][..., 3]
            self.assertTrue((alpha == 0).any() and (alpha == 255).any(), name)

    def test_new_names_are_the_works_painters(self):
        from procibattle import workstex
        self.assertEqual(set(workstex.PAINTERS), set(atlas.WORKS_COLOURS))
        for name in workstex.PAINTERS:
            self.assertIs(texgen.painter_for(name), workstex.PAINTERS[name], name)
        tiles = texgen.layout_tiles("works", tile=32)
        mean = {k: tiles[k][..., :3].reshape(-1, 3).mean(0) for k in ("crane_yellow", "molten", "camo_desert",
                                                                       "camo_woodland", "sewer_water")}
        self.assertGreater(mean["crane_yellow"][1], mean["crane_yellow"][2] + 60)
        self.assertGreater(mean["molten"][0], mean["molten"][2] + 80)
        self.assertGreater(mean["camo_desert"].mean(), mean["camo_woodland"].mean() + 20)
        self.assertLess(mean["sewer_water"].mean(), 140)

    def test_seeds_vary_and_repeat(self):
        for aid, v in (("industrial/building", "factory"), ("underground/sewer", "straight"),
                       ("military/building", "barracks"), ("military/prop", "ammo_crates")):
            a = registry.build(aid, v, 3)
            b = registry.build(aid, v, 3)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)
            c = registry.build(aid, v, 4)
            self.assertNotEqual(a.world_mesh().tris, c.world_mesh().tris, (aid, v))

    def test_ground_tiles_are_eight_metres(self):
        for kit in KITS:
            for v in registry.get(f"{kit}/ground").variants:
                m = registry.build(f"{kit}/ground", v)
                lo, hi = m.world_mesh().bounds()
                with self.subTest(kit=kit, variant=v):
                    self.assertAlmostEqual(hi[0] - lo[0], 8.0, places=1)
                    self.assertAlmostEqual(hi[2] - lo[2], 8.0, places=1)
                    self.assertAlmostEqual(hi[1], 0.05, delta=0.5)

    def test_patches_build_for_every_variant(self):
        for kit in KITS:
            a = registry.get(f"{kit}/patch")
            for v in a.variants:
                sc = a.build(v, 0, size=48)
                with self.subTest(kit=kit, variant=v):
                    self.assertGreater(len(sc.meta["instances"]), 4)
                    self.assertEqual(sc.meta["footprint"], [48.0, 48.0])
                    for i in sc.meta["instances"]:
                        x, _, z = i["pos"]
                        self.assertLessEqual(max(abs(x), abs(z)), 24.0, i["name"])


class IndustrialTests(unittest.TestCase):
    def test_buildings_have_doors_and_colliders(self):
        for v in registry.get("industrial/building").variants:
            m = registry.build("industrial/building", v, 0)
            with self.subTest(variant=v):
                self.assertTrue(asm.colliders(m))
                if "door" in asm.sockets(m):
                    self.assertAlmostEqual(asm.sockets(m)["door"]["pos"][1], m.meta["floor"], delta=0.1)

    def test_chimneys_smoke_and_the_warehouse_docks(self):
        station = asm.sockets(registry.build("industrial/building", "power_station", 0))
        self.assertTrue(any(k.startswith("smoke") for k in station))
        tower = registry.build("industrial/building", "cooling_tower", 0)
        self.assertIn("smoke", asm.sockets(tower))
        self.assertGreater(tower.meta["height"], 20.0)
        house = registry.build("industrial/building", "warehouse", 0)
        docks = [s for k, s in asm.sockets(house).items() if k.startswith("dock")]
        self.assertEqual(len(docks), house.meta["bays"])
        for s in docks:
            self.assertAlmostEqual(s["pos"][1], house.meta["dock"], delta=0.05)

    def test_runs_run_their_length(self):
        for v in registry.get("industrial/structure").variants:
            for L in (8.0, 24.0):
                m = registry.build("industrial/structure", v, 0, length=L)
                s = asm.sockets(m)
                with self.subTest(variant=v, length=L):
                    self.assertAlmostEqual(s["end_b"]["pos"][0] - s["end_a"]["pos"][0], L, places=3)
                    lo, hi = m.world_mesh().bounds()
                    self.assertLess(lo[0], 0.8)
                    self.assertGreater(hi[0], L - 0.8)

    def test_the_gantry_trolley_travels(self):
        clips = registry.get("industrial/structure").clips("gantry_crane", 0)
        xs = {round(f.parts["trolley"].offset[0], 2) for f in clips["travel"]["models"]}
        self.assertGreater(max(xs) - min(xs), 4.0)

    def test_the_ladle_pours_and_glows(self):
        m = registry.build("industrial/prop", "ladle", 0)
        self.assertIn("molten", materials(m))
        self.assertEqual(m.meta["hazard"], "heat")
        frames = registry.get("industrial/prop").clips("ladle", 0)["pour"]["models"]
        self.assertGreater(len({round(f.parts["ladle"].rot[0], 3) for f in frames}), 3)


class SewerTests(unittest.TestCase):
    def test_open_sides_have_sockets_on_the_walkway(self):
        for v, sides in underground.SEWERS.items():
            m = registry.build("underground/sewer", v, 0)
            s = asm.sockets(m)
            with self.subTest(variant=v):
                self.assertEqual(sorted(m.meta["open"]), sorted(sides))
                for d in sides:
                    self.assertEqual(s[d]["kind"], "sewer")
                    self.assertAlmostEqual(s[d]["pos"][1], m.meta["walkway"], places=3)
                    dx, dz = underground.DIRS[d]
                    self.assertAlmostEqual(s[d]["pos"][0], dx * 4.0, places=3)
                    self.assertAlmostEqual(s[d]["pos"][2], dz * 4.0, places=3)
                self.assertLess(m.meta["water_level"], m.meta["walkway"])

    def test_the_roof_comes_off(self):
        on = registry.build("underground/sewer", "straight", 0, roof=1)
        off = registry.build("underground/sewer", "straight", 0, roof=0)
        self.assertGreater(on.world_mesh().bounds()[1][1], off.world_mesh().bounds()[1][1] + 0.3)
        self.assertIn("manhole", asm.sockets(registry.build("underground/sewer", "end", 0)))

    def test_turning_a_piece_turns_its_sides(self):
        self.assertEqual(underground.turn_sides("s", math.pi / 2), "e")
        self.assertEqual(underground.turn_sides("se", math.pi), "nw")
        self.assertEqual(underground.turn_sides("ns", math.pi / 2), "ew")
        for k in range(4):                                                  # agrees with the sockets of a turned piece
            m = registry.build("underground/sewer", "corner", 0)
            turned = asm.sockets(m)
            for d in "se":
                x, _, z = turned[d]["pos"]
                t = k * math.pi / 2
                wx, wz = x * math.cos(t) + z * math.sin(t), -x * math.sin(t) + z * math.cos(t)
                got = min(underground.DIRS, key=lambda c: (underground.DIRS[c][0] * 4 - wx) ** 2
                          + (underground.DIRS[c][1] * 4 - wz) ** 2)
                self.assertIn(got, underground.turn_sides("se", t))

    def test_a_network_is_one_connected_tree(self):
        for seed in range(4):
            net = underground.network(5, 4, seed)
            self.assertEqual(len(net), 20)
            step = {"e": (1, 0), "w": (-1, 0), "s": (0, 1), "n": (0, -1)}
            back = {"e": "w", "w": "e", "s": "n", "n": "s"}
            links = 0
            for (i, j), sides in net.items():
                for d in sides:
                    nb = (i + step[d][0], j + step[d][1])
                    self.assertIn(nb, net)
                    self.assertIn(back[d], net[nb])
                    links += 1
            self.assertEqual(links // 2, len(net) - 1)                      # a tree: no loops
            todo, seen = [next(iter(net))], set()
            while todo:
                c = todo.pop()
                if c in seen:
                    continue
                seen.add(c)
                todo += [(c[0] + step[d][0], c[1] + step[d][1]) for d in net[c]]
            self.assertEqual(len(seen), len(net))
            rng = underground._rng("t", seed)
            for sides in net.values():
                v, turn = underground._piece_for(sides, rng)
                self.assertEqual(underground.turn_sides(underground.SEWERS[v], turn), sides)


class MetroTests(unittest.TestCase):
    def test_the_train_floor_meets_the_platform(self):
        station = registry.build("underground/metro", "station", 0)
        train = registry.build("underground/train", "unit", 0)
        self.assertAlmostEqual(station.meta["rail_top"] + train.meta["floor"], station.meta["platform"], places=2)
        stops = [k for k in asm.sockets(station) if k.startswith("stop")]
        self.assertEqual(len(stops), len(station.meta["tracks"]))

    def test_the_doors_slide(self):
        train = registry.build("underground/train", "car", 0)
        self.assertTrue(all(j["type"] == "slide" for j in train.meta["joints"]))
        frames = registry.get("underground/train").clips("car", 0)["doors"]["models"]
        xs = {round(f.parts["door_0"].offset[0], 3) for f in frames}
        self.assertGreater(max(xs) - min(xs), 0.4)

    def test_runs_have_their_length(self):
        for v in ("tunnel", "station", "concourse"):
            m = registry.build("underground/metro", v, 0, length=24.0)
            s = asm.sockets(m)
            with self.subTest(variant=v):
                self.assertEqual(m.meta["length"], 24.0)
                self.assertAlmostEqual(s["end_b"]["pos"][0] - s["end_a"]["pos"][0], 24.0, places=3)

    def test_the_entrance_goes_down(self):
        m = registry.build("underground/metro", "entrance", 0)
        s = asm.sockets(m)
        self.assertAlmostEqual(s["bottom"]["pos"][1], -m.meta["depth"], places=3)
        self.assertAlmostEqual(s["top"]["pos"][1], 0.0, places=3)

    def test_spinning_props(self):
        for v in ("turnstile", "vent_fan", "valve"):
            self.assertIn("spin", registry.get("underground/prop").clips(v, 0), v)

    def test_animals_have_voices(self):
        a = registry.get("underground/animal")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                for sound, _ in m.meta["voice"].values():
                    self.assertIn(sound, foley.SOUNDS)
                self.assertLessEqual({"idle", "die"}, set(a.clips(v, 0)))


class MilitaryTests(unittest.TestCase):
    def test_buildings_have_doors_and_colliders(self):
        for v in registry.get("military/building").variants:
            m = registry.build("military/building", v, 0)
            with self.subTest(variant=v):
                self.assertTrue(asm.colliders(m))
                self.assertIn("door", asm.sockets(m))
        rec = registry.build("military/building", "barracks", 0)
        self.assertAlmostEqual(asm.sockets(rec)["door"]["pos"][1], rec.meta["floor"], places=3)

    def test_the_boom_lifts_and_the_dish_turns(self):
        frames = registry.get("military/building").clips("checkpoint", 0)["raise"]["models"]
        angles = [f.parts["boom"].rot[2] for f in frames]
        self.assertGreater(max(angles) - min(angles), 1.0)
        spin = registry.get("military/building").clips("radar_station", 0)["spin"]["models"]
        self.assertGreater(len({round(f.parts["dish"].rot[1], 3) for f in spin}), 6)

    def test_vehicles_drive_and_seat_a_driver(self):
        a = registry.get("military/vehicle")
        for v in a.variants:
            m = a.build(v, 0)
            with self.subTest(variant=v):
                self.assertIn("driver", asm.sockets(m))
                self.assertTrue(m.meta["wheels"])
                for w in m.meta["wheels"]:
                    self.assertIn(w, m.parts)
                self.assertIn("drive", a.clips(v, 0))

    def test_guns_turn_and_lift(self):
        for v in ("apc", "tank"):
            m = registry.build("military/vehicle", v, 0)
            joints = {j["part"]: j for j in m.meta["joints"]}
            self.assertEqual(joints["turret"]["axis"], "y")
            self.assertEqual(joints["gun"]["axis"], "x")
            self.assertEqual(m.parts["gun"].parent, "turret")
            self.assertIn("muzzle", asm.sockets(m))
            self.assertIn("aim", registry.get("military/vehicle").clips(v, 0))
        tank = registry.build("military/vehicle", "tank", 0)
        self.assertTrue(tank.meta["tracked"])
        self.assertIn("track_link", materials(tank))
        gun = registry.build("military/vehicle", "artillery", 0)
        self.assertIn("aim", registry.get("military/vehicle").clips("artillery", 0))
        self.assertIn("tow", asm.sockets(gun))

    def test_paints(self):
        for paint, mat in (("olive", "matte_olive"), ("woodland", "camo_woodland"), ("desert", "camo_desert")):
            m = registry.build("military/vehicle", "jeep", 0, paint=paint)
            self.assertIn(mat, materials(m), paint)
        with self.assertRaises(ValueError):
            registry.build("military/vehicle", "jeep", 0, paint="pink")

    def test_walls_run_their_length(self):
        for v in registry.get("military/structure").variants:
            for L in (6.0, 20.0):
                m = registry.build("military/structure", v, 0, length=L)
                s = asm.sockets(m)
                with self.subTest(variant=v, length=L):
                    self.assertAlmostEqual(s["end_b"]["pos"][0] - s["end_a"]["pos"][0], L, places=3)
                    lo, hi = m.world_mesh().bounds()
                    self.assertLess(lo[0], 0.8)
                    self.assertGreater(hi[0], L - 0.8)
                    self.assertTrue(asm.colliders(m))
        self.assertIn("razor_wire", materials(registry.build("military/structure", "perimeter_fence", 0)))

    def test_props(self):
        a = registry.get("military/prop")
        drop = a.clips("target", 0)["drop"]["models"]
        self.assertLess(min(f.parts["board"].rot[0] for f in drop), -1.0)
        self.assertIn("light", asm.sockets(a.build("searchlight", 0)))
        self.assertEqual(len([k for k in asm.sockets(a.build("bunk_bed", 0)) if k.startswith("bed")]), 2)
        self.assertGreater(a.build("obstacle_wall", 0).meta["climb"], 1.9)
        self.assertEqual(a.build("ammo_crates", 0).meta["hazard"], "explosive")

    def test_set_pieces(self):
        want = {"base": {("building", "command_post"), ("structure", "perimeter_fence")},
                "checkpoint": {("building", "checkpoint"), ("structure", "hesco_wall")},
                "motor_pool": {("building", "vehicle_shed"), ("vehicle", "tank")},
                "range": {("prop", "target"), ("prop", "obstacle_wall")},
                "outpost": {("building", "guard_tower"), ("prop", "tent"), ("vehicle", "artillery")}}
        for v, need in want.items():
            sc = registry.build("military/patch", v, 0, size=64)
            got = {(i.get("asset"), i.get("variant")) for i in sc.meta["instances"]}
            self.assertLessEqual(need, got, v)


if __name__ == "__main__":
    unittest.main()
