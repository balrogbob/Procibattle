"""Cyber cities: their plan, who lives there, their cars, gangs, police, work, tales, shops and homes."""
import json
import math
import random

import pytest

from procibattle import deepspace as ds
from procibattle import citycars, citylife, citytales, cybercity, emporium, mechs, outland, universe

DT = 1 / 30


@pytest.fixture(scope="module")
def world():
    u = universe.Universe(seed=11, size=14)
    return json.dumps(u.to_dict())


@pytest.fixture
def land(world):
    u = universe.Universe.from_dict(json.loads(world))
    p = min(u.cities(), key=lambda p: p.has["city"]["km2"])
    u.you.system, u.you.money = p.system, 1.0e6
    return outland.Outland(u, p.body, at=p)


def stand(L, kind, near=None):
    """You're in the street by a block of a kind."""
    w = L.city
    c = min((c for c in w.c.cells.values() if c.kind == kind), key=lambda c: math.dist(c.at, near or (0, 0)))
    L.go_to(w.way(c.at[0], c.at[1] + citylife.RING))
    return c


def run(L, seconds, until=None, **more):
    seen = []
    for _ in range(int(seconds / DT)):
        L.u.step(DT)
        L.step(DT, **more)
        seen += L.take()
        if until and until(seen):
            break
    return seen


# ------------------------------------------------------------------------------------------------- the plan
@pytest.mark.parametrize("seed, km2", [(1, 3.0), (2, 5.0), (3, 7.5), (4, 10.0)])
def test_a_city_has_all_one_needs(seed, km2):
    c = cybercity.plan(seed, km2)
    assert 0.7 * km2 < c.area < 1.4 * km2
    kinds = {q.kind for q in c.cells.values()}
    assert {"clinic", "police", "mega", "park", "port", "market", "towers", "flats", "den", "plaza"} <= kinds
    doors = {d.what for d in c.doors}
    assert {"guns", "food", "bar", "home", "clinic", "police", "mega", "parts", "cars", "office"} <= doors
    assert len(c.pads()) == 5 and len(c.dens) == 3
    assert c is cybercity.plan(seed, km2)


def test_nothing_stands_in_a_street_or_a_door():
    c = cybercity.plan(5, 6.0)
    for d in c.doors:
        a = math.radians(d.yaw)
        assert c.free(d.at[0] + math.sin(a) * 1.5, d.at[1] + math.cos(a) * 1.5, 0.5), d
    r = random.Random(3)
    for _ in range(400):
        i, j = r.randrange(c.n + 1), r.randrange(c.n + 1)
        x, z = c.cross(i, j)
        assert c.free(x + r.uniform(-7, 7), z + r.uniform(-7, 7), 0.5)


def test_walls_stop_steps_and_shots():
    c = cybercity.plan(5, 6.0)
    q = next(q for q in c.cells.values() if q.kind == "mega")
    x, z = q.at
    assert c.hit((x, 20.0, z - 90), (x, 20.0, z + 90)) == pytest.approx((90 - 53) / 180, abs=0.01)
    assert c.hit((x, 300.0, z - 90), (x, 300.0, z + 90)) is None
    dx, dz = c.slide((x, 0.2, z - 54.0), (0.0, 1.5), 0.4)
    assert abs(dz) < 0.65 and dx == 0
    assert c.floor(x, 260.0, z) > 200 and c.floor(x, 0.2, z - 60) == cybercity.KERB


def test_a_way_by_the_streets():
    c = cybercity.plan(5, 6.0)
    way = c.way((-600, -300), (500, 400))
    assert len(way) > 5
    for a, b in zip(way, way[1:]):
        assert a[0] == b[0] or a[1] == b[1]


def test_bad_sizes():
    with pytest.raises(ValueError):
        cybercity.plan(1, 40.0)


# ------------------------------------------------------------------------------------------------- the galaxy
def test_every_galaxy_has_one_not_far_off():
    for seed in range(4):
        u = universe.Universe(seed=seed, size=12)
        some = u.cities()
        assert some and min(len(u.route(0, p.system)) - 1 for p in some) <= 3
        for p in some:
            assert 3.0 <= p.has["city"]["km2"] <= 10.0 and p.room and p.works
    assert not universe.Universe(seed=1, plan={"off": ["cities"]}).cities()


