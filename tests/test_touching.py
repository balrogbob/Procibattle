"""Hands on people and creatures (procibattle.touching)."""
import math

import pytest

np = pytest.importorskip("numpy")

from procibattle import deepspace as ds, outland as O  # noqa: E402
from procibattle.hifi import habitat, hulls  # noqa: E402
from test_outland import go, land  # noqa: E402
from test_storming import DT, aboard  # noqa: E402

UP = 1.2


def beast(w, size, bold, plan="hopper", far=1.0):
    w.mobs.clear()
    s = O.Species("x", "Hob", plan, 3, size, bold, 1, "temperate", False)
    m = w._beast(s, w.put(w.up, far, 0.0))
    m.mode, m.t, m.lift = "idle", 60.0, 0.0
    return m


def high(w, m):
    return ds.size(m.p) - w.R - w.high(ds.unit(m.p))


def test_small_ones_are_carried_and_thrown():
    _, _, w = land()
    m = beast(w, 0.6, 0.2)
    assert w.touch(m) == "flees" and w.hold(m) == "carry"
    to = ds.add(ds.add(w.p, w.up, UP), w.ahead, 0.5)
    for _ in range(40):
        w.drag(m, to)
        go(w, 0.034)
    assert math.dist(m.p, to) < 1e-6 and m.grip is not None
    health, at = m.health, m.p
    w.let(m, ds.mul(w.ahead, 5.0))
    go(w, 0.1)
    assert m.grip.how == "flies"
    go(w, 1.5)
    assert m.grip is None and abs(high(w, m)) < 0.05 and math.dist(m.p, at) > 1.5
    assert m.mode == "flee" and m.health == health


def test_a_bold_one_bites_and_a_friend_does_not():
    _, _, w = land()
    m = beast(w, 0.6, 0.9, "crawler")
    assert w.touch(m) == "angry"
    m.mode = "idle"
    w.hold(m)
    w.drag(m, m.p)
    out = go(w, 3)
    assert [e for e in out if e[0] == "hurt"] and m.grip is not None
    m = beast(w, 0.6, 0.9, "crawler")
    m.trust = 1
    assert w.touch(m) == "likes"
    w.hold(m)
    w.drag(m, m.p)
    assert not [e for e in go(w, 3) if e[0] == "hurt"]
    w.let(m)
    go(w, 0.5)
    assert m.grip is None and m.mode == "idle"


def test_big_ones_come_slowly_and_get_loose():
    _, _, w = land()
    m = beast(w, 2.4, 0.1, "brute", 2.0)
    assert w.hold(m) == "limb"
    a = m.p
    w.drag(m, ds.add(m.p, w.ahead, 3.0))
    go(w, 1)
    assert 0.2 < math.dist(m.p, a) < 1.2
    out = go(w, 3)
    assert ("loose", m.id) in out and m.grip is None and m.mode == "flee"


def test_somebody_who_shoots_does_not_while_held():
    _, _, w = land()
    w.mobs.clear()
    m = w._mob("raider", w.put(w.up, 1.0, 0.0), 1, 60.0, site="x", look=dict(people="human", role="guard"))
    assert w.touch(m) == "angry" and m.mode == "fight"
    m.wait = 0.0
    assert w.hold(m) == "limb"
    w.drag(m, m.p)
    assert not [e for e in go(w, 2) if e[0] == "shot"]
    assert [e for e in go(w, 4) if e[0] == "shot"] and m.grip is None


def test_nobody_else_s_and_none_that_are_down():
    _, _, w = land()
    m = beast(w, 0.6, 0.2)
    m.whose = 1
    assert w.touch(m) == "" and w.hold(m) == ""
    m.whose, m.mode = -1, "down"
    assert w.touch(m) == "" and w.hold(m) == ""


