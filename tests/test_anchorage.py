"""Asteroid stations: where one can stand, what joins on to it, how it's built, docked at and lost."""
import json
import math

import numpy as np
import pytest

from procibattle import anchorage as A, deepspace as ds, founding, skirmish as K, universe as U

from test_rockwork import belt


def based(seed=4, least=60.0, name="den"):
    """You, by a rock with a base of yours dug into it, and a place on its face that a neck can stand on."""
    u, sc, k = belt(seed)
    k = max(sc.rocks, key=lambda r: r.size) if least > 100 else k
    w = sc.work_on(k)
    way = ds.unit((0.3, 0.8, 0.5))
    at = ds.mul(way, w._out(way) - 8.0)
    b = sc.found_base(k, at, ds.facing((0.5, 0.0, -0.3), way), name, free=True)
    b.building.chamber((0, 0, 0), (6, 3, 5), "hull", "inside")
    b.building.airlock((5.0, 0, 0), (3, 2.6, 2.6), "hull", "inside")
    sc.base_done(k)
    return u, sc, k


def stands(sc, k, kind="dock"):
    """A place where a dock can be put."""
    w, r = sc.work_on(k), np.random.default_rng(2)
    for v in [(0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), *r.normal(size=(60, 3))]:
        v = ds.unit(tuple(map(float, v)))
        foot = ds.mul(v, w._out(v))
        if not sc.may_anchor(k, kind, foot):
            return foot
    raise AssertionError(sc.may_anchor(k, kind, foot))


def opened(kind="dock", least=60.0):
    u, sc, k = based(least=least)
    u.ship.cargo = {"construction": 9000.0, "manufacture": 9000.0, "energy": 9000.0}
    p = sc.anchor(k, kind, stands(sc, k, kind))
    while p.kind == "site":
        assert u.raise_part(p, [u.ship.cargo], 5.0)
    u.ship.cargo = {}
    return u, sc, k, p


def test_where_one_stands():
    u, sc, k = belt()
    assert sc.may_anchor(k) == "That takes a base on the rock" and sc.anchor(k, "dock", (0, 30, 0)) is None
    u, sc, k = based()
    assert "Too near" in sc.may_anchor(k, "dock", sc.base_on(k).at)
    assert sc.may_anchor(k, "factory") and "small" in sc.may_anchor(k, "capital") or k.size >= 120
    foot = stands(sc, k)
    p = sc.anchor(k, "dock", foot)
    assert p.kind == "site" and p.was == A.KIND and A.is_one(p) and not p.dock and p.name == "Den Station"
    assert sc.station_on(k) is p and "a station on it" in sc.may_anchor(k, "dock", foot)
    # the rock's all below it, and its neck comes down where the foot is
    rock = sc.work_on(k).P.reshape(-1, 3)
    t = sc.rock_turned(k)
    own = np.array([sc.inside(p, sc.space.move(k.at, ds.qturn(t, tuple(map(float, v))))) for v in rock[::97]])
    assert own[:, 1].max() < A.LOW
    down = sc.inside(p, sc.space.move(k.at, ds.qturn(t, foot)))
    assert down == pytest.approx((0.0, -A.neck(p), 0.0), abs=0.05)
    # and it goes round with it no more
    was = sc.turned(p), sc.rock_turned(k)
    u.time += 500.0
    assert (sc.turned(p), sc.rock_turned(k)) == was


def test_it_is_built_bit_by_bit():
    u, sc, k = based()
    p = sc.anchor(k, "dock", stands(sc, k))
    need = u.cost_of_part("dock")
    hold = {"construction": need["construction"] / 2, "manufacture": 999.0, "energy": 999.0}
    for _ in range(200):
        u.raise_part(p, [hold], 5.0)
    assert p.kind == "site" and p.built == pytest.approx(0.5, abs=0.01) and "construction" not in hold
    assert not u.raise_part(p, [hold], 5.0)
    assert u.lacks(p, hold)["construction"] == pytest.approx(need["construction"] / 2, rel=0.03)
    hold["construction"] = 999.0
    while p.kind == "site":
        assert u.raise_site(p, hold, 5.0)
    assert p.kind == A.KIND and p.dock and p.market and p.hull == 1.0 and p in u.anchorages()
    assert 999.0 - hold["construction"] == pytest.approx(need["construction"] / 2, rel=0.03)
    # what your ships there have is taken by itself
    assert u.join(p, "stores", (0, "fore"))
    u.ship.cargo = {"construction": 500.0, "manufacture": 500.0, "energy": 50.0}
    u.you.at = sc.ship.at
    assert not u.part_lacks(p)
    for _ in range(40):
        u._anchorages_step(5.0)
    assert A.count(p, "stores") == 1 and u.ship.cargo["construction"] < 500.0