def test_old_saves_get_theirs(world):
    d = json.loads(world)
    gone = {p["id"] for p in d["places"] if "city" in p["has"]}
    d["places"] = [p for p in d["places"] if p["id"] not in gone]
    for s in d["systems"]:
        s["places"] = [i for i in s["places"] if i not in gone]
    del d["you"]["more"]["cities"]
    u = universe.Universe.from_dict(d)
    assert u.cities()
    assert len(universe.Universe.from_dict(json.loads(json.dumps(u.to_dict()))).cities()) == len(u.cities())


# ------------------------------------------------------------------------------------------------- being there
def test_people_and_cars_are_about(land):
    stand(land, "market")
    seen = run(land, 12)
    folk = [m for m in land.mobs.values() if m.kind == "folk"]
    assert len(folk) > 8 and any(m.clip == "walk" for m in folk)
    assert len(land.autos) > 6 and any(q.speed > 3 for q in land.autos)
    assert land.air_cars() and land.parked(400.0)
    assert ("city", land.city.p) in seen and land.u.you.tally["city"] == 1
    c = land.city.c
    for m in folk:
        x, y, z = land.city.inn(m.p)
        assert c.free(x, z, 0.05) and -0.2 < y < 1.0
    for q in land.autos:
        assert c.free(q.x, q.z, 0.8), q


def test_cars_over_the_streets_are_the_same_ones_a_moment_later(land):
    stand(land, "towers")
    was = {q[6]: q for q in land.air_cars(300.0, 99)}
    land.u.time += 0.1
    now = {q[6]: q for q in land.air_cars(300.0, 99)}
    both = was.keys() & now.keys()
    assert len(both) > 0.8 * len(was) > 4
    for k in both:
        a, b = was[k], now[k]
        assert a[:2] == b[:2] and 1.5 < abs(a[2] - b[2]) + abs(a[4] - b[4]) < 3.0


def test_cars_keep_apart_and_go_on(land):
    stand(land, "towers")
    run(land, 5)
    was = {q.id: (q.x, q.z) for q in land.autos}
    run(land, 25)
    now = {q.id: (q.x, q.z) for q in land.autos}
    assert sum(math.dist(was[i], now[i]) > 20 for i in was if i in now) >= 2


def test_walls_streets_and_roofs(land):
    c = stand(land, "mega")
    w = land.city
    land.ahead = land._flat(citylife.sub(w.out(*c.at[:1], 1.0, c.at[1]), land.p))
    run(land, 6, move=(0, 1), run=True)
    x, y, z = w.inn(land.p)
    assert abs(z - c.at[1]) > 52.9 or abs(x - c.at[0]) > 52.9
    land.p = w.out(c.at[0], 260.0 if c.var else 216.0, c.at[1])  # on its roof
    run(land, 0.6)
    assert w.inn(land.p)[1] > 210
    assert land.hidden(w.out(c.at[0] - 80, 10, c.at[1]), w.out(c.at[0] + 80, 10, c.at[1]))


def test_nothing_wild_grows_in_a_city(land):
    stand(land, "park")
    assert not land.nodes
    assert not any(m.kind == "beast" for m in land.mobs.values())
    assert land.in_shelter()


def test_ships_have_somewhere_to_land(land):
    w = land.city
    pads = [b for b in land.layout(w.p).places if b.kind == "pad"]
    assert len(pads) == 5
    d = land.put_flat(w.p.way, *pads[0].at)
    assert land.high(d) == pytest.approx(w.high + 0.6, abs=0.05)


