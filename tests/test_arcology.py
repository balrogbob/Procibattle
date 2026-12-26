import json
import math

import pytest

from procibattle import arcology as A
from procibattle import deepspace as ds
from procibattle import homes, skirmish, universe


def begin(seed=2, plans=False):
    u = universe.Universe(seed)
    for s in u.systems:
        s.danger = 0.0
    if plans:
        u.you.more["genome_plans"] = 1
    return u


def station(u, quality=1.0, system=0):
    """One of yours, open."""
    s = u.systems[system]
    p = u._place(s, "site", "Karyon", u._berth_for(s), "you", 0, was="genome", built=0.0)
    if quality < 1:
        p.has["quality"] = quality
    u.raise_site(p, {"construction": 9e9, "manufacture": 9e9, "energy": 9e9}, 1e5)
    assert p.kind == "genome"
    for g in p.room:
        p.stock[g] = p.room[g]
    return p


def raised(u, p, kind, at, turn=0, look=0):
    for g in ("construction", "manufacture", "energy"):
        p.stock[g] = p.room[g]
    assert u.may_raise(p, kind, at, turn) == ""
    m = u.raise_module(p, kind, at, turn, look)
    left = A.MODULES[kind]["time"] / A.quality(p)
    u.step(left * 3 + 5)
    assert u.has_module(p, kind)
    return m


def test_there_is_one_in_every_galaxy():
    for seed in range(5):
        u = universe.Universe(seed)
        got = [q for q in u.strays() if q[0] == A.KIND]
        assert len(got) == 1 and got[0][1] != 0
        assert "station" in u._tell_stray(got[0][4]) and u.karyon() is None
    u.you.more["genome"] = {"on": False}
    assert not u.strays()


def test_found_put_right_and_only_three_quarters():
    u = begin()
    _, system, _, at, i = next(q for q in u.strays() if q[0] == A.KIND)
    u.you.system, u.you.place, u.ship.system, u.ship.place = system, "", system, ""
    sc = skirmish.Scene(u)
    sc.enter(system, at=ds.add(at, (0.0, 900.0, 0.0)))
    sc.trouble = 1e9
    for _ in range(8):
        sc.step(0.1)
    p = u.karyon()
    assert p.kind == "ruin" and p.was == A.KIND and p.system == system and p in sc.near
    assert any(e[0] == "karyon" for e in sc.take()) and sum(m.name == "Warden" for m in sc.movers.values()) == 5
    assert not [q for q in u.strays() if q[0] == A.KIND]
    a = u._new("build", "league", ["constructor"], u.spots(system)[0].id, plan={"home": system})
    for s in u.systems:
        s.owner = "league"
    assert u._next_site(a) is not p  # (nobody else dares touch it)
    c = u._craft("constructor", "league", "Mason")
    c.system, c.place = system, ""
    assert u.salvage(c, p) and p.kind == "site" and p.owner == "you" and p.built == 0.4
    hold = {"construction": 1e5, "manufacture": 1e5, "energy": 1e5}
    u.raise_site(p, hold, 1e5)
    assert 1e5 - hold["construction"] == pytest.approx(0.6 * A.PLAN[0])
    assert p.kind == "genome" and A.quality(p) == 0.75 and p.dock and u.ship_room(p)[0] == 75 + 12
    p.stock.update(p.room)
    assert "patched" in u.may_raise(p, "drive", (0, 0, -2))
    again = universe.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert again.karyon().has == p.has and A.quality(again.karyon()) == 0.75


