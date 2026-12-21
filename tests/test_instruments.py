import unittest

import numpy as np

from procibattle import assembly as asm
from procibattle import atlas, figure, music, registry, tabletex, texgen
from procibattle.kits import instruments as I

TABLE = atlas.layout("tabletop")
NEW = ["spruce_top", "rosewood", "sunburst", "piano_keys", "piano_black", "drum_head", "drum_shell", "cymbal",
       "nickel", "speaker_cloth", "bellows_pleat"]


def mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


class AtlasTest(unittest.TestCase):
    def test_new_tiles_have_painters(self):
        self.assertLessEqual(len(TABLE.slots), TABLE.cols * TABLE.rows)
        for name in NEW:
            self.assertIn(name, TABLE.slots, name)
            self.assertIn(name, tabletex.PAINTERS, name)
            self.assertIs(texgen.painter_for(name), tabletex.PAINTERS[name], name)   # no other kit's painter
            self.assertIn(name, asm.FALLBACK, name)

    def test_piano_keys_tile_is_one_octave(self):
        img = np.asarray(tabletex.PAINTERS["piano_keys"](112, np.random.default_rng(0)))
        row = img[int(112 * 0.3), :, :3].mean(axis=1) < 80        # across the black keys
        runs = np.count_nonzero(row[1:] & ~row[:-1]) + int(row[0])
        self.assertEqual(runs, len(tabletex.BLACK_KEYS))
        front = img[int(112 * 0.9), :, :3].mean(axis=1)            # the white keys' fronts
        self.assertGreater(front.mean(), 150)

    def test_kit_materials_are_in_the_atlas(self):
        for fam, variants in (("held", I.HELD), ("large", I.LARGE)):
            a = registry.get("instruments/" + fam)
            for v in variants:
                missing = mats(a.build(v, 0)) - set(TABLE.slots)
                self.assertFalse(missing, (fam, v, missing))

    def test_folk_stand_ins_are_not_plain_metal(self):
        guitar = asm.retarget(registry.get("instruments/held").build("guitar", 0), "folk")
        self.assertNotEqual(mats(guitar), {"metal"})
        mapping = asm.material_map(NEW, "folk")
        self.assertEqual(mapping["nickel"], "steel")
        self.assertEqual(mapping["piano_black"], "paint_black")


class HeldTest(unittest.TestCase):
    def test_every_instrument_has_sockets_and_music(self):
        a = registry.get("instruments/held")
        for v in I.HELD:
            m = a.build(v, 0)
            socks = asm.sockets(m)
            self.assertIn("grip", socks, v)
            self.assertEqual("front" in socks, v in I.STRAPPED, v)
            self.assertIn(m.meta["play"]["clip"], figure.PLAY_CLIPS, v)
            self.assertIn(m.meta["play"]["socket"], socks, v)
            mus = m.meta["music"]
            if mus["voice"] == "drums":
                self.assertTrue(set(mus["hits"]) <= set(music.DRUMS), v)
            else:
                self.assertIn(mus["voice"], music.VOICES, v)
                lo, hi = mus["range"]
                self.assertTrue(0 <= lo < hi <= 127, v)

    def test_real_sizes(self):
        a = registry.get("instruments/held")
        for v, lo, hi in (("guitar", 0.95, 1.1), ("ukulele", 0.5, 0.75), ("violin", 0.55, 0.65),
                          ("flute", 0.6, 0.72), ("drumstick", 0.38, 0.45), ("bass_guitar", 1.1, 1.3)):
            m = a.build(v, 0)
            (x0, y0, z0), (x1, y1, z1) = m.world_mesh().bounds()
            size = max(x1 - x0, y1 - y0, z1 - z0)
            self.assertTrue(lo <= size <= hi, (v, size))

    def test_accordion_bellows_open_and_close(self):
        clips = registry.get("instruments/held").clips("accordion", 0)
        frames = clips["play"]["models"]
        xs = [f.parts["left_end"].offset[0] for f in frames]
        self.assertGreater(max(xs) - min(xs), 0.05)


