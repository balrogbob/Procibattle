"""Bases on asteroids: where there's air in them, the rock that makes room, what's kept, and what friends are told."""
import json
import math

import numpy as np
import pytest

from procibattle import bailing, deepspace as ds, hideout as H, rockwork, skirmish as K

from test_rockwork import belt


def run(air, seconds, *open_):
    lost = False
    for _ in range(int(seconds * 20)):
        lost |= air.step(0.05, open_)
    return lost


def house():
    b = H.first()
    b.chamber((-6, 0, 0), (6, 3, 5), "hull", "inside")
    b.hatch((-3, 0.2, 0), (1.2, 2.1, 0.3), "inside", "black", turn=90)
    b.hatch((0, 0.2, 2.42), (1.2, 2.1, 0.25), "inside", "black")
    return b


def test_air_is_kept_and_lost():
    b = house()
    a = H.Air(b)
    room, lock, other = (a.room(p) for p in ((0, 1, 0), (4.7, 1, 0), (-6, 1, 0)))
    assert len({room, lock, other, a.OUT}) == 4 and a.room((0, 1, 4)) == a.OUT
    assert a.doors[1, 0] == (lock, room) and a.doors[1, 1] == (lock, a.OUT)
    assert set(a.doors[3, 0]) == {room, other} and set(a.doors[4, 0]) == {room, a.OUT}
    assert not run(a, 1) and a.full == [1.0] * 3
    assert run(a, 3, (1, 1)) and a.full[lock] < 0.05 and a.full[room] == 1.0
    run(a, 0.2, (1, 0))                                  # (let in from the room: some of the room's goes in)
    assert 0.3 < a.full[lock] and a.full[room] < 1.0
    run(a, 8)
    assert a.full == [1.0] * 3
    assert run(a, 4, (4, 0), (3, 0)) and a.full[room] < 0.05 and a.full[other] < 0.05 and a.full[lock] == 1.0


def test_a_hole_lets_it_out():
    b = H.first()
    a = H.Air(b)
    b.box((0, 1, 2.4), (1, 1, 1), how="cut")
    run(a, 3)
    assert a.at((0, 1, 0)) < 0.05 and a.at((4.7, 1, 0)) == 1.0
    b = H.first()
    b.box((0, 1, 0), (1, 1, 1), how="cut")               # (that's only in the room)
    assert not run(H.Air(b), 2)


def test_a_house_door_keeps_no_air():
    b = house()
    b.door((0, 0.2, -2.42), (0.9, 2.1, 0.25), "oak", "white")
    assert run(H.Air(b), 2)
    b = house()
    b.wall((0, 0.2, 0), (5, 2.4, 0.2), "plaster")        # (and one that's between two rooms of a house in there)
    b.door((0, 0.2, 0), (0.9, 2.1, 0.25), "oak", "white")
    assert not run(H.Air(b), 2)


def test_a_hangar_lets_the_air_out_and_a_window_does_not():
    b = house()
    b.porthole((0, 1, 2.42), (1.2, 1.2, 0.3), "hull", "inside")
    assert not run(H.Air(b), 2)
    b.hangar((0, 0.2, -2.42), (3, 2.3, 0.4), "hull", "inside")
    air = H.Air(b)
    i = len(b.steps) - 1
    assert (i, 0) in air.doors and not air.step(0.1) and air.step(0.1, [(i, 0)])
    b.hangar((0, 0.2, -2.42), (3, 2.3, 0.4), "hull", "inside", kind="shielded")
    assert (i + 1, 0) not in H.Air(b).doors


def test_rooms_that_meet_have_the_same_air():
    b = H.plot()
    b.chamber((0, 0, 0), (6, 3, 5), "hull", "inside")
    b.corridor((6, 0, 0), (6.2, 2.8, 2.4), "hull", "inside")
    b.shaft((-1, 2.8, 0), (1.2, 3.4, 1.2), "hull", "black")
    a = H.Air(b)
    of, out = a.together()
    assert len(set(of)) == 1 and out not in of
    assert a.kind((-1, 4.5, 0)) == "shaft" and a.kind((6, 1, 0)) == "corridor" and a.kind((0, 9, 0)) == ""