def test_or_studied_and_then_built_whole():
    u = begin()
    _, system, _, at, _ = next(q for q in u.strays() if q[0] == A.KIND)
    p = u._come_on_it(system, 0, at)
    c = u._craft("constructor", "league", "Mason")
    c.system, c.place = 0, ""
    c.at = u._berth_for(u.systems[0])
    assert "Genome Corp" in u.may_found(c, "genome") and "yard" in u.may_unravel(p)
    yard = next(q for q in u.places.values() if q.kind == "yard")
    yard.owner, yard.slips = "you", []
    yard.stock.update(manufacture=0.0, circuits=0.0)
    assert "short" in u.may_unravel(p, yard)
    yard.room.update(manufacture=2000, circuits=500), yard.stock.update(manufacture=1500, circuits=300)
    was = dict(yard.stock)
    assert u.unravel(p, yard) and p.id not in u.places and u.karyon() is None
    assert was["manufacture"] - yard.stock["manufacture"] == A.STUDY[0]["manufacture"]
    u._slips(yard, 2 * A.STUDY[1])
    assert u.knows_genome() and not yard.slips
    q = u.found(c, "genome")
    assert q is not None and q.was == "genome"
    u.raise_site(q, {"construction": 9e9, "manufacture": 9e9, "energy": 9e9}, 1e5)
    assert A.quality(q) == 1.0 and u.ship_room(q)[0] == 112
    whole = u.to_dict()
    assert universe.Universe.from_dict(whole).places[q.id].kind == "genome"


def test_what_goes_where():
    u = begin()
    p = station(u)
    assert "walk" in u.may_raise(p, "walkway", (5, 0, 0))  # nothing to join on to
    assert "core" in u.may_raise(p, "walkway", (2, 0, 0)) and "ships" in u.may_raise(p, "walkway", (0, 2, 1))
    assert "far out" in u.may_raise(p, "walkway", (40, 0, 0))
    assert u.turns_for(p, "factory", (3, 0, 0)) == [3]  # (its door has to be on the core's side)
    raised(u, p, "walkway", (3, 0, 0))
    assert "something there" in u.may_raise(p, "lounge", (3, 0, 0))
    raised(u, p, "concourse", (4, 0, 0))
    assert u.turns_for(p, "factory", (5, 0, 0)) == [3]
    f = raised(u, p, "factory", (5, 0, 0), 3, 2)
    assert len(A.cells("factory", f.at, f.turn)) == 3 * 3 * 4 and "there" in u.may_raise(p, "hab", (6, 0, 1))
    walk = next(m for m in u.modules(p) if m.kind == "walkway")
    assert "beyond" in u.may_raze(p, walk) and not u.raze(p, walk)
    f = next(m for m in u.modules(p) if m.kind == "factory")
    assert u.raze(p, f) and not u.has_module(p, "factory") and not p.works
    p.stock.update(construction=0.0)
    assert "Short of" in u.may_raise(p, "hab", (4, 0, 1))


def test_up_and_down_by_turbolift():
    u = begin()
    p = station(u)
    raised(u, p, "turbolift", (3, 0, 0))
    assert "walk" in u.may_raise(p, "garden", (4, 1, 0)) and "walk" in u.may_raise(p, "turbolift", (4, 1, 0))
    raised(u, p, "turbolift", (3, 1, 0))
    raised(u, p, "garden", (4, 1, 0))
    raised(u, p, "gallery", (4, 1, -1))
    stops = u.lift_stops(p)
    assert [c for _, c in stops] == [(0, 0, 0), (3, 0, 0), (3, 1, 0)] and "garden" in stops[2][0]
    assert len({n for n, _ in stops}) == 3


def test_what_they_do():
    u = begin()
    p = station(u)
    p.stock["energy"] = p.stock["water"] = 0.0
    p.works = []
    raised(u, p, "concourse", (3, 0, 0))
    raised(u, p, "hab", (4, 0, 0))
    raised(u, p, "solar", (4, 0, -1), 0)
    raised(u, p, "water", (3, 0, 1), 2)
    p.stock["energy"] = p.stock["water"] = 0.0
    money = u.you.money
    u.step(120)
    assert p.stock["energy"] > 8 and p.stock["water"] > 8 and u.you.money > money + 30
    room = p.room["food"]
    raised(u, p, "stores", (4, 0, 1))
    assert p.room["food"] > room and u.ship_room(p)[0] == 152
    raised(u, p, "factory", (5, 0, 1), 3)
    assert len(p.works) == 1 and u.set_lines(p, ["food", "parts"]) and [w[0] for w in p.works] == ["line_food"]
    p.stock.update(p.room), p.stock.update(food=0.0)
    u.step(400)
    assert p.stock["food"] > 0
    assert u.shot_at(p) == 1.0 and u.battery(p) == 1.0


