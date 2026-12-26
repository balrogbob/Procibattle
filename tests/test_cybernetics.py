"""Machines in people, robots among the crew, and what goes wrong with them."""
import json
import random

import pytest

from procibattle import crew, cybernetics as C, outland as O, robots as R, storming as S, universe as U
from procibattle.hifi import habitat, hulls
from test_storming import DT, away, fly, play, shooter


@pytest.fixture(scope="module")
def rooms():
    return {k: habitat.aboard(hulls.make(k, "patched", 0, 0.2)) for k in ("frigate", "corvette", "hauler")}


def rich(seed=5, money=5e6):
    u = U.Universe(seed)
    u.you.money = money
    return u


def city(u):
    return next(p for p in u.places.values() if p.has.get("city"))


def test_parts_are_rolled_like_guns():
    for slot in C.SLOTS:
        a, b = C.part(slot, 3, "rare", 7), C.part(slot, 3, "rare", 7)
        assert a == b and a["slot"] == slot and C.lines(a)
        best = {r: C.part(slot, 3, r, 7) for r in ("common", "rare", "legendary")}
        for s in C.STATS[slot]:
            assert abs(best["common"]["stats"][s]) < abs(best["rare"]["stats"][s]) < abs(best["legendary"]["stats"][s])
        assert best["common"]["value"] < best["rare"]["value"] < best["legendary"]["value"]
        assert best["legendary"]["says"] and not best["common"]["says"]
    many = [C.part("arms", 1, None, i)["rarity"] for i in range(400)]
    assert many.count("common") > many.count("rare") > 0


def test_who_does_it():
    few = set()
    for seed in range(30):
        u = U.Universe(seed)
        backs = [p for p in u.places.values() if u.surgeon(p) == "alley"]
        few.add(len(backs))
        assert all(p.dock for p in backs)
        assert all((u.surgeon(p) == "clinic") == bool(p.has.get("city")) for p in u.places.values() if p not in backs)
    assert few == {1, 2}
    u = U.Universe(3)
    assert u.alley_clue(random.Random(1)) and u.you.more["cyber"]["heard"]
    C.settings(u)["on"] = False
    assert not any(u.surgeon(p) for p in u.places.values())


def test_a_part_put_in_and_taken_out():
    u = rich()
    p = city(u)
    some = u.implants(p)
    assert len(some) == 12 and {q["slot"] for q in some} == set(C.SLOTS)
    q, was = some[1], C.body(u)
    cost = u.implant_cost(p, q)
    assert u.implant(p, q) == "well" and u.you.money == 5e6 - cost
    assert C.body(u)["hurt"] > was["hurt"] and len(u.implants(p)) == 11
    other = C.part("arms", 5, "epic", 3)
    C.spares(u).append(other)
    assert u.implant_cost(p, other) < other["value"] and u.implant(p, other) == "well"
    assert C.augments(u)["arms"]["seed"] == other["seed"] and C.spares(u) == [q]
    assert u.sell_part(p, C.spares(u)[0]) > 0 and not C.spares(u)
    assert u.take_out(p, "arms") and C.body(u)["hurt"] == 1.0
    u.you.money = 0
    assert u.implant(p, u.implants(p)[0]) == ""
    port = next(o for o in u.places.values() if o.dock and not u.surgeon(o))
    u.you.money = 1e6
    assert not u.implants(port) and u.implant(port, C.spares(u)[0]) == "" and u.convert(port) == ""


def test_the_back_alley_is_cheaper_and_sometimes_wrong():
    u = rich()
    p = next(o for o in u.places.values() if u.surgeon(o) == "alley")
    assert u.convert_cost(p) < u.convert_cost(city(u))
    how = set()
    for i in range(80):
        q = C.part("skin", 1, "common", i)
        C.spares(u).append(q)
        how.add(u.implant(p, q))
        got = C.augments(u)["skin"]
        assert bool(got.get("botched")) == (got["stats"]["hard"] < q["stats"]["hard"] * 0.9)
    assert how == {"well", "badly"}


