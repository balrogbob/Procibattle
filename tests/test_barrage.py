"""Ships that fire on the ground you're standing on."""
import math

import pytest

np = pytest.importorskip("numpy")

from procibattle import barrage as B  # noqa: E402
from procibattle import deepspace as ds  # noqa: E402
from procibattle import mechs as M  # noqa: E402
from procibattle import skirmish  # noqa: E402
from test_machines import clear, go, land, seat  # noqa: E402

BIG = dict(id=0, name="Old Reliable", side="you", size="XL")


def test_who_is_over_it():
    u, town, w = land()
    sc = skirmish.Scene(u)
    b = sc.space.bodies[w.body + 1]
    u.ship.kind = "corvette"
    sc.new_ship()
    sc.docked, u.you.place = "", ""
    sc.ship.at, sc.ship.landed = b.above((0.0, 1.0, 0.0), 2.0e5), False
    assert [o["id"] for o in B.over(sc, w.body)] == [0]
    sc.ship.at = b.above((0.0, 1.0, 0.0), 9.0e7)
    assert not B.over(sc, w.body)
    sc.away = True
    for _ in range(50):
        sc.hurt_you(900.0)
    assert sc.hull >= 0.12  # (she pulls out before it's the end of her)


def test_fire_on_a_mark():
    _, _, w = land()
    assert w.call_fire(w.p)  # nobody's up there
    w.overhead = [BIG]
    d = w.put_flat(w.up, 300.0, 0.0)
    m = w.add_mech("tank", "reavers", d)
    assert not w.danger(m.p) and w.call_fire(m.p) == ""
    assert w.call_fire(m.p)  # they're loading
    got = go(w, 14.0)
    kinds = [e[0] for e in got]
    booms = [e for e in got if e[0] == "boom" and e[3] == "orbital"]
    assert kinds.count("salvo") == 1 and len(booms) == B.SHIPS["XL"][0]
    assert all(math.dist(e[1], m.p) < 130 for e in booms)
    assert w.f["health"] == 100 and (m.mode == "down" or m.health < m.most)
    go(w, 10.0)
    assert w.ready_in() == 0.0 and w.call_fire(m.p) == ""


def test_your_own_ship_can_kill_you():
    _, _, w = land()
    w.overhead = [dict(BIG, size="XXL")]
    assert w.danger(w.p)
    got = []
    for _ in range(4):
        w.fired_last.clear()
        w.call_fire(w.p)
        got += go(w, 9.0)
        if any(e[0] == "died" for e in got):
            break
    assert any(e[0] == "died" for e in got)


def test_at_will():
    u, _, w = land()
    w.overhead = [BIG]
    d = w.put_flat(w.up, 260.0, 0.0)
    m = w.add_mech("tank", "reavers", d)
    assert not [e for e in go(w, 1.0) if e[0] == "salvo"]
    w.fire_at_will(True)
    assert u.you.more["at_will"] and [e for e in go(w, 1.0) if e[0] == "salvo"]
    w.fire_at_will(False)
    clear(w)
    del m


def test_a_dome_and_an_uplink():
    u, _, w = land()
    w.overhead = [BIG]
    seat(w, "builder")
    from procibattle.outland import foot
    for kind in ("dome", "uplink"):
        for g, n in M.WORKS[kind][1].items():
            u.you.pack[g] = u.you.pack.get(g, 0) + n
    assert w.raise_work("dome") == ""
    go(w, 52.0)
    clear(w)
    assert w.call_fire(w.p) == ""
    got = go(w, 14.0)
    assert [e for e in got if e[0] == "boom" and e[3] == "dome"]
    assert w.mech["health"] > 0.95 and foot(u)["health"] == 100
    w.works.append(dict(kind="uplink", on=w.key, way=list(w.put_flat(w.up, 40.0, 40.0)), face=list(w.ahead), done=1.0,
                        t=0.0, store={}))
    w.fired_last.clear()
    w.call_fire(ds.mul(w.put_flat(w.up, 400.0, 0.0), w.R))
    assert w.ready_in() == pytest.approx(B.SHIPS["XL"][4] / 2, abs=0.1)


def test_theirs_fire_too():
    _, _, w = land()
    w.overhead = [dict(id=7, name="Gallows Bird", side="reavers", size="L")]
    assert w.call_fire(w.p)
    got = go(w, 60.0)
    assert [e for e in got if e[0] == "salvo" and e[2] == "reavers"]
