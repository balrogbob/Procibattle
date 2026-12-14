import unittest
from collections import Counter

import numpy as np

from procibattle import atlas, civicplan as CP, encounters, levelpack, nav, registry, texgen
from procibattle.kits import city, emergency as E

LAY = atlas.layout("emergency")


def mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


def unreached(m, g):
    """Rooms (but stairs, lifts and the pole hole) with no floor cell joined
    to the entrance."""
    lab = g.regions()
    home = lab[g.nearest(*m.meta["spots"]["entrance"][0][:3])]
    xs = g.origin[0] + (g.node_ix + 0.5) * g.cell
    zs = g.origin[1] + (g.node_iz + 0.5) * g.cell
    out = []
    for r in m.meta["rooms"]:
        if r["kind"] in ("stairwell", "lift", "pole_hole"):
            continue
        x0, z0, x1, z1 = r["rect"]
        inside = (xs > x0) & (xs < x1) & (zs > z0) & (zs < z1) & (np.abs(g.node_y - r["y"]) < 0.4)
        if not np.any(inside & (lab == home)):
            out.append((r["kind"], r["floor"]))
    return out


def whole(test, p, key):
    test.assertTrue(p.all_reachable(), key)
    for f in range(len(p.floors)):   # rooms tile each storey
        cells = [c for r in p.rooms_on(f) for c in r.cells]
        test.assertEqual(len(cells), len(set(cells)), (key, f))
        test.assertEqual(len(cells), p.cols * p.rows, (key, f))
    first = p.doors[0]   # the main way in comes first
    test.assertIsNone(first["rooms"][1])


