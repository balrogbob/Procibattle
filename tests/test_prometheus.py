"""The Prometheus: how she's come by, her pocket and her deck, her flak and her drones, and the gate module."""
import pytest

from procibattle import arcology, deepspace as ds, fleets, genome, prometheus as P, prototypes, skirmish, universe


def flown(seed=5, **plan):
    """(universe, scene): out in the open, at the helm of her."""
    u = universe.Universe(seed, plan=plan)
    c = u._prize()
    c.system, c.at = 0, ds.add(u.places[u.you.place].at, (0.0, 9.0e4, 2.0e5))
    u.you.ship, u.you.place, u.you.at = c.id, "", c.at
    return u, skirmish.Scene(u)


def craft(u, kind, **more):
    i, u.next = u.next, u.next + 1
    c = universe.Craft(i, kind, "league", f"{kind} {i}", u.you.system, **more)
    u.you.ships.append(c)
    return c


def foe(sc, kind="fighter", at=(0.0, 0.0, 1500.0), side="reavers"):
    m = sc._mover(kind, side, sc.space.move(sc.ship.at, ds.qturn(sc.ship.q, at)), (0, 0, 1), "Foe", angry=True)
    m.last = sc.rel(m.ship.at)
    return m


def test_beating_the_grey_is_the_only_way_to_have_her():
    from test_hollow import run, station, woken
    u = woken(hollow={"grace": 0.02, "gap": 0.01, "waves": 1})
    station(u, u.within_id)
    assert u.prometheus() is None and P.KIND not in list(universe.SHIPS) and P.KIND not in list(ds.CLASSES)
    for _ in range(60):
        run(u, 10, 5.0)
        for a in u.greys():
            u.lost(a, "you")
    c = u.prometheus()
    assert u.beaten() and c.system in (u.within_id, u.hollow["system"]) and c.at
    assert c.yours and u.you.tally.get("prometheus") == 1
    assert u._prize() is None  # (one's all there is)
    v = universe.Universe.from_dict(u.to_dict())
    assert v.prometheus().drones == c.drones and v.pocket(v.prometheus()) == (0, 200)
    for p in u.places.values():
        if p.kind in ("yard", "port", "citadel"):
            assert P.KIND not in dict(u.for_sale(p))


def test_left_out_there_is_none():
    assert universe.Universe(5, plan={"off": ["prometheus"]})._prize() is None


def test_what_she_is():
    s, m = ds.spec_of(P.KIND), ds.spec_of("corvette")
    assert s["size"] == "L" and s["fast"] >= m["fast"] and s["turn"] > 0.7 * m["turn"]
    assert s["push"][0] >= 0.9 * m["push"][0] and s["shield"] > 2 * ds.spec_of("frigate")["shield"]
    assert not prototypes.is_one(P.KIND)


def test_her_pocket_holds_two_hundred():
    u, sc = flown()
    c = u.ship
    some = [craft(u, "corvette") for _ in range(20)]
    for o in some:
        o.aboard = c.id
    assert u.pocket(c) == (200, 200) and u.hangar(c) == (200, 200)
    small = craft(u, "fighter")
    assert not u.fits_pocket(small, c) and u.fits(small, c)  # (there's the deck)
    some[0].aboard = 0
    for _ in range(10):
        craft(u, "scout", aboard=c.id)
    assert u.pocket(c) == (200, 200)
    assert P.weighs(craft(u, "frigate")) is None
    host = craft(u, "pocket carrier")
    craft(u, "fighter", aboard=host.id)
    for o in some[1:]:
        o.aboard = 0
    assert not u.fits(host, c)  # (not with others aboard)


