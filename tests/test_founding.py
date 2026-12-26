"""Building stations and ships, and stations destroyed and built up again."""
import json

import pytest

from procibattle import deepspace as ds, founding as F, skirmish, universe as U
from test_fleets import fly, space


def builder(kind="constructor", load=1.0, what="outpost"):
    u, sc, _ = space(flown=kind)
    u.system.owner = ""
    u.ship.cargo = {g: n * load for g, n in F.needs(what).items()}
    if u.ship.drones:
        u.ship.drones = {}
    return u, sc


def test_a_station_of_your_own():
    u, sc = builder()
    assert sc.may_build("outpost") == ""
    p = sc.build("outpost", "Lantern Rest")
    assert (p.kind, p.was, p.owner, p.name) == ("site", "outpost", "you", "Lantern Rest") and not p.dock
    assert sc.build("port") is None and "Too near" in sc.may_build("port")
    fly(sc, 60)
    assert 0.3 < p.built < 0.5 and sc.building == "on"
    now = u.ship.cargo["construction"]
    assert now == pytest.approx(240 * (1 - p.built), abs=1)
    u2 = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert u2.places[p.id].built == p.built and u2.ship.builds == p.id
    fly(sc, 110)
    assert p.kind == "outpost" and p.dock and p.market and not u.ship.builds and p.owner == "you"
    assert ("built", p.name, p.id) in sc.take() or u.you.tally["built"] == 1
    assert sum(p.stock.values()) < 0.2 * sum(p.room.values())  # (what's in it you bring)
    assert u.regard(p.owner) == 1.0 and len(u.works_for_sale(p)) > 3


def test_it_stops_when_something_runs_out():
    u, sc = builder(load=0.5)
    p = sc.build("outpost")
    fly(sc, 130)
    assert sc.building == "short" and p.built == pytest.approx(0.5, abs=0.02)
    assert u.lacks(p, u.ship.cargo)["construction"] == pytest.approx(120, abs=5)
    u.ship.cargo = F.needs("outpost")
    fly(sc, 90)
    assert p.kind == "outpost"


def test_where_and_who():
    u, sc = builder()
    assert u.may_found(u.ship, "palace", sc.ship.at) == "Nobody knows how"
    u.system.owner = "engine"
    u.you.likes["engine"] = 0.0
    assert "strangers" in sc.may_build("port")
    u.you.likes["engine"] = 0.2
    assert sc.may_build("port") == ""
    b = u.system.bodies[0]
    assert "Too low" in u.may_found(u.ship, "port", b["at"])
    u.ship.kind = "frigate"
    assert "construction ship" in sc.may_build("port")


def test_factories_make_what_you_say():
    u, sc = builder(what="factory")
    p = sc.build("factory", makes=["food", "energy"])
    u.raise_site(p, u.ship.cargo, 1e4)
    assert p.kind == "factory" and [w[0] for w in p.works] == ["line_food", "line_energy"]
    p.stock.update({g: p.room[g] for g in p.wants})
    money = u.you.money
    u._make(600.0)
    assert p.stock["food"] > 0 and u.you.money == money


def test_shot_to_pieces_and_built_up_again():
    u, sc, _ = space(flown="dreadnought")
    p = next(p for p in u.spots() if p.dock)
    owner, kind = p.owner, p.kind
    u.agents = {a.id: a for a in u.agents.values() if a.job != "build"}  # (nobody else is to see to it)
    j = u.add_job("Go there", "", "deliver", ("visit", p.id), 100)
    sc.ship.at = sc.out(p, 3000.0)
    sc.ship.sense()
    sc.near = [p]
    m = sc.besiege(p)
    m.angry, sc.low = True, True
    sc.hurt(m, 1e9)
    assert p.dock and m.hull > 0  # (she's to be taken)
    sc.low = False
    sc.hurt(m, 1e9)
    assert p.kind == "ruin" and p.was == kind and not p.market and m.id not in sc.movers
    assert ("ruined", p.name, p.id) in sc.events and sc.pods and j not in u.you.jobs
    assert u.you.likes[owner] < -0.3
    skirmish.p_reach(p)
    fly(sc, 5)
    u.ship.kind, u.ship.cargo = "constructor", F.needs(kind)
    assert sc.ruin_near() is p and sc.rebuild(p) and p.owner == "you"
    while p.kind == "site":
        assert u.raise_site(p, u.ship.cargo, 50.0)
    assert p.kind == kind and u.ship.cargo["construction"] == pytest.approx(F.PLANS[kind][0] * F.REUSED, rel=0.02)


