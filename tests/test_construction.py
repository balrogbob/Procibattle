"""Construction kit, and the cutout (alpha-masked) materials it brought in."""

import json
import os
import struct
import tempfile
import unittest

from procibattle import assembly as asm
from procibattle import atlas, mesh, registry, render, texgen
from procibattle.kits import construction as C


def glb_doc(path):
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + n])


def world_point(model, part, p):
    return mesh.apply(model.world_matrix(part), p)


class CutoutTests(unittest.TestCase):
    def test_atlas_alpha(self):
        lay = atlas.layout("urban")
        self.assertEqual(lay.cutout, {"chainlink", "weld_mesh", "netting"})
        img = texgen.atlas_image(layout="urban", tile=32)
        self.assertEqual(img.shape[2], 4)

        def alpha(name):
            c, r = lay.cell(name)
            return img[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32, 3]

        for name in lay.cutout:
            a = alpha(name)
            self.assertTrue((a == 0).any() and (a == 255).any(), name)
        for name in ("asphalt", "sign_stop", "machine_yellow", "lamp_red"):
            self.assertTrue((alpha(name) == 255).all(), name)
        # the rts layout has no cutouts and stays RGB
        self.assertEqual(texgen.atlas_image(tile=32).shape[2], 3)

    def test_exports_mask_the_cutout(self):
        from procibattle import gltf

        fence = registry.build("construction/fence", "chainlink")
        lay = atlas.layout(fence)
        cut = sum(1 for t in fence.world_mesh().tris if t[6] in lay.cutout)
        self.assertGreater(cut, 0)
        with tempfile.TemporaryDirectory() as d:
            for name, write in (("mesh", lambda m, p: mesh.export_glb(m, p)),
                                ("nodes", lambda m, p: gltf.export(m, p)),
                                ("skinned", lambda m, p: gltf.export(m, p, skinned=True))):
                path = os.path.join(d, name + ".glb")
                write(fence, path)
                doc = glb_doc(path)
                mats = doc["materials"]
                self.assertEqual(mats[2]["name"], "atlas_cutout", name)
                self.assertEqual(mats[2]["alphaMode"], "MASK")
                counts = {}
                for m in doc["meshes"]:
                    for pr in m["primitives"]:
                        k = pr["material"]
                        counts[k] = counts.get(k, 0) + doc["accessors"][pr["attributes"]["POSITION"]]["count"] // 3
                self.assertEqual(counts.get(2), cut, name)
            mesh.export_obj(fence, os.path.join(d, "fence.obj"))
            with open(os.path.join(d, "fence.mtl")) as f:
                mtl = f.read()
            self.assertIn("newmtl atlas_cutout", mtl)
            self.assertIn("map_d", mtl)
            self.assertNotIn("atlas_emissive", mtl)

    def test_used_materials_trims_the_tail_only(self):
        bench = registry.build("city/bench", "park")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bench.glb")
            mesh.export_glb(bench, path)
            self.assertEqual([m["name"] for m in glb_doc(path)["materials"]], ["atlas"])

    def test_renderer_sees_through_cutouts(self):
        img = texgen.atlas_image(layout="urban", tile=32)
        opaque = img.copy()
        opaque[..., 3] = 255
        fence = registry.build("construction/fence", "chainlink")
        seen = render.render(fence, img, 96, 0, 5)[..., 3]
        solid = render.render(fence, opaque, 96, 0, 5)[..., 3]
        self.assertLess((seen > 128).mean(), (solid > 128).mean() * 0.8)  # posts and rails stay solid


