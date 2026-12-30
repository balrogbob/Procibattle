"""On foot: planets, their creatures and landmarks, errands, crafting, bases, and people indoors."""
import json
import math

import pytest

np = pytest.importorskip("numpy")

from procibattle import deepspace as ds  # noqa: E402
from procibattle import outland as O  # noqa: E402
from procibattle import skirmish as K  # noqa: E402
from procibattle import universe as U  # noqa: E402


def land(seed=1, n=1):
    u = U.Universe(seed)
    town = [p for p in u.spots() if p.kind == "town"][n]
    return u, town, O.Outland(u, town.body, at=town)


def go(w, seconds, dt=1 / 30, **more):
    out = []
    for _ in range(int(seconds / dt)):
        w.u.step(dt)
        w.step(dt, **more)
        out += w.take()
    return out


def face(w, p):
    v = ds.sub(p, w.eye())
    w.ahead, w.pitch = w._flat(v), math.asin(ds.dot(ds.unit(v), w.up))


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_a_planet_to_live_on(seed):
    u, town, w = land(seed)
    assert len([m for m in w.mobs.values() if m.kind == "folk"]) == 4 + 5 * town.size
    assert {t.kind for t in w.things.values()} >= {"door", "folk"}
    near = w.sites_near(town.way, 3)
    assert len(near) >= 6 and near[0].key == w.sites_near(town.way, 3)[0].key
    jobs = w.board(town)
    assert 2 <= len(jobs) <= 4 and all(j["pay"] > 100 and j["title"] and j["text"] for j in jobs)
    assert [j["id"] for j in jobs] == [j["id"] for j in w.board(town)]
    assert w.accept(jobs[0]) == "" and jobs[0]["id"] not in [j["id"] for j in w.board(town)]
    assert abs(ds.size(w.p) - w.R - w.high(w.up)) < 0.01 and w.high(w.up) > 1.0


def test_the_ground_is_what_is_drawn():
    _, _, w = land(1)
    for i in range(12):
        d = w.put_flat(w.up, 37.0 * i, 91.0 * i)
        assert abs(w.high(d) - float(w.ground.height(np.array([d]))[0])) < 0.6


def test_walking_running_and_flying_a_little():
    _, _, w = land(1)
    a = w.p
    go(w, 4, move=(0, 1))
    walked = math.dist(a, w.p)
    a = w.p
    go(w, 4, move=(0, 1), run=True)
    assert 9 < walked < 15 and 20 < math.dist(a, w.p) < 28
    low, best = ds.size(w.p), 0.0
    for _ in range(60):
        go(w, 1 / 30, jump=True)
        best = max(best, ds.size(w.p) - low)
    assert 4 < best < 30 and w.f["jet"] < 0.4
    go(w, 6)
    assert w.on and w.f["jet"] == 1.0


def test_arms_that_pull_through_water():
    """Swimming by hand: ahead with a pull that way, and under for as long as you mean to be."""
    for seed in range(1, 9):
        u = U.Universe(seed)
        towns = [p for p in u.spots() if p.kind == "town"]
        w = next((w for w in (O.Outland(u, p.body, at=p) for p in towns) if w.sea), None)
        if w is not None:
            break
    w.mobs, w.high = {}, lambda d: -60.0                 # (out at sea)
    w._floor = lambda p: None
    w.p, w.vel = ds.mul(w.up, w.R - 1.4), O.ZERO
    go(w, 3)
    floats, a = w.water, w.p
    assert 1.1 < floats < 1.6
    w.pull = ds.mul(w.ahead, 1.5)
    go(w, 2)
    assert 1.5 < math.dist(a, w.p) < 4 and w.water < 1.7
    w.pull = ds.mul(w.up, -1.5)
    go(w, 3)
    assert w.water > floats + 2.5
    w.pull = O.ZERO
    go(w, 8)
    assert abs(w.water - floats) < 0.3