# ------------------------------------------------------------------------------------------------- cars
def test_a_parked_car_is_taken_and_driven(land):
    w = land.city
    stand(land, "clinic")
    key, kind, paint, x, z, yaw = min((q for q in land.parked(400.0)), key=lambda q: citycars.CARS[q[1]][6])
    land.go_to(w.way(x + 2.6, z))
    t = next(t for t in land._city_near() if t.key == key)
    assert land.use(t) == "mech" and land.mech["kind"] == kind and land.mech["stolen"]
    assert key not in [q[0] for q in land.parked(400.0)]
    sx, sz, a = w.c.near_street(*w.xz(land.up))
    land.p, land.up = w.out(sx, 0.0, sz), w.way(sx, sz)
    land.ahead = land.hips = w.turn(math.radians(a))
    was = w.inn(land.p)
    run(land, 4, move=(0, 1))
    now = w.inn(land.p)
    assert math.dist(was, now) > 25 and land.speed > 8 or land.mech["health"] < 0.9
    land.vel, way = ds.mul(land.hips, 5.0), land.hips                            # and by its wheel
    land.by_legs = -1.0
    run(land, 0.2, move=(0, 1), look=(0.02, 0.0))
    assert ds.dot(land.hips, ds.cross(way, land.up)) < -0.02 and ds.dot(land.ahead, land.hips) > 0.9999
    land.by_legs = None
    land.get_off()
    assert land.mech is None and land.u.cars


def test_a_car_of_your_own(land):
    u, w = land.u, land.city
    stand(land, "market")
    d, way = land.by_road(*w.xz(land.up))
    m = u.buy_car("glider", 3, [land.system, land.body, *d])
    assert m["kind"] == "glider" and u.you.money == 1.0e6 - citycars.CARS["glider"][6]
    m["way"] = list(way)
    land._mechs_about()
    assert land.climb(m)
    run(land, 5, move=(0, 0), jump=True)
    assert w.inn(land.p)[1] > 25 and land.flying
    run(land, 14)
    assert w.inn(land.p)[1] < 3
    land.get_off()
    stand(land, "clinic")
    assert land.call_car(m) and math.dist(m["at"][2:], land.up) * land.R < 90
    got = u.sell_car(m)
    assert got == pytest.approx(citycars.CARS["glider"][6] * citycars.SELL, rel=0.05) and not u.cars


def test_a_car_from_somebodys_hands(land):
    stand(land, "market")
    run(land, 3)
    q = land.autos[0]
    q.speed = 0.0
    from procibattle.outland import Thing
    land.use(Thing("auto", "auto", land.p, "", more=dict(auto=q)))
    assert land.mech["kind"] == q.kind and q not in land.autos and land.heat >= 1
    assert any(m.name == "Driver" for m in land.mobs.values())


def test_every_kind_is_a_mech_to_the_rest():
    for k in citycars.CARS:
        s = mechs.spec(k, "city")
        assert s.health > 0 and s.gift == ("glide" if k in citycars.HOVER else "wheels")
        assert mechs.worth(dict(kind=k, who="city", arms={})) == s.price


# ------------------------------------------------------------------------------------------------- gangs, police
def test_gangs_and_what_comes_of_them(land):
    w, u = land.city, land.u
    c = w.c.dens[0]
    st = land.city_state()
    x, z = w.c.spot(c, w.c.block_of(c).nooks[0])
    land.go_to(w.way(x + 9.0, z))
    crew = land.gangers(c.gang, (x, z), 4, "somebody")
    seen = run(land, 6, lambda e: any(q[0] == "alarm" for q in e))
    assert any(q[0] == "alarm" for q in seen)
    was, money = list(st["rep"]), u.you.money
    for m in crew:
        land.strike(m, 500)
    seen = land.take()
    assert ("corner", w.c.gangs[c.gang]) in seen
    assert st["rep"][c.gang] < was[c.gang] and st["rep"][(c.gang + 1) % 3] > was[(c.gang + 1) % 3]
    assert u.you.money > money and u.you.tally["ganger"] == 4
    st["perks"].append(f"truce {c.gang}")
    crew = land.gangers(c.gang, (x, z), 3, "others")
    for m in list(land.mobs.values()):
        if m.kind == "ganger" and m not in crew:
            del land.mobs[m.id]
    run(land, 3)
    assert all(m.mode != "fight" for m in crew if m.id in land.mobs)


