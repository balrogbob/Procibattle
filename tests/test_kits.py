"""The asset registry, atlas layouts, polygon helpers and the non-RTS kits."""

import math
import os
import unittest

from procibattle import atlas, mesh, registry

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None


def _contains(tri, x, z):
    (ax, _, az), (bx, _, bz), (cx, _, cz) = tri[:3]
    d1 = (x - bx) * (az - bz) - (ax - bx) * (z - bz)
    d2 = (x - cx) * (bz - cz) - (bx - cx) * (z - cz)
    d3 = (x - ax) * (cz - az) - (cx - ax) * (z - az)
    return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))


class RegistryTests(unittest.TestCase):
    def test_kits_registered(self):
        self.assertTrue({"rts", "roads", "city"} <= set(registry.kits()))
        self.assertEqual(registry.get("tank").id, "rts/tank")
        self.assertEqual(registry.get("roads/sign").kit, "roads")
        with self.assertRaises(ValueError):
            registry.get("nonexistent")
        with self.assertRaises(ValueError):
            registry.build("roads/sign", "no_such_sign")

    @unittest.skipIf(os.environ.get("GITHUB_ACTIONS") == "true", "builds every asset: too slow for CI, run it locally")
    def test_every_asset_builds_in_its_layout(self):
        for asset in registry.assets():
            lay = atlas.layout(asset.layout)
            for variant in asset.variants:
                model = asset.build(variant, 1)
                self.assertEqual(model.meta["atlas"], asset.layout, asset.id)
                self.assertEqual(model.meta["kit"], asset.kit)
                self.assertGreater(model.triangle_count(), 3, (asset.id, variant))
                for part in model.parts.values():
                    for tri in part.mesh.tris:
                        self.assertIn(tri[6], lay, (asset.id, variant, tri[6]))
                        for u, v in tri[3:6]:
                            self.assertTrue(-1e-6 <= u <= 1 + 1e-6 and -1e-6 <= v <= 1 + 1e-6,
                                            (asset.id, variant, tri[6], u, v))
                        area = mesh.length(mesh.cross(mesh.sub(tri[1], tri[0]), mesh.sub(tri[2], tri[0])))
                        self.assertGreater(area, 1e-10, (asset.id, variant))

    def test_same_seed_same_model(self):
        for asset in registry.assets(kit=["roads", "city"]):
            a = asset.build(asset.variants[-1], 4)
            b = asset.build(asset.variants[-1], 4)
            self.assertEqual(a.world_mesh().tris, b.world_mesh().tris, asset.id)


class LayoutTests(unittest.TestCase):
    def test_layouts(self):
        urban = atlas.layout("urban")
        self.assertEqual(urban.image_size(64), (512, 1024))
        self.assertEqual(set(urban.colours), set(urban.slots))
        self.assertEqual(atlas.to_atlas("paint", 0, 0), atlas.layout("rts").to_atlas("paint", 0, 0))
        u, v = urban.to_atlas("asphalt", 1, 1)
        self.assertTrue(0 < u <= 1 and 0 < v <= 1)
        m = mesh.Model("x", {"atlas": "urban"})
        self.assertIs(atlas.layout(m), urban)
        with self.assertRaises(KeyError):
            urban.cell("paint")

    @unittest.skipIf(np is None, "numpy not installed")
    def test_atlas_styles(self):
        from procibattle import texgen

        lay = atlas.layout("urban")
        tex = texgen.atlas_image(layout="urban", tile=32)
        flat = texgen.atlas_image(layout="urban", tile=32, style="flat")
        self.assertEqual(tex.shape, (512, 256, 4))  # RGBA: the urban layout has cutout materials
        self.assertEqual(flat.shape, tex.shape)

        def tile(img, name):
            c, r = lay.cell(name)
            return img[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32, :3].reshape(-1, 3)

        self.assertEqual(len(np.unique(tile(flat, "asphalt"), axis=0)), 1)  # solid colour
        self.assertGreater(len(np.unique(tile(tex, "asphalt"), axis=0)), 20)
        stop = np.unique(tile(flat, "sign_stop"), axis=0)
        self.assertTrue(2 <= len(stop) <= 4)  # red, white and the plate grey


