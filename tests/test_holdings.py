"""All that's yours at once: the overview, orders from afar, pods, and satellites, mines and platforms."""
import json
import math

import pytest

from procibattle import crew, deepspace as ds, founding as F, holdings as H, skirmish as K, universe as U
from test_fleets import fly, foe, of, space


def hand(i, job="pilot", level=1):
    return crew.Hand(i, f"H{i}", job, level)


def far(u, n=2):
    """A system some gates off, and a harbour in it."""
    for s in u.systems:
        way = u.route(u.you.system, s.id)
        docks = [p for p in u.spots(s.id) if p.dock and not u.hostile("you", p.owner)]
        if way and len(way) == n + 1 and docks:
            s.seen = True
            return s, docks[0]
    raise AssertionError("nowhere")


def yours(u, kind="yard", system=None):
    s = u.systems[u.you.system if system is None else system]
    p = u._site(s, kind, "you", u._berth_for(s), "Mine")
    u._opens(p)
    return p


def wait(u, t, until=None):
    for _ in range(int(t / 2)):
        u.step(2.0)
        if until and until():
            return True
    return until is None


def flat(some, deep=0):
    for o in some:
        yield deep, o
        yield from flat(o.under, deep + 1)


def test_the_tree():
    u, sc, (a, b, c, d) = space("frigate", "fighter", "carrier", "interceptor")
    for o in (a, b):
        u.put(o, 1)
    d.aboard, d.order = c.id, "stay"
    p = yours(u)
    e = U.Craft(950, "freighter", "league", "Load", 3, "", base=p.id)
    u.you.ships.append(e)
    tree = {o.it.name: (n, [q.it.name for q in o.under]) for n, o in flat(u.holdings())}
    assert tree["S0"] == (0, ["S1"]) and tree["S2"][1] == ["S3"] and tree["Mine"] == (0, ["Load"])
    names = [o.it.name for _, o in flat(u.holdings(kind="work"))]
    assert "Mine" in names and "Load" in names and "S0" not in names  # (what she's under comes too)
    assert not next(o for _, o in flat(u.holdings(kind="work")) if o.it.name == "Mine").hit
    assert [o.it.name for _, o in flat(u.holdings(text="s1")) if o.hit] == ["S1"]
    assert all(o.system == 3 for _, o in flat(u.holdings(system=3)) if o.hit)
    assert [o.it.name for _, o in flat(u.holdings(kind="stations"))] == ["Mine"]
    for s in ("name", "class", "far", "hull", "doing"):
        assert len(list(flat(u.holdings(sort=s)))) == len(tree)
    assert u.doing(d) == "Aboard the S2" and u.doing(a) == "With you" and u.doing(u.ship) == "You fly her"


def test_orders_from_afar():
    u, sc, (a, b) = space("freighter", "frigate", pilot=1)
    s, p = far(u)
    assert u.send(a, p.id, "trade") and a.order == "go" and p.name in u.doing(a)
    assert not u.send(b, "nowhere") and not u.send(b, p.id, "dance")
    assert u.send(b, p.id, "patrol")
    assert wait(u, 3000, lambda: a.order == "trade" and b.order == "patrol")
    assert u.agents[b.agent].plan["home"] == s.id == u.system_of(b)
    assert u.order(b, "follow") and u.doing(b).startswith("Coming to you")
    assert u.system_of(b) == s.id
    assert wait(u, 3000, lambda: not b.agent)
    assert b.system == u.you.system and b in u.followers()
    fly(sc, 3)
    assert of(sc, b) is not None


def test_what_she_does_then():
    u, sc, (a,) = space("freighter")
    a.habit = "trade"
    p = next(p for p in u.spots() if p.dock and not u.hostile("you", p.owner))
    u.agents.clear()
    assert u.order(a, "stay")
    u.recall(a)
    a.place = p.id
    assert u.settle(a) and a.order == "trade" and a.agent
    y = yours(u)
    u.you.more["habit"] = "mine"
    y.slips.append(["build", "miner", "league", 5.0])
    u._slips(y, 10.0)
    new = u.you.ships[-1]
    assert (new.kind, new.base, new.order) == ("miner", y.id, "mine")