def test_full_conversion():
    u = rich()
    p, likes = city(u), dict(u.you.likes)
    f = O.foot(u)
    f["health"], u.you.pack = 40.0, {"medkit": 2, "metal": 2, "scrap": 4, "cell": 100}
    assert u.convert(p) == "well" and u.convert(p) == "" and u.you.money == 5e6 - C.CONVERSION
    assert C.most(u) == 300 == f["health"] and C.airless(u) and C.borg(u)["power"] == 1.0
    assert u.you.likes["aumbrel"] < likes["aumbrel"] and u.you.likes["engine"] > likes["engine"]
    f["health"] = 100.0
    assert not O.eat(u, "medkit") and C.mend(u) == "metal" and C.mend(u) == "scrap" and C.mend(u) == ""
    assert f["health"] == 170.0
    low = [C.run(u, 60.0) for _ in range(60)]
    assert "low" in low and "flat" in low and low.index("low") < low.index("flat")
    assert C.body(u)["run"] < 1 and C.shield(u) == 0
    assert C.charge(u) and C.borg(u)["power"] == 0.5 and C.body(u)["run"] > 1.2 and not C.charge(u)
    C.settings(u)["trade"] = False
    assert O.eat(u, "medkit") and C.run(u, 9999) == "" and C.borg(u)["power"] == 1.0
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert C.borg(v) and C.most(v) == 300


def test_a_borg_in_space_and_aboard():
    from procibattle import skirmish
    for made in (False, True):
        u = rich(7)
        if made:
            O.foot(u)["borg"] = {"power": 0.4}
        sc = skirmish.Scene(u)
        sc.leave() if sc.docked else None
        air = u.you.more["air"] = 100.0
        c = sc.bail()
        assert c or sc.suited
        if sc.suited:
            u.you.more["air"] = air
            for _ in range(60):
                sc.step(0.1)
            assert (sc.air == air) == made
    u = rich(7)
    O.foot(u)["borg"] = {"power": 0.4}
    u.step(120)
    assert C.borg(u)["power"] == 1.0


def test_what_a_hit_does():
    u = rich()
    C.augments(u)["skin"] = C.part("skin", 5, "legendary", 1)
    C.augments(u)["mind"] = C.part("mind", 5, "legendary", 1)
    C.augments(u)["heart"] = C.part("heart", 5, "legendary", 1)
    r = random.Random(1)
    hits = [C.soak(u, 10.0, r) for _ in range(400)]
    assert 30 < hits.count(0.0) < 95 and 0 < max(hits) < 9.0
    f = O.foot(u)
    f["health"] = 0.0
    assert C.spared(u) and f["health"] >= 30 and not C.spared(u)
    u.time += C.WIND + 1
    assert C.spared(u)


# ---------------------------------------------------------------------- the crews
def test_what_theyre_worth_and_cost():
    a, b, c, d = [crew.Hand(i, "A", "marine", 1, make=m) for i, m in enumerate(("", "robot", "cyborg", "borg"))]
    assert [R.strength(h) for h in (a, b, c, d)] == [1, 5, 10, 20]
    assert a.wage < b.wage < c.wage < d.wage


def test_robots_look_for_work():
    u = rich(2)
    some = []
    for i in range(6):
        u.time = i * crew.STAYS + 1
        u._pool = {}
        some += u.recruits(city(u))
    robots = [h for h in some if h.make == "robot"]
    assert 0.15 < len(robots) / len(some) < 0.35 and any(h.make == "cyborg" for h in some)
    assert 0 < sum(h.rogue for h in robots) < len(robots) * 0.25
    assert not any(h.rogue for h in some if h.make != "robot")
    C.settings(u)["on"] = False
    u._pool = {}
    assert not any(h.make for h in u.recruits(city(u)))


def crewed(n=6, **more):
    u = rich(4)
    c = u.ship
    c.crew = [crew.Hand(100 + i, f"M{i}", "marine") for i in range(n)]
    c.crew.append(crew.Hand(7, "Tessel-41", "engineer", make="robot", **more))
    return u, c


def test_hired_as_they_are():
    u, c = crewed(0)
    u._sign(crew.Hand(-3, "Oro-12", "marine", 2, make="robot", rogue=True, mood=0.7), c)
    h = c.crew[-1]
    assert (h.make, h.rogue, h.mood, h.name) == ("robot", True, 0.7, "Oro-12") and h.id > 0
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert v.ship.crew[-1].make == "robot" and v.ship.crew[-1].rogue


def test_one_thats_treated_well_never_turns():
    u, c = crewed(rogue=True)
    u.step(4 * crew.PAYDAY)
    assert u.mutiny is None and c.crew[-1].mood > 0.7
    assert u.bonus(c) > 0 and c.crew[-1].mood == 1.0


def test_one_that_isnt_paid_does():
    for rogue in (False, True):
        u, c = crewed(rogue=rogue)
        u.you.money = 0
        snapped = False
        for _ in range(500):
            u.step(5)
            u.you.money = 0
            c.place = ""  # (nobody walks off)
            if u.mutiny:
                snapped = True
                break
        assert snapped == rogue
        if rogue:
            assert not any(h.make == "robot" for h in c.crew)
            for _ in range(60):
                u.step(5)
            assert u.mutiny is None


