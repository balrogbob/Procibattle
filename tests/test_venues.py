import unittest
from collections import Counter

import numpy as np

from procibattle import atlas, nav, registry, texgen, venueplan as VP
from procibattle.kits import venues as V

LAY = atlas.layout("civic")


def mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


def unreached(m, g):
    """Rooms (but stairs and lifts) with no floor cell joined to the entrance."""
    lab = g.regions()
    home = lab[g.nearest(*m.meta["spots"]["entrance"][0][:3])]
    xs = g.origin[0] + (g.node_ix + 0.5) * g.cell
    zs = g.origin[1] + (g.node_iz + 0.5) * g.cell
    out = []
    for r in m.meta["rooms"]:
        if r["kind"] in ("stairwell", "lift"):
            continue
        x0, z0, x1, z1 = r["rect"]
        inside = (xs > x0) & (xs < x1) & (zs > z0) & (zs < z1) & (np.abs(g.node_y - r["y"]) < 0.4)
        if not np.any(inside & (lab == home)):
            out.append((r["kind"], r["floor"]))
    return out


class PlanTest(unittest.TestCase):
    def test_every_plan_is_whole(self):
        for kind, variants in VP.KINDS.items():
            for variant in variants:
                prog = VP.VENUES[kind][variant]
                for seed in range(4):
                    p = VP.generate(kind, variant, seed)
                    key = (kind, variant, seed)
                    self.assertTrue(p.all_reachable(), key)
                    self.assertEqual(len(p.floors), prog["floors"], key)
                    for f in range(len(p.floors)):           # rooms tile each storey
                        cells = [c for r in p.rooms_on(f) for c in r.cells]
                        self.assertEqual(len(cells), len(set(cells)), (key, f))
                        self.assertEqual(len(cells), p.cols * p.rows, (key, f))
                    first = p.doors[0]                       # the main way in comes first
                    self.assertIsNone(first["rooms"][1], key)
                    self.assertIn(p.rooms[first["rooms"][0]].kind, VP.LOBBIES, key)
                    self.assertEqual(first["rooms"][0], p.meta["lobby"], key)
                    self.assertTrue(p.windows, key)
                self.assertEqual(VP.generate(kind, variant, 0).to_dict(), VP.generate(kind, variant, 0).to_dict())
        with self.assertRaises(ValueError):
            VP.generate("casino")
        with self.assertRaises(ValueError):
            VP.generate("prison", "castle")
        self.assertEqual(VP.generate("prison").meta["variant"], "jail")
        self.assertEqual(VP.generate("lab", "biolab", 2, decay=0.4).meta["decay"], 0.4)

    def test_rooms(self):
        def kinds(kind, variant):
            return Counter(r.kind for r in VP.generate(kind, variant, 1).rooms)
        jail, prison = kinds("prison", "jail"), kinds("prison", "prison")
        self.assertEqual(jail["prison_cell"], 4)
        self.assertEqual(prison["prison_cell"], 6 * 3)            # one row below, two above
        for k in ("mess_hall", "visiting_room", "guard_office", "kitchen", "shower_room", "prison_lobby"):
            self.assertGreater(jail[k], 0, k)
        for k in ("intake", "control_room", "infirmary", "library", "classroom", "stairwell"):
            self.assertGreater(prison[k], 0, k)
        p = VP.generate("prison", "prison", 1)
        bars = [d for d in p.doors if d.get("kind") == "bars"]
        self.assertEqual(len(bars), len(p.meta["cells"]))
        self.assertIsNotNone(p.meta["yard_door"])
        g, h = kinds("museum", "gallery"), kinds("museum", "history")
        self.assertGreaterEqual(g["art_gallery"], 2)
        for k in ("sculpture_hall", "gift_shop", "cafe", "museum_lobby"):
            self.assertGreater(g[k], 0, k)
        for k in ("fossil_hall", "mineral_room", "conservation_lab", "archive", "lift"):
            self.assertGreater(h[k], 0, k)
        arches = [d for d in VP.generate("museum", "history", 1).doors if d.get("kind") == "arch"]
        self.assertGreater(len(arches), 6)
        r, b = kinds("lab", "research"), kinds("lab", "biolab")
        for k in ("wet_lab", "fume_lab", "server_room", "cold_room", "specimen_store", "lift"):
            self.assertGreater(r[k], 0, k)
        self.assertEqual((b["airlock"], b["clean_room"]), (1, 1))
        p = VP.generate("lab", "biolab", 1)
        clean = p.rooms[p.meta["clean_room"]]
        into = [d for d in p.doors if clean.id in d["rooms"]]
        self.assertEqual([p.rooms[d["rooms"][0]].kind for d in into], ["airlock"])   # only through the airlock
        for variant in ("parish", "chapel"):
            c = kinds("church", variant)
            for k in ("narthex", "nave", "chancel", "vestry", "side_chapel"):
                self.assertEqual(c[k], 1, (variant, k))
        p = VP.generate("church", "parish", 1)
        self.assertEqual(p.floors[0]["height"], 8.0)
        self.assertEqual(p.rooms[p.doors[0]["rooms"][0]].kind, "narthex")
        self.assertEqual(p.doors[0]["side"], "w")                 # the west doors
        p = VP.generate("warehouse", "distribution", 1)
        self.assertGreaterEqual(len(p.meta["docks"]), 4)
        hall = p.rooms[p.meta["floor_room"]]
        docks = [d for d in p.doors if d["rooms"] == (hall.id, None) and d["side"] == "n"]
        self.assertEqual(len(docks), 2 * len(p.meta["docks"]))
        self.assertGreater(kinds("warehouse", "storage")["storage_unit"], 12)
        o, ht = kinds("lobby", "office"), kinds("lobby", "hotel")
        self.assertGreater(o["open_office"], 2)
        self.assertGreater(ht["guest_room"], 12)
        for k in ("restaurant", "hotel_bar", "hotel_lobby"):
            self.assertGreater(ht[k], 0, k)
        self.assertEqual(VP.generate("lobby", "office", 1).floors[0]["height"], 5.5)
        pub, inn = kinds("tavern", "pub"), kinds("tavern", "inn")
        for k in ("bar_room", "snug", "kitchen", "cellar", "washroom"):
            self.assertEqual(pub[k], 1, k)
        self.assertEqual(pub["stairwell"], 0)
        self.assertGreaterEqual(inn["guest_room"], 4)


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = {(k, v): registry.build(f"walkable/{k}", v, 1)
                 for k, v in (("prison", "prison"), ("museum", "history"), ("lab", "biolab"), ("church", "parish"),
                              ("warehouse", "distribution"), ("lobby", "hotel"), ("tavern", "inn"))}

    def test_materials_parts_and_meta(self):
        lay = set(LAY.slots)
        for key, m in self.m.items():
            self.assertTrue(mats(m) <= lay, (key, mats(m) - lay))
            self.assertIn("grounds", m.parts, key)
            self.assertIn("roof", m.parts, key)
            self.assertTrue(m.meta["spots"]["entrance"], key)
            self.assertEqual(m.meta["venue"]["kind"], key[0])
            for t in m.world_mesh().tris[::97]:
                for uv in t[3:6]:
                    self.assertTrue(all(-1e-6 <= c <= 1 + 1e-6 for c in uv), (key, t[6], uv))
        want = {
            ("prison", "prison"): (["steel_bunk", "mess_table", "serving_counter", "visiting_booth", "guard_console",
                                    "watchtower", "yard_fence"], ["prison_paint", "prison_floor", "cell_bars",
                                                                  "chainlink"]),
            ("museum", "history"): (["fossil_skeleton", "mineral_case", "artefact_case", "ticket_counter"],
                                    ["terrazzo", "bone"]),
            ("lab", "biolab"): (["flow_cabinet", "fume_hood", "specimen_shelf", "lab_bench"],
                                ["cleanroom_wall", "specimen_jar"]),
            ("church", "parish"): (["pew", "altar", "organ", "font", "pulpit", "tower", "bell", "headstones"],
                                   ["stained_glass", "nave_stone", "organ_pipes", "altar_cloth", "slate"]),
            ("warehouse", "distribution"): (["pallet_rack", "forklift", "dock_front", "shutter_1", "truck_1"],
                                            ["racking", "warehouse_floor", "pallet_wrap", "cardboard"]),
            ("lobby", "hotel"): (["reception_desk", "luggage_trolley", "dining_table", "bar_counter", "bed_double"],
                                 ["marble", "wood_slats"]),
            ("tavern", "inn"): (["bar_counter", "bar_stool", "pool_table", "dartboard", "booth", "fireplace",
                                 "keg_stack", "sign", "picnic"], ["pub_carpet", "bottles", "dartboard", "bar_wood"]),
        }
        for key, (pieces, materials) in want.items():
            m = self.m[key]
            names = " ".join(m.parts)
            for piece in pieces:
                self.assertIn(piece, names, (key, piece))
            for mat in materials:
                self.assertIn(mat, mats(m), (key, mat))
        church = self.m[("church", "parish")]
        self.assertGreater(len(church.meta["spots"]["seats"]), 30)                # the pews
        self.assertEqual(len(self.m[("prison", "prison")].meta["venue"]["cells"]), 18)
        self.assertGreater(len(self.m[("prison", "prison")].meta["spots"]["beds"]), 15)
        self.assertGreater(len(self.m[("lobby", "hotel")].meta["spots"]["beds"]), 12)
        for key in (("tavern", "inn"), ("lobby", "hotel"), ("museum", "history")):
            self.assertTrue(self.m[key].meta["spots"].get("keeper"), key)

    def test_walk_everywhere(self):
        for key in (("prison", "prison"), ("church", "parish"), ("tavern", "inn"), ("lab", "biolab")):
            m = self.m[key]
            g = nav.from_model(m)
            self.assertEqual(unreached(m, g), [], key)
            for k in m.meta["links"]:
                self.assertIsNotNone(g.path(k["bottom"][0], k["top"][0]), (key, k))

    def test_clips(self):
        a = registry.get("walkable/church")
        clips = a.clips("chapel", 0)
        self.assertIn("ring", clips)
        bells = [f.parts["bell"].rot for f in clips["ring"]["models"]]
        self.assertGreater(len({tuple(np.round(np.ravel(r), 3)) for r in bells}), 2)
        clips = registry.get("venues/furniture").clips("forklift", 0)
        ys = [f.parts["forks"].offset[1] for f in clips["lift"]["models"]]
        self.assertGreater(max(ys) - min(ys), 1.5)

    def test_repeatable_and_params(self):
        a = registry.build("walkable/tavern", "pub", 2, outside=False)
        b = registry.build("walkable/tavern", "pub", 2, outside=False)
        self.assertEqual(len(a.world_mesh().tris), len(b.world_mesh().tris))
        self.assertEqual(a.meta["rooms"], b.meta["rooms"])
        self.assertIn("roof", a.parts)                  # a pitched roof comes either way
        self.assertNotIn("picnic_1", a.parts)
        bare = registry.build("walkable/tavern", "pub", 2, furnished=False, outside=False)
        self.assertLess(len(bare.world_mesh().tris), len(a.world_mesh().tris))
        flat = registry.build("walkable/lab", "biolab", 0, outside=False)
        self.assertNotIn("grounds", flat.parts)
        self.assertEqual(registry.build("walkable/museum", "gallery", 0, decay=0.5, outside=False)
                         .meta["venue"]["decay"], 0.5)


