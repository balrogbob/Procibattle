"""Asteroids dug into: one skin whatever's been done to it, ore that adds up, and what's kept of it."""
import json
import math

import numpy as np
import pytest

from procibattle import bailing, convoy, deepspace as ds, rockwork as R, skirmish as K, universe as U
from procibattle.hifi import surfaces


def bored(size=150, deep=14, seed=12345):
    """A rock with a tunnel into it: (its Work, which way, how far out it starts, what came out)."""
    w = R.Work(seed, size, "copper", {"copper": 1.0, "ice": 0.5})
    way = np.array((0.3, 0.8, 0.5)) / np.linalg.norm((0.3, 0.8, 0.5))
    out, got = w._out(way), {}
    for i in range(deep):
        for g, n in (w.dig(way * (out - i * 0.7), 1.3) or {}).items():
            got[g] = got.get(g, 0.0) + n
    return w, way, out, got


def triangles(w):
    a = [w.skin()] + [w.arrays(k) for k in sorted(w.stale | set(w.grids))]
    return np.concatenate([x["pos"][x["idx"]] for x in a if len(x["idx"])]).astype(float)


def first(v, at, way):
    """How far the first triangle is, some way; and whether it's seen from its front."""
    e1, e2 = v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]
    h = np.cross(way, e2)
    a = (e1 * h).sum(1)
    ok = np.abs(a) > 1e-12
    f = np.where(ok, 1 / np.where(ok, a, 1), 0)
    s = at - v[:, 0]
    u = f * (s * h).sum(1)
    q = np.cross(s, e1)
    t, k = f * (e2 * q).sum(1), f * (q @ way)
    hit = ok & (u >= -1e-6) & (k >= -1e-6) & (u + k <= 1 + 1e-6) & (t > 1e-4)
    if not hit.any():
        return None, None
    i = np.where(hit)[0][t[hit].argmin()]
    return t[i], float(np.cross(e1[i], e2[i]) @ way) < 0


@pytest.mark.parametrize("size", (40, 150, 600))
def test_its_skin_has_no_holes(size):
    w, way, out, _ = bored(size)
    v, rng = triangles(w), np.random.default_rng(1)
    side = np.linalg.norm(w._quad[w.hidden] - way * out, axis=1).max() + 2
    for _ in range(150):                                 # from outside, all about where it's been dug
        at = way * out + rng.normal(size=3) * side * 0.5
        d = at / np.linalg.norm(at)
        t, front = first(v, d * size * 1.2, -d)
        assert t is not None and front
    middle = way * (out - 5.0)                           # and from inside the tunnel
    assert w.face(middle)[0] > 0.5
    for _ in range(150):
        d = rng.normal(size=3)
        d /= np.linalg.norm(d)
        t, front = first(v, middle, d)
        if t is None:
            assert d @ way > 0.5                         # (out of the way in)
        else:
            assert front


def test_a_grid_is_its_own_face_where_nobody_has_dug():
    w, way, _, _ = bored()
    a = w.skin()
    p = a["pos"][a["mat"][:, 0] == surfaces.INDEX["rock"]]   # (and not the crystals that stand on it)
    assert np.abs(w.whole(p)).max() < 1e-3
    assert w.whole([(0.0, 0.0, 0.01)])[0] < 0 < w.whole([way * 200.0])[0]
    a = np.concatenate([w.arrays(k)["pos"] for k in w.grids])
    assert np.abs(w.face(a)).max() < 0.35


def test_lodes_hold_what_the_rock_did():
    w = R.Work(7, 200.0, "copper", {"copper": 1.0, "nickel": 1.0})
    assert sum(k.whole for k in w.lodes) == pytest.approx(R.tonnes(200.0))
    assert w.lodes == R.Work(7, 200.0, "copper", {"copper": 1.0, "nickel": 1.0}).lodes
    k = w.lodes[0]
    got = w.dig(k.at, k.r * 0.8)
    assert got[k.good] > 1.0 and k.left == pytest.approx(k.whole - got[k.good])
    assert w.dig(k.at, k.r * 0.5) is None                # (there's nothing there any more)


def test_a_room_is_cut_square():
    w = R.Work(3, 120.0)
    q = ds.qabout((0.0, 1.0, 0.0), 0.5)
    got = w.dig((0, 0, 0), 0, box=((5.0, 2.0, 4.0), q))
    assert sum(got.values()) > 0
    for x, inside in (((4.8, 0, 0), True), ((5.3, 0, 0), False), ((0, 1.8, 3.8), True), ((0, 2.3, 0), False)):
        assert (w.face([ds.qturn(q, x)])[0] > 0) == inside


