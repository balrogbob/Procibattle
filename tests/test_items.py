"""The folk atlas and the items kit: weapons, shields, tools, magic, loot, gear and headwear."""

import unittest

import numpy as np

from procibattle import assembly as asm
from procibattle import atlas, registry, texgen
from procibattle.kits import items
from procibattle.texgen import _rng

FOLK = atlas.layout("folk")


def materials(model):
    return {t[6] for p in model.parts.values() for t in p.mesh.tris}


class FolkAtlasTests(unittest.TestCase):
    def test_every_material_has_a_painter_and_a_colour(self):
        tiles = texgen.layout_tiles(layout="folk", tile=32)
        self.assertEqual(set(tiles), set(FOLK.slots))
        self.assertEqual(set(FOLK.colours), set(FOLK.slots))

    def test_faces_are_cutouts_with_eyes(self):
        self.assertEqual(set(FOLK.cutout), set(atlas.FACES + atlas.EMBLEMS + atlas.PRINTS))
        for name in atlas.FACES:
            tile = texgen.painter_for(name)(64, _rng("atlas", "folk", 0, name))
            with self.subTest(face=name):
                self.assertEqual(tile.shape, (64, 64, 4))
                alpha = tile[..., 3]
                self.assertTrue(set(np.unique(alpha)) <= {0, 255})  # crisp: no half-covered pixels
                ink = alpha > 0
                self.assertGreater(ink.mean(), 0.02)
                self.assertLess(ink.mean(), 0.4)  # skin shows through everywhere else
                rows = np.where(ink.any(axis=1))[0]
                self.assertGreater(np.ptp(rows), 64 * 0.3)  # eyes and a mouth, far apart

    def test_glowing_things_are_unlit(self):
        for name in ("fire", "magic_blue", "blade_glow", "visor"):
            self.assertIn(name, FOLK.unlit)


class ItemTests(unittest.TestCase):
    def test_every_item_builds_in_the_folk_atlas(self):
        for a in registry.assets(kit="items"):
            for v in a.variants:
                m = a.build(v, 3)
                with self.subTest(item=a.name, variant=v):
                    self.assertEqual(m.meta["atlas"], "folk")
                    self.assertTrue(materials(m) <= set(FOLK.slots), materials(m) - set(FOLK.slots))
                    self.assertGreater(m.triangle_count(), 4)
                    self.assertIn("base", asm.sockets(m))

    def test_seed_changes_an_item(self):
        a = registry.build("items/melee", "sword", 0)
        b = registry.build("items/melee", "sword", 5)
        self.assertNotEqual(a.world_mesh().tris, b.world_mesh().tris)

    def test_held_things_have_a_grip_and_a_hold(self):
        for name in ("melee", "ranged", "magic", "tool", "consumable", "shield"):
            a = registry.get("items/" + name)
            for v in a.variants:
                m = a.build(v, 0)
                with self.subTest(item=name, variant=v):
                    self.assertEqual(asm.sockets(m)["grip"]["kind"], "grip")
                    self.assertIn("hold", m.meta)

    def test_worn_things_have_their_sockets(self):
        for v in items.GEAR:
            sock = "back" if v in items.BACK_GEAR else "hip"
            self.assertEqual(asm.sockets(registry.build("items/gear", v, 0))[sock]["kind"], sock)
        for v in items.HEADWEAR:
            sock = "eyes" if v in items.EYEWEAR else "head"
            self.assertIn(sock, asm.sockets(registry.build("items/headwear", v, 0)), v)
        self.assertEqual(asm.sockets(registry.build("items/shield", "round", 0))["arm"]["kind"], "arm")
        self.assertIn("head", asm.sockets(registry.build("items/treasure", "crown", 0)))

    def test_headwear_fits_the_head_size(self):
        small = registry.build("items/headwear", "great_helm", 0, size=0.16).world_mesh().bounds()
        big = registry.build("items/headwear", "great_helm", 0, size=0.32).world_mesh().bounds()
        for k in range(3):
            # within 5 mm: overlapping trim is lifted a fixed 3 mm at any size (audit.resolve)
            self.assertAlmostEqual(big[1][k] - big[0][k], 2 * (small[1][k] - small[0][k]), delta=0.005)

    def test_chest_opens(self):
        clips = registry.get("items/treasure").clips("chest", 0)
        lids = [m.parts["lid"].rot for m in clips["open"]["models"]]
        self.assertNotEqual(lids[0], lids[-1])

    def test_blade_points_along_the_grip(self):
        # +Y from the grip runs to the business end
        lo, hi = registry.build("items/melee", "longsword", 0).world_mesh().bounds()
        self.assertGreater(hi[1], 4 * -lo[1])


if __name__ == "__main__":
    unittest.main()