def test_mining_and_making():
    u, town, w = land(1)
    w.go_to(w.put_flat(town.way, 600.0, 300.0))
    n = min(w.nodes.values(), key=lambda n: math.dist(n.p, w.p))
    w.go_to(ds.unit(ds.add(n.p, w.right(), 2.0)))
    for _ in range(30 * 30):
        face(w, ds.add(n.p, w.up, 0.7))
        go(w, 1 / 30, dig=True)
        if n.key not in w.nodes:
            break
    assert n.key not in w.nodes and n.key in w.f["taken"] and sum(u.you.pack.values()) > 130
    O.give(u, "ore", 30)
    ore = u.you.pack["ore"]
    assert O.craft(u, "metal") == 1 and u.you.pack["ore"] == ore - 3 and O.craft(u, "circuit") == 0
    u.you.money = 5000
    O.give(u, "fibre", 20)
    O.give(u, "metal", 10)
    assert O.upgrade(u, "suit") and w.f["gear"]["suit"] == 1 and u.you.money == 4600
    assert O.buy(u, "medkit", 2) == 2 and O.sell(u, "medkit", 1) == 1 and u.you.money < 4600
    w.f["health"] = 30
    assert O.eat(u, "medkit") and w.f["health"] == 90 and not O.eat(u, "filter")
    assert O.give(u, "stone", 10**6) < 10**6 and O.slots(u.you.pack) == w.f["slots"]


def fight(w, s, seconds=60):
    w.go_to(w.put_flat(s.d, 40.0, 0.0))
    out = []
    for i in range(seconds * 30):
        foes = [m for m in w.mobs.values() if m.site == s.key and m.mode != "down"]
        if not foes:
            break
        m = min(foes, key=lambda m: math.dist(m.p, w.p))
        face(w, ds.add(m.p, w.up, m.size * 0.5 + m.lift))
        w.f["health"] = 100.0
        out += go(w, 1 / 30, move=(math.sin(i / 20), float(math.dist(m.p, w.p) > 25)), fire=True)
    return out


def test_a_camp_a_ruin_and_what_they_keep():
    u, town, w = land(1)
    u.you.pack["cell"] = 200
    w.f["gun"] = "rifle"
    w.f["guns"].append("rifle")
    for kind, thing in (("camp", "crate"), ("ruin", "relic")):
        s = next(s for s in w.sites_near(town.way, 4) if s.kind == kind)
        w.accept(
            dict(id=kind, kind="clear", title=kind, text="", owner="league", like=0.02, back=False, until=0.0,
                 goal=u._goal("clear", s.key), pay=500.0, **{"from": town.id}))
        money = u.you.money
        got = [e[0] for e in fight(w, s)]
        assert "alarm" in got and "cleared" in got and ("hurt" in got or kind == "ruin"), kind
        assert u.you.money >= money + 500 and not any(j["id"] == kind for j in u.you.jobs)
        t = next(t for t in w.things.values() if t.kind == thing and t.site.key == s.key)
        assert w.use(t) == thing and t.key not in w.things
        w.go_to(town.way)
        w.go_to(w.put_flat(s.d, 40.0, 0.0))
        assert not any(m.site == s.key for m in w.mobs.values()) and t.key not in w.things


def test_creatures():
    u, town, w = land(1)
    kinds = O.species_of(u, 0, town.body)
    assert 5 <= len(kinds) <= 7 and [s.name for s in kinds] == [s.name for s in w.species]
    w.go_to(w.put_flat(town.way, 900.0, 900.0))
    shy, bold = min(kinds, key=lambda s: s.bold), max(kinds, key=lambda s: s.bold)
    a = w._beast(shy, w.put(w.up, 0.0, -12.0))
    face(w, ds.add(a.p, w.up, shy.size * 0.5 + a.lift))
    w.step(1 / 60, scan=True)                       # (one press will do)
    got = go(w, 1.5)
    assert any(e[0] == "species" for e in got) and shy.key in u.you.found
    a.mode, a.t, far = "flee", 5.0, math.dist(a.p, w.p)
    go(w, 3)
    assert math.dist(a.p, w.p) > far + 3
    b = w._beast(bold, w.put(w.up, 0.0, 9.0))
    b.mode, b.t = "fight", 60.0
    got = go(w, 8)
    assert any(e[0] == "hurt" for e in got) and w.f["shield"] < 60
    w.strike(b, 1000)
    assert b.mode == "down" and u.you.pack["meat"] >= 1 and u.you.tally["beast"] == 1


