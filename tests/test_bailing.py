"""Getting out of ships: suits, yachts, pods, and ships nobody's in."""
import json
import random

from procibattle import bailing as B, crew, deepspace as ds, skirmish as K, universe as U
from test_fleets import fly, foe, of, space


def got(sc, what):
    return next((e for e in sc.events if e[0] == what), None)


def shoot(sc):
    sc.hurt_you(1e9, by=0, shield=False)


def test_out_of_a_small_ship_in_a_suit():
    u, sc, (a,) = space("corvette", flown="fighter")
    old, e = u.ship, foe(sc, "fighter", (0, 0, 2500.0))
    e.mode, e.quarry = "fight", 0
    shoot(sc)
    assert got(sc, "bailed")[1] == "suit" and not got(sc, "died") and got(sc, "boom")
    assert sc.suited and old not in u.you.ships and not u.sell_ship(u.ship) and u.ship.guns == (0, 0)
    fly(sc, 5)
    assert e.quarry != 0 and sc.hull == 1.0 and sc.air < B.AIR - 4
    assert sc.pickup() is None                              # (not with that one about)
    sc.movers.pop(e.id, None)
    of(sc, a).ship.at = sc.space.move(sc.ship.at, (0, 0, 200.0))
    fly(sc, 0.1)
    assert sc.boards().craft == a.id and sc.over(a)
    assert u.ship is a and sc.ship.kind == "corvette" and [c.kind for c in u.you.ships] == ["corvette"]


def test_picked_up():
    u, sc, _ = space(flown="fighter")
    shoot(sc)
    money = u.you.money
    p = sc.pickup()
    assert p is not None and sc.docked == p.id and u.ship.lent and u.ship.kind == "scout"
    assert u.you.money == money - B.PICKUP and len(u.you.ships) == 1 and "air" not in u.you.more


def test_the_air_runs_out_and_somebody_comes():
    u, sc, _ = space(flown="shuttle")
    shoot(sc)
    u.you.more["air"] = 31.0
    out = fly(sc, 40, lambda: sc.docked)
    assert ("air", 30) in out and any(e[0] == "fetched" for e in out) and sc.docked


def test_shot_in_your_suit():
    u, sc, _ = space(flown="shuttle")
    shoot(sc)
    sc.events.clear()
    shoot(sc)
    assert got(sc, "died") and sc.docked and u.ship.lent


def test_into_harbour_in_a_suit():
    u, sc, _ = space(flown="fighter")
    shoot(sc)
    p = next(p for p in u.spots() if p.dock and not u.hostile("you", p.owner))
    sc.near, sc.asked = [p], p.id
    sc._arrive(p)
    assert sc.docked == p.id and u.ship.kind == "scout" and sc.ship.kind == "scout" and u.ship.place == p.id


def test_a_big_ship_goes_and_her_people_dont():
    u, sc, (a, b) = space("fighter", "fighter", flown="cruiser")
    u.ship.kind = "carrier"
    sc.new_ship()
    big = u.ship
    for c in (a, b):
        u.stow(c, big)
    a.crew.append(crew.Hand(1, "A", "pilot", 2))
    big.crew = [crew.Hand(100 + i, f"H{i}", "gunner" if i else "engineer", 3, 500.0) for i in range(130)]
    sc._follow()
    shoot(sc)
    e = got(sc, "bailed")
    assert e[1] == "fighter" and e[3] == 130 and u.ship.name == "Captain's Yacht" and u.ship.guns[0]
    assert len([f for f in sc.floats if f.kind == "scout"]) == 4
    assert big not in u.you.ships and b not in u.you.ships and a in u.followers() and of(sc, a)
    p = u.places[u.you.more["adrift"][0]["place"]]
    assert not u.old_hands(p)
    u.step(60)
    u.time += 600
    assert len(u.old_hands(p)) == 130
    u.docked(p.id)
    u.ship.kind = "frigate"
    money, h = u.you.money, u.recruits(p)[0]
    assert h.fee == 0 and u.hire(h) and u.you.money == money and u.ship.crew[0].level == 3
    assert len(u.old_hands(p)) == 129 and not u.hire(h)
    u2 = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert len(u2.old_hands(u2.places[p.id])) == 129


def test_leaving_her_and_coming_back():
    u, sc, _ = space(flown="corvette")
    old = u.ship
    old.cargo["parts"] = 7.0
    assert sc.bail() and sc.suited and old in u.you.ships
    fly(sc, 2)
    m = sc.boards()
    assert m.craft == old.id and not sc._foe(m) and sc.over(old)
    assert u.ship is old and old.cargo["parts"] == 7.0 and u.you.ships == [old]
    assert sc.ship.kind == "corvette" and not sc.suited


