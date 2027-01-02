"""Bases at sea: floating, hanging at a depth and on the sea floor; pylons, hangars under water, decks, and friends."""
import json
import math

import pytest

from procibattle import deepspace as ds, hideout as H, perching as P, seaholds as Z, skirmish as K
from procibattle.universe import Universe

from test_perching import run


def at_sea(kind="fighter", high=60.0, floor=-180.0, seed=4):
    """You, level, over (or in) a sea that's so deep: (u, scene)."""
    u = Universe(seed=seed)
    s, i = next((s.id, i) for s in u.systems for i, b in enumerate(s.bodies) if b["kind"] in ("ocean", "terran"))
    sc = K.Scene(u)
    u.you.system = s
    u.you.place = ""
    sc.docked = ""
    sc.enter(s, at=(0.0, 0.0, 9e7))
    c = u._craft(kind, "human", "Trial")
    c.cargo["construction"] = 20.0
    u.you.ship = c.id
    sc.new_ship()
    b = sc.space.bodies[i + 1]
    bed = floor if callable(floor) else lambda way: floor
    sc.ground = lambda body, way: (bed(way), way, 0.0)
    sc.ship.at = b.above(b.outside((0.3, 0.2, 0.9)), high)
    sc.ship.vel = (0.0, 0.0, 0.0)
    sc.ship.sense()
    sc.ship.q = ds.facing(ds.unit(ds.cross(sc.ship.n, (0.0, 1.0, 0.0))), sc.ship.n)
    u.system.danger = 0
    sc.step(1 / 60)
    sc.take()
    return u, sc


def here(sc, k):
    return sc.in_rock(k, (0.0, 0.0, 0.0))


@pytest.mark.parametrize("kind, high", (("floating", 40.0), ("deep", -70.0), ("floor", -70.0)))
def test_begun(kind, high):
    u, sc = at_sea(high=high)
    assert sc.may_moor(kind) == ""
    k = sc.moor(kind)
    b = sc.base_on(k)
    assert b.building.steps and b.building.name and sc.moorings == [k]
    assert u.ship.cargo["construction"] == 20.0 - H.COST
    lo, hi = b.building.bounds
    if kind == "floating":
        assert k.high == 0 and lo[1] < 0 < hi[1] and not k.legs
    elif kind == "deep":
        assert k.high == pytest.approx(high, abs=1) and not k.legs and not k.held
    else:
        assert k.high == -180 + Z.LEG and len(k.legs) >= 4
        assert all(low == pytest.approx(-Z.LEG) and low < top <= 0.5 for _, _, low, top in k.legs)
    assert len(b.air.rooms) >= 1 and not b.air.step(1.0, ()) and min(b.air.full) == 1.0
    assert sc.may_moor(kind).startswith("There's one near")
    assert ds.size(sc.rel(k.at)) > sc.ship.spec["long"]


def test_why_not():
    u, sc = at_sea(high=900.0)
    assert "Lower" in sc.may_moor()
    u, sc = at_sea(floor=-4.0)
    assert "shallow" in sc.may_moor()
    u, sc = at_sea(floor=-20.0)
    assert sc.may_moor() == "" and "shallow" in sc.may_moor("deep") and "shallow" in sc.may_moor("floor")
    u, sc = at_sea(floor=30.0)
    assert "no sea" in sc.may_moor()
    u, sc = at_sea(floor=lambda way: -150.0 + 60.0 * math.sin(way[0] * 2e5))
    assert "rough" in sc.may_moor("floor")
    u.ship.cargo.clear()
    assert "construction" in sc.may_moor() and sc.moor() is None


def test_it_goes_round_with_its_planet():
    u, sc = at_sea(high=30.0)
    k = sc.moor()
    was, chart, q = here(sc, k), k.at, sc.ship.q
    run(sc, 20)
    assert ds.size(ds.sub(k.at, chart)) > 0.01
    assert here(sc, k) == pytest.approx(was, abs=0.5)
    assert abs(sum(a * b for a, b in zip(q, sc.ship.q))) > 0.999
    assert ds.qturn(k.q, (0.0, 1.0, 0.0)) == pytest.approx(sc.ship.n, abs=1e-3)