class LargeTest(unittest.TestCase):
    def test_stand_on_the_ground_at_their_size(self):
        a = registry.get("instruments/large")
        for v, lo, hi in (("piano", 1.2, 1.4), ("cello", 1.1, 1.4), ("double_bass", 1.7, 2.0), ("harp", 1.6, 1.9),
                          ("mic_stand", 1.5, 1.7), ("keyboard", 0.85, 1.0)):
            m = a.build(v, 0)
            (_, y0, _), (_, y1, _) = m.world_mesh().bounds()
            self.assertGreater(y0, -0.02, v)
            self.assertTrue(lo <= y1 <= hi, (v, y1))

    def test_players_and_moving_parts(self):
        a = registry.get("instruments/large")
        for v in I.LARGE:
            m = a.build(v, 0)
            if v in I.PLAY:
                self.assertIn("player", asm.sockets(m), v)
                self.assertEqual(m.meta["play"]["seated"], m.meta["play"]["clip"] in I.SEATED_CLIPS, v)
            for mv in m.meta["moving"]:
                self.assertIn(mv["part"], m.parts, v)
        for v in ("drum_kit", "harp"):
            self.assertIn("play", a.clips(v, 0), v)

    def test_keyboards_have_octaves_of_keys(self):
        m = registry.get("instruments/large").build("piano", 0)
        keys = [t for p in m.parts.values() for t in p.mesh.tris if t[6] == "piano_keys"]
        self.assertEqual(len(keys), 2 * 7)


class MusicTest(unittest.TestCase):
    def test_every_voice_sounds(self):
        for v in music.VOICES + music.DRUMS:
            x = music.note(v, 60, 0.3)
            self.assertEqual(x.dtype, np.float32, v)
            self.assertTrue(np.isfinite(x).all(), v)
            self.assertGreater(np.abs(x).max(), 0.05, v)
            self.assertLess(np.abs(x).max(), 1.5, v)

    def test_note_is_repeatable_and_rejects_unknown_voices(self):
        np.testing.assert_array_equal(music.note("piano", 64), music.note("piano", 64))
        with self.assertRaises(ValueError):
            music.note("kazoo", 60)

    def test_instrument_ranges_play(self):
        for name, (voice, lo, hi) in I.MUSIC.items():
            for p in (lo, hi):
                self.assertTrue(np.isfinite(music.note(voice, p, 0.2)).all(), (name, p))


class CharacterTest(unittest.TestCase):
    def test_figures_have_a_front_socket(self):
        m = registry.get("characters/modern").build("civilian", 0)
        s = asm.sockets(m)["front"]
        self.assertEqual(s["part"], "chest")
        self.assertEqual(s["kind"], "front")

    def test_musicians_carry_and_play(self):
        for kit, v, part, clip in (("fantasy", "bard", "front/", "strum"), ("modern", "guitarist", "front/", "strum"),
                                   ("modern", "accordionist", "front/", "squeeze"),
                                   ("modern", "marching_drummer", "front/", "march_drum"),
                                   ("modern", "horn_player", "hand_r/", "horn"),
                                   ("modern", "drummer", "hand_l/", "drum")):
            c = registry.get(f"characters/{kit}")
            m = c.build(v, 0)
            self.assertTrue(any(p.startswith(part) for p in m.parts), (v, part))
            clips = c.clips(v, 0)
            self.assertEqual(len(clips[clip]["models"]), 12, v)
            self.assertTrue(clips[clip]["loop"], v)

    def test_standing_play_clips_keep_their_feet_down(self):
        c = registry.get("characters/modern")
        m = c.build("civilian", 3)
        out = figure.clips(m, [k for k in figure.PLAY_CLIPS if k not in I.SEATED_CLIPS])
        for k, clip in out.items():
            for f in clip["models"]:
                y = f.world_mesh().bounds()[0][1]
                self.assertTrue(-0.02 < y < 0.03, (k, y))

    def test_strapped_instrument_hangs_in_front(self):
        m = registry.get("characters/modern").build("guitarist", 0)
        body = [n for n in m.parts if n.startswith("front/")]
        chest_z = m.world_matrix("chest")[2][3]
        z = min(m.world_matrix(n)[2][3] for n in body)
        self.assertGreater(z, chest_z)

if __name__ == "__main__":
    unittest.main()