def test_out_of_a_big_one_her_crew_stay():
    u, sc, _ = space(flown="cruiser")
    big = u.ship
    big.crew = [crew.Hand(100 + i, f"H{i}", "pilot" if not i else "gunner", 3) for i in range(20)]
    assert sc.bail() and u.ship.kind == B.YACHT and big in u.you.ships and len(big.crew) == 20
    fly(sc, 10)
    assert "adrift" not in u.you.more and not sc.floats and of(sc, big).mode == "hold"


def test_into_harbour_without_her():
    u, sc, _ = space(flown="corvette")
    c = u.ship
    c.crew = [crew.Hand(1, "A", "pilot", 3)]
    assert sc.walk_out()
    p = next(p for p in u.spots() if p.dock and not u.hostile("you", p.owner))
    sc.near, sc.asked = [p], p.id
    sc._arrive(p)
    assert sc.docked == p.id and u.ship is not c and u.ship.lent and c in u.you.ships and len(c.crew) == 1
    assert c.agent and u.piloted(c) and u.order(c, "patrol")       # (told so from the station)
    for _ in range(100):
        u.step(1.0)
    assert u.agents[c.agent].job == "patrol" and c in u.you.ships


def test_they_get_out_and_you_claim_her():
    u, sc, _ = space(flown="gunship")
    e = foe(sc, "corvette", (0, 0, 300.0))
    sc.rng = random.Random(0)
    sc.rng.random = lambda: 0.0
    money = u.you.money
    sc.hurt(e, e.shield + e.hull * 0.7)
    assert e.empty and not sc._foe(e) and got(sc, "abandoned") and u.you.money > money and sc.floats
    c = sc.claim(e)
    assert c in u.followers() and c.prize and c.kind == "corvette" and 0.2 < c.hull < 0.4 and of(sc, c)
    assert not u.can(c, "protect") and u.can(c, "follow")
    c.place, c.order = "x", "stay"
    u.you.place = "x"
    assert 0 < u.sell_ship(c) < c.worth() * 0.31


def test_how_often_they_do():
    u, sc, _ = space(flown="gunship")
    n = {}
    for kind in ("fighter", "corvette", "frigate", "dreadnought"):
        n[kind] = 0
        for _ in range(300):
            e = foe(sc, kind, (0, 0, 5000.0))
            sc.hurt(e, e.shield + e.hull * 0.8)
            n[kind] += bool(e.empty)
            sc.movers.clear()
    assert 20 < n["fighter"] < 65 and n["fighter"] > n["corvette"] > n["frigate"] >= n["dreadnought"] <= 5


def test_one_nobody_has_seen_for_years():
    for seed in range(1, 9):
        u = U.Universe(seed)
        f = next((f for s in u.systems for f in K.finds(u, s.id) if f.kind == "empty"), None)
        if f:
            break
    sc = K.Scene(u)
    sc.leave()
    sc.ship.at = sc.space.move(f.at, (0.0, 0.0, 700.0))
    sc._found(f)
    m = next(m for m in sc.movers.values() if m.empty)

    fly(sc, 1)
    sc.ship.at = sc.space.move(m.ship.at, (0.0, 0.0, 300.0))
    fly(sc, 0.1)
    assert sc.claim(sc.boards()).style == m.style


def test_your_captains_get_out_too():
    u, sc, (a,) = space("frigate", pilot=3)
    sc._dies(of(sc, a), "reavers")
    assert got(sc, "pods")[2] == 1 and a not in u.you.ships and u.you.more["adrift"][0]["crew"][0]["level"] == 3


def test_a_suit_is_a_model():
    from procibattle.hifi import hulls
    s = hulls.make("suit", "league")
    assert s.engines and s.body is not None and ds.spec_of("suit")["long"] == s.long


def test_a_walk_outside():
    u, sc, _ = space(flown="corvette")
    c = u.ship
    c.crew.append(crew.Hand(1, "A", "gunner", 2))
    assert sc.may_walk() == "" and sc.walk_out() and sc.suited and got(sc, "walk")
    m = sc.walked
    assert m.craft == c.id and c in u.you.ships and len(c.crew) == 1 and not m.empty
    was = m.ship.at
    fly(sc, 20)
    assert ds.size(sc.space.look(was, m.ship.at)) < 1.0 and sc.air < B.AIR - 19     # (she holds still)
    assert sc.boards() is m and sc.walk_in() and u.ship is c and not sc.suited
    assert [o.kind for o in u.you.ships] == [c.kind] and "walk" not in u.you.more and "air" not in u.you.more