def test_the_police_come_and_lose_interest(land):
    stand(land, "market")
    run(land, 2)
    m = next(m for m in land.mobs.values() if m.kind == "folk")
    land.strike(m, 5)
    assert land.heat >= 1
    land.crime(1.5, sure=True)
    seen = run(land, 25, lambda e: any(q[0] == "sirens" for q in e))
    assert any(q[0] == "sirens" for q in seen)
    assert land.fine() > 0
    land.go_to(land.city.way(*next(c.at for c in land.city.c.cells.values() if c.kind == "park")))
    land.mobs, land.autos = {}, []
    land.city_state()["heat"] = 0.4
    for _ in range(400):
        land._city_step(0.1)
    assert land.heat == 0


def test_you_can_pay_or_be_taken_in(land):
    u = land.u
    stand(land, "market")
    land.crime(1.0, sure=True)
    n, was = land.fine(), u.you.money
    assert land.pay_fine() and u.you.money == was - n and land.heat == 0
    land.crime(1.0, sure=True)
    x, _, z = land.city.inn(land.p)
    m = land._officer(land.city, x + 6, z)
    seen = run(land, 12, lambda e: any(q[0] == "arrested" for q in e))
    assert any(q[0] == "arrested" for q in seen), m
    assert land.heat == 0 and u.you.tally["arrested"] == 1


def test_you_wake_in_a_hospital(land):
    stand(land, "market")
    land.hurt(1000, "somebody")
    seen = land.take()
    assert any(e[:2] == ("woke", "clinic") for e in seen)
    x, z = land.city.xz(land.up)
    assert min(math.dist(q.at, (x, z)) for q in land.city.c.doors if q.what == "clinic") < 5


# ------------------------------------------------------------------------------------------------- work
def finish(L, j):
    """Does a city's job, the quick way: whatever it takes."""
    u, w = L.u, L.city
    for _ in range(60):
        if j not in u.you.jobs:
            return True
        leg = j["legs"][j["leg"]]
        if "at" in leg:
            x, z = leg["at"]
            if L.mech is not None:
                L.p, L.up, L.vel = w.out(x, 0.2, z), w.way(x, z), (0.0, 0.0, 0.0)
                L._around()
            else:
                L.go_to(w.way(x, z))
        do = leg["do"]
        if do in ("ride", "drive") and L.mech is None:
            m = u.new_mech("saloon", "city", {})
            m["at"] = [L.system, L.body, *L.up]
            L.climb(m)
        for _ in range(40 if do != "hold" else 3200):
            L.f["health"], L.f["shield"] = 100.0, 90.0
            if L.mech is not None:
                L.mech["health"] = 1.0
            u.step(DT)
            L.step(DT)
            for m in list(L.mobs.values()):
                if m.kind == "ganger" and m.mode != "down" and do in ("clear", "hold", "take"):
                    L._falls(m)
            if do == "lose":
                L.city_state()["heat"] = 0.0
            t = next((t for t in L._leg_things() if t.more["job"] is j), None)
            if t is not None:
                L.use(t)
                break
            if j not in u.you.jobs or j["legs"][j["leg"]] is not leg:
                break
    return j not in u.you.jobs


def test_the_desks_have_work_and_pay_for_it(land):
    u, seen = land.u, set()
    stand(land, "market")
    for what in ("police", "bar", "office", "clinic", "mega", "cars", "guns"):
        door = next(q for q in land.city.c.doors if q.what == what)
        jobs = land.board(land.desk(door))
        assert 3 <= len(jobs) <= 4
        assert [j["id"] for j in jobs] == [j["id"] for j in land.board(land.desk(door))]
        j = next((j for j in jobs if j["title"] not in seen), jobs[0])
        seen.add(j["title"])
        assert land.accept(j) == ""
        j = u.you.jobs[-1]
        words, at, left = land.job_leg(j)
        assert words and j["pay"] > 100
        was = u.you.money
        u.you.money = 1.0e5
        assert finish(land, j), j
        assert u.you.money > 1.0e5, (was, j["title"])
        if land.mech is not None:
            land.get_off()
    assert json.dumps(u.to_dict())


