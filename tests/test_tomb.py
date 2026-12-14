import unittest

from procibattle import atlas, nav, registry, texgen
from procibattle import tombplan as TP
from procibattle.kits import tomb as T


def _built(variant, seed=0, **kw):
    return T.pyramid(variant, seed, **kw) if variant in TP.PYRAMIDS else T.tomb(variant, seed, **kw)


class PlanTest(unittest.TestCase):
    def test_plans_are_whole_and_repeatable(self):
        for variant in TP.KINDS:
            for seed in range(3):
                p = TP.generate(variant, seed)
                m = p.meta
                self.assertTrue(p.all_reachable(), (variant, seed))
                self.assertEqual(m["variant"], variant)
                self.assertEqual(m["kind"], "pyramid" if variant in TP.PYRAMIDS else "tomb")
                self.assertIn("burial", m["chambers"])
                self.assertEqual({r.id: r.kind for r in p.rooms}[m["chambers"]["burial"]], "burial")
                self.assertTrue(m["entrances"] and m["entrances"][0]["kind"] in ("main", "stair"))
                for e in m["entrances"]:
                    self.assertEqual(e["side"], "s")
                    r = p.room_at(e["floor"], tuple(e["cell"]))
                    self.assertIsNotNone(r)
                    self.assertIsNone(p.room_at(e["floor"], p.neighbour(tuple(e["cell"]), "s")))
                for f in range(len(p.floors)):     # rooms never overlap
                    cells = [c for r in p.rooms_on(f) for c in r.cells]
                    self.assertEqual(len(cells), len(set(cells)), (variant, seed, f))
                for t in m["traps"]:
                    self.assertIn(t["kind"], TP.TRAPS)
                    self.assertIn(p.room_at(t["floor"], tuple(t["cell"])).kind, TP.WALKS)
                for k in p.links:            # slopes rise one storey over RAMP cells
                    self.assertEqual(k.kind, "ramp")
                    self.assertEqual(len(k.cells), TP.RAMP)
            self.assertEqual(TP.generate(variant, 1).to_dict(), TP.generate(variant, 1).to_dict())
        with self.assertRaises(ValueError):
            TP.generate("ziggurat")

    def test_pyramids_fit_inside_their_shells(self):
        for variant in TP.PYRAMIDS:
            p = TP.generate(variant, 0)
            shape = p.meta["shape"]
            for r in p.rooms:
                y = p.floors[r.floor]["y"]
                top = y + p.meta["clear"][r.id]
                for c in r.cells:
                    reach = max(abs(p.x(c[0])), abs(p.z(c[1]))) + T.C / 2
                    if y >= 0:
                        self.assertLessEqual(reach, TP.pyramid_half(shape, top) + 1e-6, (variant, r.kind, c))
                    else:
                        self.assertLessEqual(reach, shape["half"], (variant, r.kind, c))

    def test_pyramid_features(self):
        great = TP.generate("great", 0).meta
        self.assertIn("gallery", great["chambers"])
        self.assertIn("pit", great["chambers"])
        self.assertTrue(great["false"])
        self.assertTrue(great["dead_ends"])
        rock = TP.generate("rock_cut", 0).meta
        self.assertEqual(rock["shape"]["kind"], "cliff")
        self.assertEqual(len(rock["wells"]), 1)
        self.assertEqual(TP.generate("mastaba", 0).meta["shape"]["kind"], "mastaba")
        self.assertIn("stair", TP.generate("sunken", 0).meta["shape"])


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = {v: _built(v) for v in TP.KINDS}

    def test_parts_and_meta(self):
        for v, m in self.models.items():
            meta = m.meta
            for key in ("plan", "tomb", "spots", "rooms", "doors", "traps", "plugs", "seals", "secrets", "links",
                        "chambers", "floors"):
                self.assertIn(key, meta, (v, key))
            self.assertEqual(meta["variant"], v)
            self.assertIn("outside_shell", m.parts)
            self.assertTrue(any(n.endswith("walls") for n in m.parts))
            self.assertEqual(len(meta["spots"]["entrance"]), len(meta["tomb"]["entrances"]))
            self.assertEqual(len(meta["spots"]["burial"]), 1, v)
            self.assertTrue(meta["spots"]["loot"], v)
            self.assertEqual(len(meta["traps"]), len(meta["tomb"]["traps"]))
            self.assertEqual(len(meta["links"]), len(TP.generate(v, 0).links))
            for k in meta["links"]:
                self.assertAlmostEqual(k["top"][0][1] - k["bottom"][0][1], TP.H)
            seals = [d for d in meta["doors"] if d["kind"] == "sealed"]
            self.assertEqual(len(seals), len(meta["seals"]))
            for s in meta["seals"] + meta["secrets"]:
                self.assertIn(s["part"], m.parts)
            for pl in meta["plugs"]:
                self.assertTrue(all(n in m.parts for n in pl["parts"]))
            joints = {j["part"] for j in meta.get("joints", [])}
            for d in meta["doors"]:
                if d["kind"] in ("slab", "portcullis", "secret"):
                    self.assertIn(d["part"], joints, (v, d))
            names = list(m.parts)
            self.assertEqual(len(names), len(set(names)))
            colliders = meta.get("colliders", [])
            self.assertTrue(colliders)

    def test_traps(self):
        seen = set()
        for v in TP.PYRAMIDS:
            for seed in range(3):
                m = T.pyramid(v, seed, furnished=False, outside=False)
                joints = {j["part"] for j in m.meta.get("joints", [])}
                for t in m.meta["traps"]:
                    seen.add(t["kind"])
                    self.assertTrue(t["parts"])
                    self.assertTrue(all(n in m.parts for n in t["parts"]), t)
                    x0, z0, x1, z1 = t["trigger"]
                    self.assertAlmostEqual(x1 - x0, T.C)
                    if t["kind"] != "darts":
                        self.assertTrue(any(n in joints for n in t["parts"]), t["kind"])
                    if t["kind"] == "darts":
                        self.assertEqual(len(t["emitters"]), 12)
                    if t["kind"] == "boulder":
                        self.assertEqual(len(t["path"]), 3)
                        self.assertLess(t["path"][2][1], t["path"][1][1])
        self.assertGreaterEqual(len(seen), 3, seen)

    def test_walk_in_from_outside(self):
        for v in ("stepped", "rock_cut", "mastaba", "sunken"):
            m = self.models[v]
            skip = [n for n in m.parts if any(k in n for k in ("door_", "seal_", "plug_", "_blade"))]
            g = nav.from_model(m, skip_joints=False, skip=skip)
            start = m.meta["spots"]["entrance"][0][:3]
            for r in m.meta["rooms"]:
                x0, z0, x1, z1 = r["rect"]
                got = g.path(start, ((x0 + x1) / 2, r["y"], (z0 + z1) / 2))
                self.assertIsNotNone(got, (v, r["kind"]))
                self.assertTrue(abs(got[-1][1] - r["y"]) < 0.5 and x0 <= got[-1][0] <= x1 and z0 <= got[-1][2] <= z1,
                                (v, r["kind"], got[-1]))
            self.assertIsNotNone(g.path(start, m.meta["spots"]["burial"][0][:3]), v)

    def test_seals_block_the_way(self):
        m = self.models["sunken"]
        g = nav.from_model(m, skip_joints=False, skip=[n for n in m.parts if "door_" in n])
        start = m.meta["spots"]["entrance"][0][:3]
        self.assertIsNone(g.path(start, m.meta["spots"]["burial"][0][:3]))

    def test_cutaway_and_outside(self):
        m = self.models["great"]
        cut = T.cutaway(m, 0)
        self.assertFalse(any(n.startswith("outside") or n.endswith("_roof") for n in cut.parts))
        self.assertFalse(any(n.startswith(("f1_", "f2_", "f3_")) for n in cut.parts))
        self.assertTrue(any(n.startswith("f0_") for n in cut.parts))
        self.assertNotIn("f0_ceiling", cut.parts)
        o = T.outside("great")
        self.assertTrue(all(n.startswith("outside") for n in o.parts))
        tris = sum(len(p.mesh.tris) for p in o.parts.values())
        self.assertLess(tris, sum(len(p.mesh.tris) for p in m.parts.values()))
        shape = m.meta["tomb"]["shape"]
        ys = [v[1] for t in o.parts["outside_shell"].mesh.tris for v in t[:3]]
        self.assertAlmostEqual(max(ys), shape["height"], 3)

    def test_casing(self):
        def mats(m):
            return {t[-1] for t in m.parts["outside_shell"].mesh.tris}
        bare = T.pyramid("smooth", 0, furnished=False, casing=0.0)
        full = T.pyramid("smooth", 0, furnished=False)
        self.assertNotIn("limestone", mats(bare) - mats(full))
        self.assertIn("limestone_blocks", mats(bare))
        self.assertIn("gold_leaf", mats(full))


