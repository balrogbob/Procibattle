"""Your other ships: orders, wings, formations, carriers and mercenaries."""
import json
import math

import pytest

from procibattle import crew, deepspace as ds, fleets, skirmish as K, universe as U


def space(*kinds, flown="corvette", pilot=0, seed=4):
    """You, out in the open, with ships that follow: (universe, scene, the ships)."""
    u = U.Universe(seed)
    for s in u.systems:
        s.danger = 0
    u.ship.kind = flown
    ships = []
    for i, k in enumerate(kinds):
        c = U.Craft(900 + i, k, "league", f"S{i}", u.you.system, u.you.place, order="follow")
        if pilot:
            c.crew.append(crew.Hand(i, "P", "pilot", pilot))
        u.you.ships.append(c)
        ships.append(c)
    sc = K.Scene(u)
    sc.leave()
    b = u.system.bodies[0]
    sc.ship.at = sc.space.move(sc.ship.at, ds.mul(sc.ship.n, 90000.0))
    sc.ship.sense()
    for m in [m for m in sc.movers.values() if not m.craft]:
        sc.movers.pop(m.id)
    sc._follow()
    assert b is not None
    return u, sc, ships


def fly(sc, t, until=None, **hands):
    out = []
    for _ in range(int(t * 30)):
        sc.step(1 / 30, **hands)
        out += sc.events
        sc.events.clear()
        if until and until():
            break
    return out


def of(sc, c):
    return next((m for m in sc.movers.values() if m.craft == c.id), None)


def foe(sc, kind="fighter", way=(0, 0, 4000.0), **more):
    m = sc._mover(kind, "reavers", sc.space.move(sc.ship.at, way), (0, 0, -1), "R", angry=True, **more)
    m.ship.vel = sc.ship.vel
    return m


def test_places_in_formation():
    for form in fleets.FORMS:
        at = [fleets.place_in(form, i, 100.0) for i in range(1, 12)]
        assert all(math.dist(a, b) > 40 for i, a in enumerate(at) for b in at[:i]), form
        assert at == [fleets.place_in(form, i, 100.0) for i in range(1, 12)]


def test_a_wing_keeps_together():
    u, sc, ships = space("fighter", "fighter", "fighter", "corvette")
    for c in ships[:3]:
        u.put(c, 2)
    assert {w: len(q) for w, q in u.wings().items()} == {0: 1, 2: 3}
    assert u.form(2, "wall") == "wall" and u.form(0) == "wedge"
    sc._form_up()
    fly(sc, 25)
    for c in ships:
        m = of(sc, c)
        want = ds.qturn(sc.ship.q, m.slot)
        assert math.dist(m.last, want) < 80, (c.name, m.last, want)
    with pytest.raises(ValueError):
        sc.command("dance")


def test_what_an_autopilot_can_be_told():
    u, sc, (a, b) = space("fighter", "freighter")
    b.crew.append(crew.Hand(1, "P", "pilot"))
    assert sc.command("protect") == [b] and not u.can(a, "protect") and not u.can(a, "scout") and u.can(b, "explore")
    assert {c.id for c in sc.command("follow")} == {a.id, b.id}
    assert sc.command("hold", a) == [a]
    fly(sc, 20, thrust=(0, 0, 1))
    assert ds.size(of(sc, a).last) > 1500 and ds.size(of(sc, b).last) < 2200


def test_attack_my_target():
    u, sc, (a,) = space("gunship")
    e = foe(sc, "shuttle", (0, 0, 5000.0))
    e.mode, e.think = "park", 99.0
    fly(sc, 3)
    assert of(sc, a).mode == "follow"                      # (on her autopilot she leaves it be)
    sc.target = e.id
    assert sc.command("attack") == [a]
    e.hull = 60.0
    fly(sc, 60, lambda: e.id not in sc.movers)
    assert e.id not in sc.movers
    fly(sc, 2)
    assert a.task == "follow" and of(sc, a).mode == "follow"


def test_pilots_look_for_trouble():
    for task, way, kind, fights in (("intercept", 22000.0, "fighter", True), ("protect", 22000.0, "fighter", False),
                                    ("protect", 7000.0, "corvette", True), ("screen", 7000.0, "corvette", False),
                                    ("screen", 7000.0, "fighter", True), ("hunt", 40000.0, "corvette", True)):
        u, sc, (a,) = space("fighter", pilot=3)
        assert sc.command(task) == [a]
        e = foe(sc, kind, (0, 0, way))
        e.think, e.mode = 99.0, "park"
        fly(sc, 1.5)
        assert (of(sc, a).mode == "fight") == fights, (task, way, kind)