def test_in_rooms_they_turn_and_come_along():
    d = O.Deck(habitat.make("bar", "league", 1, 0.2).inside(), "league", 3)
    f = next(f for f in d.folk if not f.stays)
    d.folk = [f, next(o for o in d.folk if o.stays)]
    f.path, f.t = [], 50.0
    d.at, d.yaw = f.at, 0.0
    way = next(w for w in ((1, 0), (-1, 0), (0, 1), (0, -1)) if d.inn.floor(f.at[0] + 2 * w[0], f.at[1] + 2 * w[1], 0.4)
               is not None and d.inn.floor(f.at[0] + w[0], f.at[1] + w[1], 0.4) is not None)
    d.at = f.at[0] + way[0], f.at[1] + way[1]
    assert d.touch(f) == "turns"
    for _ in range(40):
        d.step(DT)
    assert abs(math.remainder(f.yaw - math.atan2(*way), 2 * math.pi)) < 0.1
    a = f.at
    assert d.hold(f) == "limb"
    d.drag(f, (a[0] + way[0], f.y, a[1] + way[1]))
    for _ in range(30):
        d.step(DT)
    assert 0.5 < math.dist(a, f.at) < 1.2
    d.let(f)
    assert f.grip is None
    seat = next(f for f in d.folk if f.stays)
    a = seat.at
    d.hold(seat)
    d.drag(seat, (a[0] + 1, seat.y, a[1]))
    for _ in range(170):
        d.step(DT)
    assert seat.at == a and seat.grip is None


def test_a_foe_aboard_gets_loose_and_shoots_again():
    *_, f = aboard({"frigate": habitat.aboard(hulls.make("frigate", "patched", 0, 0.2))})
    foe = f.up("theirs")[0]
    f.folk = [foe]
    f.theirs, f.rest = [], []
    foe.at = f._spot_by(f.at, 1.0)
    assert f.touch(foe) == "angry" and f.hold(foe) == "limb"
    foe.cool, seen = 0.0, []
    f.drag(foe, (foe.at[0], foe.y, foe.at[1]))
    for _ in range(int(1.0 / DT)):
        f.step(DT)
        seen += f.take()
    assert not [e for e in seen if e[0] == "shot"]
    for _ in range(int(5.0 / DT)):
        f.step(DT)
        seen += f.take()
    assert ("loose", foe.id) in seen and [e for e in seen if e[0] == "shot"]


def test_what_is_brought_along_hits_what_your_own_would():
    """Outland.bolt and Melee.bolt: a step at a time, as something that flies comes along."""
    _, _, w = land()
    m = beast(w, 1.2, 0.2, far=6.0)
    a, way, was = w.eye(), ds.unit(ds.sub(ds.add(m.p, w.up, 0.6), w.eye())), m.health

    def flies(who, a, way, step, most, hurt):
        for k in range(int(most / step)):
            d = who.bolt(ds.add(a, way, k * step), way, step, hurt)
            if d is not None:
                return k * step + d
        return None
    d = flies(w, a, way, 0.5, 30.0, 5.0)
    assert 5.0 < d < 7.0 and m.health == pytest.approx(was - 5.0)
    w.mobs.clear()
    down = ds.unit(ds.add(w.ahead, w.up, -1.0))
    d = flies(w, a, down, 0.2, 30.0, 5.0)
    assert d is not None and 1.0 < d < 8.0
    assert flies(w, a, w.up, 0.5, 40.0, 5.0) is None
    m = beast(w, 1.2, 0.2, far=20.0)
    w.heard()
    assert m.mode == "flee"


def test_and_aboard():
    *_, f = aboard({"frigate": habitat.aboard(hulls.make("frigate", "patched", 0, 0.2))})
    foe = f.up("theirs")[0]
    f.folk, f.theirs, f.rest = [foe], [], []
    foe.at, foe.hits, foe.holds = f._spot_by(f.at, 1.0), 2, True
    a = f.eye()
    way = ds.unit((foe.at[0] - a[0], foe.y + 0.95 - a[1], foe.at[1] - a[2]))
    assert f.bolt(a, way, 0.2, 90.0) is None and foe.hits == 2
    assert f.bolt(a, way, 3.0, 90.0) < 2.0 and foe.down >= 0
    assert ("hit", foe.id) in f.take()
    k = 0                                                # (short steps, and a wall's a wall)
    while f.bolt(ds.add(a, way, k * 0.1), way, 0.1, 9.0) is None and k < 900:
        k += 1
    assert 3 < k < 900
