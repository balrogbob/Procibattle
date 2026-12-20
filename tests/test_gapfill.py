"""The gap-fill extras: fireworks and trail effects, the new decals (hoof
prints, bike and tread tracks, skid marks), dialogue portraits with moods
and moods in story talks."""

import numpy as np
import pytest

from procibattle import decals, effects, portraits, registry, story, texgen

NEW_EFFECTS = ["firework_peony", "firework_willow", "firework_ring", "firework_crossette", "firework_chrysanthemum",
               "firework_palm", "rocket", "ripple", "wake", "foam_trail", "smoke_trail", "contrail", "magic_trail",
               "slash"]
TRAILS = ["foam_trail", "smoke_trail", "contrail", "magic_trail"]


@pytest.mark.parametrize("name", NEW_EFFECTS)
def test_new_effects_make_frames(name):
    frames, info = effects.make(name, size=64, seed=2)
    assert frames and frames[0].shape == (64, 64, 4)
    assert info["frames"] == len(frames)
    if name in effects.SINGLE_FRAME:
        assert len(frames) == 1
    lit = max(int(f[..., 3].max()) for f in frames)
    assert lit > 40, name  # something shows


@pytest.mark.parametrize("name", TRAILS)
def test_trails_tile_along_v(name):
    frames, info = effects.make(name, size=64, seed=1)
    a = frames[0][..., 3].astype(float)
    assert np.abs(a[0] - a[-1]).mean() < 40  # the top and bottom rows meet when the strip repeats


def test_fireworks_burst_and_fade():
    frames, _ = effects.make("firework_peony", size=96, seed=3)
    cover = [(f[..., 3] > 30).mean() for f in frames]
    peak = int(np.argmax(cover))
    assert 0 < peak < len(frames) - 1
    assert cover[-1] < cover[peak]


def test_ribbon_strip():
    pos, uvs, tris = effects.ribbon([(0, 0, 0), (0, 0, 1), (0, 0, 2.5)], [0.4, 0.3, 0.1], tile=1.0)
    assert len(pos) == 6 and len(uvs) == 6 and len(tris) == 4
    assert abs(uvs[-1][1] - 2.5) < 1e-6


@pytest.mark.parametrize("name", ["hoof_prints", "bike_track", "tank_treads", "skid_marks"])
def test_new_decals(name):
    img, info = decals.make(name, size=64, seed=1)
    assert img.shape == (64, 64, 4)
    assert img[..., 3].max() > 100
    if info["tile"] == "v":
        assert np.abs(img[0, :, 3].astype(int) - img[-1, :, 3].astype(int)).mean() < 40
    else:
        rim = np.concatenate([img[0, :, 3], img[-1, :, 3], img[:, 0, 3], img[:, -1, 3]])
        assert rim.max() < 40


def test_mood_faces_differ():
    folk = texgen.atlas_image(layout="folk", tile=32)
    happy = portraits.mood_atlas(folk, "happy")
    angry = portraits.mood_atlas(folk, "angry")
    assert happy.shape == np.asarray(folk).shape
    assert np.abs(happy.astype(int) - angry.astype(int)).sum() > 0


def test_portrait_and_dialogue_box():
    folk = texgen.atlas_image(layout="folk", tile=32)
    m = registry.build("characters/fantasy", "merchant", 0, armed=False)
    img = portraits.portrait(m, folk, "smug", size=64)
    assert img.shape == (64, 64, 4)
    assert img[..., 3].min() > 0 or img[32, 32, 3] == 255
    box = portraits.dialogue_box(img, "Odrin", "Fine wares, friend. Care to look?", width=320,
                                 options=["Show me.", "Not today."])
    assert box.shape[1] == 320 and box.shape[2] == 4
    sheet = portraits.sheet([img, img, img], columns=3)
    assert sheet.shape[1] > 64 * 3


def test_story_moods_parse_and_round_trip():
    talk = story.parse("@start\nIlsa (worried): The mill is quiet.\n> Bye -> gone\n\n@gone\n~ angry\nGo away!\n-> END\n")
    nodes = talk["nodes"]
    assert any(n.get("mood") == "worried" for n in nodes.values())
    assert any(n.get("mood") == "angry" for n in nodes.values())
    again = story.parse(story.script(talk))
    assert again["nodes"] == talk["nodes"]
    conv = story.Conversation(talk, story.State(story.Journal()))
    assert conv.mood in portraits.MOODS


def test_chain_talks_have_moods():
    ch = story.chain(seed=4)
    moods = {n.get("mood") for t in ch["talks"].values() for n in t["nodes"].values()} - {None}
    assert moods and moods <= set(portraits.MOODS)
