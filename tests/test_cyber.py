"""The cyber city kit and its neon atlas."""

import unittest
from unittest import mock

import numpy as np

from procibattle import assembly as asm
from procibattle import atlas, cybertex, recipe, registry, texgen, urbantex
from procibattle.kits import cyber
from procibattle.mesh import apply
from procibattle.texgen import _rng

GLYPH_TILES = ["glyph_sign", "glyph_bar", "holo_ad", "ad_screen", "menu_board"]


def erode(mask):
    """A 2 x 2 erosion: what is left of strokes at least 2 px wide."""
    right, down = np.roll(mask, -1, 1), np.roll(mask, -1, 0)
    return mask & right & down & np.roll(right, -1, 0)


class NeonAtlasTests(unittest.TestCase):
    def test_every_material_has_a_painter(self):
        tiles = texgen.layout_tiles(layout="neon", tile=32)
        self.assertEqual(set(tiles), set(atlas.layout("neon").slots))

    def test_glyphs_are_bold_enough_to_read(self):
        # a glyph on a 64 px tile is at least 14 px with strokes about 2 px wide
        # (plus glow): a good share of its bright core survives a 2 x 2 erosion,
        # which wipes out 1 px lines
        x, y = urbantex._xy(64)
        for seed in range(12):
            img = np.zeros((64, 64, 3))
            cybertex._glyph(img, x, y, 0.5, 0.5, 0.1, (60, 230, 255), np.random.default_rng(seed))
            ink = img.max(axis=2) > 200
            with self.subTest(seed=seed):
                self.assertGreater(np.ptp(np.where(ink.any(axis=0))[0]) + 1, 13)  # 0.1 is raised to GLYPH_MIN
                self.assertGreater(erode(ink).sum() / ink.sum(), 0.25)

    def test_glyph_tiles_have_glyphs(self):
        for name in GLYPH_TILES:
            with mock.patch.object(cybertex, "_glyph", wraps=cybertex._glyph) as spy:
                cybertex.PAINTERS[name](64, _rng("atlas", "neon", 0, name))
            self.assertGreaterEqual(spy.call_count, 3, name)

    def test_words_are_drawn_full_size(self):
        # every word on the billboard and poster tiles uses the 5 x 7 font at
        # full size or more (7 px tall) on a 64 px tile, as the town signs do
        heights = []
        real = urbantex._text_mask

        def spy(s, max_w, max_h):
            m = real(s, max_w, max_h)
            heights.append((s, m.shape[0]))
            return m

        with mock.patch.object(urbantex, "_text_mask", spy):
            for seed in range(6):
                for name in ("billboard", "poster"):
                    urbantex.PAINTERS[name](64, _rng("atlas", "neon", seed, name))
        self.assertTrue(heights)
        for s, h in heights:
            self.assertGreaterEqual(h, 7, s)


