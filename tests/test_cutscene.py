import json
import math

import numpy as np
import pytest

from procibattle import cutscene as C
from procibattle import racetrack


def test_eases_end_points():
    for name in C.EASES:
        assert C.ease(name, 0) == pytest.approx(0, abs=1e-9)
        assert C.ease(name, 1) == pytest.approx(1, abs=1e-9)
    assert C.ease("in", 0.5) < 0.5 < C.ease("out", 0.5)
    with pytest.raises(ValueError):
        C.ease("wobbly", 0.5)


def test_path_goes_through_points_at_even_speed():
    pts = [(0, 0, 0), (10, 0, 0), (10, 0, 30), (40, 5, 30)]
    p = C.Path(pts)
    for q in pts:
        assert np.min(np.linalg.norm(p.dense - np.array(q, float), axis=1)) < 1e-6
    assert np.allclose(p.at(0), pts[0]) and np.allclose(p.at(1), pts[-1])
    steps = [np.linalg.norm(p.at((k + 1) / 50) - p.at(k / 50)) for k in range(50)]
    assert max(steps) / min(steps) < 1.15
    assert p.length >= 10 + 30 + math.hypot(30, 5) - 1e-6
    assert np.linalg.norm(p.tangent(0.5)) == pytest.approx(1.0)


def test_path_single_point_and_closed():
    p = C.Path([(1, 2, 3)])
    assert np.allclose(p.at(0.7), (1, 2, 3)) and p.length == 0
    ring = C.Path([(10, 0, 0), (0, 0, 10), (-10, 0, 0), (0, 0, -10)], closed=True)
    assert np.allclose(ring.at(0), ring.at(1))
    r = np.linalg.norm(ring.dense[:, [0, 2]], axis=1)
    assert r.min() > 8.5 and r.max() < 11.5


def test_up_vector_and_roll():
    up = C.up_vector((0, 0, 0), (0, 0, 10))
    assert np.allclose(up, (0, 1, 0))
    tilted = C.up_vector((0, 0, 0), (0, 0, 10), 90)
    assert abs(tilted[1]) < 1e-9 and abs(abs(tilted[0]) - 1) < 1e-9
    assert np.linalg.norm(C.up_vector((0, 0, 0), (0, -10, 0))) == pytest.approx(1)
    m = C.view_matrix((0, 0, 5), (0, 0, 0))
    assert np.allclose(m @ (0, 0, 0, 1), (0, 0, -5, 1))


def test_shot_makers_look_at_their_subject():
    c = np.array([5.0, 0.0, -3.0])
    o = C.orbit(c, 12, 4, 0, 180, 6)
    for t in (0, 3, 6):
        p, q, fov, roll = o.sample(t)
        assert np.linalg.norm((p - c)[[0, 2]]) == pytest.approx(12, rel=0.05)
        assert np.allclose(q, c + (0, 1, 0))
    p0, _, _, _ = o.sample(0)
    p1, _, _, _ = o.sample(6)
    assert np.allclose(p0[[0, 2]] - c[[0, 2]], -(p1[[0, 2]] - c[[0, 2]]), atol=0.3)
    cr = C.crane(c, c, low=1, high=10, duration=4)
    assert cr.sample(0)[0][1] == pytest.approx(1) and cr.sample(4)[0][1] == pytest.approx(10)
    down = C.crane(c, c, low=1, high=10, duration=4, down=True)
    assert down.sample(0)[0][1] == pytest.approx(10)


def test_vertigo_keeps_subject_size():
    s = C.push_in((0, 0, 20), (0, 0, 0), 3, 0.6, 40, vertigo=True)
    widths = []
    for t in (0, 1.5, 3):
        p, q, fov, _ = s.sample(t)
        widths.append(2 * np.linalg.norm(q - p) * math.tan(math.radians(fov) / 2))
    assert np.allclose(widths, widths[0])
    assert s.sample(3)[2] > s.sample(0)[2] + 20


def test_over_shoulder_and_two_shot():
    a, b = np.array([0.0, 0, 0]), np.array([4.0, 0, 0])
    p, q, _, _ = C.over_shoulder(a, b).sample(0)
    assert p[0] < 0 < q[0] and q[0] == pytest.approx(4, abs=0.3)
    p, q, fov, _ = C.two_shot(a, b).sample(0)
    for actor in (a, b):                           # both inside the frame
        d, v = q - p, actor + (0, 1.6, 0) - p
        cos = d @ v / np.linalg.norm(d) / np.linalg.norm(v)
        assert math.degrees(math.acos(min(1, cos))) < fov * 0.6


def test_follow_and_aim_use_actors():
    s = C.follow("hero", (0, 2, -5), (0, 1, 0), 2)
    p, q, _, _ = s.sample(1, {"hero": (10, 0, 10)})
    assert np.allclose(p, (10, 2, 5)) and np.allclose(q, (10, 1, 10))
    aim = C.Shot((0, 5, 0), (0, 1, 0), 2, aim="boss")
    assert np.allclose(aim.sample(1, {"boss": (3, 0, 4)})[1], (3, 1, 4))


def test_shake_is_small_and_seeded():
    a = C.static((0, 2, 10), (0, 1, 0), 3, shake=0.05, seed=4)
    b = C.static((0, 2, 10), (0, 1, 0), 3, shake=0.05, seed=4)
    pa = [a.sample(t)[0] for t in np.linspace(0, 3, 20)]
    assert np.allclose(pa, [b.sample(t)[0] for t in np.linspace(0, 3, 20)])
    off = np.linalg.norm(np.array(pa) - (0, 2, 10), axis=1)
    assert off.max() < 0.1 and off.max() > 0.005


