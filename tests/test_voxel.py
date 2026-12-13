import os
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from procibattle import registry, texgen, voxel
from procibattle.mesh import Model, Part, box

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = texgen.atlas_image(tile=32, layout="urban")


def _model(*boxes):
    m = Model("test")
    for i, (size, centre, mat) in enumerate(boxes):
        m.parts[f"p{i}"] = Part(f"p{i}", box(*size, mat, center=centre))
    m.meta["atlas"] = "urban"
    return m


class VoxelizeTests(unittest.TestCase):
    def test_cube_is_exact(self):
        m = _model(((1, 1, 1), (0.5, 0.5, 0.5), "concrete"))
        for fill, count in (("shell", 32 ** 3 - 30 ** 3), ("thin", 32 ** 3 - 30 ** 3), ("solid", 32 ** 3)):
            v = voxel.voxelize(m, IMG, 32, fill)
            self.assertEqual(v.count(), count, fill)
            lo, hi = v.bounds()
            self.assertEqual(lo.tolist(), [0, 0, 0])
            self.assertEqual(hi.tolist(), [31, 31, 31])

    def test_thin_fill_makes_slabs_solid(self):
        m = _model(((1, 1, 0.3), (0.5, 0.5, 0.15), "concrete"))
        self.assertEqual(voxel.voxelize(m, IMG, 32, "thin").count(), 32 * 32 * 10)
        self.assertLess(voxel.voxelize(m, IMG, 32, "shell").count(), 32 * 32 * 10)

    def test_cutout_texels_leave_holes(self):
        solid = voxel.voxelize(_model(((2, 2, 0.02), (0, 1, 0), "concrete")), IMG, 32, "shell").count()
        mesh_ = voxel.voxelize(_model(((2, 2, 0.02), (0, 1, 0), "chainlink")), IMG, 32, "shell").count()
        self.assertLess(mesh_, solid * 0.9)

    def test_palette_ranges(self):
        m = _model(((1, 1, 1), (0, 0.5, 0), "concrete"), ((0.5, 0.5, 0.5), (2, 0.25, 0), "lamp_white"),
                   ((0.5, 0.5, 0.1), (4, 0.25, 0), "glass"))
        v = voxel.voxelize(m, IMG, 16, parts=True)
        kinds = {name: {v.material(int(i)) for i in np.unique(idx)} for name, _, idx in v.objects}
        self.assertEqual(kinds, {"p0": {voxel.DIFFUSE}, "p1": {voxel.EMISSIVE}, "p2": {voxel.GLASS}})
        self.assertTrue((v.palette[1:224, 3] == 255).any())

    def test_frames_share_a_palette(self):
        a = registry.get("construction/machine")
        frames = a.clips("excavator", 0)["work"]["models"][:2]
        v0, v1 = voxel.voxelize_frames(frames, IMG, 8)
        self.assertTrue(np.array_equal(v0.palette, v1.palette))
        self.assertNotEqual(sorted(map(tuple, v0.objects[0][1].tolist())),
                            sorted(map(tuple, v1.objects[0][1].tolist())))


class VoxFileTests(unittest.TestCase):
    def test_round_trip_with_chunks(self):
        # 10 m long: more than one 256-voxel model at 32 voxels per metre
        m = _model(((10, 0.5, 0.5), (0, 0.25, 0), "concrete"), ((0.3, 0.3, 0.3), (0, 1, 0), "lamp_red"))
        v = voxel.voxelize(m, IMG, 32)
        with tempfile.TemporaryDirectory() as d:
            path = voxel.write_vox(v, os.path.join(d, "t.vox"))
            models, palette, ids, transforms = voxel.read_vox(path)
        self.assertGreater(len(models), 1)
        self.assertEqual(ids[:2], ["SIZE", "XYZI"])
        self.assertIn("MATL", ids)
        self.assertTrue(np.array_equal(palette[1:], v.palette[1:]))
        self.assertEqual(sum(len(x) for _, x in models), v.count())
        # every model back in place: voxel = translation + local - size // 2, then .vox axes to model axes
        shape_t = [t for _, t in transforms]
        back = []
        for (size, xyzi), t in zip(models, shape_t):
            self.assertTrue(all(s <= 256 for s in size))
            w = xyzi[:, :3].astype(int) + np.array(t) - np.array(size) // 2
            back.append(np.stack([w[:, 0], w[:, 2], -w[:, 1] - 1], 1))
        got = {tuple(p) for p in np.concatenate(back).tolist()}
        want = {tuple(p) for p in v.objects[0][1].tolist()}
        self.assertEqual(got, want)


class VoxelMeshTests(unittest.TestCase):
    def test_faces_face_out_and_cover_the_surface(self):
        # centred on the origin: negative coordinates once broke the run merging
        m = _model(((1, 1, 1), (0, 0, 0), "concrete"))
        vm, png = voxel.voxel_model(m, IMG, 8, fill="solid")  # hollow, the cavity would have faces too
        self.assertTrue(png.startswith(b"\x89PNG"))
        tris = vm.parts["p0"].mesh.tris
        P = np.array([t[:3] for t in tris])
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        area = np.linalg.norm(n, axis=1).sum() / 2
        self.assertAlmostEqual(area, 6.0, places=6)
        outward = (n * P.mean(1)).sum(1)
        self.assertTrue((outward > 0).all())

    def test_parts_and_clips_survive(self):
        a = registry.get("construction/fence")
        model = a.build("gate", 0)
        vm, _ = voxel.voxel_model(model, IMG, 8)
        self.assertEqual(list(vm.parts), list(model.parts))
        self.assertEqual(vm.meta["atlas"], "voxel")
        for name, p in model.parts.items():
            self.assertEqual((vm.parts[name].offset, vm.parts[name].rot), (p.offset, p.rot))
        from procibattle import gltf
        with tempfile.TemporaryDirectory() as d:
            gltf.export(vm, os.path.join(d, "g.glb"), clips=a.clips("gate", 0))
            self.assertGreater(os.path.getsize(os.path.join(d, "g.glb")), 1000)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, "-m", "procibattle", "kit", "--kits", "construction", "--assets",
                            "barrier", "--variants", "jersey", "--formats", "vox,voxglb", "--vpm", "16",
                            "--vox-clips", "--out", d], check=True, cwd=ROOT, capture_output=True)
            files = sorted(os.listdir(os.path.join(d, "kits", "construction", "models")))
        self.assertIn("barrier_jersey_0.vox", files)
        self.assertIn("barrier_jersey_0_vox.glb", files)
        self.assertIn("barrier_jersey_0_idle_0.vox", files)


if __name__ == "__main__":
    unittest.main()