def test_parts_join_on():
    u, sc, k, p = opened()
    big = dict(p.room)
    for n in (1, 2):
        slot = u.free_slots(p, "factory")[0]
        assert u.may_join(p, "factory", slot) == "" and u.join(p, "factory", slot)
        assert u.may_join(p, "stores", slot)             # (that's taken)
        hold = {g: 999.0 for g in ("construction", "manufacture", "energy")}
        while u.raise_part(p, [hold], 5.0):
            pass
        assert u.most_lines(p) == 2 * n == len([w for w in p.works if w[0].startswith("line_")])
    assert u.set_lines(p, ["food", "parts", "energy"]) and [w[0] for w in p.works][:3] == [
        "line_food", "line_parts", "line_energy"]
    for kind in ("yard", "solar", "turret", "quarters", "refinery", "stores", "capital"):
        for slot in u.free_slots(p, kind)[:1]:
            assert u.join(p, kind, slot)
            p.has["parts"] = [r[:3] + [1.0] for r in p.has["parts"]]
    u._stores(p)
    some = A.parts_of(p)
    assert {"yard", "stores", "turret"} <= {q.kind for q in some} and p.room["food"] > big["food"]
    for i, a in enumerate(some):
        assert a.box[0][1] >= A.LOW - 1
        for b in some[i + 1:]:
            assert A._apart(a.box, b.box), (a, b)
    for q in some:
        if q.kind in A.FIRST:                            # (the arms stay where ships can come to them)
            assert abs(q.turn[0][0]) == 1.0
    assert u.is_yard(p)
    u.you.designs.append({"kind": "scout", "style": "league"})
    for g in ("construction", "manufacture", "energy"):
        p.stock[g] = p.room[g]
    assert u.may_lay_down(p, "scout") == "" and u.lay_down(p, "scout")
    last = len(some) - 1
    assert u.may_part(p, 0) == "The station hangs on it" and u.may_part(p, 1)
    assert u.part_with(p, last) and len(A.parts_of(p)) == last
    json.dumps(p.has)


@pytest.mark.parametrize("ship,side", [("scout", (0.4, 0.5, 0.8)), ("freighter", (0.1, -1.0, 0.2)),
                                       ("frigate", (-0.9, -0.3, -0.4)), ("frigate", (0.1, 1.0, 0.1))])
def test_ships_come_alongside(ship, side):
    u, sc, k, p = opened()
    if ship != u.ship.kind:
        c = u._craft(ship, "league", "Burr")
        c.system = p.system
        u.you.ship = c.id
        sc.new_ship()
    u.hostile = lambda *a: False
    sc.ship.at, sc.ship.vel = sc.spot(p, ds.mul(ds.unit(side), 2500.0)), (0.0, 0.0, 0.0)
    sc.auto = ("dock", p.id)
    worst, rock = 9e9, sc.work_on(k)
    for _ in range(20 * 240):
        sc.step(0.05)
        at = ds.qback(sc.rock_turned(k), sc.space.look(k.at, sc.ship.at))
        worst = min(worst, float(rock.face([at])[0]))
        if sc.docked:
            break
    assert sc.docked == p.id and u.you.place == p.id and worst > 3.0, (worst, sc.inside(p), sc.auto)
    x, y, z = sc.inside(p)
    long = sc.ship.spec["long"]
    assert abs(x) == pytest.approx(A.ARMS["dock"] + long * 0.25 + 6.0, abs=0.5) and abs(y) < 0.5
    assert p.market
    sc.leave(led=True)
    for _ in range(20 * 60):
        sc.step(0.05)
        if sc.tow is None:
            break
    assert sc.tow is None and not sc.docked


def test_what_each_dock_takes():
    u, sc, k, p = opened()
    assert A.dock_for(p, "L").kind == "dock" and A.dock_for(p, "XL") is None
    p.has["parts"].append(["capital", 0, "fore", 1.0])
    assert A.dock_for(p, "XL").kind == "capital" and A.dock_for(p, "S").kind == "dock"
    assert A.shape_of(p, "XXL")["arms"] == A.ARMS["capital"]
    p.has["parts"].pop()
    c = u._craft("cruiser", "league", "Burr")
    c.system, u.you.ship = p.system, c.id
    sc.new_ship()
    assert not sc.ask(p) and sc.asked != p.id


