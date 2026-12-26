"""Crews and marines: hiring, learning, wages, and what they do for a ship."""
import json

from procibattle import crew, skirmish as K, universe as U


def rich(seed=4, kind="corvette"):
    u = U.Universe(seed)
    u.you.money, u.ship.kind = 5.0e6, kind
    return u


def test_every_class_has_work_for_its_berths():
    assert set(crew.BERTHS) == {*U.SHIPS, *U.SHIPS.only}
    for kind, (n, bunks) in crew.BERTHS.items():
        w = crew.wanted(kind)
        assert sum(w.values()) == n + bunks and min(w.values()) >= 0 and w["pilot"] >= 1
    assert crew.BERTHS["dreadnought"][0] >= 300


def test_who_is_looking_for_work():
    u = rich()
    p = u.places[u.you.place]
    some = u.recruits(p)
    assert len(some) > 40 and some == u.recruits(p) and {h.job for h in some} == set(crew.JOBS)
    assert sum(h.level == 1 for h in some) > len(some) / 2 and all(h.fee >= 10 * h.wage for h in some)
    h, money = some[0], u.you.money
    assert u.hire(h) and u.you.money == money - h.fee and not u.hire(h) and len(u.recruits(p)) == len(some) - 1
    u.step(crew.STAYS + 10)
    assert len({h.name for h in u.recruits(p)} & {h.name for h in some}) < 10


def test_berths_are_kept_to():
    u = rich()
    c = u.ship
    assert u.berths(c) == 7 and u.berths(c, "marine") == 6             # (you've one of the eight)
    got = sum(u.hire_many(j, 99) for j in crew.JOBS)
    assert got == len(c.crew) == 13 and not u.berths(c) and not u.berths(c, "marine")
    assert u.dismiss(c.crew[0], c) and len(c.crew) == 12


def test_a_poor_captain_hires_nobody():
    u = rich()
    u.you.money = 10.0
    assert u.hire_many("gunner", 5) == 0 and not u.ship.crew


def test_they_make_a_difference():
    u = rich()
    c = u.ship
    bare = c.spec(), c.hurts
    c.crew = [crew.Hand(i, "A", j, 5) for j, n in crew.wanted(c.kind).items() for i in range(n)]
    assert all(c.skill(j) == 1.0 for j in crew.JOBS)
    assert abs(c.hurts / bare[1] - 1.4) < 1e-6 and all(c.spec()[k] > bare[0][k] for k in ("agile", "fast"))
    p = u.places[u.you.place]
    g = next(g for g in p.room if p.stock[g] > 20)
    was, cost = u.you.money, p.quote(g, 10, "buy")
    assert u.buy(g, 10) == 10 and abs(was - u.you.money - cost * 0.97) < 1e-6
    was = u.you.money
    assert u.sell(g, 10) < cost * 0.97 and u.you.money > was             # (no money to be made of standing still)
    sc = K.Scene(u)
    sc.leave()
    sc.hull = 0.5
    for _ in range(300):
        sc.step(1 / 30)
    assert 0.51 < sc.hull < 0.53


def test_experience_and_promotion():
    u = rich()
    c = u.ship
    h = crew.Hand(1, "Oda", "gunner", knack=1.0)
    c.crew.append(h)
    assert h.title == "Gunner" and not h.ready and not u.promote(h)
    for _ in range(10):
        u.shot("reavers", "fighter")
    assert h.ready and u.risers() == [h]
    wage = h.wage
    assert u.promote(h) and h.level == 2 and h.wage > wage and h.title == "Second gunner"
    u.you.more["promote"] = True                                         # (or it's left to them)
    u.learn(c, "", 9999)
    assert h.level == 5 and not h.ready and h.title == "Chief gunner"


def test_payday():
    u = rich()
    c = u.ship
    c.crew = [crew.Hand(i, "A", "engineer") for i in range(4)]
    u.step(10)
    was, bill = u.you.money, u.payroll()
    u.step(crew.PAYDAY + 10)
    assert abs(was - bill - u.you.money) < 1e-6
    u.you.money = 0.0
    u.step(crew.PAYDAY * crew.PATIENCE + 10)
    assert len(c.crew) == 4 and c.crew[0].owed == 3
    u.docked(u.you.place)
    assert not c.crew and any("walked off" in t for _, t in u.news)


def test_changing_ships():
    u = rich(kind="scout")
    a = u.ship
    b = U.Craft(77, "fighter", "league", "Wren", a.system, a.place)
    u.you.ships.append(b)
    assert u.berths(a) == 0 and u.hire_many("pilot", 3, b) == 1
    assert u.take(b) and u.ship is b and not b.crew and len(a.crew) == 1  # (her pilot has the other now)
    b.kind = "corvette"
    assert u.move(a.crew[0], a, b) and not a.crew and len(b.crew) == 1


def test_kept_with_everything_else():
    u = rich()
    u.hire_many("marine", 4)
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert v.ship.crew == u.ship.crew and len(v.ship.crew) == 4
    assert len(v.recruits(v.places[v.you.place])) == len(u.recruits(u.places[u.you.place]))
    d = u.to_dict()
    for c in d["you"]["ships"]:
        del c["crew"]
    assert U.Universe.from_dict(d).ship.crew == []


def test_they_are_about_the_ship():
    import math

    from procibattle import outland
    from procibattle.hifi import habitat, hulls
    for kind, least in (("corvette", 3), ("frigate", 6), ("cruiser", 10)):
        inn = habitat.aboard(hulls.make(kind, "league", 0, 0.2))
        hands = [crew.Hand(i + 1, f"N{i}", j) for i, j in enumerate(list(crew.JOBS) * 20)]
        d = outland.Deck(inn, crew=hands)
        assert len(d.folk) >= least and {f.hand for f in d.folk} <= {h.id for h in hands}, (kind, len(d.folk))
        assert all(inn.floor(*f.at) is not None for f in d.folk if not f.stays)
        assert all(math.dist(a.at, b.at) > 0.3 for a in d.folk for b in d.folk if a is not b)
        assert outland.Deck(inn, crew=[]).folk == []