def test_knives_and_grenades():
    u, town, w = land(1)
    w.go_to(w.put_flat(town.way, 900.0, 900.0))
    m = w._beast(max(w.species, key=lambda s: s.bold), w.put(w.up, 0.0, 5.0))
    w.mobs = {m.id: m}
    side = ds.unit(ds.cross(w.up, w.ahead))
    m.p, m.pet, m.lift = ds.add(w.p, w.ahead, 1.2), False, 0.0
    chest = ds.add(ds.add(w.p, w.up, m.size * 0.5), w.ahead, 0.3)
    was = m.health = 500.0
    assert w.stab(chest, side) is None and w.stab(chest, w.ahead) is m and 0 < was - m.health < 80
    u.you.pack["grenade"] = 1
    m.p, was = ds.add(w.p, w.ahead, 9.0), m.health
    assert w.throw(None, ds.add(ds.mul(w.ahead, 9.0), w.up, 1.0)) and not w.throw() and w.shells[0].what == "grenade"
    for _ in range(200):
        w._fly_shells(1 / 60)
    assert not w.shells and any(e[0] == "boom" for e in w.events) and m.health < was - 15


def test_dying_is_not_the_end():
    u, town, w = land(1)
    w.go_to(w.put_flat(town.way, 4000.0, 0.0))
    u.you.pack["ore"] = 90
    w.hurt(500, "Vorn")
    assert w.f["health"] == 70 and u.you.pack["ore"] == 60 and math.dist(w.up, town.way) * w.R < 20


def test_a_base():
    u, town, w = land(1)
    assert isinstance(w.found(), str)
    w.f["slots"] = 60
    for g in ("stone", "timber", "fibre", "metal", "glass", "circuit", "crystal"):
        O.give(u, g, 300)
    w.go_to(w.put_flat(town.way, 1500.0, 200.0))
    b = w.found("Lowfield")
    assert not isinstance(b, str) and u.you.pack["stone"] == 280
    q = lambda kind, x=0, y=0, z=0, r=0: w.build(b, dict(kind=kind, x=x, y=y, z=z, r=r))
    assert not any((q("floor"), q("wall", r=0), q("wall", r=1), q("window", r=3), q("doorway", r=2), q("roof")))
    assert q("wall", r=0) == q("doorway", z=1, r=2) == "There's one there"
    assert q("floor", 4, 1, 4) == "Nothing's holding it up" and q("bed", 5, 1) == "It needs a floor"
    assert not any((q("extractor", 2), q("bed", -2), q("turret", -1), q("pad", 0, 0, 4), q("floor", 1), q(
        "stair", 1), q("floor", 1, 1, 1)))

    def stand(x, z, ahead, y=0.3):
        w.p = w.of_base(b, x, y, z)
        w.up, w.vel, w.ahead = ds.unit(w.p), K.ZERO, ds.mul(w.axes(b)[2], ahead)

    stand(0, 0, 1)
    go(w, 2, move=(0, 1))
    assert 1.2 < w.in_base(b, w.p)[2] < 1.8 and w.sheltered  # the wall stops you
    stand(0, 0, -1)
    go(w, 2, move=(0, 1))
    assert w.in_base(b, w.p)[2] < -4  # and the doorway doesn't
    stand(4, -2.3, 1)
    go(w, 2, move=(0, 1))
    assert w.in_base(b, w.p)[1] > 3.0  # up the stair
    bed = next(t for t in w.things.values() if t.kind == "bed")
    assert w.use(bed) == "bed"
    w.sleep(bed)
    u.step(400)
    w._works()
    assert b["store"]["ore"] > 30 and w.store(b, "ore", -20) == 20 and w.store(b, "ore", 5) == 5
    n = len(b["pieces"])
    w.unbuild(b, b["pieces"][-1])
    assert len(b["pieces"]) == n - 1
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    again = O.Outland(v, town.body, at=tuple(v.you.more["foot"]["at"][2:]))
    assert len(again.bases()) == 1 and again.base_near() and abs(again.high(tuple(b["way"])) - b["high"]) < 0.05


