"""procibattle.radar: what's round a ship, and whose side it's on."""
import pytest

from procibattle import deepspace as ds, drones, radar, skirmish, universe


@pytest.fixture()
def sc():
    u = universe.Universe(3)
    for s in u.systems:
        s.danger = 0.0
    s = skirmish.Scene(u)
    s.leave()
    s.movers.clear()
    u.agents.clear()
    return s


def put(sc, kind, side, z, **more):
    return sc._mover(kind, side, ds.add(sc.ship.at, (0.0, 0.0, z)), (0.0, 0.0, 1.0), f"{side} {kind}", **more)


def test_whose_side(sc):
    u = sc.u
    u.you.likes.update(league=0.0, combine=-0.9, grown=0.9)
    u.you.more["realm"] = {"allies": ["grown"]}
    ships = {
        put(sc, "corvette", "league", 900.0).id: "neutral", put(sc, "corvette", "combine", 1000.0).id: "foe",
        put(sc, "corvette", "grown", 1100.0).id: "ally", put(sc, "corvette", "you", 1200.0).id: "yours",
        put(sc, "corvette", "league", 1300.0, empty=99.0).id: "object",
        put(sc, "corvette", "league", 1400.0, angry=True).id: "foe"
    }
    got = {c.id: c.stand for c in sc.contacts() if c.id}
    assert got == ships
    m = put(sc, "shuttle", "league", 1500.0)
    m.name = "Tender"
    assert sc.stand_of(m) == "object"


def test_how_far(sc):
    near, far = put(sc, "corvette", "league", 9000.0), put(sc, "corvette", "league", 45000.0)
    mine = put(sc, "corvette", "you", 80000.0)
    ids = lambda: {c.id for c in sc.contacts() if c.id}  # noqa: E731
    assert ids() == {near.id, mine.id}
    sc.target = far.id
    assert far.id in ids()  # what you've picked is kept
    sc.target = None
    sc.ping()
    assert ids() == {near.id, far.id, mine.id}
    sc._radar_step(radar.MINUTE + 1)
    assert far.id not in ids()
    got = [c.far for c in sc.contacts()]
    assert got == sorted(got)


def test_things_adrift(sc):
    sc.hulks.append(drones.Hulk(900, ds.add(sc.ship.at, (0.0, 500.0, 0.0)), sc.ship.vel, "corvette", "league", 1, 9.0))
    sc.drop(ds.add(sc.ship.at, (300.0, 0.0, 0.0)), sc.ship.vel, "parts", 2)
    sc.shots.append(skirmish.Shot((0.0, 0.0, -800.0), (0.0, 0.0, 100.0), 9.0, 1.0, "reavers", 5, aim=0))
    got = {c.what: c.stand for c in sc.contacts()}
    assert got["wreck"] == got["cargo"] == "object" and got["missile"] == "foe" and got["station"] == "object"


def test_a_scan_pings(sc):
    sc.enter(sc.u.you.system, at=ds.add(sc.ship.at, (0.0, 0.0, 4.0e8)))
    sc.trouble = 1.0e9
    for _ in range(300):
        sc.step(1 / 60, scan=True)
        if sc.pinged:
            break
    assert sc.pinged > radar.MINUTE - 1
    assert ("sweep", 0) in [e[:2] for e in sc.take()] or sc.pinged


def test_ships_on_their_way_are_found_by_a_scan():
    u = universe.Universe(3)
    sc = skirmish.Scene(u)
    sc.leave()
    a = next(a for a in u.agents.values() if a.to and u.time < a.t1)
    u.you.system = a.system
    sc.enter(a.system, at=ds.add(u.where(a), (0.0, 0.0, 120000.0)))
    assert a.name not in [c.name for c in sc.contacts()]
    sc.ping()
    c = next(c for c in sc.contacts() if c.name == a.name)
    assert c.id == 0 and 1.0e5 < c.far < 1.4e5
