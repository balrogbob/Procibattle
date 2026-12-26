"""Drones: what each kind does for its ship, and what others' do to yours."""
import json

import pytest

from procibattle import deepspace as ds
from procibattle import drones as D
from procibattle import skirmish as K
from procibattle import universe as U


def scene(kind="corvette", seed=3, quiet=True, **aboard):
    """In a ship of your own, out in the empty part of a system."""
    u = U.Universe(seed)
    for s in u.systems:
        s.danger = 0.0
    if quiet:
        u.agents = {}
    c = u.ship
    c.kind, c.drones, c.missiles = kind, {k.replace("_", " "): n for k, n in aboard.items()}, 24
    u.undocked()
    b = u.system.bodies[0]
    u.you.at = ds.add(b["at"], (0.0, 3.0e7, 0.0))
    sc = K.Scene(u)
    sc.near = []
    sc.ship.vel = (0.0, 0.0, 0.0)
    return u, sc, c


def run(sc, seconds, until=lambda: False, dt=1 / 20, **more):
    out = []
    for _ in range(int(seconds / dt)):
        sc.step(dt, **more)
        out += sc.take()
        if until():
            break
    return out


def foe(sc, kind="fighter", at=(0.0, 0.0, 5000.0), **more):
    m = sc._mover(kind, "reavers", sc.space.move(sc.ship.at, at), (0.0, 0.0, -1.0), "Reaver", angry=True, **more)
    return m


def test_bays_and_shops():
    u = U.Universe(1)
    u.you.money, c = 1e6, u.ship
    assert c.bays == 0 and not u.buy_drone("cargo drone")  # (she's too small)
    c.kind = "corvette"
    assert [u.buy_drone("cargo drone") for _ in range(5)] == [True] * 4 + [False]
    assert c.flights == {"cargo drone:collect": 4} and u.you.money == 1e6 - 4 * U.DRONES["cargo drone"][1]
    D.assign(c, "cargo drone", "guard", 3)
    assert c.flights == {"cargo drone:collect": 1, "cargo drone:guard": 3}
    assert u.sell_drone("cargo drone") > 0 and c.drones == {"cargo drone": 3}
    D.ready(c)
    assert sum(c.flights.values()) == 3
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert v.ship.drones == c.drones and v.ship.flights == c.flights
    assert set(D.CAN) == set(U.DRONES) == set(ds.DRONES) and all(U.DRONES[k][3] in D.CAN[k] for k in D.CAN)


def test_they_go_and_come_home():
    u, sc, c = scene(cargo_drone=2, combat_drone=2)
    c.flights = {"cargo drone:collect": 2, "combat drone:guard": 2}
    run(sc, 5)
    assert not sc.out_drones()
    sc.drones_out = True
    got = run(sc, 8)
    assert len(sc.out_drones()) == 4 and sum(e[0] == "drone" for e in got) == 4
    run(sc, 12)
    assert all(ds.size(sc.rel(m.ship.at)) < 400 and m.mode == "near" for m in sc.out_drones())
    sc.drones_out = False
    run(sc, 25, lambda: not sc.out_drones())
    assert not sc.out_drones() and c.drones == {"cargo drone": 2, "combat drone": 2}


def test_cargo_and_wrecks():
    u, sc, c = scene(cargo_drone=4)
    c.flights = {"cargo drone:collect": 2, "cargo drone:scrap": 2}
    sc.drones_out = True
    for i in range(3):
        sc.drop(sc.space.move(sc.ship.at, (3000.0 * (i - 1), 500.0, 6000.0)), (0.0, 0.0, 0.0), "parts", 6)
    m = foe(sc, "corvette", (0.0, 2000.0, -3000.0))
    m.hull = 0
    sc._dies(m, "you")
    sc.pods = [p for p in sc.pods if p.good == "parts" and p.n == 6]
    assert len(sc.hulks) == 1
    run(sc, 240, lambda: not sc.pods and not sc.hulks and not any(m.hold for m in sc.out_drones()))
    assert c.cargo["parts"] >= 18 and c.cargo["scrap"] > 8 and not sc.hulks
    assert sum(c.cargo.values()) == pytest.approx(18 + D.SALVAGE["M"], abs=0.2)


def test_fighters_and_rams():
    u, sc, c = scene(combat_drone=4)
    c.flights = {"combat drone:guard": 4}
    sc.drones_out = True
    run(sc, 6)
    m = foe(sc, "interceptor", (0.0, 0.0, 22000.0), mode="park")
    run(sc, 3)
    assert not any(d.quarry == m.id for d in sc.out_drones())  # too far for a guard
    m.ship.at = sc.space.move(sc.ship.at, (0.0, 0.0, 6000.0))
    run(sc, 60, lambda: m.id not in sc.movers)
    assert m.id not in sc.movers
    c.flights = {"combat drone:bomb": 1}
    m = foe(sc, "frigate", (0.0, 3000.0, 9000.0), mode="park")
    was, n = m.hull + m.shield, c.drones["combat drone"]
    for d in sc.out_drones():
        d.hull = d.spec["hull"]
    m.wait, m.turrets, m.drones = 1e9, 1e9, 0
    run(sc, 60, lambda: c.drones["combat drone"] < n)
    assert c.drones["combat drone"] == n - 1
    assert was - m.hull - m.shield > 2 * ds.DRONES["combat drone"]["hull"]


