"""The vehicles kit (bicycles, motorbikes, trucks and trailers) and its
garage atlas, the mounts kit (rideable beasts) and the seated figure clips."""

import importlib
import math
import pkgutil
import unittest

import procibattle
from procibattle import assembly as asm
from procibattle import atlas, figure, registry, texgen


def materials(model):
    return {t[6] for p in model.parts.values() if p.mesh for t in p.mesh.tris}


def world_point(model, part, p):
    m = model.world_matrix(part)
    return tuple(sum(m[i][k] * (list(p) + [1.0])[k] for k in range(4)) for i in range(3))


class GarageAtlasTests(unittest.TestCase):
    def test_every_garage_material_has_a_painter(self):
        tiles = texgen.layout_tiles("garage", tile=32)
        lay = atlas.layout("garage")
        self.assertEqual(set(tiles), set(lay.slots))
        self.assertEqual(set(lay.colours), set(lay.slots))
        self.assertLessEqual(len(lay.slots), 128)

    def test_new_names_are_the_garage_painters(self):
        from procibattle import garagetex
        self.assertEqual(set(garagetex.PAINTERS), set(atlas.GARAGE_COLOURS))
        for info in pkgutil.iter_modules(procibattle.__path__):
            if info.name.endswith("tex") and info.name != "garagetex":
                other = importlib.import_module("procibattle." + info.name)
                self.assertFalse(set(garagetex.PAINTERS) & set(getattr(other, "PAINTERS", {})), info.name)


class VehicleTests(unittest.TestCase):
    def test_every_vehicle_builds_on_the_ground_in_the_garage_atlas(self):
        slots = set(atlas.layout("garage").slots)
        seen = 0
        for a in registry.assets(kit="vehicles"):
            self.assertEqual(a.layout, "garage", a.id)
            for v in a.variants:
                m = a.build(v, 1)
                with self.subTest(asset=a.id, variant=v):
                    self.assertLessEqual(materials(m) - slots, set())
                    lo, hi = m.world_mesh().bounds()
                    self.assertGreater(lo[1], -0.01)
                    self.assertLess(lo[1], 0.02)  # the tyres touch the ground
                    self.assertTrue(m.meta["wheels"])
                    for w in m.meta["wheels"]:
                        self.assertIn(w, m.parts)
                    self.assertIn("colliders", m.meta)
                seen += 1
        self.assertGreaterEqual(seen, 28)

    def test_clips_spin_the_wheels_and_steer(self):
        for aid, v in (("vehicles/bicycle", "road"), ("vehicles/motorbike", "cruiser"), ("vehicles/truck", "dump"),
                       ("vehicles/trailer", "car_carrier")):
            clips = registry.get(aid).clips(v, 0)
            self.assertIn("drive", clips)
            frames = clips["drive"]["models"]
            w = frames[0].meta["wheels"][0]
            self.assertNotEqual(frames[0].parts[w].rot, frames[3].parts[w].rot, aid)
            if aid != "vehicles/trailer":
                steer = [j["part"] for j in frames[0].meta["joints"] if j.get("role") == "steer"]
                self.assertTrue(steer, aid)
                self.assertNotEqual(clips["left"]["models"][0].parts[steer[0]].rot,
                                    clips["right"]["models"][0].parts[steer[0]].rot)

    def test_working_parts_have_clips(self):
        for v, clip, part in (("dump", "tip", "bed"), ("tow", "lift", "boom"), ("refuse", "lift", "hopper"),
                              ("ice_cream_van", "serve", "hatch"), ("food_truck", "serve", "hatch")):
            clips = registry.get("vehicles/truck").clips(v, 0)
            self.assertIn(clip, clips, v)
            mid = clips[clip]["models"][5]
            self.assertNotEqual(mid.parts[part].rot, clips[clip]["models"][0].parts[part].rot, v)
        lower = registry.get("vehicles/trailer").clips("car_carrier", 0)["lower"]["models"]
        self.assertNotEqual(lower[5].parts["upper_deck"].rot, lower[0].parts["upper_deck"].rot)

    def test_dump_bed_tips_up_at_the_front(self):
        clips = registry.get("vehicles/truck").clips("dump", 0)
        rest, up = clips["tip"]["models"][0], clips["tip"]["models"][5]
        top = lambda m: m.world_mesh().bounds()[1][1]  # noqa: E731
        self.assertGreater(top(up), top(rest) + 1.0)

    def test_trailers_couple_to_tractors(self):
        for tractor in ("semi_tractor", "cab_over"):
            t = registry.build("vehicles/truck", tractor, 0)
            tr = registry.build("vehicles/trailer", "box", 0)
            fifth = asm.sockets(t)["fifth_wheel"]
            self.assertAlmostEqual(fifth["pos"][1], tr.meta["kingpin_height"], delta=0.12)
            asm.attach(t, "fifth_wheel", tr, "kingpin")
            lo, hi = t.world_mesh().bounds()
            self.assertGreater(lo[1], -0.15)
            self.assertGreater(hi[2] - lo[2], 15.0)

    def test_riders_have_seats_and_grips(self):
        for aid in ("vehicles/bicycle", "vehicles/motorbike"):
            for v in registry.get(aid).variants:
                m = registry.build(aid, v, 0)
                s = asm.sockets(m)
                self.assertEqual(s["rider"]["kind"], "seat")
                self.assertIn("grip_l", s)
                self.assertGreater(m.meta["seat_height"], 0.3)
        self.assertIn("sidecar", asm.sockets(registry.build("vehicles/motorbike", "sidecar", 0)))
        self.assertIn("passenger", asm.sockets(registry.build("vehicles/motorbike", "touring", 0)))

    def test_seeds_repeat(self):
        a = registry.build("vehicles/truck", "food_truck", 3)
        b = registry.build("vehicles/truck", "food_truck", 3)
        self.assertEqual(a.world_mesh().tris, b.world_mesh().tris)


