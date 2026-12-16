"""Tests for names, props, LOD, damage, sound and the other generators.

Run with: python -m unittest discover tests
"""

import math
import unittest

from procibattle import atlas, damage, lod, mesh, props, registry, units
from procibattle.names import STYLES, Names

try:
    import numpy as np
except ImportError:
    np = None


def signed_volume(m):
    return sum(mesh.dot(a, mesh.cross(b, c)) for a, b, c, *_ in m.tris) / 6.0


class NameTests(unittest.TestCase):
    def test_deterministic_and_varied(self):
        a, b = Names(3, "hard"), Names(3, "hard")
        self.assertEqual([a.faction() for _ in range(5)], [b.faction() for _ in range(5)])
        self.assertNotEqual(Names(1, "flowing").word(), Names(1, "hard").word())

    def test_every_style_produces_sane_words(self):
        for style in STYLES:
            g = Names(0, style)
            for _ in range(40):
                w = g.word()
                self.assertTrue(1 < len(w) <= 9 and w.isalpha(), (style, w))
            self.assertIn("Operation", g.operation())
            self.assertGreater(len(g.briefing()), 40)


class PropTests(unittest.TestCase):
    OPEN = {"oil_seep", "crater"}  # flat decals, not closed solids

    def test_props_build(self):
        for name in props.PROPS:
            for seed in range(3):
                m = props.build(name, seed)
                self.assertGreater(m.triangle_count(), 5, name)
                self.assertIn("footprint_radius", m.meta)
                lo, _ = m.world_mesh().bounds()
                self.assertGreater(lo[1], -0.6, name)
                if name not in self.OPEN:
                    self.assertGreater(signed_volume(m.parts["root"].mesh), 0, (name, seed))


class LodTests(unittest.TestCase):
    def test_simplify_reduces_and_keeps_parts(self):
        tank = units.tank("heavy", 0)
        far = lod.simplify(tank, 0.3)
        self.assertLess(far.triangle_count(), tank.triangle_count() * 0.45)
        self.assertEqual(list(far.parts), list(tank.parts))
        self.assertGreater(len(far.parts["gun"].mesh), 0)  # the barrel is big enough to survive

    def test_flat_pieces_keep_their_volume(self):
        # a wide, low turret used to collapse flat at coarse levels and vanish
        def volume(m):
            return sum(mesh.dot(a, mesh.cross(b, c)) for a, b, c, *_ in m.tris) / 6.0

        for variant in ("heavy", "medium", "light"):
            for seed in range(3):
                tank = units.tank(variant, seed)
                full = volume(tank.parts["turret"].mesh)
                for ratio in (0.25, 0.1):
                    kept = volume(lod.simplify(tank, ratio).parts["turret"].mesh)
                    self.assertGreater(kept, 0.75 * full, (variant, seed, ratio))


class DamageTests(unittest.TestCase):
    def test_wrecks(self):
        for kind, (fn, variants) in units.UNITS.items():
            model = fn(variants[0], 0)
            w = damage.wreck(model, 1)
            self.assertEqual(list(w.parts), list(model.parts))
            self.assertTrue(w.meta["wreck"])
        burnt = damage.wreck(units.tank("medium", 0), 0, burn=1.0)
        mats = {t[6] for p in burnt.parts.values() for t in p.mesh.tris}
        self.assertIn("char", mats)
        self.assertNotIn("paint", mats)
        # models in other atlases burn with a material their atlas has
        for asset, variant in (("characters/fantasy", "knight"), ("medieval/building", "cottage")):
            model = registry.build(asset, variant, 1)
            layout = model.meta["atlas"]
            w = damage.wreck(model, 0, burn=1.0)
            mats = {t[6] for p in w.parts.values() for t in p.mesh.tris}
            self.assertLessEqual(mats, set(atlas.layout(layout).slots), asset)
            self.assertIn(damage.burnt_material(layout), mats, asset)

    @unittest.skipIf(np is None, "numpy not installed")
    def test_damaged_atlas(self):
        from procibattle import texgen
        img = texgen.atlas_image(tile=32)
        d = damage.damaged_atlas(img, 0.8)
        self.assertEqual(d.shape, img.shape)
        self.assertLess(d.mean(), img.mean())