def test_missiles_and_mines():
    u, sc, c = scene(combat_drone=3)
    c.flights = {"combat drone:guard": 3}
    sc.drones_out = True
    run(sc, 10)
    m = foe(sc, "bomber", (0.0, 0.0, 12000.0), mode="park")
    m.ship.vel = (0.0, 0.0, 0.0)
    m.mode, m.think, m.wait = "park", 1e9, 1e9
    sc.hull = sc.shield = 1.0
    for i in range(6):
        sc.shots.append(K.Shot((800.0 * i - 2000, 0.0, 7000.0), (0.0, 0.0, -300.0), 18.0, 420.0, "reavers", m.id, 1.0,
                               0, 620.0))
    sc.shots.append(K.Shot((0.0, 900.0, 0.0), (0.0, 0.0, 0.0), 100.0, 320.0, "reavers", m.id, 1.0, -2, mine=True))
    got = run(sc, 14)
    assert not sc.shots and sc.hull == 1.0 and sum(e[0] == "zap" for e in got) >= 6
    for d in sc.out_drones():
        sc.movers.pop(d.id)
    sc.drones_out = False
    sc.shots.append(K.Shot((0.0, 100.0, 0.0), (0.0, 0.0, 0.0), 100.0, 320.0, "reavers", m.id, 1.0, -2, mine=True))
    sc.step(0.05)
    assert sc.shield < 1.0 and not sc.shots  # and without them


def test_mending():
    for cargo, whole in (({}, False), ({"construction": 60}, True)):
        u, sc, c = scene(construction_drone=2)
        c.cargo, c.flights, sc.hull = dict(cargo), {"construction drone:repair": 2}, 0.3
        sc.drones_out = True
        run(sc, 400, lambda: sc.hull >= 0.999, dt=1 / 10)
        assert (sc.hull > 0.99) == whole and sc.hull >= 0.59
        if whole:
            assert 5 < 60 - c.cargo["construction"] < U.build_cost("corvette")["construction"]


def test_scouts():
    u, sc, c = scene(cargo_drone=1)
    c.flights = {"cargo drone:scout": 1}
    before = sum(p.known for p in u.spots()), len(u.you.more.get("signals", []))
    sc.drones_out = True
    got = run(sc, 200, lambda: False, dt=1 / 10)
    after = sum(p.known for p in u.spots()), len(u.you.more.get("signals", []))
    assert sum(after) > sum(before) and any(e[0] == "say" and e[1] == "Scout drone" for e in got)
    assert c.drones == {"cargo drone": 1}


def test_freight():
    u = U.Universe(3)
    p = u.places[u.you.place]
    for s in u.systems:
        s.danger = 0.0
    c = u.ship
    c.kind, c.drones, c.cargo = "frigate", {"freight drone": 2}, {"energy": 70.0}
    p.room["energy"], p.stock["energy"], p.stock["food"] = 500, 10.0, 200.0
    sc = K.Scene(u)
    sc.leave()
    was = u.you.money
    assert sc.trade("sell", p.id, "energy", 500) == 70 and sc.trade("sell", p.id, "energy", 500) == 0
    got = run(sc, 200, lambda: "energy" not in c.cargo and not sc.orders and not sc.out_drones(), dt=1 / 15)
    assert "energy" not in c.cargo and u.you.money > was and sum(e[3] for e in got if e[0] == "traded") == 70
    was = u.you.money
    assert sc.trade("buy", p.id, "food", 40) == 40
    run(sc, 200, lambda: c.cargo.get("food", 0) >= 40, dt=1 / 15)
    assert c.cargo["food"] == 40 and u.you.money < was and not sc.docked


def test_theirs():
    u, sc, c = scene("frigate")
    m = foe(sc, "frigate", (0.0, 0.0, 9000.0))
    run(sc, 20, lambda: len(sc.out_drones(m.id)) >= 3)
    mine = sc.out_drones(m.id)
    assert len(mine) == 3 and all(d.side == "reavers" and sc._foe(d) for d in mine)
    m.hull = 0
    sc._dies(m, "you")
    run(sc, 40, lambda: not [d for d in sc.movers.values() if d.host == m.id])
    assert not [d for d in sc.movers.values() if d.host == m.id]


def test_they_go_with_the_ship():
    u, sc, c = scene(cargo_drone=2)
    c.flights = {"cargo drone:guard": 2}
    sc.drones_out = True
    run(sc, 5)
    assert sc.out_drones()
    sc.hurt_you(1e9)
    assert u.ship.lent and not u.ship.drones and not sc.out_drones()
