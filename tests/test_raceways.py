"""Racing in tubes, pipes and on circuits."""
import json
import math

import numpy as np
import pytest

from procibattle import raceways as W, universe as U
from procibattle.hifi import raceway as looks

DT = 1 / 60


def flat(x, z):
    return 0.0


def hills(x, z):
    return 14.0 * math.sin(x * 0.004) * math.cos(z * 0.005) + 6.0


@pytest.fixture(scope="module")
def courses():
    return {k: W.Course(k, 7, hills if k in ("pipe", "circuit") else None) for k in W.KINDS}


def test_courses_close_and_bend_gently(courses):
    for k, c in courses.items():
        assert W.KINDS[k]["long"][0] * 0.7 < c.length or k == "circuit"
        gap = np.linalg.norm(np.diff(np.concatenate([c.p, c.p[:1]]), axis=0), axis=1)
        assert gap.max() < 3 * np.median(gap), k
        for i in (0, c.n // 3, c.n - 1) if c.track is None else ():
            assert abs(float(c.t[i] @ c.left[i])) < 1e-3 and abs(float(c.t[i] @ c.up[i])) < 1e-3
        a, b = (c.at(s)[0] for s in (0.0, c.length)) if c.track is None else (c.p[0], c.p[0])
        assert np.linalg.norm(a - b) < 1.0
        assert W.Course(k, 7, hills if k in ("pipe", "circuit") else None).length == c.length


def test_a_pipe_stays_over_the_ground(courses):
    c = courses["pipe"]
    assert min(p[1] - c.r - hills(p[0], p[2]) for p in c.p) > 0.0


def drive(h, seconds, me=0.9):
    """Yours goes as a rival would."""
    got, end = [], h.time + seconds
    while h.time < end and not h.over:
        h.me.skill = me
        a = h.me.drive(DT)
        h.me.skill = None
        h.step(DT, *a)
        got += h.take()
    return got


@pytest.mark.parametrize("kind", ["reef", "flare", "pipe"])
def test_a_race_is_run_to_its_end(courses, kind):
    c = courses[kind]
    h = W.Heat(c, laps=1, paint=3, name="Me", seed=2)
    assert len(h.racers) == 16 and len({r.paint for r in h.racers}) == 16 and h.me.paint == 3
    assert h.light == 1 and not h.take()
    got = drive(h, 140)
    names = [e[0] for e in got]
    assert names[0] == "go" and h.over and h.me.finished and 1 <= h.me.place <= 16
    assert ("finish", h.me, h.me.place) in got and h.me.best_lap > 20
    assert "ring" in names
    if kind == "pipe":
        assert all(math.hypot(r.x, r.y) < c.r for r in h.racers)
    else:
        assert all(math.hypot(r.x, r.y) <= c.r for r in h.racers)
    assert sorted(r.place for r in h.racers) == list(range(1, 17))


def test_nobody_moves_before_the_lamps_are_out(courses):
    h = W.Heat(courses["reef"], seed=1)
    was = [r.s for r in h.racers]
    for _ in range(int(W.LIGHTS * 60) - 3):
        h.step(DT, throttle=1.0, boost=True)
    assert [r.s for r in h.racers] == was and h.light == 4


def test_the_forcefield_holds_and_costs(courses):
    h = W.Heat(courses["reef"], trial=True)
    h.time = -DT
    for _ in range(600):
        h.step(DT, steer=0.0, throttle=1.0)
    fast = h.me.going
    walls = 0
    for _ in range(240):
        h.step(DT, steer=1.0, throttle=1.0)
        walls += sum(e[0] == "wall" for e in h.take())
        assert math.hypot(h.me.x, h.me.y) <= courses["reef"].r
    assert walls and h.me.going < fast


def test_a_hop_crosses_the_pipe(courses):
    h = W.Heat(courses["pipe"], trial=True)
    h.time, h.c.blocks[:] = -DT, h.c.blocks[:]
    for _ in range(60):
        h.step(DT, throttle=0.4)
    a = h.me.a
    h.step(DT, hop=True)
    for _ in range(45):
        h.step(DT)
    names = [e[0] for e in h.take()]
    assert "hop" in names and "land" in names
    assert abs(math.remainder(h.me.a - a - math.pi, 2 * math.pi)) < 0.5
    p, ahead, up = h.pose(h.me)
    mid, t, _, _ = h.c.at(h.me.s)
    assert float((mid - p) @ up) > 0  # (stood on the wall)


def test_cars_go_round_a_circuit(courses):
    h = W.Heat(courses["circuit"], laps=1, seed=3, league=2)
    assert len(h.racers) == 12
    ends, t = 0, 0.0
    while t < 200 and ends < 6:
        h.step(DT, throttle=0.3)
        t += DT
        ends += sum(e[0] == "finish" for e in h.take())
    assert ends >= 6


def test_faster_leagues_are_faster(courses):
    out = []
    for i in (0, 2):
        h = W.Heat(courses["reef"], laps=1, league=i, seed=5)
        h.me.skill = 0.5
        while h.time < 150 and len(h.finished) < 3:
            h.step(DT)
        out.append(h.finished[0].finished)
    assert out[1] < out[0]


def test_a_universe_has_races_and_pays_for_them():
    u = U.Universe(1)
    all_ = [(p, w) for p in u.places.values() for w in u.raceways(p)]
    kinds = {w["kind"] for _, w in all_}
    assert kinds == set(W.KINDS) and len({w["id"] for _, w in all_}) == len(all_)
    p, w = all_[0]
    assert u.raceways(p)[0] == w
    u.you.money = 1000
    assert u.race_league(0) == "" and u.race_league(1) and u.race_league(2)
    assert not u.race_entry(w, 1) and u.race_entry(w, 0) and u.you.money == 500
    assert u.race_done(w, 0, 1, 40.0) == 5000 and u.you.money == 5500
    assert u.race_done(w, None, 0, 39.0) == 0 and u.racing()["best"][w["id"]] == 39.0
    assert u.race_league(1) == ""
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert v.racing()["wins"] == [1, 0, 0] and v.racing()["best"][w["id"]] == 39.0
    u.racing()["on"] = False
    assert not u.raceways(p)


def test_a_place_for_a_course():
    def high(d):
        return 40.0 * math.sin(d[0] * 900) * math.cos(d[2] * 700)

    R, start = 6.0e4, (0.36, 0.48, 0.8)
    d = W.spot({"id": "x"}, start, high, R, 1200.0, 500.0)
    far = math.dist(d, start) * R
    assert 1500 < far < 6500
    axes, low, there = W.ground(d, high, R)
    assert np.allclose(axes.T @ axes, np.eye(3), atol=1e-9) and np.linalg.det(axes) > 0
    assert abs(there(0.0, 0.0)) < 1e-6 and there(1000.0, 0.0) < 80
    assert abs(low - R) < 60


def test_the_looks(courses):
    assert len(looks.JOBS) == W.PAINTS
    for what in (looks.ship, looks.car):
        m = what(4, 0.2)
        a = m.body.arrays()
        assert len(a["idx"]) > 900 and np.isfinite(a["pos"]).all()
    pts, across = looks.shell(courses["reef"])
    assert np.isfinite(pts).all() and pts.shape[:2] == across.shape[:2]
    for k in ("pipe", "circuit"):
        for mid, s in looks.parts(courses[k]):
            assert np.isfinite(s.arrays()["pos"]).all() and np.isfinite(mid).all()