class MountTests(unittest.TestCase):
    def test_every_mount_builds_with_tack_and_a_rider_socket(self):
        slots = set(atlas.layout("folk").slots)
        for v in registry.get("mounts/mount").variants:
            m = registry.build("mounts/mount", v, 0)
            with self.subTest(variant=v):
                self.assertLessEqual(materials(m) - slots, set())
                lo, hi = m.world_mesh().bounds()
                self.assertAlmostEqual(lo[1], 0.0, delta=0.03)
                s = asm.sockets(m)
                self.assertEqual(s["rider"]["kind"], "seat")
                info = m.meta["mount"]
                self.assertGreater(info["seat_height"], 0.8)
                self.assertGreater(info["run_speed"], info["walk_speed"])
                seat = world_point(m, "body", s["rider"]["pos"])
                self.assertAlmostEqual(seat[1], info["seat_height"], delta=0.05)

    def test_tack_options(self):
        for tack, sockets in (("saddle", {"stirrup_l", "stirrup_r"}), ("pack", {"pack_l", "pack_r"}),
                              ("harness", {"hitch_l", "hitch_r"}), ("barding", {"stirrup_l"}), ("bareback", set())):
            m = registry.build("mounts/mount", "riding_horse", 0, tack=tack)
            self.assertLessEqual(sockets, set(asm.sockets(m)), tack)
            self.assertEqual(m.meta["tack"], tack)
        self.assertTrue(registry.build("mounts/mount", "draft_horse", 0).meta["mount"]["pulls"])

    def test_clips(self):
        clips = registry.get("mounts/mount").clips("riding_horse", 0)
        self.assertLessEqual({"idle", "walk", "run", "eat", "hit", "die", "rear"}, set(clips))
        rear = clips["rear"]["models"]
        self.assertGreater(rear[-1].world_mesh().bounds()[1][1], rear[0].world_mesh().bounds()[1][1])

    def test_coats(self):
        a = registry.build("mounts/mount", "riding_horse", 0, coat="black")
        b = registry.build("mounts/mount", "riding_horse", 0, coat="white")
        self.assertIn("fur_black", materials(a))
        self.assertIn("fur_white", materials(b))


class SeatedClipTests(unittest.TestCase):
    def test_ride_and_sit_put_the_seat_at_the_origin(self):
        m = registry.build("characters/fantasy", "archer", 0)
        clips = figure.clips(m, figure.SEATED_CLIPS)
        for kind in figure.SEATED_CLIPS:
            f = clips[kind]["models"][0]
            lo, hi = f.world_mesh().bounds()
            self.assertLess(lo[1], -0.2, kind)  # the legs hang below the seat
            hips = f.world_matrix("hips")
            self.assertAlmostEqual(hips[1][3], m.meta["legs"][3] * 0.55, delta=0.06)
            self.assertTrue(clips[kind]["loop"])

    def test_a_rider_fits_a_horse(self):
        horse = registry.build("mounts/mount", "riding_horse", 0)
        seat = world_point(horse, "body", asm.sockets(horse)["rider"]["pos"])
        stirrup = world_point(horse, "body", asm.sockets(horse)["stirrup_l"]["pos"])
        self.assertGreater(seat[1] - stirrup[1], 0.35)
        self.assertLess(seat[1] - stirrup[1], 0.7)
        self.assertFalse(math.isnan(seat[1]))


if __name__ == "__main__":
    unittest.main()