@pytest.mark.parametrize("kind", ("interceptor", "fighter", "courier", "corvette"))
def test_a_ship_lands_on_the_deck(kind):
    u, sc = at_sea(kind, high=50.0)
    k = sc.moor()
    assert sc.may_alight() == ("", k) and sc.alight()
    b, hi = sc.base_on(k), float(sc.base_on(k).building.bounds[1][1])
    low = 1e9
    for _ in range(60 * 90):
        sc.step(1 / 60)
        p = here(sc, k)
        if b.building.ray(p, (0.0, -1.0, 0.0), 300.0) is None:
            low = min(low, p[1])
        if sc.perched is not None:
            break
    assert sc.perched is k and low > P._tall(sc.ship)
    assert here(sc, k)[1] == pytest.approx(Z.DECK + P._tall(sc.ship), abs=0.1) and hi > Z.DECK
    assert ds.dot(sc.ship.top, sc.ship.n) > 0.999 and not sc.ship.deep
    at = here(sc, k)
    run(sc, 5)
    assert here(sc, k) == pytest.approx(at, abs=0.01) and sc.perched is k
    run(sc, 2, thrust=(0.0, 1.0, 0.0))
    assert sc.perched is None and here(sc, k)[1] > at[1] + 2


def test_flown_down_by_hand():
    u, sc = at_sea(high=40.0)
    k = sc.moor()
    q = k.q
    sc.ship.at = sc.space.move(k.at, ds.qturn(q, (0.0, 20.0, 0.0)))
    assert run(sc, 60, lambda: sc.perched is not None, thrust=(0.0, -0.03, 0.0))
    assert here(sc, k)[1] == pytest.approx(Z.DECK + P._tall(sc.ship), abs=0.1)
    hull = sc.hull
    assert hull == 1.0


def test_it_is_hard():
    """Flown against its cabin, a ship's thrown back; so she is by a pylon."""
    u, sc = at_sea(high=40.0)
    k = sc.moor()
    assert sc.hold(k)
    x, z, low, top = k.legs[0]
    for to, high in (((0.0, 4.5, -18.0), 4.5), ((x, -30.0, z), -30.0)):
        sc.ship.at = sc.space.move(k.at, ds.qturn(k.q, (to[0] + 60.0, high, to[2])))
        sc.ship.q = ds.facing(ds.qturn(k.q, (-1.0, 0.0, 0.0)), sc.ship.n)
        sc.ship.vel = ds.qturn(k.q, (-30.0, 0.0, 0.0))
        near = 1e9
        for _ in range(60 * 6):
            sc.step(1 / 60, thrust=(0.0, 0.0, 0.1))
            near = min(near, here(sc, k)[0] - to[0])
        assert 0 < near < 30, (to, near)


@pytest.mark.parametrize("kind, where", (("interceptor", "deep"), ("fighter", "floor"), ("corvette", "deep")))
def test_in_and_out_of_a_hangar_under_water(kind, where):
    u, sc = at_sea(kind, high=-90.0)
    sc.moor(where)
    k, = sc.moorings
    assert sc.ship.deep > 80 and not sc.dry
    why, plan = sc.may_house()
    assert why == "" and plan is not None
    assert sc.house(plan)
    sc.take()
    assert run(sc, 150, lambda: sc.housed is not None)
    assert sc.dry and sc.ship.deep == 0.0 and sc.hull == 1.0
    assert not [e for e in sc.take() if e[0] in ("splash", "surfaced", "bump")]
    assert sc.may_walk() == ""
    assert sc.unhouse() == ""
    assert run(sc, 150, lambda: sc.setting is None)
    run(sc, 1)
    assert sc.ship.deep > 50 and not sc.dry and sc.hull == 1.0
    assert not [e for e in sc.take() if e[0] in ("splash", "surfaced", "bump")]


def test_a_dive():
    u, sc = at_sea(high=-60.0)
    k = sc.moor("deep")
    assert sc.may_walk() == "" and sc.walk_out()
    m, at = sc.walked, sc.ship.height
    was = m.ship.height
    run(sc, 4)
    assert sc.suited and sc.ship.height == pytest.approx(at, abs=2.0) and sc.ship.deep > 50 and not sc.ship.landed
    assert m.ship.height == pytest.approx(was, abs=0.1)              # (she waits where she was, under water)
    air = sc.air
    run(sc, 2)
    assert sc.air < air
    sc.indoors = True
    run(sc, 1)
    assert sc.ship.deep == 0.0 and sc.air > air - 3
    sc.indoors = False
    run(sc, 3, thrust=(0.0, -1.0, 0.0))
    assert sc.ship.height < at - 2
    assert sc.walk_in() and not sc.suited and k in sc.moorings