def test_the_skiff():
    u, town, w = land(1)
    u.you.money = 3000
    w.go_to(w.put_flat(town.way, 1500.0, 0.0))
    assert w.buy_skiff() and u.you.money == 400
    w.use(O.Thing("skiff", "skiff", w.p, "Skiff"))
    a = w.p
    go(w, 10, move=(0, 1), run=True)
    assert w.riding and math.dist(a, w.p) > 200
    w.get_off()
    assert not w.riding and any(m[0] == "skiff" and m[3] < 20 for m in w.markers())


def test_errands_done_by_hand():
    u, town, w = land(1)
    j = dict(id="g", kind="gather", title="Ore", text="", owner="league", like=0.02, back=False, until=0.0, item="ore",
             pay=300.0, goal=u._goal("hand", f"{town.id}:ore", 20), **{"from": town.id})
    w.accept(j)
    O.give(u, "ore", 12)
    money = u.you.money
    assert w.hand(town) == 12 and u.you.money == money
    O.give(u, "ore", 12)
    assert w.hand(town) == 8 and u.you.money == money + 300 and u.you.pack["ore"] == 4
    lost = next(s for s in w.sites_near(town.way, 4) if s.kind == "lost")
    w.go_to(w.put_flat(lost.d, 1.5, 0.0))
    t = next(t for t in w.things.values() if t.kind == "lost")
    kits = u.you.pack["medkit"]
    assert w.use(t) == "lost" and u.you.pack["medkit"] == kits - 1 and u.you.tally["rescue"] == 1


def test_landing_and_towns_that_turn_with_their_planet():
    u = U.Universe(1)
    sc = K.Scene(u)
    town = next(p for p in u.spots() if p.kind == "town")
    w = O.Outland(u, town.body, at=town)
    sc.ground = lambda b, d: (w.high(d), w.slope(d))
    sc.leave()
    b = sc.space.bodies[town.body + 1]
    sc._spin()
    sc.ship.at = b.above(b.outside(town.way), 9000.0)
    sc.ship.sense()
    sc.auto = ("land", town.id)
    for _ in range(30 * 240):
        sc.step(1 / 30)
        if sc.docked:
            break
    assert sc.docked == town.id and sc.hull == 1.0
    sc.rest(600)
    assert ds.size(sc.rel(town.at)) < town.size * 200 + 4000 and b.turned > 0.5
    before = w.sun(sc)
    sc.rest(700)
    assert abs(w.sun(sc) - before) > 0.05
    d = w.put_flat(town.way, 800.0, 0.0)
    sc.set_down(town.body, d, w.high(d), 2.0)
    assert sc.landed == b.name and sc.ship.landed and not sc.docked


def test_people_indoors():
    habitat = pytest.importorskip("procibattle.hifi.habitat")
    u = U.Universe(1)
    for kind, what in (("bar", "bar"), ("shop", "goods"), ("office", "missions"), ("yard", "ships")):
        d = O.Deck(habitat.make(kind, "league", 1, 0.2).inside(), "league", 3)
        who = next(f for f in d.folk if f.what == what)
        assert who.name and d.inn.floor(*d.at) is not None
        for _ in range(300):
            d.step(1 / 30)
            d.walk((0, 1), 1 / 30)
        assert d.inn.floor(*d.at) is not None
        d.at = who.at[0] + math.sin(who.yaw) * 1.6, who.at[1] + math.cos(who.yaw) * 1.6
        d.yaw = who.yaw + math.pi
        assert d.near() is not None
    for f in U.FACTIONS:
        assert all(O.chat(u, "", f) for _ in range(20))


def test_jumping_indoors():
    habitat = pytest.importorskip("procibattle.hifi.habitat")
    d = O.Deck(habitat.make("bar", "league", 1, 0.2).inside(), "league", 3)
    floor, ys = d.y, []
    d.walk((0, 0), 1 / 60, jump=1)
    for _ in range(60):
        d.walk((0, 0), 1 / 60)
        ys.append(d.y - floor)
    assert 0.55 < max(ys) < 0.72 and ys[-1] == 0 == d.lift
    high = d.inn.where(*d.at).high
    d.walk((0, 0), 1 / 60, jump=5.0)  # (as hard as machine legs can: not through the ceiling)
    assert max((d.walk((0, 0), 1 / 60), d.y - floor)[1] for _ in range(200)) <= high - 1.85 + 1e-6
    d.y = floor + 1.0  # put down on something: it's the floor from now on, till a step takes you off it
    d.walk((0, 0), 1 / 60)
    assert floor < d.y < floor + 1.0