def test_a_yard_and_skunkworks():
    u = begin()
    p = station(u)
    assert not u.is_yard(p) and "yard" in u.may_lay_down(p, "scout")
    raised(u, p, "walkway", (3, 0, 0))
    raised(u, p, "yard", (4, 0, 0), 3)
    p.stock.update(p.room)
    u.you.designs.append(dict(kind="scout", style="league"))
    n = len(u.you.ships)
    assert u.lay_down(p, "scout")
    u.step(200)
    assert len(u.you.ships) == n + 1 and u.you.ships[-1].place == p.id
    assert not u.may_spy(p)
    raised(u, p, "skunkworks", (0, 0, -2), 0)
    a = u._new("fleet", "aumbrel", ["dreadnought", "corvette"], u.spots(0)[0].id)
    a.system = 0
    assert ("dreadnought", "aumbrel", "aumbrel") in u.may_spy(p) and not any(k == "corvette" for k, *_ in u.may_spy(p))
    assert u.spy(p, "dreadnought", "aumbrel") and not u.spy(p, "dreadnought", "aumbrel")
    u._slips(p, 1e5)
    assert u.design("dreadnought", "aumbrel")


def test_ships_in_its_docks():
    u = begin()
    p = station(u)
    for k in ["fighter"] * 10 + ["corvette"] * 5 + ["frigate"]:
        c = u._craft(k, "league", k)
        c.system, c.place = p.system, p.id
    got = u.docks(p)
    assert [z for z, _, _ in got] == ["L"] + ["M"] * 4 + ["S"] * 8 and all(c for *_, c in got)
    assert u.ship_room(p) == (112, 15)
    for (_, a, _), (_, b, _) in zip(got, got[1:]):
        assert math.dist(a, b) > 15


def test_it_defends_itself():
    u = begin()
    p = station(u)
    raised(u, p, "concourse", (3, 0, 0))
    raised(u, p, "turret", (4, 0, 0), 3)
    raised(u, p, "turret", (3, 0, 1), 2)
    raised(u, p, "shield", (3, 0, -1), 0)
    assert u.battery(p) == 3.0 and u.shot_at(p) < 0.6
    u.man(p, next(m for m in u.modules(p) if m.kind == "turret"), True)
    assert u.battery(p) == 4.0
    u.you.system, u.you.place = p.system, ""
    u.ship.system, u.ship.place = p.system, ""
    sc = skirmish.Scene(u)
    sc.enter(p.system, at=ds.add(p.at, (0.0, 3000.0, 0.0)))
    sc.movers.clear()
    m = sc._mover("corvette", "reavers", ds.add(p.at, (0.0, 1500.0, 800.0)), (0, 0, 1), "Rat", mode="fight", quarry=0)
    whole = m.hull + m.shield
    for _ in range(300):
        sc.step(0.05)
        if m.id not in sc.movers:
            break
    assert m.id not in sc.movers or m.hull + m.shield < whole


def test_barracks_see_boarders_off():
    u = begin()
    p = station(u)
    raised(u, p, "barracks", (3, 0, 0))
    u.step(A.DRILL * 30)
    assert 19 < p.has["guard"] <= 20 and u.gunners(p) >= 20
    u._taken_back(p, "league")
    assert p.owner == "you" and p.has["guard"] < 19
    p.has["guard"] = 0
    u._taken_back(p, "league")
    assert p.owner == "league"


