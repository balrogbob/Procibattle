"""Shields: the hex bubble mesh, ship and spell shield state, fitting, sprites, effects and sounds."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "numpy not installed")
class ShieldTests(unittest.TestCase):
    def test_hex_sphere(self):
        from procibattle import shields
        for level, cells in ((1, 42), (2, 162), (3, 642)):
            h = shields.hex_sphere(level)
            self.assertEqual(h["cells"], cells)
            p, tri = h["positions"], h["indices"].reshape(-1, 3)
            self.assertTrue(np.allclose(np.linalg.norm(p, axis=1), 1, atol=1e-5))
            n = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
            self.assertTrue(((n * p[tri[:, 0]]).sum(axis=1) > 0).all())        # all wound outwards
            rim = h["colors"][:, 0]
            self.assertEqual(int((rim == 0).sum()), cells)                        # one centre per cell
            self.assertEqual(len(h["uvs"]), len(p))
        self.assertIs(shields.hex_sphere(2), shields.hex_sphere(2))               # cached

    def test_ship_shield(self):
        from procibattle import shields
        s = shields.Shield.ship(100, delay=2.0)
        self.assertTrue(s.up)
        self.assertEqual(s.glow(), 0.0)                    # invisible until struck
        self.assertEqual(s.absorb(30, (1, 0, 0)), 0)
        self.assertGreater(s.glow(), 0.0)
        self.assertEqual(s.pop_events(), [("hit", (1, 0, 0))])
        self.assertEqual(s.absorb(100, (0, 1, 0)), 30)     # 70 soaked, 30 through
        self.assertFalse(s.up)
        self.assertEqual([e for e, _ in s.pop_events()], ["hit", "break"])
        self.assertEqual(s.absorb(10), 10)                 # down: everything gets through
        s.step(1.0)
        self.assertEqual(s.value, 0)                       # still within the delay
        for _ in range(40):
            s.step(0.1)
        self.assertTrue(s.up)
        self.assertIn(("up", None), s.pop_events())
        self.assertEqual(s.sound("hit"), "shield_hit")
        for _ in range(20):
            s.step(0.1)
        self.assertEqual(s.hits, [])                       # old hits fade

    def test_spell_shield(self):
        from procibattle import shields
        w = shields.Shield.spell(40, duration=2.0, cooldown=3.0)
        self.assertFalse(w.up)
        self.assertTrue(w.ready)
        self.assertTrue(w.cast())
        self.assertFalse(w.cast())
        self.assertEqual(w.glow(), 0.0)                    # it fades in...
        w.step(0.3)
        self.assertGreater(w.glow(), 0.0)                  # ...and shows while up
        self.assertEqual(w.absorb(15), 0)
        for _ in range(22):
            w.step(0.1)
        self.assertFalse(w.up)                             # ran out
        self.assertFalse(w.ready)
        self.assertAlmostEqual(w.cooldown_left, 3.0, delta=0.6)
        for _ in range(35):
            w.step(0.1)
        self.assertTrue(w.ready)
        w.cast()
        self.assertEqual(w.absorb(50), 10)                 # broken by a big blow
        self.assertEqual([e for e, _ in w.pop_events()][-1], "break")
        self.assertEqual(w.sound("break"), "ward_break")
        with self.assertRaises(ValueError):
            shields.Shield("cloak")

    def test_fit_and_directions(self):
        from procibattle import shields
        centre, radii = shields.fit_box((-1, -0.2, -4), (1, 0.4, 4))
        self.assertAlmostEqual(centre[1], 0.1)
        self.assertGreater(radii[2], 4)                    # wraps the length
        self.assertGreaterEqual(radii[1], radii[2] * 0.35 - 1e-9)   # flat hulls still get a rounded bubble
        corner = np.array((1, 0.4, 4)) - centre
        self.assertLess(((corner / radii) ** 2).sum(), 1)  # the corners sit inside
        d = shields.local_dir((0, 0, 10), (0, 0, 0), radii=(1, 1, 5))
        self.assertEqual(d, (0.0, 0.0, 1.0))
        basis = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)   # local z points along world -x
        d = shields.local_dir((-3, 0, 0), (0, 0, 0), basis)
        self.assertTrue(np.allclose(d, (0, 0, 1)))
        self.assertTrue(np.allclose(shields.surface_point(d, (0, 0, 0), basis, (2, 2, 2)), (-2, 0, 0)))
        pts = shields.hex_sphere(1)["positions"] * 3
        c, r = shields.fit_points(pts)
        self.assertTrue(all(v > 3 for v in r))

    def test_sprite_effects_sounds(self):
        from procibattle import effects, sfx, shields
        img = shields.bubble_sprite(64)
        self.assertEqual(img.shape, (64, 64, 4))
        self.assertEqual(img[0, 0, 3], 0)                  # clear outside the bubble
        self.assertGreater(int(img[32, 2, 3]), int(img[32, 32, 3]))   # brighter at the rim than the middle
        lit = shields.bubble_sprite(64, hit=(0.5, 0.0))
        self.assertGreater(int(lit[32, 48, 3]), int(img[32, 48, 3]))
        for name in shields.EFFECTS.values():
            frames, info = effects.make(name, 48)
            self.assertEqual(info["blend"], "additive")
        for kind in shields.SOUNDS.values():
            for s in kind.values():
                if s:
                    x = sfx.make(s)
                    self.assertGreater(len(x), 1000)
                    self.assertTrue(np.isfinite(x).all())


if __name__ == "__main__":
    unittest.main()