def test_what_is_kept_brings_it_back():
    w, *_ = bored()
    b = R.Work(12345, 150, "copper", {"copper": 1.0, "ice": 0.5}, kept=json.loads(json.dumps(w.save())))
    for k in w.grids:
        assert np.array_equal(w.arrays(k)["pos"], b.arrays(k)["pos"])
    assert [k.left for k in b.lodes] == pytest.approx([k.left for k in w.lodes], abs=0.01)


def belt(seed=4):
    """You, by a middling rock of a belt."""
    u = U.Universe(seed)
    for s in u.systems:
        s.danger = 0
    p = next(p for p in u.places.values() if p.kind == "belt" and p.body < 0)
    u.you.system = p.system
    sc = K.Scene(u)
    sc.leave()
    sc.ship.at, sc.ship.vel = p.at, (0.0, 0.0, 0.0)
    for _ in range(70):
        sc.step(1 / 60, thrust=(0, 0, 0), turn=(0, 0, 0))
    k = min((k for k in sc.rocks if 60 < k.size < 250), key=lambda k: ds.size(sc.rel(k.at)))
    way = ds.unit(sc.rel(k.at))
    sc.ship.at = sc.space.move(k.at, ds.mul(way, -k.size - 60.0))
    sc.ship.vel, sc.ship.q = (0.0, 0.0, 0.0), ds.facing(way, (0.0, 1.0, 0.1))
    sc.step(1 / 60)
    return u, sc, k


def fly(sc, seconds, **hands):
    out = []
    for _ in range(int(seconds * 30)):
        sc.ship.vel = (0.0, 0.0, 0.0)
        sc.step(1 / 30, **hands)
        out += sc.events
        sc.events = []
    return out


def test_scanned_dug_and_kept():
    u, sc, k = belt()
    assert not sc.rock_known(k)
    assert any(e[0] == "lodes" and e[1] is k for e in fly(sc, 4, scan=True)) and sc.rock_known(k)
    o = sc.works[k.key].lodes[0]
    a, left = sc.turned(k), k.left
    got = sc.dig_rock(k, o.at, 1.5)
    assert got[o.good] > 0 and k.left == pytest.approx(left - got[o.good])
    fly(sc, 3)
    assert sc.turned(k) == a and any(x is k for x in sc.rocks)   # (it's the same one, and stands still)
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    s2 = K.Scene(v)
    s2.leave()
    s2.ship.at = sc.ship.at
    for _ in range(70):
        s2.step(1 / 60)
    k2 = next(x for x in s2.rocks if x.key == k.key)
    assert k2.left == pytest.approx(k.left, abs=0.01) and s2.turned(k2) == pytest.approx(a)
    assert s2.work_on(k2).face([o.at])[0] > 0.5


def test_it_turns_slowly_till_then():
    u, sc, k = belt()
    a = sc.turned(k)
    fly(sc, 4)
    b = sc.turned(k)
    assert 0 < 2 * math.acos(min(1.0, abs(sum(x * y for x, y in zip(a, b))))) * k.size * 0.6 < 4 * R.CREEP * 1.1


def test_shots_and_beams_leave_their_marks():
    u, sc, k = belt()
    sc.ship.at = sc.space.move(sc.ship.at, ds.mul(sc.ship.ahead, 30.0))
    fly(sc, 2, fire=True)
    w = sc.works[k.key]
    n = len(w.digs)
    assert n and w.scars == n
    u.ship.cargo.clear()
    fly(sc, 4, beam=True)
    assert len(w.digs) > n and sum(o.left for o in w.lodes) == pytest.approx(k.left, rel=1e-3)
    assert k.left < R.tonnes(k.size) and u.ship.load > 0


def test_an_empty_rock_stays_if_it_was_worked_on():
    u, sc, k = belt()
    sc.dig_rock(k, sc.lodes_of(k)[0].at, 1.0)
    sc.mined[k.key] = 1e6
    fly(sc, 2)
    assert any(x is k for x in sc.rocks)


def test_a_suit_goes_along_with_a_rock():
    u, sc, k = belt()
    assert sc.may_walk() == "" and sc.walk_out()
    w = sc.work_on(k)
    at = ds.mul((0.0, 1.0, 0.0), w._out((0.0, 1.0, 0.0)) + 1.0)
    sc.strolls(k, at, (0.0, 0.0, 0.0), sc.ship.q)
    fly(sc, 1)
    assert sc.hull == 1.0 and ds.size(ds.sub(sc.in_rock(k, (0.0, 0.0, 0.0)), at)) < 1e-3
    assert bailing.AIR > sc.air


def test_friends_hear_of_it():
    assert "dig" in convoy.HEARD
    u, sc, k = belt()
    sc._told_dig(list(k.key), 0.3, [1.0, 2.0, 3.0, 1.0])
    assert sc.works[k.key].face([(1.0, 2.0, 3.0)])[0] > 0.5
    sc._told_dig(["nowhere", 1, 2, 3, 4], 0.3, [1.0, 2.0, 3.0, 1.0])