class PlanTest(unittest.TestCase):
    def test_hospitals(self):
        for variant in CP.HOSPITAL_KINDS:
            prog = CP.HOSPITALS[variant]
            for seed in range(4):
                p = CP.generate_hospital(variant, seed)
                whole(self, p, (variant, seed))
                self.assertEqual(len(p.floors), len(prog["floors"]))
                self.assertEqual(p.rooms[p.doors[0]["rooms"][0]].kind, "hospital_lobby")
                self.assertEqual(p.rows, CP.ROWS)
                self.assertEqual(p.meta["er"] is not None, bool(prog["er"]))
            self.assertEqual(CP.generate_hospital(variant, 0).to_dict(), CP.generate_hospital(variant, 0).to_dict())
        kinds = {v: Counter(r.kind for r in CP.generate_hospital(v, 1).rooms) for v in CP.HOSPITAL_KINDS}
        self.assertEqual(kinds["clinic"]["stairwell"], 0)
        self.assertEqual(kinds["clinic"]["emergency"], 0)
        for v in ("community", "general"):
            for k in ("emergency", "resus", "triage", "imaging", "pharmacy", "waiting_room", "lift", "recovery"):
                self.assertGreater(kinds[v][k], 0, (v, k))
            self.assertGreaterEqual(kinds[v]["operating_theatre"], 2)
            self.assertGreater(kinds[v]["ward"] + kinds[v]["single_room"], 3)
        self.assertGreater(kinds["general"]["icu"], 0)
        self.assertEqual(CP.generate_hospital("abandoned", 2).meta["decay"], 0.8)
        self.assertEqual(CP.generate_hospital("clinic", 2, decay=0.3).meta["decay"], 0.3)
        with self.assertRaises(ValueError):
            CP.generate_hospital("asylum")

    def test_stations(self):
        for variant in CP.STATION_KINDS:
            prog = CP.STATIONS[variant]
            for seed in range(4):
                p = CP.generate_station(variant, seed)
                whole(self, p, (variant, seed))
                self.assertEqual(len(p.floors), prog["floors"])
                self.assertIn(p.rooms[p.doors[0]["rooms"][0]].kind, ("station_lobby", "police_lobby"))
                if prog["service"] != "police":
                    self.assertEqual(len(p.meta["bays"]), prog["bays"])
                    bay = p.rooms[p.meta["bay_room"]]
                    fronts = [d for d in p.doors if d["rooms"] == (bay.id, None) and d["side"] == "s"]
                    self.assertEqual(len(fronts), CP.BAY * prog["bays"])
                    self.assertTrue(all(d["kind"] == "open" for d in fronts))
                else:
                    self.assertGreaterEqual(len(p.meta["cells"]), 2)
                    bars = [d for d in p.doors if d.get("kind") == "bars"]
                    self.assertEqual(len(bars), len(p.meta["cells"]))
            self.assertEqual(CP.generate_station(variant, 0).to_dict(), CP.generate_station(variant, 0).to_dict())
        p = CP.generate_station("fire_station", 1)
        i, j = p.meta["pole"]
        self.assertIn((i, j), p.voids[1])                       # a hole down to the bays
        self.assertEqual(p.room_at(0, (i, j)).kind, "apparatus_bay")
        self.assertTrue(CP.generate_station("fire_hq", 1).meta["through"])
        self.assertEqual(Counter(r.kind for r in CP.generate_station("police_station", 1).rooms)["sally_port"], 1)
        with self.assertRaises(ValueError):
            CP.generate_station("lighthouse")


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = {v: registry.build("walkable/hospital", v, 1) for v in ("clinic", "general", "abandoned")}
        cls.s = {v: registry.build("walkable/station", v, 1) for v in ("fire_station", "fire_hq", "police_station",
                                                                       "ambulance_station")}

    def test_materials_parts_and_meta(self):
        lay = set(LAY.slots)
        for v, m in list(self.h.items()) + list(self.s.items()):
            self.assertTrue(mats(m) <= lay, (v, mats(m) - lay))
            for name in ("roof", "canopy", "grounds", "flagpole"):
                self.assertIn(name, m.parts, (v, name))
            self.assertTrue(m.meta["spots"]["entrance"])
            for t in m.world_mesh().tris[::97]:
                for uv in t[3:6]:
                    self.assertTrue(all(-1e-6 <= c <= 1 + 1e-6 for c in uv), (v, t[6], uv))
        g = self.h["general"]
        self.assertIsNotNone(g.meta["hospital"]["helipad"])
        self.assertIn("helipad", g.parts)
        self.assertIn("er_canopy", g.parts)
        self.assertGreater(len(g.meta["spots"]["beds"]), 30)
        names = " ".join(g.parts)
        for piece in ("bed_bay", "operating_table", "scanner", "crash_cart", "pharmacy_shelf", "nurse_counter",
                      "waiting_seats", "ambulance_1"):
            self.assertIn(piece, names, piece)
        for mat in ("hospital_sign", "privacy_curtain", "vitals_screen", "hospital_floor", "helipad", "livery"):
            self.assertIn(mat, mats(g), mat)
        rotten, fresh = mats(self.h["abandoned"]), mats(g)
        for mat in ("broken_glass", "dirty_floor", "stained_ceiling", "dead_panel"):
            self.assertIn(mat, rotten)
            self.assertNotIn(mat, fresh)
        fire = self.s["fire_station"]
        st = fire.meta["station"]
        self.assertEqual([v for _, v in st["vehicles"]], ["fire_engine", "ladder_truck", "fire_engine"])
        self.assertEqual(len(st["bay_doors"]), 3)
        self.assertIsNotNone(st["pole_at"])
        names = " ".join(fire.parts)
        for piece in ("turnout_rack", "bunk_bed", "dispatch_desk", "hose_rack", "fire_pole"):
            self.assertIn(piece, names, piece)
        self.assertEqual(len(self.s["fire_hq"].meta["station"]["bay_doors"]), 8)     # front and back
        police = self.s["police_station"]
        self.assertIn("police_van", [v for _, v in police.meta["station"]["vehicles"]])
        names = " ".join(police.parts)
        for piece in ("cell_bunk", "front_counter", "interview_table", "evidence_shelf", "height_wall"):
            self.assertIn(piece, names, piece)
        self.assertIn("cell_bars", mats(police))
        self.assertEqual([v for _, v in self.s["ambulance_station"].meta["station"]["vehicles"]],
                         ["ambulance", "ambulance"])

    def test_walk_everywhere(self):
        for m in (self.h["clinic"], self.s["fire_station"], self.s["police_station"]):
            g = nav.from_model(m)
            self.assertEqual(unreached(m, g), [], m.name)
            for k in m.meta["links"]:
                self.assertIsNotNone(g.path(k["bottom"][0], k["top"][0]), (m.name, k))

    def test_repeatable_and_params(self):
        a = registry.build("walkable/station", "police_post", 2, outside=False)
        b = registry.build("walkable/station", "police_post", 2, outside=False)
        self.assertEqual(len(a.world_mesh().tris), len(b.world_mesh().tris))
        self.assertEqual(a.meta["rooms"], b.meta["rooms"])
        self.assertNotIn("police_car_1", a.parts)
        bare = registry.build("walkable/station", "police_post", 2, furnished=False, outside=False)
        self.assertLess(len(bare.world_mesh().tris), len(a.world_mesh().tris))
        rotted = registry.build("walkable/hospital", "clinic", 0, decay=0.9, outside=False)
        self.assertEqual(rotted.meta["hospital"]["decay"], 0.9)
        self.assertIn("broken_glass", mats(rotted))

    def test_encounters_and_pack(self):
        dead = encounters.place(self.h["abandoned"], level=2, seed=0)
        self.assertEqual(dead["theme"], "dead_hospital")
        foes = {sp["enemy"]["variant"] for e in dead["encounters"] for sp in e["spawns"]}
        self.assertTrue(foes <= set(encounters.POOLS["dead_hospital"]), foes)
        self.assertEqual(encounters.place(self.s["fire_station"], level=2, seed=0)["theme"], "modern")
        d, _ = levelpack.pack(self.h["abandoned"], level=2, seed=0)
        self.assertEqual((d["ambient"], d["music"]), ("amb_wind", "dungeon"))