def test_the_rock_makes_room():
    u, sc, k = belt()
    w = sc.work_on(k)
    way = ds.unit((0.3, 0.8, 0.5))
    at = ds.mul(way, w._out(way) - 8.0)
    assert sc.may_found(k) and sc.found_base(k, at, (1.0, 0.0, 0.0, 0.0)) is None      # (nothing to build it of)
    q = ds.facing((0.5, 0.0, -0.3), way)
    b = sc.found_base(k, at, q, "den", free=True)
    b.building.chamber((0, 0, 0), (6, 3, 5), "hull", "inside", turn=20)
    assert sc.base_on(k) is b and sc.may_found(k) == "There's one on it"
    got = sc.base_done(k)
    assert got[""] > 0 and w.at(np.array([b.out((0, 1.5, 0))]))[0] > 0.5
    m = b.building.steps[0].matrix
    for x, z in ((2.9, 2.4), (-2.9, 2.4), (2.9, -2.4), (-2.9, -2.4)):
        for y in (0.1, 2.9):
            assert w.at(np.array([b.out((m @ (x, y, z, 1))[:3])]))[0] > 0
    n = len(w.digs)
    sc.base_done(k)
    assert len(w.digs) == n                              # (once is enough)
    d = json.loads(json.dumps(u.you.more["rocks"]))
    u.you.more["rocks"] = d
    u.you.at = sc.ship.at
    sc2 = K.Scene(u)
    sc2.near, sc2.ship.at = sc.near, sc.ship.at
    sc2._belts()
    k2 = next(r for r in sc2.rocks if r.key == k.key)
    b2 = sc2.base_on(k2)
    assert b2.name == "den" and len(b2.building.steps) == 1 and math.dist(b2.at, at) < 1e-9
    assert sc2.bases()[0][1:] == ("den", "") and math.dist(sc2.bases()[0][0], k.at) < 1e-6
    assert b2.far(b.out((0, 1, 0))) == 0.0 and 3.5 < b2.far(b.out((0, 1, 7))) < 5.0


def test_it_costs_supplies():
    u, sc, k = belt()
    old = u.ship
    old.cargo["construction"] = 8.0
    sc.ship.vel = (0.0, 0.0, 0.0)
    if not sc.walk_out():
        pytest.skip(sc.may_walk())
    assert sc.may_found(k) == "" and sc.found_base(k, (0, 0, 40), (1, 0, 0, 0)) is not None
    assert old.cargo["construction"] == pytest.approx(8.0 - H.COST)


def test_you_breathe_in_there():
    u, sc, k = belt()
    sc.ship.vel = (0.0, 0.0, 0.0)
    if not sc.walk_out():
        pytest.skip(sc.may_walk())
    u.you.more["air"] = 100.0
    sc.indoors = True
    for _ in range(40):
        sc.step(0.05)
    assert sc.air > 130
    sc.indoors, was = False, sc.air
    for _ in range(40):
        sc.step(0.05)
    assert sc.air == pytest.approx(was - 2.0, abs=0.1) and sc.air < bailing.AIR


def test_friends_see_it():
    from test_convoy import Net
    net = Net(2)
    a, b = net.fly()
    p = next(p for p in net.us[0].places.values() if p.kind == "belt" and p.body < 0)
    for u, sc in zip(net.us, (a, b)):
        u.you.system = p.system
        sc.enter(p.system, p.at)
        sc._belts()
    net.run(1.0)
    k = next(k for k in a.rocks if 60 < k.size < 250)
    way = ds.unit((0.3, 0.8, 0.5))
    a.dig_rock(k, ds.mul(way, a.work_on(k)._out(way)), 2.0)
    q = a.found_base(k, ds.mul(way, 20.0), (1.0, 0.0, 0.0, 0.0), "den", free=True)
    q.building.chamber((0, 0, 0), (6, 3, 5), "hull", "inside")
    a.base_done(k)
    net.run(1.0)
    theirs = next(r for r in b.rocks if r.key == k.key)
    w = b.base_on(theirs)
    assert w.name == "den" and w.by == "P0" and len(w.building.steps) == 1
    assert b.work_on(theirs).digs == a.works[k.key].digs
    assert b.rock_kept(theirs)["turn"] == a.rock_kept(k)["turn"]
    # and somebody who comes later is told
    net.us[1].you.more["rocks"].clear()
    net.scs[1]._bases.clear()
    net.scs[1].works.clear()
    net.cs[0].friends[1].rocks = None
    net.run(4.0)
    name = rockwork.name_of(k.key)
    got = net.us[1].you.more["rocks"][name]
    assert got["digs"] == a.rock_kept(k)["digs"] and got["base"]["name"] == "den"
    bad = json.loads(json.dumps(a.rock_kept(k)["base"]))
    head = {**{n: v for n, v in bad.items() if n != "of"}, "of": {"joinery": 1, "name": "x", "colours": [["a", 9999]]}}
    net.cs[1].hear(0, ["base", p.system, list(k.key), 0.1, 0, 1, head, [["box"]]])
    assert net.us[1].you.more["rocks"][name]["base"]["name"] == "den"