@pytest.mark.parametrize("how", ["attack", "hack"])
def test_left_to_itself(how):
    u, c = crewed(0, rogue=True)
    c.crew += [crew.Hand(200 + i, f"G{i}", "gunner") for i in range(5)]
    c.place = ""
    q = u.snap(c, next(h for h in c.crew if h.make))
    q["how"] = how
    u.rng = random.Random(3)
    seen = set()
    for _ in range(60):
        u._robots_step(5.0)
        if u.mutiny:
            seen |= set(u.mutiny["hacked"])
    assert u.mutiny is None and (len(c.crew) < 5 if how == "attack" else seen)


def test_your_crew_can_have_it_done_too():
    u, c = crewed(2)
    p = city(u)
    c.place = u.you.place = p.id
    h, robot = c.crew[0], c.crew[-1]
    assert u.refit(p, c, h, "cyborg") and h.make == "cyborg" and u.refit_cost(p, h, "borg") == 110000
    assert u.refit(p, c, h, "borg") and not u.refit(p, c, h, "cyborg") and not u.refit(p, c, robot, "borg")


# ---------------------------------------------------------------------- aboard
def test_a_few_of_theirs_are_too():
    u = rich()
    foes = R.chromed(u, [1] * 40000, random.Random(1))
    assert 0.008 < sum(n > 5 for n in foes) / 40000 < 0.012 and set(foes) == {1, 10, 20}
    assert [R.kind_of(n) for n in (3, 10, 20)] == ["", "cyborg", "borg"]
    u, sc, e, r = away()
    was = sc.odds(r)
    r.men[0][1].make = "borg"
    assert sc.odds(r) > was


def test_you_meet_one(rooms):  # noqa: F811
    u, sc, e, r = away()
    sc.auto = ("pod", e.id)
    fly(sc, 120, lambda: r.state == "fight")
    r.foes = [10, 20, 1, 1]
    f = sc.go_in(rooms["frigate"], "reavers")
    made = {o.make: o for o in f.up("theirs")}
    assert made["borg"].hits == 20 and made["borg"].level == 5 and made["cyborg"].hits == 10
    f._hit(made[""], True)
    assert not C.spares(u)
    for _ in range(10):
        f._hit(made["cyborg"], True)
    assert len(C.spares(u)) == 1 and ("part", C.spares(u)[0]) in f.take()


def test_joining_a_fight_thats_going_badly(rooms):  # noqa: F811
    from test_boarding import open_up, ready
    u, sc, e = ready("frigate", n=12, level=1)
    open_up(sc, e)
    assert not sc.may_join()
    r = sc.board(e)
    fly(sc, 200, lambda: r.state == "fight")
    r.foes = [5] * 40
    assert sc.may_join() and sc.join_raid() is r and sc.podded and not r.you and not sc.may_join()
    sc._killed = lambda c, h: None
    sc.auto = ("pod", e.id)
    r.left = 60.0
    out = fly(sc, 60, lambda: r.you)
    assert r.you and ("storm", e.id) in out
    f = sc.go_in(rooms["frigate"], "reavers")
    assert len(f.up("yours")) == min(S.ABREAST, len(r.men))
    assert f.theirs_left == len(r.foes)
    assert sc.go_home() and sc.raid is None and not sc.podded


def test_they_ask_for_help():
    from test_boarding import open_up, ready
    u, sc, e = ready("frigate", n=12, level=1)
    open_up(sc, e)
    r = sc.board(e)
    fly(sc, 200, lambda: r.state == "fight")
    r.foes = [5] * 60
    r.said = 99.0
    out = fly(sc, 4, lambda: r.asked)
    assert r.asked and ("help", e.id) in out


def deck_of(u, inn):
    return O.Deck(inn, "league", 1, crew=u.ship.crew)