class PartsTest(unittest.TestCase):
    def test_atlas(self):
        self.assertEqual(len(LAY.slots), len(set(LAY.slots)))
        self.assertLessEqual(len(LAY.slots), 128)
        tiles = texgen.layout_tiles("civic", tile=32)
        self.assertEqual(set(tiles), set(LAY.slots))
        for name in ("cell_bars", "chainlink"):
            self.assertEqual(tiles[name].shape[-1], 4)
        for name in atlas.CIVIC_COLOURS:            # no tile the same all over
            self.assertGreater(float(np.std(tiles[name][..., :3])), 2.0, name)

    def test_furniture(self):
        lay = set(LAY.slots)
        self.assertEqual(len(V.PIECES), len(set(V.PIECES)))
        self.assertGreaterEqual(len(V.PIECES), 45)
        for name in V.PIECES:
            m = registry.build("venues/furniture", name, 0)
            tris = m.world_mesh().tris
            self.assertTrue(tris, name)
            self.assertTrue({t[6] for t in tris} <= lay, (name, {t[6] for t in tris} - lay))
            ys = [v[1] for t in tris for v in t[:3]]
            self.assertGreaterEqual(min(ys), -0.01 if name not in ("bell", "inn_sign") else -1.0, name)   # those two hang

    def test_fills_cover_the_plans(self):
        """Every room kind a plan makes has a fill (or is a passage)."""
        seen = set()
        for kind, variants in VP.KINDS.items():
            for variant in variants:
                seen |= {r.kind for r in VP.generate(kind, variant, 0).rooms}
        bare = {"stairwell", "lift", "utility"}
        self.assertEqual(sorted(seen - set(V.FILLS) - bare), [])


if __name__ == "__main__":
    unittest.main()