def test_the_game_moves_you_along_a_hull():
    u, sc, _ = space(flown="corvette")
    sc.walk_out()
    m = sc.walked
    m.ship.vel, m.ship.q = (30.0, 0.0, 0.0), ds.qabout((0.0, 1.0, 0.0), 0.7)
    sc.strolls(m, (1.0, 2.0, 3.0), (0.0, 0.0, 0.0), sc.ship.q)      # (well inside the egg that's round her)
    fly(sc, 1.0)
    at = ds.qback(m.ship.q, sc.space.look(m.ship.at, sc.ship.at))
    assert ds.size(ds.sub(at, (1.0, 2.0, 3.0))) < 1e-3 and sc.hull == 1.0
    sc.strolls(None, None, (0.0, 0.0, 5.0), sc.ship.q)
    sc.ship.at = sc.space.move(m.ship.at, (500.0, 0.0, 0.0))
    was = sc.ship.at
    fly(sc, 1.0)
    assert abs(ds.size(sc.space.look(was, sc.ship.at)) - 5.0) < 0.5


def test_no_air_left_on_a_walk():
    u, sc, _ = space(flown="corvette")
    c = u.ship
    sc.walk_out()
    u.you.more["air"] = 1.0
    out = fly(sc, 3, lambda: not sc.suited)
    assert u.ship is c and not sc.docked and any(e[0] == "switched" for e in out)


def losing(seed=0, kind="corvette"):
    u, sc, _ = space(flown=kind)
    u.ship.crew = [crew.Hand(1, "A", "pilot", 3)]
    e = foe(sc, "fighter", (0, 0, 2500.0))
    e.mode, e.quarry, sc.hull = "fight", 0, 0.4
    sc.rng = random.Random(seed)
    sc.rng.random = lambda: 0.1
    return u, sc, e, fly(sc, 0.2)


def test_your_ship_or_your_life():
    u, sc, e, out = losing()
    c = u.ship
    assert any(q[0] == "demand" for q in out) and sc.demand[0] is e and not sc.may_walk() == ""
    was = sc.hull
    fly(sc, 5)
    assert sc.demand and sc.hull >= was and not sc.shots                       # (they wait)
    assert sc.give_up() and sc.suited and c not in u.you.ships and not got(sc, "boom")
    theirs = next(m for m in sc.movers.values() if m.name == c.name)
    assert theirs.side == e.side and theirs.kind == c.kind and e.quarry != 0
    assert len(u.you.more["adrift"][0]["crew"]) == 1                           # (her people got away)
    fly(sc, 5)
    assert sc.hull == 1.0 and e.side in sc.truce and not sc._foe(e)
    f = foe(sc, "fighter", (0, 0, 2000.0))
    f.mode, f.goal = "loop", f.ship.at
    fly(sc, 5)
    assert not sc._foe(f) and f.quarry != 0                                    # (nor do their friends)
    sc.docked = "x"
    assert not sc.truce and "truce" not in u.you.more


def test_the_yacht_they_want_too():
    for luck, kept in ((0.1, False), (0.9, True)):
        u, sc, e, _ = losing(kind="cruiser")
        assert sc.demand
        sc.rng.random = lambda: luck
        assert sc.give_up() and u.ship.kind == B.YACHT and bool(sc.truce) == kept
        assert (e.quarry == 0) != kept and next(q for q in sc.events if q[0] == "given up")[3] == kept
        sc.hurt(e, 1.0)
        assert not sc.truce                                                    # (you shot at them)


def test_you_say_no():
    u, sc, e, _ = losing()
    sc.step(0.05, fire=True)
    assert sc.demand is None and got(sc, "refused") and e.quarry == 0 and not sc.give_up()
    fly(sc, 3)
    assert sc.demand is None                                                   # (they only ask once)
    u, sc, e, _ = losing()
    out = fly(sc, B.TERMS + 1, lambda: sc.demand is None)
    assert any(q[0] == "refused" for q in out) and u.ship.kind == "corvette"


def test_nobody_asks_if_its_left_out():
    u, sc, _ = space(flown="corvette")
    u.turn("demands", False)
    e = foe(sc, "fighter", (0, 0, 2500.0))
    e.mode, e.quarry, sc.hull = "fight", 0, 0.4
    fly(sc, 1)
    assert sc.demand is None


def test_pods_between_ships_cant_be_hit():
    u, sc, (a,) = space("frigate", flown="corvette")
    h = crew.Hand(1, "A", "gunner", 3)
    u.ship.crew = [h]
    assert u.transfer([h], u.ship, a) == 1 and not sc.floats and not sc.pods   # (there's nothing out there to shoot at)
    foe(sc, "fighter", (0, 0, 2500.0))
    u.step(1.0)
    u.time += 3600
    for _ in range(20):
        u.step(1.0)
    assert [g.name for g in a.crew] == ["A"]


def test_told_to_hold_no_place_in_particular():
    u, sc, (a,) = space("frigate", flown="corvette")
    a.crew = [crew.Hand(1, "A", "pilot", 3)]
    a.order, a.task, a.to = "follow", "hold", None
    foe(sc, "fighter", (0, 0, 2500.0))
    fly(sc, 2)
    assert of(sc, a).quarry >= 0