class AssetTest(unittest.TestCase):
    def test_registered(self):
        for a in ("tomb/pyramid", "tomb/tomb", "tomb/outside", "tomb/furniture"):
            self.assertIsNotNone(registry.get(a))
        m = registry.build("tomb/tomb", "mastaba", 1, cutaway_floor=0)
        self.assertFalse(any(n.startswith("outside") for n in m.parts))
        with self.assertRaises(ValueError):
            T.pyramid("mastaba")

    def test_furniture(self):
        for name in T.PIECES:
            m = registry.build("tomb/furniture", name, 0)
            self.assertTrue(m.parts, name)
            self.assertTrue(sum(len(p.mesh.tris) for p in m.parts.values()) > 0, name)
        for name in ("sarcophagus", "chest", "shrine"):
            self.assertTrue(registry.build("tomb/furniture", name, 0).meta.get("joints"), name)
        clips = registry.get("tomb/furniture").clips("sarcophagus", 0)
        self.assertIn("open", clips)

    def test_atlas(self):
        lay = atlas.LAYOUTS["tomb"]
        self.assertEqual(len(lay.slots), len(set(lay.slots)))
        self.assertTrue(set(lay.colours) >= set(lay.slots))
        img = texgen.atlas_image(layout="tomb", tile=32)
        self.assertEqual(img.shape[0], 32 * 16)
        used = set()
        for v in TP.KINDS:
            m = T.outside(v)
            used |= {t[-1] for p in m.parts.values() for t in p.mesh.tris}
        self.assertTrue(used <= set(lay.slots), used - set(lay.slots))


if __name__ == "__main__":
    unittest.main()