def test_a_missile_screen():
    u, sc, (a,) = space("frigate", pilot=5)
    a.crew += [crew.Hand(9 + i, "G", "gunner", 5) for i in range(19)]
    sc.command("missiles")
    e = foe(sc, "bomber", (0, 0, 9000.0))
    e.think, e.mode = 99.0, "park"
    for i in range(5):
        way = ds.unit((0.2 * i - 0.4, 0.3, 1.0))
        sc.shots.append(K.Shot(ds.mul(way, 5000.0), ds.add(sc.ship.vel, way, -300.0), 16.0, 60.0, "reavers", e.id, 1.0, 0,
                               420.0, "reavers"))
    got = fly(sc, 16)
    assert sum(e[0] == "zap" for e in got) >= 4 and sc.hull > 0.9


def test_sent_to_a_harbour():
    u, sc, (a,) = space("fighter")
    p = min((p for p in u.spots() if p.dock), key=lambda p: math.dist(p.at, sc.ship.at))
    assert sc.command("dock", a) == [a]
    fly(sc, 240, lambda: of(sc, a) is None)
    assert a.place == p.id and a.order == "stay" and a not in u.followers()


def test_scouts_and_explorers():
    u, sc, (a,) = space("scout", pilot=2)
    seen = sum(s.seen for s in u.systems)
    assert sc.command("explore") == [a] and of(sc, a) is None and a.agent
    for _ in range(400):
        u.step(20)
        if a not in u.you.ships or sum(s.seen for s in u.systems) > seen + 1:
            break
    assert sum(s.seen for s in u.systems) > seen
    p = next(p for p in u.spots(0) if p.kind != "gate")
    p.known = False
    b = U.Craft(950, "scout", "league", "B", 0, u.systems[0].places[0], order="follow",
                crew=[crew.Hand(1, "P", "pilot")])
    u.you.ships.append(b)
    assert u.order(b, "scout")
    for _ in range(300):
        u.step(10)
        if b.place:
            break
    assert p.known and b.place and b.order == "stay" and not b.agent


def test_a_carrier_and_her_fighters():
    u, sc, ships = space("fighter", "interceptor", flown="carrier", pilot=2)
    for c in ships:
        assert u.stow(c, u.ship)
    sc._follow()
    assert u.hangar(u.ship) == (2, 12) and not [m for m in sc.movers.values() if m.craft] and not u.followers()
    assert sc.launch() == 2 and sc.launch() == 0
    got = fly(sc, 4)
    assert sum(e[0] == "launch" for e in got) == 2 and len(u.followers()) == 2 and u.hangar(u.ship)[0] == 0
    fly(sc, 5)
    assert sc.recover() == 2
    fly(sc, 60, lambda: u.hangar(u.ship)[0] == 2)
    assert u.hangar(u.ship)[0] == 2 and not [m for m in sc.movers.values() if m.craft]
    ships[0].hull = 0.5
    u.step(60)
    assert ships[0].hull > 0.5
    ships[0].hull = 1.0
    u2 = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert u2.hangar(u2.ship)[0] == 2


def test_out_of_a_carrier_yourself_and_back():
    u, sc, (a,) = space("fighter", flown="carrier")
    big = u.ship
    assert u.stow(a, big) and sc.switch(a)
    assert u.ship is a and sc.ship.kind == "fighter" and of(sc, big) is not None and not a.aboard
    fly(sc, 6, thrust=(0, 0, 1))
    assert sc.lands_on() is big or ds.size(of(sc, big).last) > sc.landing(of(sc, big))
    of(sc, big).ship.at = sc.space.move(sc.ship.at, (0, 200.0, 0))
    fly(sc, 0.1)
    assert sc.lands_on() is big and sc.switch(big)
    assert u.ship is big and sc.ship.kind == "carrier" and a.aboard == big.id and of(sc, big) is None


def test_what_is_aboard_goes_down_with_her():
    u, sc, (a, b) = space("carrier", "fighter")
    u.stow(b, a)
    sc._follow()
    sc._dies(of(sc, a), "reavers")
    assert a not in u.you.ships and b not in u.you.ships


def test_other_peoples_carriers_launch_too():
    u, sc, _ = space()
    e = foe(sc, "carrier", (0, 0, 9000.0))
    fly(sc, 12)
    some = [m for m in sc.movers.values() if m.lead == e.id and m.kind == "fighter"]
    assert e.sent == fleets.THEIRS["carrier"] and some


def test_mercenaries():
    u = U.Universe(4)
    p = u.places[u.you.place]
    u.you.money = 9e6
    offers = u.mercenaries(p)
    assert 2 <= len(offers) <= 4
    c = u.hire_ship(offers[0])
    assert c in u.followers() and u.piloted(c) and u.payroll() == 0 and not u.sell_ship(c) and not u.take(c)
    assert u.hire_ship(offers[0]) is None and len(u.mercenaries(p)) == len(offers) - 1
    assert not u.order(c, "trade")
    u.step(fleets.HIRED + 20)
    assert c not in u.you.ships


def test_an_old_save():
    u = U.Universe(2)
    d = u.to_dict()
    for c in d["you"]["ships"]:
        for k in ("wing", "task", "to", "aboard", "home", "hired", "crew"):
            del c[k]
    assert U.Universe.from_dict(d).ship.wing == 0