class PolygonTests(unittest.TestCase):
    def test_triangulate_concave(self):
        l_shape = [(0, 0), (4, 0), (4, 1), (1, 1), (1, 4), (0, 4)]
        for pts in (l_shape, l_shape[::-1]):
            tris = mesh.triangulate(pts)
            self.assertEqual(len(tris), 4)
            area = sum(abs(mesh._area2([pts[i] for i in t])) / 2 for t in tris)
            self.assertAlmostEqual(area, 7.0)

    def test_prism_is_closed_and_outward(self):
        def volume(m):
            return sum(mesh.dot(a, mesh.cross(b, c)) for a, b, c, *_ in m.tris) / 6.0

        pts = [(0, 0), (4, 0), (4, 1), (1, 1), (1, 4), (0, 4)]
        for outline in (pts, pts[::-1]):
            m = mesh.prism(outline, 0.5, 2.0, "concrete", cell=1.0, top_cell=1.0, bottom=True)
            self.assertAlmostEqual(volume(m), 7.0 * 1.5, places=6)

    def test_tiled_faces_keep_scale(self):
        m = mesh.flat_poly([(0, 0), (6, 0), (6, 2), (0, 2)], 0.0, "asphalt", cell=2.0)
        for tri in m.tris:  # every piece lies in one 2 m cell, uv = position within it
            for p, (u, v) in zip(tri[:3], tri[3:6]):
                self.assertAlmostEqual(u, (p[0] % 2.0) / 2.0 if p[0] % 2.0 > 1e-9 or u < 0.5 else 1.0)
        w = mesh.wall((0, 0), (9, 0), 0.0, 6.0, "window", cell=(3.0, 3.0))
        self.assertEqual(len(w.tris), 2 * 3 * 2)


class RoadTests(unittest.TestCase):
    def test_tiles_fit_and_connect(self):
        from procibattle.kits import roads

        probes = {"n": (0.0, -1.0), "s": (0.0, 1.0), "e": (1.0, 0.0), "w": (-1.0, 0.0)}
        for variant in roads.ROAD_VARIANTS:
            m = registry.build("roads/road", variant, 0)
            lo, hi = m.world_mesh().bounds()
            for i in (0, 2):
                self.assertGreaterEqual(lo[i], -roads.HALF - 1e-6, variant)
                self.assertLessEqual(hi[i], roads.HALF + 1e-6, variant)
            paving = [t for t in m.world_mesh().tris if t[6] == "paving"]
            for side, (dx, dz) in probes.items():
                # the middle of each edge is open road if the tile connects that way, else sidewalk
                x, z = dx * (roads.HALF - 0.05), dz * (roads.HALF - 0.05)
                paved = any(_contains(t, x, z) for t in paving)
                if variant == "parking":
                    continue
                self.assertEqual(not paved, side in m.meta["connects"], (variant, side))
                # sidewalks always run along the tile corners' edges
                if variant != "plaza" and side in m.meta["connects"]:
                    ox, oz = (dz * 3.6, dx * 3.6)
                    self.assertTrue(any(_contains(t, x + ox, z + oz) for t in paving), (variant, side))

    def test_signs_match_their_shapes(self):
        from procibattle import signs

        for kind in signs.KINDS:
            m = registry.build("roads/sign", kind)
            front = [t for t in m.world_mesh().tris if t[6] == signs.material(kind)]
            self.assertTrue(front, kind)
            us = [uv[0] for t in front for uv in t[3:6]]
            vs = [uv[1] for t in front for uv in t[3:6]]
            su = [p[0] for p in signs.SHAPES[kind]]
            sv = [p[1] for p in signs.SHAPES[kind]]
            self.assertAlmostEqual(min(us), min(su))
            self.assertAlmostEqual(max(vs), max(sv))
            for t in front:  # the design faces +z
                n = mesh.cross(mesh.sub(t[1], t[0]), mesh.sub(t[2], t[0]))
                self.assertGreater(n[2], 0, kind)

    def test_traffic_light_lamps_are_parts(self):
        m = registry.build("roads/traffic_light", "overhead")
        self.assertEqual(m.meta["lamp_parts"], ["lamp_red", "lamp_amber", "lamp_green"])
        ys = [m.world_matrix(p)[1][3] for p in m.meta["lamp_parts"]]
        self.assertEqual(ys, sorted(ys, reverse=True))  # red on top
        self.assertLess(m.world_matrix("lamp_red")[0][3], -2.5)  # hangs over the road