def test_the_floor_is_as_far_as_a_diver_goes():
    u, sc = at_sea(high=-172.0)
    assert sc.walk_out()
    run(sc, 20, thrust=(0.0, -1.0, 0.0))
    assert sc.ship.height == pytest.approx(-179.0, abs=0.5) and sc.suited and not sc.ship.landed


def test_out_on_the_deck():
    u, sc = at_sea(high=40.0)
    sc.moor()
    assert sc.may_walk() != ""                                       # (not from forty metres up)
    sc.alight()
    assert run(sc, 90, lambda: sc.perched is not None)
    assert sc.may_walk() == "" and sc.walk_out()
    assert sc.breathes()


def test_pylons():
    u, sc = at_sea(high=40.0, floor=-250.0)
    k = sc.moor()
    assert sc.may_hold(k) == "" and sc.hold(k) and k.held
    assert len(k.legs) >= 4 and all(low == pytest.approx(-250.0) and top > low for _, _, low, top in k.legs)
    assert sc.may_hold(k) and u.ship.cargo["construction"] == 20.0 - H.COST - Z.HOLDS
    assert sc.hold(k, False) and not k.held and not k.legs
    u, sc = at_sea(high=40.0, floor=-900.0)
    assert "reach" in sc.may_hold(sc.moor())


def test_up_and_down():
    u, sc = at_sea(high=-60.0)
    k = sc.moor("deep")
    low, top = sc.depths(k)
    assert -180 < low < k.high < top < 0
    assert sc.may_sink(k, top + 20) and not sc.sink(k, low - 20)
    sc.house()
    assert run(sc, 150, lambda: sc.housed is not None)
    was = here(sc, k)
    assert sc.sink(k, k.high - 9.0)
    assert sc.may_hold(k) == "It's on its way"
    at = k.high
    assert run(sc, 12, lambda: not k.moves)
    assert k.high == pytest.approx(at - 9.0) and here(sc, k) == pytest.approx(was, abs=0.05)
    assert ("sunk", sc.base_on(k).name) in sc.take()
    assert sc.hold(k) and "pylons" in sc.may_sink(k)


def test_water_comes_in():
    u, sc = at_sea(high=-60.0)
    b = sc.base_on(sc.moor("deep"))
    i = next(i for i, s in enumerate(b.building.steps) if s.name == "airlock")
    lock = b.air.room(tuple((b.building.steps[i].matrix @ (0, 1, 0, 1))[:3]))
    outer = next(g for g in (0, 1) if b.air.OUT in b.air.doors[i, g])
    for _ in range(60):
        b.air.step(1 / 30, {(i, outer)})
    assert b.air.full[lock] < 0.05 and max(b.air.full) == 1.0
    for _ in range(300):
        b.air.step(1 / 30, ())
    assert min(b.air.full) > 0.95


def test_kept():
    u, sc = at_sea(high=-60.0)
    k = sc.moor("deep")
    sc.house()
    assert run(sc, 150, lambda: sc.housed is not None)
    sc.hold(k)
    again = Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    sd = K.Scene(again)
    sd.ground = sc.ground
    run(sd, 0.2)
    j, = sd.moorings
    assert j.key == k.key and j.high == k.high and len(j.legs) == len(k.legs)
    assert sd.housed is not None and sd.dry
    assert [n for _, n, _ in sd.bases()] == [sc.base_on(k).name]
    assert ds.size(sd.rel(sd.bases()[0][0])) < 30


def test_friends_hear_of_it():
    class Line(list):
        def put(self, *m):
            self.append(json.loads(json.dumps(m)))

    u, sc = at_sea(high=30.0)
    line = Line()
    k = sc.moor()
    sc.hold(k)
    was, u.shared = u.shared, line
    sc.send_base(k.key)
    sc.tell_rocks()
    u.shared = was
    assert len(line) >= 2 and len(line[0][1]) == 5
    v, sd = at_sea(high=30.0)
    for m in line:
        sd.hear_base(m[1], *m[2:], by="Ash")
    j, = sd.moorings
    assert sd.base_on(j).by == "Ash" and j.held and len(j.legs) == len(k.legs)
    assert sd.space.look(j.at, k.at) == pytest.approx((0, 0, 0), abs=60)
    assert "yours" in sd.may_hold(j) and sd.sink(j, -30.0) is False
    head = dict(line[0][5], sea=dict(line[0][5]["sea"], high=float("nan")))
    with pytest.raises(ValueError):
        sd.hear_base(line[0][1], *line[0][2:5], head, line[0][6], by="Ash")