def test_you_go_after_it(rooms):  # noqa: F811
    from test_boarding import ready
    u, sc, e = ready("frigate", n=6, level=2)
    c, inn = u.ship, rooms["frigate"]
    h = crew.Hand(900, "Tessel-41", "engineer", make="robot", rogue=True)
    c.crew += [h, *(crew.Hand(300 + i, f"G{i}", "gunner") for i in range(6))]
    assert not sc.may_face() and sc.face(inn, deck_of(u, inn)) is None
    q = u.snap(c, h)
    q["hacked"] = ["shields", "engines"]
    sc.shield = 1.0
    sc.step(0.1)
    assert sc.shield < 0.02 and sc.may_face()
    deck = deck_of(u, inn)
    f = sc.face(inn, deck)
    assert f.at == deck.at and f.wolf.make == "robot" and f.wolf.hits == 5 and sc.within
    meek = [o for o in f.folk if o.meek]
    assert meek and [o for o in f.up("yours") if not o.meek and o.entry]
    t = u.time
    u._robots_step(200.0)
    assert u.mutiny and u.time == t  # (it's yours to see to)
    out = play(sc, f, 120, shooter, lambda: f.over)
    assert f.over == "won", out[-4:]
    assert sc.quiet_again() == ("mutiny", True, None) and u.mutiny is None
    assert not sc.within and sc.quiet_again() is None


def test_not_what_they_look_like(rooms):  # noqa: F811
    from procibattle import skirmish
    seen = 0
    for seed in range(12):
        u = rich(seed)
        C.settings(u)["impostor"] = 1.0
        for p in u.places.values():
            if u.impostor(p):
                seen += 1
                assert u.on_the_rim(p.system) and not p.has.get("city") and p.kind in ("outpost", "refinery", "town")
        assert not u.impostor(city(u))
    assert seen > 12
    p = next(q for q in u.places.values() if q.dock and u.impostor(q) and not u.hostile("you", q.owner))
    u.you.system, u.you.place, u.ship.place = p.system, p.id, p.id
    sc = skirmish.Scene(u)
    assert sc.docked == p.id
    inn = rooms["hauler"]
    deck = O.Deck(inn, p.owner, 4, 1.0)
    for i in range(600):
        if sc.watch(deck, 0.1):
            break
    assert 12 < i * 0.1 < 26
    n, money = len(deck.folk), u.you.money
    f = sc.unmask(inn, deck)
    assert f.wolf.hits == R.WOLF and n - 3 <= len(f.folk) <= n and not u.impostor(p)
    assert ("unmasked", f.wolf.name) in sc.events
    for _ in range(900):  # it goes for them
        O.foot(u)["health"] = 100.0
        f.step(DT)
    assert f.lost > 0
    while f.wolf.down < 0:
        f._hit(f.wolf, True)
    f.step(DT)
    how, won, got = sc.quiet_again()
    assert how == "impostor" and won and got in C.spares(u) and u.you.money == money + R.REWARD


def test_and_in_a_town():
    u = rich(3)
    C.settings(u)["impostor"] = 1.0
    p = next(q for q in u.places.values() if q.kind == "town" and u.impostor(q))
    land = O.Outland(u, p.body, at=p, system=p.system)
    m = next(m for m in land.mobs.values() if "wolf" in m.look)
    assert m.kind == "folk" and 12 <= m.look["wolf"] <= 25.0
    for _ in range(40 * 30):
        O.foot(u)["health"] = 100.0
        land.dead = False
        land.step(DT)
        if m.kind == "wolf" and any(o.kind == "folk" and o.mode == "down" for o in land.mobs.values()):
            break
    assert m.kind == "wolf" and m.look["make"] == "wolf" and not u.impostor(p)
    assert any(o.kind == "folk" and o.mode == "down" for o in land.mobs.values())
    money = u.you.money
    land.strike(m, 2000)
    assert m.mode == "down" and u.you.money == money + R.REWARD and C.spares(u)


def test_raiders_with_machines_in_them():
    u = rich(3)
    C.settings(u)["chance"] = 1.0
    p = next(q for q in u.places.values() if q.kind == "town")
    land = O.Outland(u, p.body, at=p, system=p.system)
    m = land._mob("raider", land.p, 1, 70.0, name="Reaver", look=dict(people="patched", role="guard"))
    land._chrome(m)
    assert m.look["make"] in ("cyborg", "borg") and m.health >= 420
    land.strike(m, 9999)
    assert m.mode == "down" and len(C.spares(u)) == 1


def test_what_they_look_like():
    from procibattle.hifi import people
    plain = people.make("human", "crew", 3, 0.2)
    for make in ("robot", "cyborg", "borg", "wolf"):
        who = people.make(people.made("human", make), "crew", 3, 0.2)
        assert len(who.arrays["pos"]) and who is not plain and who.pose("walk", 0.4).shape == plain.pose("walk").shape
    assert people.made("aumbrel", "cyborg") == "aumbrel*cyborg" and people.made("cut", "borg") == "borg"
    assert people.made("human") == "human" and people.make("borg", "armour", 2, 0.2)
    with pytest.raises(ValueError):
        people.make("human*teapot")