def test_peoples_build_them_up_again():
    u = U.Universe(3)
    assert {a.faction for a in u.agents.values() if a.job == "build"} == set(u.capital)
    s = next(s for s in u.systems if s.owner and s.id and s.id not in u.capital.values()
             and sum(p.dock for p in u.spots(s.id)) > 1)
    p = next(p for p in u.spots(s.id) if p.dock)
    owner = p.owner
    u.politics = False
    u.ruin(p)
    assert p.kind == "ruin" and any("destroyed" in t for _, t in u.news)
    for _ in range(60):
        u.step(60)
        if p.dock:
            break
    assert p.dock and p.owner == owner and p.market
    for a in [a for a in u.agents.values() if a.job == "build" and a.faction == owner]:
        u.lost(a)
    for _ in range(40):
        u.step(30)
    assert any(a.job == "build" and a.faction == owner for a in u.agents.values())


def test_they_build_in_what_they_have_taken():
    u = U.Universe(5)
    s = next(s for s in u.systems if s.owner and s.id not in u.capital.values())
    for p in [p for p in u.spots(s.id) if p.dock][1:]:
        p.kind = "belt"
        p.room = {}
    s.taken = True
    a = next(a for a in u.agents.values() if a.job == "build" and a.faction == s.owner)
    for q in u.agents.values():
        q.plan.pop("site", None)
    got = next((q for q in (u._next_site(a) for _ in range(60)) if q is not None), None)
    assert got is not None and got.kind == "site" and got.owner == s.owner


def test_yours_sees_to_it_herself():
    u, sc, (c,) = space("constructor")
    u.system.owner = ""
    u.you.money = 5e6
    p = sc.build("outpost")
    assert c.builds == p.id and c.order == "build" and c.agent
    for _ in range(120):
        u.step(30)
        if p.dock:
            break
    assert p.kind == "outpost" and p.owner == "you" and u.you.money < 5e6
    u.step(30)
    assert c.order == "stay" and not c.builds


@pytest.mark.parametrize("kind,ships,drones", [("constructor", 10, 4), ("carrier", 5, 4), ("cruiser", 0, 4),
                                               ("freighter", 0, 4), ("frigate", 0, 0), ("fighter", 0, 0)])
def test_what_can_be_built_aboard(kind, ships, drones):
    u, sc, _ = space(flown=kind)
    assert len(u.can_make(u.ship)) - drones == {10: 6, 5: 3}.get(ships, 0)  # (what you know to begin with)
    u.you.designs = [dict(kind=k, style="league") for k in U.SHIPS]
    got = u.can_make(u.ship)
    assert sum(k in U.DRONES for k in got) == drones and len(got) == ships + drones


def test_ships_built_aboard():
    u, sc, _ = space(flown="constructor")
    c = u.ship
    assert u.make(c, "corvette") is None
    u.you.designs = [dict(kind=k, style="league") for k in U.SHIPS]
    assert "Short of" in u.may_make(c, "corvette") and u.make(c, "corvette") is None
    c.cargo = {"construction": 500.0, "manufacture": 500.0}
    o = sc.make(c, "corvette")
    assert o in u.followers() and any(m.craft == o.id for m in sc.movers.values())
    assert c.cargo["construction"] == 500 - U.build_cost("corvette")["construction"]
    assert u.may_make(c, "frigate") == "She can't build that"
    for _ in range(4):
        assert u.make(c, "combat drone") is True  # as many as there's stuff for
    u, sc, _ = space(flown="carrier")
    u.ship.cargo = {"construction": 900.0, "manufacture": 900.0}
    got = [u.make(u.ship, "fighter") for _ in range(13)]
    assert all(o.aboard == u.ship.id for o in got[:12]) and got[12] is None
    assert u.may_make(u.ship, "fighter") == "Her hangar is full"


def test_a_hauler_makes_one_an_hour():
    u, sc, _ = space(flown="freighter")
    c = u.ship
    c.cargo, c.drones = {"construction": 100.0, "manufacture": 100.0}, {}
    assert u.make(c, "cargo drone") and u.make(c, "cargo drone") is None
    assert u.may_make(c, "cargo drone") == "Another in 60 minutes"
    u.time += F.HOUR
    assert u.make(c, "cargo drone") and c.drones == {"cargo drone": 2}
    assert ds.spec_of(c.kind)["size"] == "M"
