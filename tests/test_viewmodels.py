"""First-person weapons: every variant builds in view, hands hold on, forearms meet the wrists, clips behave."""

import importlib.util
import math
import os
import tempfile
import unittest

from procibattle import atlas, gltf, registry
from procibattle.kits import viewmodels as V
from procibattle.mesh import apply

FOLK = set(atlas.layout("folk").slots)
ASSETS = registry.assets(kit="fps")


def on_screen(p, fov=65.0, aspect=16 / 9):
    """Normalised screen position of a view-space point (inside when both are within -1..1)."""
    k = 1.0 / math.tan(math.radians(fov) / 2)
    return p[0] * k / aspect / -p[2], p[1] * k / -p[2]


def centre(m, part):
    lo, hi = m.parts[part].mesh.bounds()
    return apply(m.world_matrix(part), tuple((a + b) / 2 for a, b in zip(lo, hi)))


class ViewmodelTests(unittest.TestCase):
    def test_every_variant_builds_with_the_right_hand_in_view(self):
        self.assertEqual({a.name for a in ASSETS}, {"gun", "bow", "melee", "magic", "tool", "fists", "gear"})
        for a in ASSETS:
            for v in a.variants:
                with self.subTest(variant=v):
                    m = a.build(v, 2)
                    self.assertEqual(m.meta["kind"], "viewmodel")
                    mats = {t[6] for p in m.parts.values() for t in p.mesh.tris}
                    self.assertLessEqual(mats, FOLK)
                    hand = centre(m, "hand_r" if m.meta.get("pose", v) not in V.BOWS else "hand_l")
                    self.assertLess(hand[2], -0.2)  # in front, not in the camera's face
                    x, y = on_screen(hand)
                    self.assertTrue(-1.0 < x < 1.0 and -1.0 < y < 1.0, (v, x, y))

    def test_forearms_meet_the_wrists_in_every_frame(self):
        for v in ("rifle", "pistol", "longbow", "greatsword", "fists", "staff"):
            asset = registry.get("fps/" + {"gun": "gun", "bow": "bow", "melee": "melee", "magic": "magic",
                                           "fists": "fists"}[V.family(v)])
            for name, clip in asset.clips(v, 1).items():
                for k, f in enumerate(clip["models"]):
                    for arm, (hand, _, wrist) in f.meta["arms"].items():
                        got, want = f.parts[arm].offset, apply(f.world_matrix(hand), wrist)
                        self.assertTrue(all(abs(a - b) < 1e-9 for a, b in zip(got, want)), (v, name, k, arm))

    def test_fists_say_how_they_lie(self):
        """For finer hands in their place: the handle's middle, in the part that holds it."""
        for a in ASSETS:
            m = a.build(a.variants[0], 1)
            fists = m.meta["fists"]
            self.assertEqual(set(fists), {n for n in m.parts if n.startswith("hand_")}, a.id)
            for n, at in fists.items():
                lo, hi = m.parts[n].mesh.bounds()
                p = [row[3] for row in at[:3]]
                self.assertTrue(all(b - 0.02 < q < c + 0.02 for b, q, c in zip(lo, p, hi)), (a.id, n, lo, p, hi))

    def test_clips(self):
        expect = {"gun": {"fire", "reload", "aim"}, "bow": {"fire"}, "melee": {"attack", "attack_heavy", "block"},
                  "magic": {"cast"}, "fists": {"attack", "attack_heavy", "block"}}
        for a in ASSETS:
            v = a.variants[0]
            with self.subTest(asset=a.id):
                clips = a.clips(v, 0)
                self.assertLessEqual({"idle", "walk", "draw", "holster"} | expect.get(a.name, set()), set(clips))
                for name, clip in clips.items():
                    self.assertEqual(clip["fps"], V.FPS)
                    self.assertGreater(len(clip["models"]), 2)
                    if name in ("reload", "attack", "attack_heavy", "fire", "cast"):  # end back at rest
                        rest, last = a.build(v, 0), clip["models"][-1]
                        for n in rest.parts:
                            if n == "arrow":
                                continue  # the arrow has flown
                            self.assertTrue(all(abs(p - q) < 0.02 for p, q in zip(rest.parts[n].offset,
                                                                                    last.parts[n].offset)), (name, n))

    def test_guns(self):
        gun = registry.get("fps/gun")
        for v in gun.variants:
            with self.subTest(gun=v):
                m = gun.build(v, 0)
                self.assertIn("muzzle", m.meta["sockets"])
                self.assertEqual("mag" in m.parts, V.GUN[v][2] is not None)
                self.assertGreater(m.meta["fire_rate"], 0)
                fire = gun.clips(v, 0)["fire"]["models"]
                kicked = fire[0].parts["weapon"].offset[2] - m.parts["weapon"].offset[2]
                self.assertGreater(kicked, 0.005)  # back towards the camera on the shot
                aimed = gun.clips(v, 0)["aim"]["models"][-1]
                x, y = on_screen(apply(aimed.world_matrix("weapon"), (0.0, m.meta["sight"][1], 0.3)))
                self.assertLess(abs(x), 0.05)  # down the middle of the screen
                self.assertLess(abs(y), 0.12)

    def test_reload_drops_the_magazine(self):
        clip = registry.get("fps/gun").clips("rifle", 0)["reload"]["models"]
        lowest = min(f.world_matrix("mag")[1][3] for f in clip)
        self.assertLess(lowest, clip[0].world_matrix("mag")[1][3] - 0.2)

    def test_params(self):
        m = registry.get("fps/melee").build("sword", 0, skin="skin_green", sleeve="plate")
        mats = {t[6] for t in m.parts["arm_r"].mesh.tris}
        self.assertIn("plate", mats)
        self.assertEqual(m.meta["skin"], "skin_green")

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "glTF export check needs numpy")
    def test_gltf_export_with_clips(self):
        asset = registry.get("fps/gun")
        m = asset.build("smg", 0)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "smg.glb")
            gltf.export(m, path, clips=asset.clips("smg", 0))
            self.assertGreater(os.path.getsize(path), 1000)