def test_beaming_in_and_out():
    u, sc = flown()
    o = craft(u, "corvette")
    m = sc._join(o, sc.space.move(sc.ship.at, ds.mul(sc.ship.ahead, 900.0)))
    m.last = sc.rel(m.ship.at)
    m.hull *= 0.5
    assert sc.beamable() == [m] and sc.beam_in(m) == "" and m.id not in sc.movers
    assert o.aboard == u.ship.id and not o.pad and o.hull == pytest.approx(0.5)
    assert any(e[0] == "beam" and e[3] == "in" for e in sc.events)
    assert sc.beam_out(o) == "One moment"
    for _ in range(60):
        sc.step(0.05)
    assert sc.beam_out(o) == "" and not o.aboard
    m = next(m for m in sc.movers.values() if m.craft == o.id)
    assert 100 < ds.size(sc.rel(m.ship.at)) < 600 and o.order == "follow"
    m.ship.at = sc.space.move(sc.ship.at, (0.0, 9000.0, 0.0))
    m.last = sc.rel(m.ship.at)
    assert sc.beamable() == []


def test_her_deck():
    u, sc = flown()
    c = u.ship
    a, b, d, e = craft(u, "corvette"), craft(u, "fighter"), craft(u, "scout"), craft(u, "interceptor")
    for o in (a, b, d, e):
        o.aboard = o.home = c.id
    assert u.to_pad(a) == u.to_pad(b) == u.to_pad(d) == "" and u.on_pads(c) == [a, b, d]
    assert u.to_pad(e).startswith("The pads") and u.to_pad(a) and u.pocket(c)[0] == 1
    assert u.clamped_on(c) == [a, b, d] and u.clamp_of(c, d) == 2 and u.clamp_of(c, e) == -1
    assert u.to_pocket(b) == "" and u.clamped_on(c) == [a, d] and u.clamp_of(c, d) == 2
    assert u.to_pad(e) == "" and e.pad == 2
    assert sc.switch(d)  # off you go, in the one on her deck
    assert u.ship is d and c.order == "follow" and d.home == c.id
    m = next(m for m in sc.movers.values() if m.craft == c.id)
    m.last = sc.rel(m.ship.at)
    assert sc.lands_on() is c and sc.switch(c) and d.aboard == c.id and d.pad == 3
    assert sc.launch(b) and not sc.launch(craft(u, "scout"))
    for _ in range(60):
        sc.step(0.05)
    assert not b.aboard and any(m.craft == b.id for m in sc.movers.values())


def test_in_harbour():
    u = universe.Universe(5)
    c, o = u._prize(), craft(u, "shuttle", place=u.you.place)
    c.system, c.place, c.at = u.you.system, u.you.place, ()
    assert u.stow(o, c) and o.pad == 2 and u.unstow(o) and not o.aboard
    assert not u.sell_ship(c) and u.mend(c) == 0


def test_flak():
    u, sc = flown()
    pack = [foe(sc, at=(x, 0.0, 1500.0)) for x in (-60.0, 0.0, 60.0)]
    big = foe(sc, "corvette", (0.0, 40.0, 1500.0))
    was, whole = [m.hull + m.shield for m in pack], big.hull + big.shield
    sc.shots.append(skirmish.Shot((0.0, 0.0, 1400.0), (0.0, 0.0, -300.0), 9.0, 400.0, "reavers", pack[0].id, 1.0, 0,
                                  600.0))
    sc._pocket_step(0.05)
    assert any(e[0] == "flak" for e in sc.events)
    assert all(m.hull + m.shield < w for m, w in zip(pack, was)) and big.hull + big.shield == whole
    assert not any(b.aim == 0 for b in sc.shots)
    for m in list(pack):
        sc.movers.pop(m.id)
    sc.events, sc._flaks = [], {}
    sc._pocket_step(0.05)
    assert not sc.events  # (it isn't for big ones)