def test_people_go_by_pod():
    u, sc, (a, b) = space("frigate", "corvette")
    s, p = far(u)
    b.system, b.place, b.order = s.id, p.id, "stay"
    a.crew = [hand(i, j) for i, j in enumerate(("pilot", "engineer", "marine", "marine"), 1)]
    assert u.transfer(a.crew[:3], a, b) == 3 and len(a.crew) == 1 and not b.crew
    assert len(u.coming(b)) == 3 and u.payroll() > 0
    u2 = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    long = u.pod_time(u.you.system, s.id)
    wait(u, long + 12)
    assert [h.id for h in b.crew] == [1, 2, 3] and not u.coming()
    wait(u2, long + 12)
    assert len(u2.craft(b.id).crew) == 3
    y = yours(u)  # and to a station
    assert u.transfer(b.crew, b, y) == 3
    wait(u, long + 12)
    assert len(u.posted(y)) == 3 and u.staff(y, "engineer") == 1
    assert u.transfer(u.posted(y)[:1], y, b) == 1 and len(u.posted(y)) == 2
    u._gone(b)  # she's lost while they're on their way
    wait(u, long + 12)
    assert not u.coming() and sum(len(q["crew"]) for q in u.you.more["adrift"]) == 1


def test_no_more_than_there_are_beds_for():
    u, sc, (a, b) = space("frigate", "fighter")
    a.crew = [hand(i) for i in range(1, 9)]
    n = u.beds(b)
    assert u.transfer(list(a.crew), a, b) == n and len(a.crew) == 8 - n and u.beds(b) == 0
    assert u.transfer(list(a.crew), a, b) == 0


def test_hired_by_pod():
    u, sc, (a,) = space("frigate")
    s, p = far(u)
    p.known = True
    u.you.money = 1e6
    some = u.recruits(p)
    assert p in u.agencies() and some
    h = some[0]
    assert u.hire_from(p, h, a) and u.you.money == 1e6 - h.fee and not any(o.id == h.id for o in u.recruits(p))
    assert not u.hire_from(p, h, a)
    wait(u, 60)
    assert [o.name for o in a.crew] == [h.name]
    u.you.money = 0
    assert not u.hire_from(p, u.recruits(p)[0], a)


def test_you_go_too():
    u, sc, (a, b) = space("frigate", "freighter", flown="corvette")
    s, p = far(u)
    old = u.ship
    old.habit = "stay"
    b.system, b.place, b.order = s.id, p.id, "stay"
    assert u.may_change(old) and sc.may_leave() == ""
    t = u.time
    long = sc.change(b)
    assert long > 20 and u.time - t >= long - 1
    assert u.ship is b and u.you.system == s.id and sc.docked == p.id and old.agent and a.agent
    assert ("changed", b.name, long) in sc.events
    fly(sc, 1)
    sc.leave()
    fly(sc, 1)


def test_not_out_of_a_fighter_but_from_a_harbour():
    u, sc, (a,) = space("frigate", flown="scout")
    assert "pod" in u.may_change(a) and sc.change(a) is None
    p = next(p for p in u.spots() if p.dock and not u.hostile("you", p.owner))
    u.docked(p.id)
    sc.enter(u.you.system)
    a.place, a.system = "", u.you.system
    assert u.may_change(a) == "" and sc.change(a) is not None and u.ship is a


def test_from_one_to_another_out_here():
    u, sc, (a,) = space("frigate")
    old, at = u.ship, of(sc, a).ship.at
    old.habit = "follow"
    assert sc.change(a) is not None
    assert u.ship is a and math.dist(sc.ship.at, at) < 5e4 and sc.ship.kind == "frigate"
    assert old in u.followers()
    fly(sc, 3)
    assert of(sc, old) is not None