class PartsTest(unittest.TestCase):
    def test_atlas(self):
        self.assertEqual(len(LAY.slots), len(set(LAY.slots)))
        self.assertLessEqual(len(LAY.slots), 128)
        self.assertLessEqual(len(atlas.layout("urban").slots), 128)
        for s in ("lamp_blue", "livery"):
            self.assertIn(s, atlas.layout("urban").slots)
        tiles = texgen.layout_tiles("emergency", tile=32)
        self.assertEqual(set(tiles), set(LAY.slots))
        self.assertEqual(tiles["cell_bars"].shape[-1], 4)

    def test_furniture(self):
        lay = set(LAY.slots)
        for name in E.PIECES:
            m = registry.build("emergency/furniture", name, 0)
            tris = m.world_mesh().tris
            self.assertTrue(tris, name)
            self.assertTrue({t[6] for t in tris} <= lay, (name, {t[6] for t in tris} - lay))
            ys = [v[1] for t in tris for v in t[:3]]
            self.assertGreaterEqual(min(ys), -0.01, name)

    def test_city_emergency_vehicles(self):
        urban = set(atlas.layout("urban").slots)
        for v in ("ambulance", "fire_engine", "ladder_truck", "police_car", "police_van"):
            m = city.car(v, 2)
            self.assertTrue(mats(m) <= urban, (v, mats(m) - urban))
            self.assertIn("livery", mats(m))
            clips = city.car_clips(v, 2)
            for c in ("idle", "drive", "lights", "respond"):
                self.assertIn(c, clips, (v, c))
            self.assertNotEqual([t[6] for t in clips["lights"]["models"][0].parts["body"].mesh.tris],
                                [t[6] for t in clips["lights"]["models"][1].parts["body"].mesh.tris], v)
        self.assertIn("raise", city.car_clips("ladder_truck", 0))
        self.assertIn("ladder", city.car("ladder_truck", 0).parts)
        self.assertEqual(len(city.car("ladder_truck", 0).meta["wheels"]), 6)
        self.assertEqual(city.car("fire_engine", 0).meta["paint"], "car_red")
        self.assertNotIn("lights", city.car_clips("sedan", 0))

    def test_other_kits(self):
        for aid, vs, lay in (("western/wagon", ["fire_wagon", "prison_wagon", "doctor_buggy"], "rustic"),
                             ("medieval/cart", ["water_cart", "cage_cart"], "rustic"),
                             ("cyber/vehicle", ["med_hover", "police_hover", "fire_hover"], "neon")):
            slots = set(atlas.layout(lay).slots)
            for v in vs:
                m = registry.build(aid, v, 0)
                self.assertTrue(mats(m) <= slots, (aid, v, mats(m) - slots))
                self.assertTrue(registry.get(aid).clips(v, 0), (aid, v))
                if aid != "cyber/vehicle":
                    self.assertGreaterEqual(len(m.meta["wheels"]), 2, (aid, v))


if __name__ == "__main__":
    unittest.main()