class MachineTests(unittest.TestCase):
    def test_machines(self):
        for v in C.MACHINES:
            m = C.machine(v, 0)
            lo, hi = m.world_mesh().bounds()
            self.assertGreater(lo[1], -0.05, v)          # stands on the ground
            self.assertGreater(hi[2], 0.5, v)            # faces +z
            self.assertTrue(m.meta["wheels"], v)
            for w in m.meta["wheels"]:
                self.assertIn(w, m.parts, v)
            if v != "roller":
                self.assertTrue(m.meta.get("joints"), v)
            for j in m.meta.get("joints", []):
                self.assertIn(j["part"], m.parts, v)
            self.assertIn("vehicle", registry.get("construction/machine").tags)

    def test_excavator_digs(self):
        clips = C.machine_clips("excavator", 0)
        self.assertEqual(set(clips), {"idle", "work", "drive"})
        tips = {tuple(round(c, 3) for c in world_point(f, "bucket", (0.0, -0.9, 0.6))) for f in clips["work"]["models"]}
        self.assertGreater(len(tips), 4)
        # positive x rotation of the boom lowers the bucket
        m = C.machine("excavator", 0)
        y0 = world_point(m, "bucket", (0.0, 0.0, 0.0))[1]
        asm.pose(m, {"boom": 0.15})
        self.assertLess(world_point(m, "bucket", (0.0, 0.0, 0.0))[1], y0)

    def test_tipper_raises_its_front(self):
        m = C.machine("dump_truck", 0)
        front = world_point(m, "bed", (0.0, 0.0, 4.8))[1]
        asm.pose(m, {"bed": -0.7})
        self.assertGreater(world_point(m, "bed", (0.0, 0.0, 4.8))[1], front + 2.0)


class StructureTests(unittest.TestCase):
    def test_tower_crane_params(self):
        a = registry.get("construction/tower_crane")
        tall = a.build("hammerhead", 0, height=50.0)
        short = a.build("hammerhead", 0, height=20.0)
        self.assertAlmostEqual(tall.world_mesh().bounds()[1][1] - short.world_mesh().bounds()[1][1], 30.0, delta=0.5)
        self.assertEqual({j["part"] for j in tall.meta["joints"]}, {"slew", "trolley", "hook"})

    def test_scaffold_and_fence_chain(self):
        s = registry.build("construction/scaffold", "plain", bays=4, lifts=2)
        self.assertEqual(s.meta["footprint"], [8.0, 1.0])
        run = C.fence("temp_panel", 0)
        asm.attach(run, "end_b", C.fence("temp_panel", 1), "end_a", prefix="next/")
        end = asm.socket_matrix(run, "next/end_b")
        self.assertAlmostEqual(end[0][3], 7.0, places=6)
        self.assertAlmostEqual(end[2][3], 0.0, places=6)

    def test_gate_opens_inwards(self):
        m = C.fence("gate", 0)
        for leaf in ("leaf_a", "leaf_b"):
            j = next(j for j in m.meta["joints"] if j["part"] == leaf)
            lo, hi = j["range"]
            amount = hi if abs(hi) > abs(lo) else lo
            asm.pose(m, {leaf: amount})
            tip = world_point(m, leaf, (1.8 if leaf == "leaf_a" else -1.8, 1.0, 0.0))
            self.assertLess(tip[2], -1.0, leaf)

    def test_frames_grow_with_floors(self):
        a = registry.get("construction/frame")
        for v in ("concrete", "steel"):
            two = a.build(v, 0, floors=2).world_mesh().bounds()[1][1]
            six = a.build(v, 0, floors=6).world_mesh().bounds()[1][1]
            self.assertAlmostEqual(six - two, 4 * 3.2, delta=0.5, msg=v)

    def test_ground_tiles_fit_the_road_grid(self):
        for v in C.GROUNDS:
            lo, hi = C.ground(v, 0).world_mesh().bounds()
            self.assertAlmostEqual(lo[0], -4.0, places=3)
            self.assertAlmostEqual(hi[0], 4.0, places=3)
            self.assertAlmostEqual(lo[2], -4.0, places=3)
            self.assertAlmostEqual(hi[2], 4.0, places=3)

    def test_piles_sit_on_the_ground(self):
        for v in C.PILES:
            lo, hi = C.pile(v, 3, size=4.0).world_mesh().bounds()
            self.assertAlmostEqual(lo[1], 0.0, places=6)
            self.assertLess(hi[0] - lo[0], 5.5)

    def test_same_seed_same_model(self):
        for a in registry.assets(kit=["construction"]):
            x = a.build(a.variants[-1], 2)
            y = a.build(a.variants[-1], 2)
            self.assertEqual(x.world_mesh().tris, y.world_mesh().tris, a.id)


if __name__ == "__main__":
    unittest.main()