def test_taking_a_gun():
    u, sc = flown()
    with pytest.raises(ValueError):
        sc.take_gun("bows")
    assert sc.take_gun("starboard") == "" and sc.manned
    m = foe(sc, at=(0.0, 0.0, 2000.0))
    was = m.hull + m.shield
    sc.step(0.05, fire=True)
    assert sc.manned and (m.id not in sc.movers or m.hull + m.shield < was)
    sc.take_gun("port")
    sc.wait, n = 0.0, len(sc.shots)
    sc.step(0.05, fire=True)
    assert sum(b.side == "you" for b in sc.shots[n:]) >= 4
    assert sc.take_gun("") == "" and not sc.manned


def test_a_drone_an_hour():
    u, sc = flown()
    c = u.ship
    assert c.bays == 16 and sum(c.drones.values()) == 8
    for _ in range(31):
        u.step(5.0)
    assert sum(c.drones.values()) == 9 and u.next_drone() < P.EVERY
    for _ in range(9 * 30):
        u.step(5.0)
    assert sum(c.drones.values()) == 16 and u.next_drone() is None
    c.flights = {"combat drone:guard": 16}
    sc.drones_out = True
    for _ in range(600):
        sc.step(0.05)
    assert 0 < len(sc.out_drones(0)) <= 8


def test_she_cannot_be_lost():
    u, sc = flown()
    c = u.ship
    o = craft(u, "fighter", aboard=c.id)
    u._gone(c)
    assert u.prometheus() is c and genome.laid(c) and c.place and o in u.you.ships
    for _ in range(int(ds.DAY / 20) + 3):
        u.step(20.0)
    assert c.hull == 1.0


def test_the_gate_of_a_station():
    u = universe.Universe(5)
    s = u.systems[3]
    p = u._place(s, "genome", "Karyon", (0.0, 2.0e5, 9.0e5), "you", 0)
    p.known, p.built = True, 1.0
    a, big = craft(u, "corvette", place=p.id), craft(u, "frigate", place=p.id)
    a.system = big.system = 3
    assert "isn't yours" in u.may_beam(p, a)
    c = u._prize()
    assert "with a gate" in u.may_beam(p, a)
    p.has["modules"] = [arcology.Module("gate", 3, 0, 0, 3).row()]
    assert arcology.MODULES["gate"]["most"] == 1
    assert u.may_beam(p, a) == "" and "too big" in u.may_beam(p, big)
    assert u.beam(p, a) and a.aboard == c.id and a.system == c.system and not a.place
    assert u.may_beam(p, a) and u.beam_back(p, a) and a.place == p.id and a.system == 3 and not a.aboard
    c.hull = genome.CORE
    assert "laid up" in u.may_beam(p, a)


def test_her_autopilot_uses_her_flak():
    u, sc = flown()
    c, o = u.ship, craft(u, "scout")
    o.aboard = c.id
    u.to_pad(o)
    assert sc.switch(o)
    m = next(m for m in sc.movers.values() if m.craft == c.id)
    foe(sc, at=(0.0, 0.0, 900.0))
    for q in sc.movers.values():
        q.last = sc.rel(q.ship.at)
    sc.events = []
    sc._pocket_step(0.05)
    assert any(e[0] == "flak" for e in sc.events) and m.kind == P.KIND
    assert fleets.TASKS["land"]


def test_she_looks_for_you():
    u = universe.Universe(5)
    c = u._prize()
    assert c.order == "stay" and u.you.more["prometheus"]["waits"]
    p = u.places[u.you.place]
    c.system = u.you.system
    sc = skirmish.Scene(u)
    for _ in range(20):
        sc.step(0.05)
    assert not [m for m in sc.movers.values() if m.craft == c.id]  # (you're in harbour)
    u.you.place, u.ship.place = "", ""
    u.you.at = u.ship.at = ds.add(p.at, (0.0, 9.0e4, 2.0e5))
    sc = skirmish.Scene(u)
    for _ in range(20):
        sc.step(0.05)
    m = next(m for m in sc.movers.values() if m.craft == c.id)
    assert ds.size(m.last) < 900 and c.order == "follow" and not u.you.more["prometheus"]["waits"]
    assert sc.over(c) and u.ship is c
