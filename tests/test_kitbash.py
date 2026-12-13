"""Kitbash kit and the groundwork it uses: shapes, sockets, attach, joints,
prefabs, params, colliders and the clay style."""

import json
import math
import os
import struct
import tempfile
import unittest

from procibattle import assembly as asm
from procibattle import atlas, mesh, registry
from procibattle import shapes as S
from procibattle.kits import kitbash as K


def volume(m):
    v = 0.0
    for t in m.tris:
        a, b, c = t[:3]
        v += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
              + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
    return v


def glb_doc(path):
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + n])


def world_point(model, part, p):
    return mesh.apply(model.world_matrix(part), p)


class ShapeTests(unittest.TestCase):
    def test_solids_are_closed_and_outward(self):
        cases = [
            (S.plate(S.rect(2.0, 1.0), 0.5), 1.0),
            (S.plate(S.rect(2.0, 2.0), 1.0, holes=[S.rect(1.0, 1.0)]), 3.0),
            (S.bevel_box(1.0, 2.0, 3.0, 0.0), 6.0),
            # a hollow tube turned from a closed (radius, y) loop
            (S.lathe([(1.0, 0.0), (1.0, 1.0), (0.5, 1.0), (0.5, 0.0), (1.0, 0.0)], 64, caps=False, follow=True),
             math.pi * 0.75),
            (S.sweep([(0.0, 0.0, 0.0), (0.0, 0.0, 2.0)], S.rect(0.5, 0.5)), 0.5),
        ]
        for m, expect in cases:
            self.assertAlmostEqual(volume(m), expect, delta=expect * 0.02)

    def test_gear_outline(self):
        pts = S.gear(1.0, 1.2, 12)
        radii = [math.hypot(x, y) for x, y in pts]
        self.assertAlmostEqual(min(radii), 1.0, places=6)
        self.assertAlmostEqual(max(radii), 1.2, places=6)


class SocketTests(unittest.TestCase):
    def test_attach_mates_the_sockets(self):
        base = K.beam("box", 0, 2.0)
        part = K.joint("clevis", 0, 0.5)
        s = asm.sockets(part)["base"]
        # a probe socket where the mating one is, to find it again after attach
        asm.add_socket(part, "probe", s["pos"], s["normal"], s["up"], s["part"])
        target = asm.socket_matrix(base, "end_b")
        asm.attach(base, "end_b", part, "base", spin=0.7, prefix="j/")
        self.assertNotIn("end_b", asm.sockets(base))
        self.assertIn("j/arm", asm.sockets(base))
        got = asm.socket_matrix(base, "j/probe")
        for i in range(3):
            self.assertAlmostEqual(got[i][3], target[i][3], places=6)       # same place
            self.assertAlmostEqual(got[i][1], -target[i][1], places=6)      # normals face each other
        self.assertEqual([j["part"] for j in base.meta["joints"]], ["j/arm"])

    def test_sockets_export_as_glb_nodes(self):
        m = K.assembly("robot_arm", 0)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "arm.glb")
            mesh.export_glb(m, path)
            names = [n.get("name", "") for n in glb_doc(path)["nodes"]]
        for name in asm.sockets(m):
            self.assertIn("socket_" + name, names)


class JointTests(unittest.TestCase):
    def test_pose_and_clips_move_the_joint(self):
        m = K.joint("clevis", 0, 0.5)
        tip = world_point(m, "arm", (0.0, 0.5, 0.0))
        asm.pose(m, {"arm": 0.8})
        moved = world_point(m, "arm", (0.0, 0.5, 0.0))
        self.assertGreater(mesh.length(mesh.sub(moved, tip)), 0.1)
        asm.pose(m, {"arm": 0.0})  # poses are from rest, not cumulative
        back = world_point(m, "arm", (0.0, 0.5, 0.0))
        self.assertAlmostEqual(mesh.length(mesh.sub(back, tip)), 0.0, places=9)

        clips = asm.joint_clips(lambda: K.gear("spur", 0), 8, 8)
        frames = clips["work"]["models"]
        self.assertEqual(len(frames), 8)
        rots = {round(f.parts["gear"].rot[2], 6) for f in frames}
        self.assertEqual(len(rots), 8)

    def test_assemblies_keep_their_joints(self):
        for v in K.ASSEMBLIES:
            m = K.assembly(v, 0)
            self.assertTrue(m.meta.get("joints"), v)
            for j in m.meta["joints"]:
                self.assertIn(j["part"], m.parts, v)
            lo, hi = m.world_mesh().bounds()
            self.assertGreater(lo[1], -0.05, v)  # stands on the ground