def test_the_whole_station_leaves():
    u = begin(1)
    p = station(u)
    to = u.system.gates[0]
    assert "drive" in u.may_leap(p, to)
    raised(u, p, "drive", (0, 0, -2), 0)
    p.stock["energy"] = 0.0
    u.systems[to].owner, u.systems[to].seen = "", True
    assert "energy" in u.may_leap(p, to)
    p.stock["energy"] = p.room["energy"]
    c = u._craft("fighter", "league", "Wasp")
    c.system, c.place = p.system, p.id
    old = u.systems[0]
    u.you.place, u.ship.place, u.ship.system = p.id, p.id, 0
    sc = skirmish.Scene(u)
    assert sc.docked == p.id and u.leap(p, to) and "already" in u.may_leap(p, to)
    for _ in range(int(A.SPOOL / 0.1) + 30):
        sc.step(0.1)
    assert p.system == to and p.id in u.systems[to].places and p.id not in old.places
    assert u.you.system == to and sc.docked == p.id and c.system == to and u.ship.system == to
    assert ("leapt", p.id, to, True) in sc.take()
    sc.leave()
    assert ds.size(sc.rel(p.at)) < 2000
    new = u._place(old, "outpost", "Next", (0.0, 0.0, 9e7), "you", 0)
    assert len(set(old.places)) == len(old.places) and u.places[new.id] is new and new is not p


def test_somebody_elses():
    plan = {"systems": [{"stations": [{"name": "Helix", "kind": "genome", "world": 0, "makes": []}]}, {}],
            "links": [[0, 1]]}
    u = universe.Universe(3, plan=plan)
    p = next(q for q in u.places.values() if q.name == "Helix")
    some = u.modules(p)
    assert len(A.reached(some)) == len(some) and p.works and p.market and u.battery(p) > 1
    taken = [c for m in some for c in A.cells(m.kind, m.at, m.turn)]
    assert len(taken) == len(set(taken)) and not any(A._barred(c) for c in taken)
    u.step(600)
    sc = skirmish.Scene(u)
    sc.leave()


def test_a_home():
    rooms = [(0.0, 0.0, 8.0, 6.0), (8.4, 0.0, 12.0, 6.0)]
    h, door = homes.new(), [(4.0, 0.0, 1.0)]
    assert homes.settle(h, rooms, door) and not homes.settle(h, rooms, door)
    assert len(h["things"]) >= 6 and homes.worth(h) > 2000
    for i, (k, x, z, t, _) in enumerate(h["things"]):
        assert homes.fits(h, rooms, k, (x, z), t, door, i) == ""
    assert "door" in homes.fits(h, rooms, "statue", (4.0, 0.5), 0, door)
    assert "room" in homes.fits(h, rooms, "sofa", (8.2, 3.0), 0)
    x, z, t = homes.snap("picture", rooms, (0.7, 3.0), 0)
    assert t == 90.0 and x < 0.1 and homes.put(h, rooms, "picture", (x, z), t)
    n = len(h["things"])
    i = homes.at(h, (x, z))
    assert h["things"][i][0] == "picture" and homes.take(h, i) == "picture" and len(h["things"]) == n - 1
    s = next(i for i, e in enumerate(h["things"]) if e[0] == "sofa")
    assert not homes.move(h, rooms, s, (90, 90), 0)
    assert len(homes.blocks(h)) < n and any(w == "sit" for w, *_ in homes.seats(h))
    assert json.loads(json.dumps(h)) == h


# --- how it looks (needs numpy)
ALL = [["turbolift", 3, 0, 0], ["concourse", 4, 0, 0], ["mall", 5, 0, 0], ["hab", 6, 0, 0], ["garden", 4, 0, 1],
       ["lounge", 5, 0, 1], ["clinic", -3, 0, 0], ["gallery", -4, 0, 0], ["stores", 4, 0, -1], ["barracks", 5, 0, -1],
       ["walkway", 0, 0, -2], ["walkway", 0, 0, -3], ["shield", 1, 0, -3, 3], ["skunkworks", 0, 0, -4],
       ["turbolift", 3, 1, 0],
       ["walkway", 4, 1, 0], ["turret", 5, 1, 0, 3], ["water", -4, 0, 1, 2]]