@pytest.mark.parametrize("key", list(citytales.TALES))
def test_a_tale_from_one_end_to_the_other(land, key):
    u = land.u
    stand(land, "market")
    land.city_state()["ties"].setdefault(key, {"step": 0})
    t = citytales.TALES[key]
    for i, c in enumerate(t.chapters):
        q = land.contact(key)
        assert q.ready and q.step == i
        words, j = land.talk_to(key)
        assert "{" not in words and j["title"] == c.title
        assert land.accept(j) == ""
        assert land.contact(key).busy
        assert finish(land, u.you.jobs[-1]), (c.title, u.you.jobs[-1])
        assert u.places[land.city.p.id]
        if land.mech is not None:
            land.get_off()
        for w in j["legs"]:
            assert "{" not in w["say"] + w.get("words", "")
    assert land.perk(t.perk[0]) and land.talk_to(key) == (land._say(t.friend), None)
    if t.then:
        assert land.contact(t.then).known


def test_everybody_can_be_got_to_know():
    known = set(citytales.FIRST)
    for _ in citytales.TALES:
        known |= {citytales.TALES[k].then for k in known} - {""}
    assert known == set(citytales.TALES)
    assert len({t.perk[0] for t in citytales.TALES.values()}) == len(citytales.TALES)


def test_too_late_is_too_late(land):
    stand(land, "market")
    q = next(q for q in land.city.c.doors if q.what == "office")
    j = land._city_job("late", "Late", "", (("go", "clinic", "Run", {"time": 5}),), 100, random.Random(1), q)
    land.accept(j)
    land.go_to(land.city.way(0, 0))
    land.step(DT)
    left = land.job_leg(land.u.you.jobs[-1])[2]
    assert left > 40
    for _ in range(int(left) + 3):
        land._legs_step(1.0)
    assert not land.u.you.jobs and any(e[0] == "failed" for e in land.take())


# ------------------------------------------------------------------------------------------------- shops
def test_small_things_come_at_once_and_large_ones_by_and_by(land):
    u, p = land.u, land.city.p
    assert u.purchase(("gun", "needler"), p) == "" and "needler" in land.f["guns"]
    assert u.purchase(("fit", "engine"), p) == ""
    q = u.parcels[0]
    port = u.places[q["at"]]
    assert port.dock and q["due"] == pytest.approx(u.time + emporium.DELIVERY)
    assert not u.waiting(port) and u.collect(q)
    u.step(emporium.DELIVERY + 10)
    assert u.waiting(port) == [q] and any(port.name in n[1] for n in u.news)
    was = u.ship.fit.get("engine", 0)
    assert u.collect(q)  # (she isn't there)
    u.ship.place, u.ship.system = port.id, port.system
    assert u.collect(q) == "" and u.ship.fit["engine"] == was + 1 and not u.parcels


def test_harbours_have_it_in_the_back():
    u = universe.Universe(seed=11, size=14)
    u.you.money = 1.0e6
    port = u.places[u.you.place]
    assert u.sells(port)
    assert u.purchase(("fit", "hull"), port) == "" and u.ship.fit["hull"] == 1 and not u.parcels
    assert u.purchase(("armour",), port) == "" and outland.foot(u)["armour"]
    assert u.purchase(("gun", "nothing"), port)
    u.you.money = 0.0
    assert u.purchase(("fit", "hull"), port) == "You haven't the money"


def test_a_thumper_bursts(land):
    stand(land, "park")
    land.f["guns"].append("thumper")
    land.f["gun"] = "thumper"
    land.u.you.pack["cell"] = 100
    seen = run(land, 4, lambda e: any(q[0] == "boom" for q in e), fire=True)
    assert any(q[0] == "boom" for q in seen)


# ------------------------------------------------------------------------------------------------- homes
def test_a_flat_is_rented_bought_and_left(land):
    from procibattle import homes
    from procibattle.hifi import cityrooms
    u, p, c = land.u, land.city.p, land.city.c
    door = next(q for q in c.doors if q.what == "home")
    q = u.lodging(p, door)
    assert q.home is None and 100 < q.rent < q.price / 50 and u.lodging(p, next(
        d for d in c.doors if d.what == "bar")) is None
    was = u.you.money
    assert u.rent_home(q) == "" and u.you.money == was - q.rent
    assert homes.settle(q.home, cityrooms.home_rooms("home"), cityrooms.home_clear("home")) and q.home["things"]
    u = universe.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    q = u.lodgings()[0]
    assert q.home["things"] and not q.owned
    was = u.you.money
    u.step(3700.0)
    u.step(6.0)
    assert u.you.money <= was - q.rent + 1
    assert u.buy_home(q) == "" and u.lodgings()[0].owned
    assert u.leave_home(q) > q.price * 0.7 and not u.lodgings()