class PrefabTests(unittest.TestCase):
    def test_placed_copies_share_one_mesh(self):
        from procibattle import gltf

        sc = asm.scene("yard", "kitbash")
        col = K.column("fluted", 0)
        for i in range(3):
            asm.place(sc, col, (i * 2.0, 0.0, 0.0), name=f"col{i}")
        asm.place(sc, registry.build("city/bench", "park"), (0.0, 0.0, 3.0), name="bench")
        lay = atlas.layout("kitbash")
        for p in sc.parts.values():
            for t in p.mesh.tris:
                self.assertIn(t[6], lay)  # the city bench was retargeted
        self.assertEqual(len(sc.meta["instances"]), 4)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "yard.glb")
            gltf.export(sc, path, godot_colliders=True)
            doc = glb_doc(path)
        meshes = [n["mesh"] for n in doc["nodes"] if "mesh" in n and n.get("name", "").startswith("col")
                  and "convcolonly" not in n["name"]]
        self.assertEqual(len(meshes), 3)
        self.assertEqual(len(set(meshes)), 1)
        self.assertTrue(any(n.get("name", "").endswith("-convcolonly") for n in doc["nodes"]))

    def test_colliders(self):
        m = K.housing("motor", 0)
        boxes = asm.colliders(m)
        self.assertEqual(len(boxes), len([p for p in m.parts.values() if p.mesh.tris]))
        asm.box_collider(m, "body", (-1.0, 0.0, -1.0), (1.0, 2.0, 1.0))
        self.assertEqual(asm.colliders(m), [{"type": "box", "part": "body", "center": [0.0, 1.0, 0.0],
                                             "size": [2.0, 2.0, 2.0]}])

    def test_retarget_to_the_rts_atlas(self):
        m = asm.retarget(K.light("lantern", 0), "rts")
        lay = atlas.layout("rts")
        for p in m.parts.values():
            for t in p.mesh.tris:
                self.assertIn(t[6], lay)


class ParamTests(unittest.TestCase):
    def test_params_are_checked_and_recorded(self):
        a = registry.get("kitbash/piston")
        short = a.build("hydraulic", 0, length=0.6)
        tall = a.build("hydraulic", 0, length=3.0)
        self.assertEqual(tall.meta["params"]["length"], 3.0)
        self.assertGreater(tall.world_mesh().bounds()[1][1], short.world_mesh().bounds()[1][1] + 1.5)
        clamped = a.build("hydraulic", 0, length=1000)
        self.assertEqual(clamped.meta["params"]["length"], a.params["length"].hi)
        with self.assertRaises(ValueError):
            a.build("hydraulic", 0, nonsense=1)

    def test_cli_params(self):
        from procibattle.__main__ import main

        with tempfile.TemporaryDirectory() as d:
            main(["kit", "--kits", "kitbash", "--assets", "beam", "--variants", "i", "--seeds", "0",
                  "--param", "length=5", "--style", "clay", "--out", d])
            folder = os.path.join(d, "kits", "kitbash")
            self.assertEqual(sorted(os.listdir(os.path.join(folder, "models"))),
                             ["beam_i_0_length5.glb", "beam_i_0_length5.json"])
            self.assertIn("atlas_kitbash_clay.png", os.listdir(os.path.join(folder, "textures")))
            with self.assertRaises(SystemExit):
                main(["kit", "--kits", "kitbash", "--assets", "beam", "--param", "lenght=5", "--out", d])


class KitbashTests(unittest.TestCase):
    def test_clay_atlas_is_grey(self):
        from procibattle import texgen

        img = texgen.atlas_image(layout="kitbash", tile=32, style="clay")
        spread = img[..., :3].max(axis=2).astype(int) - img[..., :3].min(axis=2).astype(int)
        self.assertLess(spread.mean(), 12)

    def test_greebles_fill_with_density(self):
        sparse = K.greeble("scifi", 3, 2.0, 2.0, 0.1).triangle_count()
        dense = K.greeble("scifi", 3, 2.0, 2.0, 1.0).triangle_count()
        self.assertGreater(dense, sparse)
        lo, hi = K.greeble("industrial", 0, 3.0, 1.0).world_mesh().bounds()
        self.assertLessEqual(hi[0] - lo[0], 3.0 + 1e-6)
        self.assertLessEqual(hi[2] - lo[2], 1.0 + 1e-6)

    def test_every_part_has_a_base_or_mount_socket(self):
        for a in registry.assets(kit=["kitbash"]):
            for v in a.variants:
                m = a.build(v, 0)
                self.assertTrue(asm.sockets(m), (a.id, v))

    def test_same_seed_same_model(self):
        for a in registry.assets(kit=["kitbash"]):
            x = a.build(a.variants[-1], 2)
            y = a.build(a.variants[-1], 2)
            self.assertEqual(x.world_mesh().tris, y.world_mesh().tris, a.id)


if __name__ == "__main__":
    unittest.main()