def test_things_afield():
    afield = pytest.importorskip("procibattle.hifi.afield")
    for k in afield.KINDS:
        a = afield.make(k, "aumbrel", 2).arrays()
        assert len(a["idx"]) and np.isfinite(a["pos"]).all() and a["idx"].max() < len(a["pos"])
        n = np.linalg.norm(a["nor"], axis=1)
        assert (abs(n - 1) < 0.02).mean() > 0.98, k
    assert set(afield.PIECES) == set(O.PIECES) and afield.GATE == K.GATE
    for style in U.FACTIONS.values():
        assert len(afield.make("wall", style["style"]))
    assert "cave" in afield.SITES
    assert not set(O.SITES) - set(afield.SITES) - {"homestead", "vein"}


@pytest.mark.parametrize("n", (0, 1))
def test_nobody_walks_through_a_building(n):
    """Folk go round what's in their way, strolling or running from you."""
    u, town, w = land(3, n)
    folk = [m for m in w.mobs.values() if m.kind == "folk"]

    def inside(m):
        return math.dist(w._outside(m.p, -0.2), m.p) > 0.05

    houses = [b for b in w.layout(town).places if b.kind in O.OPEN]
    assert houses and all(math.dist(w._outside(w.put(town.way, *b.at)), w.put(town.way, *b.at)) > 2 for b in houses)
    for _ in range(300):
        w.step(0.05)
        assert not any(inside(m) for m in folk)
    # straight at the back of a house, from the front of it
    m, b = folk[0], max(houses, key=lambda b: math.hypot(*b.at))
    far = math.hypot(*b.at)
    on = [b.at[i] / far for i in (0, 1)]
    m.p = w._outside(w.put(town.way, *(b.at[i] - on[i] * b.r for i in (0, 1))))
    w.p = w.put(town.way, *(b.at[i] - on[i] * (b.r + 8) for i in (0, 1)))
    began, gone = m.p, 0.0
    for _ in range(240):
        for o in folk:
            o.mode, o.t = "flee", 9.0
        was = m.p
        w.step(0.05)
        gone += math.dist(was, m.p)
        assert not any(inside(o) for o in folk)
    assert gone > 40 and math.dist(began, m.p) > b.r  # (it kept running, and got past)


def test_low_and_round_corners():
    """What somebody can shoot at of you, and how near they must be to notice."""
    _, _, w = land()
    e = ds.cross(w.up, w.ahead)
    a = ds.add(ds.add(w.p, e, 12.0), w.up, 1.4)
    w.hidden = lambda a, b: False
    b, easy, clear = w.meant(a)
    assert easy == 1.0 and clear and math.dist(b, ds.add(w.p, w.up, 1.1)) < 1e-6 and w.sights() == w.eye()
    w.low = 0.7
    b, easy, clear = w.meant(a)
    assert easy == pytest.approx(0.55) and ds.dot(ds.sub(b, w.p), w.up) == pytest.approx(0.54)
    assert ds.dot(ds.sub(w.eye(), w.sights()), w.up) == pytest.approx(0.7) and w._hushed() < 1
    w.cover = lambda a, b: (1.0, 2.0, 3.0)
    assert w.meant(a) == ((1.0, 2.0, 3.0), 0.0, False)
    w.cover, w.low = None, 0.0
    w.hidden = lambda a, b: ds.dot(ds.sub(b, w.p), e) < 0.2  # (behind a corner)
    assert w.meant(a) is None
    w.lean = ds.mul(e, 0.4)
    b, easy, clear = w.meant(a)
    assert easy == 0.5 and clear and ds.dot(ds.sub(b, w.p), e) == pytest.approx(0.4)