def rows():
    return [A.Module(*r).row() for r in ALL]


def test_modules_look_as_big_as_they_are():
    H = pytest.importorskip("procibattle.hifi.arcology")
    import numpy as np
    for kind, m in A.MODULES.items():
        for look in range(3 if kind == "factory" else 1):
            s = H.module(kind, look, 0, 0.2)
            lo, hi = s.body.bounds()
            c = [A.middle_of(q) for q in A.cells(kind, (0, 0, 0))]
            far = np.min(c, 0) - 36, np.max(c, 0) + 36
            assert (lo + (0, -A.DROP, 0) > far[0]).all() and (hi + (0, -A.DROP, 0) < far[1]).all(), (kind, lo, hi)
            assert 1000 < len(s.body) < 60000 and hi[2] < 21.5
    assert H.module("factory", 1) is not H.module("factory", 2)


def test_every_deck_can_be_walked():
    H = pytest.importorskip("procibattle.hifi.arcology")
    assert len(A.reached([A.Module(*r) for r in rows()])) == len(ALL)
    home = homes.new()
    a = H.deck(1, 0.2, 0, rows(), home)
    for r in a.rooms:
        way = a.way((0.0, -5.0), r.middle)
        assert way, r.name
        assert r.kind == "garden" or a.where(*way[-1]) is r
    # on foot, half a metre at a time, to where one's served
    line = [(0, -10)]
    seen = set(line)
    for x, z in line:
        for q in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if q not in seen and a.floor(q[0] / 2, q[1] / 2, 0.3) is not None:
                seen.add(q)
                line.append(q)
    for s in a.spots:
        if s.what:
            assert any(math.dist((x / 2, z / 2), (s.at[0], s.at[2])) < 3.0 for x, z in seen), (s.what, s.room)
    assert {"lift", "goods", "bar", "healing", "arms", "shield", "skunkworks", "water"} <= {s.what for s in a.spots}
    b = H.deck(1, 0.2, 1, rows(), home)
    assert {r.kind for r in b.rooms} == {"lift", "corridor", "control"} and not any(r.kind == "bay" for r in b.rooms)
    kinds = [w for w, *_ in H.joints(rows())]
    assert kinds.count("cap") > 10 and kinds.count("neck") > 10 and len(H.joints([])) == 3


def test_the_apartment():
    H = pytest.importorskip("procibattle.hifi.arcology")
    rooms, clear = H.home_rooms(), H.home_clear()
    h = homes.new()
    assert homes.settle(h, rooms, clear) and len(h["things"]) >= 7
    inn = H.deck(1, 0.2, 0, (), h)
    assert [r.name for r in inn.rooms if r.kind == "home"] == ["home", "home bedroom", "home bathroom"]
    doors = [d for d in inn.doors if any(r.startswith("home") for r in d["rooms"])]
    for d in doors:
        m = (d["lo"] + d["hi"]) / 2
        p = (d["at"], m) if d["axis"] == "z" else (m, d["at"])
        assert any(math.dist(p, c[:2]) < 0.8 for c in clear), p


def test_furniture_is_the_size_it_says():
    F = pytest.importorskip("procibattle.hifi.furnish")
    for kind, (name, price, w, d, h, group, use) in homes.CATALOGUE.items():
        lo, hi = F.make(kind).bounds()
        slack = 0.45 if group == "Plants" else 0.12
        assert max(hi[0], -lo[0]) < w / 2 + slack and max(hi[2], -lo[2]) < d / 2 + slack, kind
        assert -0.03 < lo[1] and h * 0.35 < hi[1] < h + 0.6 and price > 0 and group in homes.GROUPS, kind
