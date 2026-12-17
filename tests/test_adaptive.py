import numpy as np
import pytest

from procibattle import adaptive as A
from procibattle import music


@pytest.fixture(scope="module")
def battle():
    song = music.compose(2, bars=4)
    score = A.Score(song)
    return score, A.render_stems(score, 2)


def test_stems_follow_the_layers():
    for mood in ("battle", "stealth", "boss", "tavern"):
        song = music.compose(1, bars=4) if mood == "battle" else music.compose_mood(mood, 1, bars=4)
        score = A.Score(song)
        assert score.layers == list(song.layers)
        for name in score.layers:
            gains = score.gains(score.level(name))
            playing = {t for t, g in gains.items() if g > 0.999}
            silent = {t for t, g in gains.items() if g < 1e-3}
            want = {t for t in song.layers[name] if t in song.tracks}
            assert playing == want and playing | silent == set(score.stems)
            assert score.layer_at(score.level(name)) == name


def test_gains_change_smoothly():
    score = A.Score(music.compose_mood("stealth", 3, bars=4))
    xs = np.linspace(0, 1, 401)
    for t in score.stems:
        g = np.array([score.gain(t, x) for x in xs])
        assert g.min() >= 0 and g.max() <= 1
        assert np.abs(np.diff(g)).max() < 0.05
    assert score.levels == {"hidden": 0.0, "wary": 0.5, "alert": 1.0}


def test_render_stems_are_loops_of_one_length(battle):
    score, stems = battle
    n = int(score.seconds * A.RATE)
    assert set(stems) == set(score.stems)
    for x in stems.values():
        assert x.shape == (n, 2) and x.dtype == np.float32 and np.isfinite(x).all()
    for name in score.layers:
        mixed = sum(stems[t] for t in score.song.layers[name] if t in stems)
        assert 0.2 < np.abs(mixed).max() <= 0.86


def test_new_moods_and_stingers():
    for mood in ("stealth", "boss"):
        song = music.compose_mood(mood, 5)
        assert len(song.layers) == 3
        assert all(t in song.tracks for layer in song.layers.values() for t in layer)
    song = music.compose_mood("boss", 5)
    for kind in ("rise", "hit", "alert"):
        s = music.stinger(kind, song)
        assert s.tempo == song.tempo and s.tracks
        audio = music.render_stinger(kind, song)
        assert audio.shape[1] == 2 and np.abs(audio).max() > 0.1
    with pytest.raises(ValueError):
        music.stinger("fanfare", song)


def test_conductor_quantizes_rises_and_holds():
    score = A.Score(music.compose(4, tempo=120, bars=4))     # a beat is 0.5 s, a bar 2 s
    band = A.Conductor(score, rise=10.0, fall=10.0, hold=1.0, decay=0.5)
    band.step(0.1)
    band.threat(1.0)
    events = band.step(0.3)                                 # t = 0.4: not yet a beat
    assert band.intensity == 0 and not [e for e in events if e["type"] == "stinger"]
    events = band.step(0.2)                                 # t = 0.6: the beat at 0.5 brings it in
    assert band.intensity > 0.9 and band.layer == "battle"
    kinds = [(e["type"], e.get("kind")) for e in events]
    assert ("stinger", "hit") in kinds and ("layer", None) in kinds
    hit = [e for e in events if e["type"] == "stinger"][0]
    assert hit["t"] == pytest.approx(0.5)
    for _ in range(4):                                      # held for a second from the threat ...
        band.step(0.1)
    assert band.wanted > 0.9
    for _ in range(40):                                     # ... then it eases down at 0.5 a second
        band.step(0.1)
    assert band.wanted == 0 and band.intensity < 0.05 and band.layer == "calm"


def test_conductor_events_and_clock():
    score = A.Score(music.compose(4, tempo=120, bars=4))
    band = A.Conductor(score)
    events = []
    for _ in range(int(score.seconds / 0.05) + 5):
        events += band.step(0.05)
    beats = [e for e in events if e["type"] == "beat"]
    bars = [e for e in events if e["type"] == "bar"]
    loops = [e for e in events if e["type"] == "loop"]
    assert len(beats) == 16 and len(bars) == 4 and len(loops) == 1
    band.stinger("rise")
    got = []
    for _ in range(50):
        got += [e for e in band.step(0.05) if e["type"] == "stinger"]
    assert len(got) == 1 and got[0]["t"] % score.bar_seconds == pytest.approx(0, abs=1e-6)
    with pytest.raises(ValueError):
        band.stinger("kazoo")
    clocked = A.Conductor(score)                            # follows a playing voice, across the wrap
    clocked.step(0.0, clock=score.seconds - 0.25)
    evs = clocked.step(0.016, clock=0.25)
    assert clocked.time == pytest.approx(score.seconds + 0.25) and any(e["type"] == "loop" for e in evs)
    clocked.step(0.016, clock=0.24)                         # a jitter backwards doesn't rewind
    assert clocked.time == pytest.approx(score.seconds + 0.25)


def test_danger():
    assert A.danger() == 0
    assert 0 < A.danger(near=1) < A.danger(near=3) <= 0.4
    assert A.danger(spotted=True) == 0.5
    assert A.danger(attacking=1) == pytest.approx(0.75)
    assert A.danger(attacking=4) == 1.0 and A.danger(boss=True) >= 0.9
    assert A.danger(near=2, health=0.2) > A.danger(near=2)


def test_render_adaptive_and_chart(battle):
    score, stems = battle
    curve = [(0, 0.0), (2, "threat", 1.0), (5, "calm"), (5, 0.5)]
    r = A.render_adaptive(score, curve, 9.0, stems=stems, hold=1.0)
    audio = r["audio"]
    assert audio.shape == (int(9.0 * A.RATE), 2) and np.abs(audio).max() <= 1.0
    layers = [e["layer"] for e in r["events"] if e["type"] == "layer"]
    assert "battle" in layers and layers[-1] == "tension"
    assert any(e["type"] == "stinger" and e["kind"] == "hit" for e in r["events"])
    quiet = np.abs(audio[:int(1.5 * A.RATE)]).mean()
    loud = np.abs(audio[int(3 * A.RATE):int(4.5 * A.RATE)]).mean()
    assert loud > quiet * 1.3
    img = A.chart(score, r, 400)
    assert img.shape[1] == 400 and img.shape[0] > 90 + 14 * len(score.stems)
    by_fn = A.render_adaptive(score, lambda t: min(1.0, t / 3), 3.0, stems=stems)
    assert by_fn["history"][-1][2] > 0.7
    assert A.Score(score.song).to_dict()["stems"]["drums"][0] == pytest.approx(0.75)