def test_commissioned():
    u, sc, (c,) = space("constructor")
    u.you.money = 5e6
    u.system.owner = ""
    s, q = far(u, 1)
    s.owner = "league"
    u.you.likes["league"] = 0.5
    assert u.may_commission("platform", s.id) == "Beside what?"
    p = u.commission("satellite", s.id, q.id)
    assert p.was == "satellite" and c.builds == p.id and c.order == "build"
    p2 = u.commission("mines", s.id, q.id)
    assert c.builds == p.id and u.next_work(U.Craft(1, "constructor", "league", "", s.id)) is p2
    assert H.BESIDE * 0.9 < math.dist(p.at, q.at) < 4 * H.BESIDE + u.reach_of(q) * 2
    assert wait(u, 6000, lambda: p.kind == "satellite" and p2.kind == "mines")
    wait(u, 200)
    assert not c.builds and c.order == "stay"
    assert u.watched(s.id) and all(o.known for o in u.spots(s.id))
    assert [o.it for _, o in flat(u.holdings(kind="outworks")) if o.hit] == sorted((p, p2), key=lambda e: e.name)
    assert not p.dock and U.Universe.from_dict(json.loads(json.dumps(u.to_dict()))).places[p.id].kind == "satellite"


def test_a_station_ordered_from_afar():
    u, sc, _ = space()
    s, q = far(u, 1)
    assert "construction ship" in u.may_commission("outpost", s.id)
    u.you.ships.append(U.Craft(77, "constructor", "league", "C", u.you.system, "", at=sc.ship.at))
    s.owner = ""
    p = u.commission("factory", s.id, makes=["food"])
    assert p is not None and [w[0] for w in p.works] == ["line_food"]
    assert u.call_off(p) and p.kind == "ruin" and not u.craft(77).builds


def test_lines():
    u, sc, _ = space()
    p = yours(u, "factory")
    assert u.set_lines(p, ["food", "energy"]) and [w[0] for w in p.works] == ["line_food", "line_energy"]
    p.works[0][1] = 9.0
    assert u.set_lines(p, ["energy", "food"]) and p.works[1][1] == 9.0
    assert not u.set_lines(p, []) and not u.set_lines(p, ["gravel"])


@pytest.mark.parametrize("kind", ["platform", "mines"])
def test_they_guard_what_they_are_beside(kind):
    u, sc, _ = space()
    s, q = far(u, 1)
    p = u._site(s, kind, "you", u.beside(q), "Guard")
    p.has = {"by": q.id}
    u._opens(p)
    u.agents.clear()
    a = u._new("mark", "reavers", ["fighter"], q.id, name="Rogue")
    a.plan["until"] = 1e9
    wait(u, 900, lambda: a.id not in u.agents)
    assert a.id not in u.agents and p.hull > 0


def test_a_platform_fires_and_mines_go_off():
    u, sc, _ = space()
    for kind in ("platform", "mines"):
        p = u._site(u.system, kind, "you", sc.space.move(sc.ship.at, (0, 0, 9000.0)), kind)
        u._opens(p)
        sc._late = 9.0
        m = foe(sc, "fighter", (0, 0, 9000.0 if kind == "mines" else 6000.0))
        m.ship.at = sc.space.move(p.at, (sc.mines_of(p)[0] if kind == "mines" else (0, 0, -3000.0)))
        m.last = sc.rel(m.ship.at)
        out = fly(sc, 20, lambda: m.id not in sc.movers)
        assert m.id not in sc.movers or m.hull < m.spec["hull"], kind
        assert any(e[0] == ("fire" if kind == "platform" else "hit") for e in out)
        sc.movers.pop(m.id, None)
        if kind == "mines":
            assert p.hull < 1.0 and len(sc.mines_of(p)) < H.MINES
        p.kind, p.was = "ruin", kind


def test_marines_hold_a_station():
    u, sc, _ = space()
    p = yours(u, "outpost")
    u.you.more["posted"] = {p.id: [vars(hand(i, "marine")) for i in range(1, 4)]}
    u._taken_back(p, "league")
    assert p.owner == "you" and len(u.posted(p)) == 2


def test_everything_has_its_supplies():
    assert set(F.needs("platform")) == {"construction", "manufacture", "energy"}
    assert isinstance(sc_kinds(), set)


def sc_kinds():
    return {k for k in H.WAR if k in ds.CLASSES} - set(K.PORTS)