if __name__ == "__main__":
    unittest.main()


def test_what_loads_a_gun_moves():
    """A slide, a bolt's handle or a pump is a part of its own, that goes back in the fire clip."""
    for asset, variant, kind, each in (("fps/gun", "pistol", "slide", False), ("fps/gun", "rifle", "bolt", False),
                                       ("fps/gun", "shotgun", "pump", True), ("fps/gear", "pistol", "slide", False),
                                       ("fps/gear", "sniper", "bolt", True), ("fps/gear", "shotgun", "pump", True)):
        m = registry.build(asset, variant, 3)
        act = m.meta["action"]
        assert (act["kind"], act["each"]) == (kind, each), (asset, variant)
        assert m.parts["action"].mesh.tris and m.parts["action"].parent == "weapon"
        lo, hi = m.parts["action"].mesh.bounds()
        assert all(a - 0.04 < v < b + 0.04 for a, v, b in zip(lo, act["at"], hi)), (asset, variant, lo, hi)
        fire = registry.get(asset).clips(variant, 3)["fire"]["models"]
        assert min(f.parts["action"].offset[2] for f in fire) < -0.7 * act["travel"]
        assert abs(fire[-1].parts["action"].offset[2]) < 0.002
    for asset, variant in (("fps/gun", "revolver"), ("fps/gun", "crossbow"), ("fps/gear", "launcher")):
        assert "action" not in registry.build(asset, variant, 3).meta


def test_scopes_and_strings():
    scoped = 0
    for seed in range(12):
        for role in ("pistol", "rifle", "sniper"):
            m = registry.build("fps/gear", role, seed)
            s = m.meta.get("scope")
            assert (s is not None) == (role == "sniper" or m.meta["weapon"]["parts"]["sight"] == "scope")
            if s is not None:                            # its glass is where it's said to be
                scoped += 1
                glass = [p for t in m.parts["weapon"].mesh.tris if t[6] == "glass" for p in t[:3]]
                assert min(abs(p[2] - s["front"][2]) for p in glass) < 0.01
                assert min(abs(p[1] - s["front"][1]) for p in glass) < s["r"]
    assert scoped > 12
    for asset, variant, params in (("fps/bow", "longbow", {}), ("fps/gear", "rifle", {"era": "tribal"})):
        m = registry.build(asset, variant, 1, **params)
        lo, mid, hi = m.meta["string"]
        a, b = m.parts["string"].mesh.bounds()
        assert abs(a[1] - lo[1]) < 0.01 and abs(b[1] - hi[1]) < 0.01 and abs(a[2] - mid[2]) < 0.01