def materials(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


class CyberKitTests(unittest.TestCase):
    def test_every_asset_builds_in_neon(self):
        slots = set(atlas.layout("neon").slots)
        for a in registry.assets(kit="cyber"):
            for v in a.variants:
                for seed in (0, 1):
                    m = a.build(v, seed)
                    with self.subTest(asset=a.id, variant=v, seed=seed):
                        self.assertLessEqual(materials(m), slots)
                        if a.name not in ("walkway", "street", "block", "sign"):
                            self.assertGreaterEqual(m.world_mesh().bounds()[0][1], -0.06)

    def test_floors_set_the_height(self):
        for floors in (6, 20):
            m = registry.build("cyber/tower", "megablock", 0, floors=floors)
            self.assertAlmostEqual(m.meta["height"], cyber.GROUND + floors * cyber.FLOOR, 1)
            self.assertAlmostEqual(asm.socket_matrix(m, "roof")[1][3], m.meta["height"], 4)

    def test_building_sockets_sit_on_their_faces(self):
        for aid, v in (("cyber/tower", "residential"), ("cyber/building", "noodle_bar")):
            m = registry.build(aid, v, 0)
            w, d = m.meta["footprint"]
            socks = asm.sockets(m)
            for face, (nx, nz) in cyber.FACES.items():
                for level in ("low", "high"):
                    s = socks[f"wall_{face}_{level}"]
                    self.assertAlmostEqual(s["pos"][0] * nx + s["pos"][2] * nz, (w if nx else d) / 2, 4)
                    self.assertEqual(s["normal"], [nx, 0.0, nz])
            self.assertTrue({"roof", "roof_fl", "corner_br", "door"} <= set(socks))

    def test_recipe_hangs_a_sign_on_a_wall(self):
        r = {"format": recipe.FORMAT, "name": "signed", "seed": 0,
             "base": {"asset": "cyber/building", "variant": "clinic", "params": {"floors": 3}},
             "steps": [{"id": "ad", "add": "cyber/sign", "variant": "screen", "params": {"width": 2.0, "height": 2.0},
                        "at": {"socket": "wall_l_high"}}]}
        m = recipe.build(r)
        lo, hi = m.parts["ad/body"].mesh.transformed(m.world_matrix("ad/body")).bounds()
        wall_x = -m.meta["footprint"][0] / 2
        self.assertAlmostEqual(hi[0], wall_x, 1)  # its back is on the left wall
        self.assertLess(lo[0], wall_x - 0.05)  # and it stands out from it

    def test_blocks_do_not_overlap(self):
        # the buildings' colliders (their walls) stay inside the block and apart (an arcology
        # block grows to hold its megablock, whose storeys stack on one footprint)
        for v in cyber.BLOCKS:
            for size in (24, 40):
                m = registry.build("cyber/block", v, 1, size=size)
                half = m.meta.get("size", size) / 2 + 0.01
                owners = [i["name"] for i in m.meta["instances"] if i["asset"] in ("tower", "building", "shell")]
                rects = []
                for c in m.meta["colliders"]:
                    owner = next((o for o in owners if c["part"].startswith(o + "/")), None)
                    if owner is None:
                        continue
                    w = m.world_matrix(c["part"])
                    pts = [apply(w, tuple(c["center"][i] + c["size"][i] / 2 * s for i, s in enumerate(corner)))
                           for corner in ((-1, 0, -1), (1, 0, 1))]
                    rects.append((owner, (min(p[0] for p in pts), min(p[2] for p in pts), max(p[0] for p in pts),
                                          max(p[2] for p in pts))))
                self.assertGreater(len(rects), 3 if v != "arcology" else 0)
                for i, (oa, a) in enumerate(rects):
                    self.assertLessEqual(max(map(abs, a)), half, v)
                    for ob, b in rects[i + 1:]:
                        overlap = a[0] < b[2] - 0.01 and b[0] < a[2] - 0.01 and a[1] < b[3] - 0.01 and b[1] < a[3] - 0.01
                        self.assertFalse(oa != ob and overlap, (v, size, a, b))

    def test_vehicles_hover_and_rotors_spin(self):
        frames = registry.get("cyber/vehicle").clips("delivery_drone", 0)["hover"]["models"]
        self.assertGreater(len({round(f.parts["hull"].offset[1], 3) for f in frames}), 3)
        self.assertGreater(len({round(f.parts["rotor_0"].rot[1], 3) for f in frames}), 3)
        car = registry.build("cyber/vehicle", "hover_car", 0, hover=3.0)
        self.assertGreater(car.world_mesh().bounds()[0][1], 2.9)

    def test_streets_connect(self):
        for v, sides in (("straight", "ns"), ("crossing", "ensw"), ("t_junction", "ens"), ("plaza", "")):
            m = registry.build("cyber/street", v, 0)
            self.assertEqual("".join(m.meta["connects"]), sides)
            lo, hi = m.world_mesh().bounds()
            self.assertAlmostEqual(hi[0] - lo[0], 8.0, 4)

    def test_runs_chain(self):
        m = registry.build("cyber/walkway", "skybridge", 0, length=18)
        self.assertEqual(asm.sockets(m)["end_b"]["pos"][0], 18.0)


if __name__ == "__main__":
    unittest.main()