def test_nobody_lives_for_nothing(land):
    u, p, c = land.u, land.city.p, land.city.c
    door = [q for q in c.doors if q.what == "mega"][1]
    assert u.lodging(p, door, 1) is None
    q = u.lodging(p, door, 6)
    assert u.lodging(p, c.main_door(door), 6).key == q.key
    assert u.rent_home(q) == ""
    for _ in range(6):
        u.you.money = 0.0
        u.time += 3600.0
        u._lodgings_step()
    assert not u.lodgings() and any("put out" in n[1] for n in u.news)


@pytest.mark.parametrize("what", list(cybercity.SHOPS))
def test_rooms_behind_a_door(what):
    from procibattle.hifi import cityrooms
    for level in range(len(cybercity.STOPS) - 1) if what == "mega" else (0, ):
        inn = cityrooms.inside(what, "patched", 2, 0.2, level)
        names = [r.name for r in inn.rooms]
        assert len(names) == len(set(names)) or names.count("out") == 1
        a = inn.room_of("lift" if what == "mega" else "out")
        big = max((r for r in inn.rooms if r.kind != "bay"), key=lambda r: r.size[0] * r.size[1])
        x0, z0 = next((x, z) for x, z in _about(a) if inn.floor(x, z, 0.35) is not None)
        x1, z1 = next((x, z) for x, z in _about(big) if inn.floor(x, z, 0.35) is not None)
        assert inn.way((x0, z0), (x1, z1))
        rooms = cityrooms.home_rooms(what, level)
        assert (rooms is not None) == cityrooms.homely(what, level)


def _about(r):
    n = 9
    for i in sorted(range(n * n), key=lambda i: abs(i % n - 4) + abs(i // n - 4)):
        yield r.x0 + (i % n + 0.5) / n * r.size[0], r.z0 + (i // n + 0.5) / n * r.size[1]


@pytest.mark.parametrize("auto", [False, True])
def test_ships_dont_fly_through_towers(auto):
    from procibattle import deepspace as ds, skirmish
    from procibattle.deepspace import unit
    u = universe.Universe(3)
    p = u.places["8.13"]
    u.you.system, u.you.place, u.ship.place = 8, "", ""
    sc = skirmish.Scene(u, 1)
    body = sc.space.bodies[p.body + 1]
    w = citylife.Here(p, body.true)
    sc.ground = lambda b, n: (p.has["high"], n)
    mega = next(c for c in w.c.cells.values() if c.kind == "mega")
    s = sc.ship

    def at(x, y, z):
        s.at = body.above(body.outside(unit(w.out(x, y, z))), y + w.high)

    at(mega.at[0] - 140, 120, mega.at[1])
    sc.docked, s.landed = "", ""
    sc.near = [p]
    s.vel = ds.mul(body.outside(w.turn(math.pi / 2)), 90.0)
    sc.auto = ("hold", None) if auto else None
    hull, bumps = sc.hull + sc.shield, 0
    for _ in range(240):
        s.at = sc.space.move(s.at, ds.mul(s.vel, 1 / 60))
        s.body, s.n, s.height = body, *body.up(s.at)
        sc.ship.height = s.height
        sc._towers()
        q = w.inn(ds.mul(tuple(body.inside(s.n)), body.true + s.height))
        assert w.c.free(q[0], q[2], 0.0, q[1])
        bumps += any(e[0] == "bump" for e in sc.take())
        if auto:
            s.vel = ds.add(s.vel, body.outside(w.turn(math.pi / 2)), 1.0)
    if auto:
        assert not bumps and q[1] > 125
    else:
        assert bumps == 1 and sc.hull + sc.shield < hull
