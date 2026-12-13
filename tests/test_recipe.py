"""Recipes: a pack asset plus added parts and edits, and the custom kit."""

import contextlib
import copy
import glob
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

from procibattle import assembly as asm
from procibattle import atlas, recipe, registry
from procibattle.mesh import scale

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make(base, steps=(), **extra):
    return dict({"format": recipe.FORMAT, "name": "t", "seed": 0, "base": base, "steps": list(steps)}, **extra)


def tris(model):
    return sorted((tuple(round(c, 5) for p in t[:3] for c in p), t[6]) for t in model.world_mesh().tris)


def points(mesh):
    return sorted(tuple(round(c, 4) for p in t[:3] for c in p) for t in mesh.tris)


COLUMN = {"asset": "kitbash/column", "variant": "plain"}


class RecipeTest(unittest.TestCase):
    def test_same_seed_same_model(self):
        r = make({"asset": "forest/tree", "variant": "oak"},
                 [{"id": "lamp", "add": "kitbash/light", "variant": "random", "at": {"pos": [0, 2, 0.4]},
                   "repeat": {"count": 3, "ring": 0.5}}])
        self.assertEqual(tris(recipe.build(r)), tris(recipe.build(copy.deepcopy(r))))

    def test_seed_changes_base_and_parts(self):
        r = make({"asset": "forest/tree", "variant": "oak"},
                 [{"id": "gem", "add": "kitbash/crystal", "variant": "cluster", "at": {"pos": [3, 0, 0]}}])
        a, b = recipe.build(r, seed=0), recipe.build(r, seed=1)
        self.assertNotEqual(tris(a), tris(b))
        part = lambda m, p: sorted(map(str, m.parts[p].mesh.tris))  # noqa: E731
        self.assertNotEqual(part(a, "body"), part(b, "body"))
        self.assertNotEqual(part(a, "gem/body"), part(b, "gem/body"))

    def test_pinned_seed_holds(self):
        r = make(COLUMN, [{"id": "gem", "add": "kitbash/crystal", "variant": "cluster", "seed": 7,
                           "at": {"socket": "top"}}])
        a, b = recipe.build(r, seed=0), recipe.build(r, seed=5)
        self.assertEqual(sorted(map(str, a.parts["gem/body"].mesh.tris)), sorted(map(str, b.parts["gem/body"].mesh.tris)))

    def test_socket_stands_piece_on_top(self):
        base = registry.build("kitbash/column", "plain", 0)
        top = asm.socket_matrix(base, "top")[1][3]
        m = recipe.build(make(COLUMN, [{"id": "cap", "primitive": "box", "size": [0.4, 0.3, 0.4],
                                         "material": "marble", "at": {"socket": "top"}}]))
        lo, hi = m.parts["cap/body"].mesh.transformed(m.world_matrix("cap/body")).bounds()
        self.assertAlmostEqual(lo[1], top, 4)
        self.assertAlmostEqual(hi[1], top + 0.3, 4)
        self.assertNotIn("top", m.meta["sockets"])  # used up
        self.assertIn("cap/top", m.meta["sockets"])  # and the new one is free

    def test_socket_glob_and_rings(self):
        r = make(COLUMN, [{"id": "a", "primitive": "sphere", "size": 0.2, "material": "marble",
                           "at": {"socket": "*"}},
                          {"id": "b", "primitive": "cylinder", "size": [0.1, 0.1, 0.1], "material": "marble",
                           "at": {"pos": [0, 1, 0]}, "repeat": {"count": 6, "ring": 0.5}}])
        m = recipe.build(r)
        self.assertEqual(len([p for p in m.parts if p.startswith("a_")]), 2)  # base and top
        ring = [m.world_matrix(f"b_{k}/body") for k in range(1, 7)]
        for w in ring:
            self.assertAlmostEqual((w[0][3] ** 2 + w[2][3] ** 2) ** 0.5, 0.5, 5)

    def test_params_and_variants(self):
        r = make(COLUMN, [{"id": "s", "primitive": "box", "material": "marble", "at": {"pos": [0, 0, 1]},
                           "repeat": {"count": "$n", "step": [0.5, 0, 0]}}],
                 params={"n": {"default": 2, "lo": 0, "hi": 9}}, variants={"default": {}, "many": {"n": 5}})
        count = lambda m: sum(p.startswith("s") for p in m.parts)  # noqa: E731
        self.assertEqual(count(recipe.build(r)), 2)
        self.assertEqual(count(recipe.build(r, variant="many")), 5)
        self.assertEqual(count(recipe.build(r, n=4)), 4)
        with self.assertRaises(recipe.RecipeError):
            recipe.build(r, variant="none")

    def test_remove_swap_wear(self):
        base = make({"asset": "kitbash/assembly", "variant": "robot_arm"})
        whole = recipe.build(base)
        victim = next(p.parent for p in whole.parts.values() if p.parent is not None)
        m = recipe.build(dict(base, steps=[{"remove": victim}]))
        self.assertNotIn(victim, m.parts)
        self.assertTrue(all(p.parent in m.parts or p.parent is None for p in m.parts.values()))
        self.assertTrue(all(s["part"] in m.parts for s in m.meta.get("sockets", {}).values()))
        m = recipe.build(dict(base, steps=[{"swap": {"*": "gold"}}]))
        self.assertEqual({t[6] for t in m.world_mesh().tris}, {"gold"})
        with self.assertRaises(recipe.RecipeError):
            recipe.build(dict(base, steps=[{"swap": {"*": "no_such_material"}}]))
        worn = recipe.build(make({"asset": "medieval/building", "variant": None}, [{"detail": {"wear": 1.0}}]))
        plain = recipe.build(make({"asset": "medieval/building", "variant": None}))
        mats = lambda m: {t[6] for t in m.world_mesh().tris}  # noqa: E731
        self.assertNotEqual(mats(worn), mats(plain))
        self.assertLessEqual(mats(worn), set(atlas.layout(plain.meta["atlas"]).slots))

    def test_drop_rests_on_surface(self):
        r = make({"asset": "desert/rock", "variant": "boulder"},
                 [{"id": "c", "primitive": "box", "size": 0.1, "material": "gold",
                   "at": {"anchor": [0.5, 1, 0.5], "offset": [0, 3, 0], "drop": True}}])
        m = recipe.build(r)
        w = m.world_matrix("c/body")
        base = recipe.build(make({"asset": "desert/rock", "variant": "boulder"}))
        self.assertAlmostEqual(w[1][3], recipe.surface_y(base, w[0][3], w[2][3]), 4)

    def test_scale_detail(self):
        plain = recipe.build(make(COLUMN))
        big = recipe.build(make(COLUMN, [{"detail": {"scale": [2, 3, 1]}}]))
        self.assertEqual(points(big.world_mesh()), points(plain.world_mesh().transformed(scale(2, 3, 1))))
        self.assertAlmostEqual(asm.socket_matrix(big, "top")[1][3], 3 * asm.socket_matrix(plain, "top")[1][3], 4)

    def test_scaled_keeps_joints_working(self):
        arm = registry.build("kitbash/assembly", "robot_arm", 0)
        big = asm.scaled(arm, 2.0)
        for model in (arm, big):
            asm.pose(model, {j["part"]: 0.4 for j in model.meta["joints"] if j.get("type", "rotate") == "rotate"})
        self.assertEqual(points(big.world_mesh()), points(arm.world_mesh().transformed(scale(2.0))))

    def test_clips_follow_the_base(self):
        r = make({"asset": "forest/tree", "variant": "oak"},
                 [{"id": "nest", "primitive": "sphere", "size": 0.4, "material": "twigs",
                   "at": {"anchor": [0.5, 0.8, 0.5], "part": "crown"}},
                  {"id": "rock", "primitive": "box", "size": 0.3, "material": "rock", "at": {"pos": [2, 0, 0]}}])
        clips = recipe.clips(r)
        frames = clips["sway"]["models"]
        self.assertTrue(all(set(f.parts) == set(frames[0].parts) for f in frames))
        nest = {tuple(round(c, 4) for c in (f.world_matrix("nest/body")[0][3], f.world_matrix("nest/body")[2][3]))
                for f in frames}
        rock = {tuple(f.world_matrix("rock/body")[0][3:]) for f in frames}
        self.assertGreater(len(nest), 1)  # rides the swaying crown
        self.assertEqual(len(rock), 1)  # stays put

    def test_added_joints_get_a_clip(self):
        r = make({"asset": "kitbash/housing", "variant": "motor"},
                 [{"id": "fan", "add": "kitbash/rotor", "variant": "fan", "at": {"socket": "shaft", "socket_of": "mount"}}])
        self.assertIn("work", recipe.clips(r))

    def test_validation(self):
        bad = [{}, make(COLUMN, name="has space"), make({"variant": "x"}),
               make(COLUMN, [{"add": "x", "remove": "y"}]), make(COLUMN, [{"id": "a", "remove": "x"}, {"id": "a", "remove": "y"}]),
               make(COLUMN, [{"primitive": "teapot"}]), make(COLUMN, [{"add": "x", "at": {"pos": [0, 0, 0], "socket": "a"}}])]
        for r in bad:
            with self.assertRaises(recipe.RecipeError):
                recipe.validate(r)
        with self.assertRaises(recipe.RecipeError):
            recipe.build(make(COLUMN, [{"add": "kitbash/cap", "at": {"socket": "nowhere"}}]))

    def test_custom_kit(self):
        with tempfile.TemporaryDirectory() as d:
            r = make(COLUMN, [{"id": "gem", "add": "kitbash/crystal", "at": {"socket": "top"}}], name="gem_column",
                     params={"h": {"default": 1.0, "lo": 0.5, "hi": 2}})
            recipe.save(r, os.path.join(d, "gem_column.json"))
            recipe.save(make({"asset": "custom/gem_column"}, [{"detail": {"scale": "$s"}}], name="big_gem_column",
                             params={"s": {"default": 2.0}}), os.path.join(d, "big.json"))
            with open(os.path.join(d, "broken.json"), "w") as f:
                f.write("{")
            with contextlib.redirect_stderr(io.StringIO()) as err:
                loaded = recipe.load_dir([d])
            self.assertIn("broken.json", err.getvalue())
            self.assertEqual({a.id for a in loaded}, {"custom/gem_column", "custom/big_gem_column"})
            m = registry.build("custom/big_gem_column", seed=3)
            self.assertEqual((m.meta["kit"], m.meta["seed"]), ("custom", 3))
            self.assertIn("gem/body", m.parts)
            self.assertEqual(registry.get("custom/gem_column").params["h"].check("h", 9), 2)
            loop = make({"asset": "custom/loop"}, name="loop")
            recipe.register(make(COLUMN, name="loop"))
            recipe.register(loop)
            with self.assertRaises(recipe.RecipeError):
                registry.build("custom/loop")

    def test_repo_recipes_build(self):
        paths = sorted(glob.glob(os.path.join(ROOT, "recipes", "*.json")))
        self.assertTrue(paths)
        for path in paths:
            r = recipe.load(path)
            for seed in (0, 1):
                m = recipe.build(r, seed)
                self.assertGreater(m.triangle_count(), 0, path)
                self.assertTrue(r.get("doc"), path)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, PYTHONPATH=ROOT)
            run = lambda *a: subprocess.run([sys.executable, "-m", "procibattle", "recipe", *a], cwd=d, env=env,  # noqa: E731
                                            capture_output=True, text=True)
            self.assertEqual(run("new", "mine", "forest/tree", "--variant", "pine").returncode, 0)
            with open(os.path.join(d, "recipes", "mine.json")) as f:
                self.assertEqual(json.load(f)["base"]["variant"], "pine")
            out = run("build", "custom/mine", "--seeds", "0-1", "--clips", "--tile", "32", "--out", "o")
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(sorted(os.listdir(os.path.join(d, "o")))[:2], ["mine_default_0.glb", "mine_default_0.json"])
            self.assertIn("parts:", run("info", "recipes/mine.json").stdout)
            self.assertNotEqual(run("new", "mine", "forest/tree").returncode, 0)


if __name__ == "__main__":
    unittest.main()