def test_down_to_the_rock_and_back():
    u, sc, k, p = opened()
    mine = u.ship.id
    sc._arrive(p)
    sc.near = [q for q in sc.near if q.id != p.id] + [p]
    assert sc.may_step_off() == "" and sc.step_off()
    assert sc.suited and not sc.docked and sc.walked is not None
    at = ds.qback(sc.rock_turned(k), sc.space.look(k.at, sc.ship.at))
    b = sc.base_on(k)
    assert b.far(at) < 12.0 and sc.work_on(k).face([at])[0] > 0.5
    assert sc.ask(p)
    for _ in range(20):
        sc.step(0.05)
    assert sc.docked == p.id and u.ship.id == mine and not sc.suited


def test_it_falls_and_is_built_up_again():
    u, sc, k, p = opened()
    u.join(p, "stores", u.free_slots(p, "stores")[0])
    assert u.ruin(p) and p.kind == "ruin" and p.was == A.KIND
    u._clear(p, "you")
    assert p.kind == "site" and len(A.parts_of(p)) == 1 and A.parts_of(p)[0].built == founding.REUSED
    hold = {g: 999.0 for g in ("construction", "manufacture", "energy")}
    while p.kind == "site":
        assert u.raise_site(p, hold, 5.0)
    assert p.dock


def test_it_is_kept():
    u, sc, k, p = opened()
    u.join(p, "turret", u.free_slots(p, "turret")[0])
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    q = v.places[p.id]
    assert q.kind == A.KIND and q.has == p.has and math.dist(q.at, p.at) < 1e-6
    K.Scene(v)


def test_somebody_elses():
    """Whoever has one: nothing in it is only yours."""
    u, sc, k, p = opened()
    o = u.found_on(p.system, ds.add(p.at, (9000.0, 0.0, 0.0)), (1.0, 0.0, 0.0, 0.0), "capital", 120, ("x", 0, 0, 0, 1),
                   owner="reavers", name="Gall", built=1.0)
    o.has["parts"] += [["factory", 0, "fore", 1.0], ["yard", 0, "aft", 0.0]]
    for g in o.room:
        o.stock[g] = o.room[g]
    for _ in range(200):
        u._anchorages_step(5.0)
    assert o.dock and A.count(o, "factory") == 1 and A.count(o, "yard") <= 1 and u.may_join(o, "solar", (1, "roof"))


def test_friends_have_it_too():
    from test_convoy import Net
    net = Net(2)
    net.fly()
    u, v = net.us
    p = u.found_on(u.you.system, (0.0, 9e6, 0.0), (1.0, 0.0, 0.0, 0.0), "dock", 100, ("x", 0, 0, 0, 1), built=1.0)
    net.run(3.0)
    assert v.places[p.id].kind == A.KIND and v.places[p.id].has["neck"] == 100
    assert u.join(p, "stores", (0, "fore"))
    net.run(3.0)
    assert len(A.parts_of(v.places[p.id])) == 2
    assert v.join(v.places[p.id], "solar", (0, "aft"))
    net.run(3.0)
    assert len(A.parts_of(u.places[p.id])) == 3


def test_up_from_the_rock_to_where_the_ship_was_left():
    u, sc, k, p = opened()
    assert sc.left_at() is None
    sc._arrive(p)
    assert sc.step_off() and sc.suited and sc.left_at() is p and sc.back_up(p)
    assert sc.docked == p.id and not sc.suited and sc.left_at() is None


@pytest.mark.parametrize("style", ["league", "grown", "cut", "patched"])
def test_what_it_looks_like(style):
    from procibattle.hifi import anchors
    for kind, q in A.PARTS.items():
        s = anchors.make(kind, style, 1, 0.5)
        lo, hi = (np.asarray(v, float) for v in s.body.bounds()[:2])
        z = (-q["long"] / 2, q["long"] / 2) if kind in A.FIRST else (0.0, q["long"])
        wide = max(q["half"], A.ARMS.get(kind, 0.0) + 3.0)
        assert (lo > np.array((-wide, q["low"], z[0])) - 1.5).all() and \
            (hi < np.array((wide, q["high"], z[1])) + 1.5).all(), (kind, lo, hi)
    few, most = (len(anchors.site("factory", style, 0, n).arrays()["idx"]) for n in (1, 4))
    assert 0 < few < most
    inn = anchors.deck(style, 1, ("factory", "stores", "yard"))
    names = {r.name for r in inn.rooms}
    assert {"hall", "factory", "stores", "yard"} <= names and "turret" not in names
    for gate in anchors.GATES:
        assert inn.floor(*gate, 0.3) is not None
        for r in inn.rooms:
            at = next((x, z) for x in np.linspace(r.x0 + 0.6, r.x1 - 0.6, 7)
                      for z in np.linspace(r.z0 + 0.6, r.z1 - 0.6, 7)
                      if inn.floor(x, z, 0.3) is not None)
            assert inn.way(gate, at), (gate, r.name)
