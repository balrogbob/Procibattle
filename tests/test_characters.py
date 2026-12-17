"""Figures and the characters kit: styles, bodies, outfits, items in hand, clips."""

import os
import tempfile
import unittest

from procibattle import assembly as asm
from procibattle import atlas, figure, gltf, recipe, registry
from procibattle.gui import server
from procibattle.kits import characters
from procibattle.mesh import apply

FOLK = set(atlas.layout("folk").slots)


def bounds(model):
    return model.world_mesh().bounds()


def part_bounds(model, prefix):
    pts = [apply(model.world_matrix(n), p) for n, part in model.parts.items() if n.startswith(prefix)
           for t in part.mesh.tris for p in t[:3]]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]


class FigureTests(unittest.TestCase):
    def test_styles_have_their_heights(self):
        for style in figure.STYLES:
            for body in figure.BODIES:
                spec = figure.Spec(style, 1.0, body, 2)
                m = figure.build(spec, figure.Look(hair="bald"))
                lo, hi = bounds(m)
                with self.subTest(style=style, body=body):
                    self.assertAlmostEqual(lo[1], 0.0, 2)  # standing on the ground
                    self.assertAlmostEqual(hi[1], figure.PROPORTIONS[style]["height"], delta=0.02)

    def test_size_scales_everything(self):
        one = bounds(figure.build(figure.Spec("stylized", 1.0), figure.Look(hair="bald")))
        two = bounds(figure.build(figure.Spec("stylized", 2.0), figure.Look(hair="bald")))
        self.assertAlmostEqual(two[1][1], 2 * one[1][1], 2)

    def test_heads_get_bigger_from_realistic_to_chibi(self):
        heads = [figure.Spec(s).head_w / figure.Spec(s).H for s in figure.STYLES]
        self.assertEqual(heads, sorted(heads))

    def test_rig(self):
        m = figure.build(figure.Spec(), figure.Look())
        bones = m.meta["rig"]["bones"]
        self.assertEqual(len(bones), 17)
        for b in bones:
            self.assertIn(b["name"], m.parts)
            self.assertEqual(m.parts[b["name"]].parent, b["parent"])
            self.assertTrue(b["mixamo"].startswith("mixamorig:"))

    def test_free_sockets(self):
        m = figure.build(figure.Spec(), figure.Look())
        for name in ("hand_r", "hand_l", "arm_l", "arm_r", "head", "eyes", "back", "hip_l", "hip_r", "overhead",
                     "base"):
            self.assertIn(name, asm.sockets(m))
        self.assertAlmostEqual(asm.socket_matrix(m, "base")[1][3], 0.0, 3)
        self.assertGreater(asm.socket_matrix(m, "overhead")[1][3], bounds(m)[1][1])

    def test_a_sword_points_forward_edge_down(self):
        m = figure.build(figure.Spec(), figure.Look(carry={"hand_r": ("items/melee", "longsword")}))
        lo, hi = part_bounds(m, "hand_r/")
        hand = apply(m.world_matrix("hand_r"), (0.0, 0.0, 0.0))
        self.assertGreater(hi[2] - hand[2], 0.5)  # the blade reaches out in front
        self.assertEqual(m.meta["hold"]["r"], "ready")

    def test_shield_on_the_arm_and_staff_upright(self):
        m = figure.build(figure.Spec(), figure.Look(carry={"arm_l": ("items/shield", "round"),
                                                         "hand_r": ("items/magic", "staff")}))
        self.assertEqual(m.meta["hold"], {"l": "guard", "r": "upright"})
        lo, hi = part_bounds(m, "hand_r/")
        self.assertGreater(hi[1] - lo[1], 1.0)  # the staff stands up
        lo, hi = part_bounds(m, "arm_l/")
        self.assertGreater(hi[2], 0.1)  # the shield is out in front

    def test_held_items_stay_above_the_ground(self):
        for style in figure.STYLES:
            m = figure.build(figure.Spec(style), figure.Look(carry={"hand_r": ("items/tool", "pitchfork")}))
            self.assertGreaterEqual(bounds(m)[0][1], -1e-6, style)

    def test_clothes_and_extras(self):
        look = figure.Look(top="cloth_red", skirt="robe", extras=[(p, "leather") for p in figure.EXTRAS],
                           headwear="wizard_hat", boots=1.0, shoes="plate", gloves="leather_dark", face=None)
        m = figure.build(figure.Spec("realistic"), look)
        mats = {t[6] for p in m.parts.values() for t in p.mesh.tris}
        self.assertTrue({"cloth_red", "leather", "plate", "leather_dark"} <= mats)
        self.assertFalse(mats & set(atlas.FACES))
        self.assertTrue(mats <= FOLK)


class ClipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = registry.build("characters/fantasy", "knight", 0)
        cls.clips = figure.clips(cls.model, figure.CLIPS)

    def test_every_clip(self):
        for name in figure.CLIPS:
            clip = self.clips[name]
            self.assertTrue(clip["rigid"])
            # the platformer's poses are short: a jump's four frames, a fall's two, one crouch
            self.assertGreater(len(clip["models"]), 0 if name in figure.PLATFORM_CLIPS else 4, name)
        self.assertTrue(self.clips["walk"]["loop"])
        self.assertFalse(self.clips["die"]["loop"])
        self.assertFalse(self.clips["jump"]["loop"])
        self.assertTrue(self.clips["fall"]["loop"] and self.clips["climb"]["loop"])
        self.assertEqual(len(self.clips["crouch"]["models"]), 1)

    def test_frames_share_meshes(self):
        frame = self.clips["walk"]["models"][3]
        self.assertIs(frame.parts["head"].mesh, self.model.parts["head"].mesh)
        self.assertNotEqual(frame.parts["upper_leg_l"].rot, self.model.parts["upper_leg_l"].rot)

    def test_feet_stay_on_the_ground(self):
        H = self.model.meta["height"]
        for name in ("idle", "walk", "run"):
            for i, f in enumerate(self.clips[name]["models"]):
                feet = min(part_bounds(f, "foot_l")[0][1], part_bounds(f, "foot_r")[0][1])
                self.assertGreater(feet, -0.01 * H, (name, i))  # never through the ground
                if name != "run":  # running leaves it for a moment
                    self.assertLess(feet, 0.01 * H, (name, i))

    def test_the_dead_lie_down(self):
        last = self.clips["die"]["models"][-1]
        lo, hi = part_bounds(last, "head")
        self.assertLess(hi[1], 0.3 * self.model.meta["height"])
        self.assertGreater(bounds(last)[0][1], -0.05)

    def test_held_items_follow_the_hand(self):
        frames = self.clips["attack"]["models"]
        tips = {round(part_bounds(f, "hand_r/")[1][1], 3) for f in frames}
        self.assertGreater(len(tips), 3)

    def test_gltf_export(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "knight.glb")
            gltf.export(self.model, path, clips={k: self.clips[k] for k in ("idle", "walk")})
            self.assertGreater(os.path.getsize(path), 10000)


class CharacterKitTests(unittest.TestCase):
    def test_every_archetype_in_every_style(self):
        for a in registry.assets(kit="characters"):
            for v in a.variants:
                for style in figure.STYLES:
                    m = a.build(v, 1, style=style)
                    with self.subTest(kit=a.name, variant=v, style=style):
                        self.assertAlmostEqual(bounds(m)[0][1], 0.0, 2)
                        self.assertEqual(m.meta["style"], style)
                        self.assertTrue({t[6] for p in m.parts.values() for t in p.mesh.tris} <= FOLK)

    def test_seeds_vary_and_params_fix(self):
        looks = {repr(sorted(vars(characters.look_for("modern", "civilian", s)).items())) for s in range(6)}
        self.assertGreater(len(looks), 3)
        for s in range(4):
            m = registry.build("characters/modern", "civilian", s, skin="skin_deep", hair="bald", body="heavy")
            mats = {t[6] for p in m.parts.values() for t in p.mesh.tris}
            self.assertIn("skin_deep", mats)
            self.assertEqual(m.meta["body"], "heavy")

    def test_unarmed(self):
        armed = registry.build("characters/fantasy", "knight", 0)
        bare = registry.build("characters/fantasy", "knight", 0, armed=False)
        self.assertTrue(any(n.startswith("hand_r/") for n in armed.parts))
        self.assertFalse(any(n.startswith(("hand_r/", "arm_l/")) for n in bare.parts))
        self.assertIn("hand_r", asm.sockets(bare))

    def test_clips_follow_the_params(self):
        a = registry.get("characters/western")
        self.assertTrue(a.clips_take_params)
        clips = a.clips("rancher", 0, style="chibi")
        self.assertIn("work", clips)
        for name in figure.BASE_CLIPS:
            self.assertEqual(clips[name]["models"][0].meta["style"], "chibi")

    def test_other_assets_keep_default_clips(self):
        self.assertFalse(registry.get("forest/tree").clips_take_params)
        self.assertTrue(registry.get("items/headwear").clips_take_params)  # its idle is a build

    def test_gui_build_uses_param_clips(self):
        model, clips = server.build({"asset": "characters/cyber", "variant": "punk", "seed": 2,
                                     "params": {"style": "realistic"}})
        self.assertEqual(model.meta["style"], "realistic")
        self.assertEqual(clips["walk"]["models"][0].meta["style"], "realistic")

    def test_recipe_puts_a_sword_in_the_free_hand(self):
        r = {"format": recipe.FORMAT, "name": "duelist", "seed": 0,
             "base": {"asset": "characters/fantasy", "variant": "knight", "params": {"style": "chibi"}},
             "steps": [{"id": "off", "add": "items/melee", "variant": "dagger",
                        "at": {"socket": "hand_l", "socket_of": "grip"}, "scale": 0.6}]}
        m = recipe.build(r)
        self.assertIn("off/body", m.parts)
        self.assertEqual(m.parts["off/body"].parent, "hand_l")
        clips = recipe.clips(r)
        spots = {tuple(round(c, 3) for c in apply(f.world_matrix("off/body"), (0.0, 0.0, 0.0)))
                 for f in clips["walk"]["models"]}
        self.assertGreater(len(spots), 3)  # it swings with the hand


if __name__ == "__main__":
    unittest.main()