class CityTests(unittest.TestCase):
    def test_buildings_fit_their_footprint(self):
        from procibattle.kits import city

        for variant in registry.get("city/building").variants:
            for seed in (0, 3):
                m = registry.build("city/building", variant, seed)
                w, d = m.meta["footprint"]
                self.assertEqual(w % city.MODULE, 0)
                self.assertEqual(d % city.MODULE, 0)
                pts = [p for t in m.world_mesh().tris for p in t[:3]]
                xs, ys, zs = zip(*pts)
                # awnings and canopies may overhang the street side, nothing else
                self.assertGreaterEqual(min(xs), -w / 2 - 1.6, variant)
                self.assertLessEqual(max(xs), w / 2 + 1.6, variant)
                self.assertGreaterEqual(min(zs), -d / 2 - 0.3, variant)  # sills and bands
                self.assertLessEqual(max(zs), d / 2 + 1.6, variant)
                self.assertGreaterEqual(min(ys), -0.01)
                self.assertGreaterEqual(max(ys), m.meta["height"] - 0.01)
                self.assertLess(max(ys), m.meta["height"] + 10.0)  # rooftop clutter (antennas are the tallest)

    def test_cars_have_wheels_and_a_drive_loop(self):
        for variant in registry.get("city/car").variants:
            m = registry.build("city/car", variant, 1)
            self.assertEqual(len(m.meta["wheels"]), 6 if variant == "ladder_truck" else 4)
            for w in m.meta["wheels"]:
                self.assertEqual(m.parts[w].parent, "body")
                # wheels touch the ground
                ys = [p[1] for t in m.world_mesh().tris if t[6] in ("rubber", "tyre") for p in t[:3]]
                self.assertAlmostEqual(min(ys), 0.0, places=2)
            pts = [p for t in m.world_mesh().tris for p in t[:3]]
            zs = [p[2] for p in pts]
            self.assertAlmostEqual(max(zs) - min(zs), m.meta["length"], delta=0.35)  # faces +z
            clips = registry.get("city/car").clips(variant, 1)
            self.assertLessEqual({"idle", "drive"}, set(clips))
            self.assertLessEqual(set(clips) - {"idle", "drive"}, {"lights", "respond", "raise"})
            self.assertEqual(len(clips["drive"]["models"]), 4)


class EmissiveTests(unittest.TestCase):
    @staticmethod
    def _doc(path):
        import json
        import struct

        with open(path, "rb") as f:
            data = f.read()
        n = struct.unpack_from("<I", data, 12)[0]
        return json.loads(data[20:20 + n])

    def test_lamps_get_an_emissive_material(self):
        import os
        import tempfile

        from procibattle import gltf

        lamp = registry.build("roads/traffic_light", "pole")
        bench = registry.build("city/bench", "park")
        lay = atlas.layout(lamp)
        glow = sum(1 for t in lamp.world_mesh().tris if t[6] in lay.unlit)
        self.assertGreater(glow, 0)
        with tempfile.TemporaryDirectory() as d:
            for name, write in (("mesh", lambda m, p: mesh.export_glb(m, p)),
                                ("nodes", lambda m, p: gltf.export(m, p)),
                                ("skinned", lambda m, p: gltf.export(m, p, skinned=True))):
                path = os.path.join(d, name + ".glb")
                write(lamp, path)
                doc = self._doc(path)
                self.assertEqual([m["name"] for m in doc["materials"]], ["atlas", "atlas_emissive"], name)
                self.assertEqual(doc["materials"][1]["emissiveFactor"], [1.0, 1.0, 1.0])
                self.assertEqual(doc["materials"][1]["emissiveTexture"], {"index": 0})
                counts = {0: 0, 1: 0}
                for m in doc["meshes"]:
                    for pr in m["primitives"]:
                        counts[pr["material"]] += doc["accessors"][pr["attributes"]["POSITION"]]["count"] // 3
                self.assertEqual(counts[1], glow, name)
                self.assertEqual(counts[0] + counts[1], lamp.triangle_count(), name)
                write(bench, path)  # nothing glows: one material
                self.assertEqual(len(self._doc(path)["materials"]), 1, name)
            obj = os.path.join(d, "lamp.obj")
            mesh.export_obj(lamp, obj)
            with open(obj) as f:
                self.assertIn("usemtl atlas_emissive", f.read())
            with open(os.path.join(d, "lamp.mtl")) as f:
                self.assertIn("map_Ke atlas.png", f.read())


if __name__ == "__main__":
    unittest.main()