def test_timeline_cut_blend_dip():
    tl = C.Timeline()
    a = C.static((0, 0, 10), (0, 0, 0), 4)
    b = C.static((10, 0, 0), (0, 0, 0), 4)
    tl.add(a)
    start = tl.add(b, "blend", 2.0)
    assert start == pytest.approx(2.0) and tl.duration == pytest.approx(6.0)
    mid = tl.sample(3.0).position
    assert 0 < mid[0] < 10 and 0 < mid[2] < 10
    assert np.allclose(tl.sample(1.0).position, (0, 0, 10))
    assert np.allclose(tl.sample(5.0).position, (10, 0, 0))
    tl.add(C.static((0, 5, -10), (0, 0, 0), 2), "dip", 1.0)
    assert tl.sample(6.0).fade == pytest.approx(1.0)
    assert tl.sample(5.4).fade < 0.3 and tl.sample(7.0).fade == pytest.approx(0.0)
    assert tl.sample(6.2).shot == "static"
    with pytest.raises(ValueError):
        tl.add(a, "wipe")


def test_letterbox_subtitles_cues_and_ground():
    tl = C.Timeline(letterbox=0.1, letterbox_ramp=1.0, ground=lambda x, z: 5.0, clearance=1.0)
    tl.add(C.static((0, 0, 10), (0, 0, 0), 6))
    tl.subtitle(1.0, "The bridge is out.", 2.0, "Wren")
    tl.cue(0.0, "sound", sound="wind")
    tl.cue(2.5, "actor", who="Wren", action="point")
    assert tl.sample(0).letterbox == 0 and tl.sample(3).letterbox == pytest.approx(0.1)
    assert tl.sample(5.5).letterbox == pytest.approx(0.05)
    assert tl.sample(3).position[1] == pytest.approx(6.0)
    assert tl.sample(0.5).subtitle is None
    s = tl.sample(1.1).subtitle
    assert s["speaker"] == "Wren" and 0 < s["reveal"] < 1 and s["alpha"] < 1
    assert tl.sample(2.0).subtitle["reveal"] == 1
    pb = C.Playback(tl)
    names = []
    for _ in range(20):
        names += [c["name"] for c in pb.step(0.1)[1]]
    assert names == ["sound"]
    assert [c["name"] for c in pb.skip()] == ["actor"] and pb.done
    assert C.reading_time("one two three four five six seven eight nine ten") > C.reading_time("hi")


def test_round_trip_and_bake():
    tl = C.intro((0, 0, 0), 50, 7, "Low Fen", hero=(3, 0, 2))
    back = C.Timeline.from_dict(json.loads(json.dumps(tl.to_dict())))
    a, b = tl.bake(12), back.bake(12)
    assert a.shape == b.shape and a.shape[1] == 9
    assert np.abs(a - b).max() < 1e-2
    assert np.all(np.diff(a[:, 0]) > 0)
    assert np.all(np.isfinite(a))


def test_intro_and_dialogue():
    tl = C.intro((0, 0, 0), 80, 1, "Ashgrove", hero=(10, 0, 0))
    assert len(tl.shots) == 3 and 10 < tl.duration < 20
    assert tl.sample(0).fade == 1 and tl.sample(tl.duration).fade == pytest.approx(1)
    assert tl.sample(3).fade == 0 and tl.sample(2).subtitle["text"] == "Ashgrove"
    end = tl.sample(tl.duration - 0.01)
    assert np.linalg.norm(end.position - (10, 0, 0)) < 8
    lines = [(0, "We should not be here."), (1, "And yet here we are."), (1, "Keep your lamp low."),
             (0, "Fine.")]
    d = C.dialogue((0, 0, 0), (3, 0, 0), lines, ("Isel", "Corr"), seed=2)
    assert [s.name for s in d.shots] == ["two_shot", "over_shoulder", "over_shoulder", "push_in", "over_shoulder"]
    voices = [c for c in d.cues if c["name"] == "voice"]
    assert [v["speaker"] for v in voices] == ["Isel", "Corr", "Corr", "Isel"]
    for v, (_, text) in zip(voices, lines):
        f = d.sample(v["t"] + 0.5)
        assert f.subtitle["text"] == text
    # Corr speaks from x=3: the camera is behind Isel (x<0) looking towards +x
    f = d.sample(voices[1]["t"] + 0.5)
    assert f.position[0] < 0.5 and f.target[0] > 2


def test_track_intro_stays_above_the_land():
    tr = racetrack.Track("circuit", 3)
    tl = C.track_intro(tr, 3, "Saltmarsh Loop")
    assert [s.name for s in tl.shots] == ["establishing", "flyover", "grid"]
    for t in np.linspace(0, tl.duration, 40):
        f = tl.sample(t)
        assert f.position[1] >= tr.ground([(f.position[0], f.position[2])])[0] + 1.9
    end = tl.sample(tl.duration - 0.01)
    line = np.array(tr.point(0.0, 0.0))
    assert np.linalg.norm(end.position - line) < 60
    assert any(c["name"] == "grid" for c in tl.cues)


def test_preview_image():
    tr = racetrack.Track("oval", 1)
    img = C.track_intro(tr, 1).preview(200, backdrop=tr.xz[::5])
    assert img.shape == (220, 200, 3) and img.dtype == np.uint8
    assert len(np.unique(img.reshape(-1, 3), axis=0)) > 20