@unittest.skipIf(np is None, "numpy not installed")
class SoundTests(unittest.TestCase):
    def test_every_sound(self):
        from procibattle import sfx
        for name in sfx.SOUNDS:
            x = sfx.make(name, 0)
            self.assertTrue(np.isfinite(x).all(), name)
            self.assertLessEqual(np.abs(x).max(), 1.0, name)
            self.assertGreater(np.abs(x).max(), 0.1, name)
            self.assertGreater(len(x), sfx.RATE * 0.02, name)

    def test_loops_are_seamless(self):
        from procibattle import sfx
        for name in sfx.LOOPING:
            x = sfx.make(name, 3)
            steps = np.abs(np.diff(x))
            # wrapping round costs no bigger a jump than the sound makes on its own
            self.assertLessEqual(abs(x[-1] - x[0]), np.percentile(steps, 99.9), name)

    def test_foley_registered(self):
        from procibattle import foley, sfx
        self.assertLessEqual(set(foley.SOUNDS), set(sfx.SOUNDS))
        self.assertEqual(foley.LOOPING, {n for n in foley.SOUNDS if n.startswith("amb_")})
        self.assertLessEqual(foley.LOOPING, sfx.LOOPING)
        self.assertEqual(len(sfx.make("amb_forest", 0)), int(foley.AMBIENT_SECONDS * sfx.RATE))
        a, b = sfx.make("sword_hit", 0), sfx.make("sword_hit", 1)
        n = min(len(a), len(b))
        self.assertFalse(np.allclose(a[:n], b[:n]))  # seeds vary the sound

    def test_thunder(self):
        from procibattle import sfx

        def low_share(x, hz=300):
            power = np.abs(np.fft.rfft(x)) ** 2
            return power[np.fft.rfftfreq(len(x), 1 / sfx.RATE) < hz].sum() / power.sum()

        r = sfx.RATE
        for seed in range(5):
            near, far = sfx.make("thunder", seed), sfx.make("thunder_far", seed)
            self.assertGreater(low_share(near), 0.6)                 # mostly a low roll...
            self.assertLess(low_share(near[:r // 5], 2000), 0.9)     # ...after a crack with real top end
            self.assertGreater(low_share(far), 0.8)
            self.assertGreater(low_share(far[:r // 5], 2000), 0.95)  # no crack far off
            rms = [float(np.sqrt((near[i * r:(i + 1) * r] ** 2).mean())) for i in range(5)]
            self.assertTrue(rms[0] > rms[3] > rms[4] and rms[1] > rms[4])   # it rolls away
        roof, rain = sfx.make("amb_rain_roof", 2), sfx.make("amb_rain", 2)
        self.assertGreater(low_share(roof, 1000), low_share(rain, 1000) + 0.3)  # muffled under a roof

    def test_pitch_changes_sound(self):
        from procibattle import sfx
        a, b = sfx.make("ack_move", 0, 1.0), sfx.make("ack_move", 0, 1.5)
        self.assertFalse(len(a) == len(b) and np.allclose(a, b))

    def test_wav_roundtrip(self):
        import os
        import tempfile

        from procibattle import sfx, wavio
        x = sfx.make("ui_click", 0)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.wav")
            wavio.write_wav(p, x, sfx.RATE)
            y, rate = wavio.read_wav(p)
        self.assertEqual(rate, sfx.RATE)
        self.assertLess(np.abs(y - x).max(), 1e-3)


@unittest.skipIf(np is None, "numpy not installed")
class ShadowTests(unittest.TestCase):
    def test_shadow_modes(self):
        from procibattle import render, texgen
        at = texgen.atlas_image(tile=32)
        tank = units.tank("light", 0)
        plain = render.render(tank, at, 48)
        under = render.render(tank, at, 48, shadow="under")
        layer = render.render(units.plane("fighter", 0), at, 48, shadow="layer")
        self.assertGreater((under[:, :, 3] > 0).sum(), (plain[:, :, 3] > 0).sum() * 0.8)
        self.assertEqual(int(layer[:, :, :3].max()), 0)
        self.assertGreater((layer[:, :, 3] > 0).mean(), 0.02)


if __name__ == "__main__":
    unittest.main()


class BuildingTests(unittest.TestCase):
    def test_every_building_and_stage(self):
        from procibattle import buildings
        for name, (_, footprint) in buildings.BUILDINGS.items():
            w, d = footprint[0] * buildings.TILE, footprint[1] * buildings.TILE
            complete = buildings.build(name, 0)
            self.assertEqual(complete.meta["footprint_tiles"], list(footprint))
            lo, hi = complete.parts["root"].mesh.bounds()
            self.assertLess(max(abs(lo[0]), abs(hi[0])), w / 2 + 2.0, name)
            self.assertLess(max(abs(lo[2]), abs(hi[2])), d / 2 + 2.0, name)
            counts = []
            for label, model in buildings.stages(name, 1):
                self.assertGreater(model.triangle_count(), 0, (name, label))
                counts.append(model.triangle_count())
            ruin = buildings.build(name, 1, ruined=True)
            self.assertEqual(ruin.meta["state"], "ruined")
            self.assertEqual(list(ruin.parts), ["root"])  # moving parts are gone

    def test_stages_rise(self):
        from procibattle import buildings
        heights = [buildings.build("hq", 0, s).parts["root"].mesh.bounds()[1][1] for s in (0.0, 0.5, 1.0)]
        self.assertLess(heights[0], heights[2])
        self.assertTrue(buildings.build("radar", 0).parts.get("dish"))


@unittest.skipIf(np is None, "numpy not installed")
class EffectEmblemTests(unittest.TestCase):
    def test_effects(self):
        from procibattle import effects
        for name in effects.EFFECTS:
            frames, info = effects.make(name, 48, seed=1)
            self.assertEqual(info["frames"], len(frames), name)
            self.assertEqual(frames[0].shape, (48, 48, 4), name)
            self.assertGreater(max(int(f[:, :, 3].max()) for f in frames), 0, name)  # something visible
        frames, _ = effects.make("smoke", 32, frames=5)
        self.assertEqual(effects.sheet(frames, 3).shape, (64, 96, 4))

    def test_emblems_deterministic(self):
        from procibattle import emblems
        a, spec = emblems.emblem(4, size=64)
        b, _ = emblems.emblem(4, size=64)
        self.assertTrue((a == b).all())
        self.assertEqual(a.shape, (64, 64, 4))
        self.assertEqual(a[0, 0, 3], 0)  # transparent corner
        f, _ = emblems.flag(4, width=90, spec=spec)
        self.assertEqual(f.shape[:2], (60, 90))


@unittest.skipIf(np is None, "numpy not installed")
class MapTests(unittest.TestCase):
    def test_styles_fair_and_connected(self):
        from procibattle import terrain
        for i, style in enumerate(terrain.STYLES):
            players = 2 + i % 3
            m = terrain.generate(64, players, style, seed=i)
            self.assertEqual(len(m.starts), players, style)
            self.assertEqual(m.height.shape, (64, 64))
            self.assertTrue(0 <= m.height.min() and m.height.max() <= 1, style)
            for x, y in m.starts:
                self.assertTrue(m.walkable[y, x], style)
            for s in m.starts[1:]:
                self.assertTrue(terrain._connected(m.walkable, m.starts[0], s), style)
            # every player owns the same resource fields at the same distance
            owned = [sorted((r["type"], round(math.hypot(r["x"] - m.starts[p][0], r["y"] - m.starts[p][1])))
                            for r in m.resources if r["owner"] == p) for p in range(players)]
            for o in owned[1:]:
                self.assertEqual([t for t, _ in o], [t for t, _ in owned[0]], style)
                for (_, d0), (_, d1) in zip(owned[0], o):
                    self.assertLessEqual(abs(d0 - d1), 2, style)

    def test_deterministic_and_outputs(self):
        import json
        import os
        import tempfile
        from procibattle import pngio, terrain
        a = terrain.generate(48, 2, "islands", seed=5)
        b = terrain.generate(48, 2, "islands", seed=5)
        self.assertTrue((a.height == b.height).all())
        self.assertEqual(a.props, b.props)
        self.assertEqual(len(a.tile_grid()), 48)
        with tempfile.TemporaryDirectory() as d:
            a.save(d, px_per_cell=2)
            a.export_glb(os.path.join(d, "t.glb"), step=2)
            data = json.load(open(os.path.join(d, "map.json")))
            self.assertEqual(len(data["starts"]), 2)
            self.assertEqual(pngio.read_png(os.path.join(d, "colour.png")).shape[:2], (96, 96))
            with open(os.path.join(d, "t.glb"), "rb") as f:
                self.assertEqual(f.read(4), b"glTF")


@unittest.skipIf(np is None, "numpy not installed")
class UITests(unittest.TestCase):
    def test_kit(self):
        from procibattle import ui
        kit = ui.hud_kit(ui.theme("red", "brass"))
        for name, img in kit.items():
            self.assertEqual(img.dtype, np.uint8, name)
            self.assertEqual(img.shape[2], 4, name)
            self.assertGreater(int(img[:, :, 3].max()), 150, name)  # something solid is drawn

    def test_nine_slice_keeps_corners(self):
        from procibattle import ui
        img, border = ui.panel(64, 48, ui.theme())
        big = ui.nine_slice(img, border, 200, 90)
        self.assertEqual(big.shape, (90, 200, 4))
        self.assertTrue((big[:border, :border] == img[:border, :border]).all())
        self.assertTrue((big[-border:, -border:] == img[-border:, -border:]).all())

    def test_bars_and_text(self):
        from procibattle import ui
        lo, hi = ui.health_bar(60, 8, 0.1), ui.health_bar(60, 8, 0.9)
        self.assertGreater(int(hi[4, 40, 1]), int(lo[4, 40, 1]))  # fill reaches further when fuller
        t = ui.text("HP 99", 2)
        self.assertEqual(t.shape, ((ui.FONT_H + 2) * 2, (5 * (ui.FONT_W + 1) - 1 + 2) * 2, 4))
        for c in ui.CURSORS:
            img, (hx, hy) = ui.cursor(c)
            self.assertTrue(0 <= hx < img.shape[1] and 0 <= hy < img.shape[0], c)

    def test_portrait_and_icon(self):
        from procibattle import texgen, ui
        at = texgen.atlas_image(tile=32)
        p = ui.portrait(units.build("soldier", "rifle", 0), at, 48)
        i = ui.build_icon(units.build("tank", "light", 0), at, 48, hotkey="T")
        self.assertEqual(p.shape, (48, 48, 4))
        self.assertEqual(i.shape, (48, 48, 4))


class MusicTests(unittest.TestCase):
    def test_compose_and_midi(self):
        from procibattle import music
        a, b = music.compose(5), music.compose(5)
        self.assertEqual(a.tracks, b.tracks)
        self.assertEqual(a.bars, 16)
        for layer in music.LAYERS.values():
            for t in layer:
                self.assertIn(t, a.tracks)
        for notes in a.tracks.values():
            for start, length, _, vel in notes:
                self.assertTrue(0 <= start < a.beats and length > 0 and 0 < vel <= 1)
        data = music.midi_bytes(a)
        self.assertEqual(data[:4], b"MThd")
        self.assertEqual(data.count(b"MTrk"), len(a.tracks) + 1)
        music.stinger("victory", a)

    def test_moods(self):
        from procibattle import music
        for mood, spec in music.MOODS.items():
            song = music.compose_mood(mood, 4)
            self.assertEqual(song.tracks, music.compose_mood(mood, 4).tracks)
            self.assertEqual((song.mood, song.layers, song.beats_per_bar), (mood, spec["layers"], spec["beats"]))
            self.assertIn(song.tempo, spec["tempos"])
            for layer in spec["layers"].values():
                for t in layer:
                    self.assertIn(t, song.tracks, (mood, t))
            for notes in song.tracks.values():
                for start, length, _, vel in notes:
                    self.assertTrue(0 <= start < song.beats and length > 0 and 0 < vel <= 1, mood)
            self.assertEqual(music.midi_bytes(song).count(b"MTrk"), len(song.tracks) + 1)

    @unittest.skipIf(np is None, "numpy not installed")
    def test_render_moods(self):
        from procibattle import music
        for mood in music.MOODS:
            song = music.compose_mood(mood, 1, tempo=160, bars=4)
            layers = music.render_layers(song)
            self.assertEqual(set(layers), set(music.MOODS[mood]["layers"]))
            for v in layers.values():
                self.assertEqual(v.shape, (int(song.seconds * music.RATE), 2))
                self.assertTrue(np.isfinite(v).all())
                self.assertGreater(np.abs(v).max(), 0.5)

    @unittest.skipIf(np is None, "numpy not installed")
    def test_render_layers_loop(self):
        from procibattle import music
        song = music.compose(2, tempo=180, bars=4)
        layers = music.render_layers(song)
        lengths = {v.shape for v in layers.values()}
        self.assertEqual(len(lengths), 1)  # identical lengths, so they crossfade
        self.assertEqual(lengths.pop(), (int(song.seconds * music.RATE), 2))
        for v in layers.values():
            self.assertTrue(np.isfinite(v).all())
            self.assertLessEqual(np.abs(v).max(), 1.0)


class FactionTests(unittest.TestCase):
    def test_generate(self):
        from procibattle import faction
        a, b = faction.generate(3), faction.generate(3)
        self.assertEqual(a.to_json(), b.to_json())
        self.assertNotEqual(a.name, faction.generate(4).name)
        kinds = {u["kind"] for u in a.roster}
        self.assertEqual(kinds, {"tank", "plane", "boat", "soldier"})
        keys = [u["hotkey"] for u in a.roster]
        self.assertEqual(len(keys), len(set(keys)))  # hotkeys are unique
        self.assertTrue(all(k and k.isalpha() for k in keys))
        for u in a.roster:
            self.assertGreater(u["stats"]["hp"], 0)
            self.assertGreater(u["stats"]["cost"], 0)
            units.build(u["kind"], u["variant"], u["model_seed"])  # every unit builds

    def test_doctrines_trade_off(self):
        from procibattle import faction
        for d in faction.DOCTRINES:
            m = d["mult"]
            gain = m.get("hp", 1) * m.get("speed", 1) * m.get("damage", 1) * m.get("range", 1) / \
                (m.get("cost", 1) * m.get("build", 1) ** 0.5 * m.get("reload", 1))
            self.assertLess(abs(gain - 1), 0.12, d["name"])

    @unittest.skipIf(np is None, "numpy not installed")
    def test_export_light(self):
        import os
        import tempfile
        from procibattle import faction
        f = faction.generate(1)
        with tempfile.TemporaryDirectory() as d:
            out = faction.export(f, d, tile=32, models=False, audio=False, ui_kit=False)
            for name in ("faction.json", "emblem.png", "flag.png", "atlas.png", "atlas_naval.png"):
                self.assertTrue(os.path.exists(os.path.join(out, name)), name)
        self.assertEqual(faction.card(f, tile=32).shape[2], 4)
