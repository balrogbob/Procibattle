"""Mechs on the ground: what each people's is like, owning, arming, driving, fighting and stealing them."""
import json
import math

import pytest

np = pytest.importorskip("numpy")

from procibattle import deepspace as ds  # noqa: E402
from procibattle import mechs as M  # noqa: E402
from procibattle import outland as O  # noqa: E402
from procibattle import underground  # noqa: E402
from procibattle import universe as U  # noqa: E402


def land(seed=1, away=900.0):
    """Out on the plain, some way from a town."""
    u = U.Universe(seed)
    town = [p for p in u.spots() if p.kind == "town"][1]
    w = O.Outland(u, town.body, at=town)
    for i in range(40):
        d = w.put_flat(town.way, math.sin(i * 0.7) * (away + 40 * i), math.cos(i * 0.7) * (away + 40 * i))
        if w.high(d) > 4 and ds.dot(w.slope(d, 30.0), d) > 0.97:
            break
    w.go_to(d)
    clear(w)
    return u, town, w


def clear(w):
    for i in [i for i, m in w.mobs.items() if not m.look.get("own")]:
        del w.mobs[i]


def go(w, seconds, dt=1 / 30, **more):
    out = []
    for _ in range(int(seconds / dt)):
        w.u.step(dt)
        w.step(dt, **more)
        out += w.take()
    return out


def seat(w, kind, who="league", **more):
    q = w.u.new_mech(kind, who, **more)
    w.set_down_mech(q)
    assert w.climb(q)
    w.take()
    return q


def face(w, p):
    v = ds.sub(p, w.eye())
    w.ahead, w.pitch = w._flat(v), math.asin(ds.dot(ds.unit(v), w.up))


def test_each_people_has_its_own():
    names = set()
    for who in M.PEOPLES:
        a, b, t, c = (M.spec(k, who) for k in M.KINDS)
        names |= {a.name, b.name, t.name, c.name}
        assert set(a.mounts) == {"shoulder.r", "arm.r"} and "chest" in b.mounts and "hand.r" in b.mounts
        assert ("shoulder.l" in b.mounts) == (who != "aumbrel")
        assert a.speed[1] > b.speed[1] * (1.0 if who == "combine" else 1.5) and b.health > 4 * a.health and not c.mounts
        for s in (a, b, t, c):
            assert s.about and all(w in M.fits(s.kind, who, k) for k, w in s.mounts.items())
    assert len(names) == 4 * len(M.PEOPLES)
    assert "naval gun" in M.fits("heavy", "league", "shoulder.l") and "naval gun" not in M.fits("light", "league",
                                                                                                "arm.r")
    with pytest.raises(ValueError, match="unknown mech"):
        M.spec("walker")


def test_buying_arming_and_carrying():
    u = U.Universe(1)
    p = next(p for p in u.places.values() if p.kind == "yard" and p.owner in u.you.likes)
    u.you.likes[p.owner], u.you.money = 0.6, 2e6
    u.you.place, u.you.system = p.id, p.system
    u.ship.place, u.ship.system = p.id, p.system
    assert {k for k, _, _ in u.mechs_for_sale(p)} == set(M.KINDS)
    u.ship.kind = "scout"
    assert M.room_in("scout") == 0 and "room" in u.buy_mech("light", p.owner)
    big = u._craft("cruiser", "league", "Big")
    big.system, big.place = p.system, p.id
    m = u.buy_mech("light", p.owner)
    assert isinstance(m, dict) and m["ship"] == big.id and u.mech_room(big) == M.room_in("cruiser") - 1
    money = u.you.money
    assert u.arm(m, "arm.r", "lance") == "" and m["arms"]["arm.r"] == "lance" and u.you.money < money
    assert u.arm(m, "arm.r", "naval gun") and u.arm(m, "chest", "lance")
    m["health"] = 0.5
    assert u.mend_mech(m) > 0 and m["health"] == 1.0
    again = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert again.mechs == u.mechs
    assert u.sell_mech(m) > 0 and not u.mechs


@pytest.mark.parametrize("kind", M.KINDS)
def test_driving(kind):
    u, _, w = land()
    q = seat(w, kind)
    s = M.spec(kind, "league")
    a = w.p
    go(w, 6, move=(0, 1), run=True)
    far = math.dist(a, w.p)
    assert s.speed[1] * 2.0 < far < s.speed[1] * 6.6 and w.on
    assert abs(ds.size(w.p) - w.R - w.high(w.up)) < 0.01
    w.step(0.1, look=(1.2, 0))
    go(w, 3)
    assert ds.dot(w.hips, w.ahead) > 0.95  # (the hips come round)
    w.get_off()
    assert not w.riding and w.mech is None and 2 < math.dist(w.p, w.work_at(dict(way=q["at"][2:]))) < 12
    t = w.near()
    assert t.kind == "mech" and w.use(t) == "mech" and w.mech is q


def test_jets_to_the_edge_of_the_air():
    _, _, w = land()
    seat(w, "light")
    high, t = 0.0, 0.0
    while w.capacitor > 0.02:
        go(w, 0.5, jump=True)
        t += 0.5
        high = max(high, ds.size(w.p) - w.R - w.high(w.up))
    assert high > w.edge() * 0.5 and 20 < t < 32
    go(w, 40)
    assert ds.size(w.p) - w.R - w.high(w.up) < w.edge() * 1.1
    ev = []
    for _ in range(40):
        ev += go(w, 5)
        if w.on:
            break
    assert w.on and w.mech is not None and w.mech["health"] > 0.9  # (it lands itself)
    assert w.capacitor > 0.1
    seat(w, "heavy")
    go(w, 2, jump=True)
    assert w.on  # (too heavy)


def test_wings_go_far():
    _, _, w = land()
    seat(w, "light", "aumbrel")
    go(w, 9, jump=True)
    go(w, 9)
    a = w.p
    go(w, 12)
    assert w.gliding and math.dist(a, w.p) > 350


def test_a_drop_from_orbit():
    u, _, w = land()
    q = u.new_mech("heavy", "league")
    q["ship"] = 1
    assert not w.drop(u.new_mech("light", "league"))
    assert w.drop(q, w.put_flat(w.up, 500.0, 0.0)) and w.dropping
    m = w.add_mech("tank", "reavers", w.put_flat(w.up, 6.0, 0.0), empty=True)
    assert ds.size(w.p) - w.R - w.high(w.up) > 1000
    ev = []
    for _ in range(90):
        ev += go(w, 1)
        if w.on:
            break
    assert "crater" in [e[0] for e in ev] and w.on and q["health"] > 0.8 and q["ship"] == 0
    assert m.health < m.most * 0.9
    go(w, 1)


def test_a_fight_and_a_theft():
    u, _, w = land(2)
    q = seat(w, "heavy")
    foe = w.add_mech("light", "reavers", w.put_flat(w.up, 0.0, 120.0))
    foe.look["brave"] = True
    ev = []
    for _ in range(300):
        if foe.mode == "down":
            break
        face(w, ds.add(foe.p, w.up, foe.lift + foe.size * 0.5))
        ev += go(w, 0.2, fire=True, dig=True)
    kinds = {e[0] for e in ev}
    assert foe.mode == "down" and {"boom", "fired", "shot", "hit", "fell"} <= kinds
    assert u.you.tally.get("mech down") or u.you.tally.get("mech down:light") or q["health"] <= 1.0
    # one that's been left standing
    w.get_off()
    own = [m["id"] for m in u.mechs]
    e = w.add_mech("tank", "reavers", w.put_flat(w.up, 3.0, 0.0), empty=True)
    t = next(t for t in w._mechs_near() if t.more["mob"] == e.id)
    assert "take" in t.name and w.use(t) == "mech"
    assert w.mech["kind"] == "tank" and w.mech["stolen"] and w.mech["id"] not in own
    assert any(x[0] == "stolen" for x in w.take())


def test_it_takes_the_blows_and_throws_you_clear():
    u, _, w = land()
    q = seat(w, "light")
    health = w.f["health"]
    w.hurt(300.0, "x")
    assert w.f["health"] == health and q["health"] < 0.7
    w.hurt(5000.0, "x")
    assert w.mech is None and not w.riding and q not in u.mechs and w.f["health"] > 0
    assert {"wrecked", "boom"} <= {e[0] for e in w.take()}
    go(w, 3)


def test_two_sides_fight_each_other():
    u, _, w = land(3)
    a = [w.add_mech("light", "reavers", w.put_flat(w.up, x, 160.0)) for x in (-20.0, 20.0)]
    b = [w.add_mech("light", "league", w.put_flat(w.up, x, 60.0)) for x in (-20.0, 20.0)]
    w.f["health"] = 1e6
    for _ in range(40):
        go(w, 5, dt=1 / 15)
        if any(m.mode == "down" or m.look.get("empty") for m in a + b):
            break
    else:
        raise AssertionError("nobody won")


def test_yours_follow_with_a_crew():
    u, _, w = land()
    q = u.new_mech("tank", "league")
    w.set_down_mech(q)
    assert w.order_mech(q, "follow")
    from procibattle.crew import Hand
    u.ship.crew.append(Hand(900, "Ansel", "marine"))
    assert w.order_mech(q, "follow") == ""
    seat(w, "light")
    go(w, 12, move=(0, 1), run=True)
    m = next(m for m in w.mobs.values() if m.look.get("own") == q["id"])
    assert math.dist(m.p, w.p) < 70


def test_building_big():
    u, _, w = land()
    assert w.raise_work("tower")  # (it takes a builder)
    seat(w, "builder")
    assert "taken" not in w.raise_work("tower") and not w.works
    u.you.pack.update(stone=400, metal=200, circuit=40, glass=30, crystal=30)
    assert w.raise_work("tower") == "" and w.raise_work("tower")
    go(w, M.WORKS["tower"][2] + 2)
    k = w.works[0]
    assert k["done"] == 1.0
    w.hips = w.ahead = w._flat(ds.mul(w.ahead, -1.0))
    assert w.raise_work("drill") == ""
    go(w, M.WORKS["drill"][2] + 2)
    foe = w.add_mech("light", "reavers", w.put_flat(w.up, 90.0, 0.0))
    go(w, 12)
    assert foe.health < foe.most
    del w.mobs[foe.id]
    u.time += 600
    w._drills()
    w.get_off()
    w.p = w.work_at(w.works[1])
    w.p, w.up = ds.add(w.p, w.right(), 6.0), ds.unit(w.p)
    t = next(t for t in w._works_near())
    before = u.you.pack.get("ore", 0)
    assert w.use(t) == "drill" and u.you.pack["ore"] > before
    json.dumps(u.to_dict())


def test_a_dome_keeps_shells_out():
    _, _, w = land()
    d = w.put_flat(w.up, 0.0, 20.0)
    w.works.append(dict(kind="dome", on=w.key, way=list(d), face=list(w.ahead), done=1.0, t=0.0, store={}))
    c = w.work_at(w.works[0])
    assert w.shielded(ds.add(c, w.up, 90.0), ds.add(c, w.up, 50.0)) and not w.shielded(c, c)


def test_power_armour():
    u, _, w = land()
    u.you.money = 1e5
    a = w.p
    go(w, 4, move=(0, 1), run=True)
    bare = math.dist(a, w.p)
    assert w.buy_armour() and w.armoured and not w.buy_armour()
    a = w.p
    go(w, 4, move=(0, 1), run=True)
    assert math.dist(a, w.p) > bare * 1.2
    health = w.f["health"]
    w.f["shield"] = 0.0
    w.hurt(100.0, "x")
    assert health - w.f["health"] < 25


def test_fields_where_a_battle_goes_on():
    u, town, w = land()
    s = O.Site("x/s1", "front", "Front line", w.put_flat(w.up, 0.0, 300.0), 5, owner="league", style="reavers")
    s.p = ds.mul(s.d, w.R + w.high(s.d))
    w.sites[s.key] = s
    w._open(s)
    sides = {m.look["side"] for m in w.mobs.values() if m.kind == "mech"}
    assert sides == {"league", "reavers"} and any(m.look["empty"] for m in w.mobs.values() if m.kind == "mech")
    w._close(s)
    assert not [m for m in w.mobs.values() if m.kind == "mech"]
    some = w.sites_near(town.way, 14)
    assert any(s.kind == "front" for s in some)

def test_a_crater():
    """Something as big as a ship leaves a hole that can be walked into, with a rim, and it's there next time."""
    u, _, w = land(2)
    at = w.put_flat(w.up, 400.0, 300.0)
    was = [w.high(w.put_flat(at, x, 0.0)) for x in (0.0, 94.0, 200.0)]
    assert w.crater(at, 94.0, 22.0)
    now = [w.high(w.put_flat(at, x, 0.0)) for x in (0.0, 94.0, 200.0)]
    assert abs(was[0] - now[0] - 22.0) < 0.5 and now[1] > was[1] + 3.0 and abs(was[2] - now[2]) < 0.3
    assert abs(float(w.ground.elevation(np.array([at]))[0]) - now[0]) < 0.8  # (what's drawn is what's stood on)
    assert w.crater(w.put_flat(at, 10.0, 0.0), 94.0, 22.0) and len(w._craters()) == 1  # (not one in another)
    two = O.Outland(u, w.body, at=at)
    assert abs(two.high(w.put_flat(at, 10.0, 0.0)) - w.high(w.put_flat(at, 10.0, 0.0))) < 0.5
    for i in range(100):
        w.crater(w.put_flat(at, 40.0 * (i % 10), 300.0 + 40.0 * (i // 10)), 12.0, 3.0)
    assert len(w._craters()) == len(w.ground.digs) == underground.CRATERS and w._craters()[0][4] == 94.0
    town = next((d for d, r, b, _ in w.ground.flats), None)
    assert town is None or not w.crater(tuple(town), 12.0, 3.0)


def test_a_battlefield():
    """What bursts on the ground digs it up, in the air it doesn't, and nothing's built fast there for some time."""
    u, town, w = land(2)
    at = w.put_flat(w.up, 150.0, 0.0)
    p = ds.mul(at, w.R + w.high(at))
    was = w.high(at)
    w.burst(ds.add(p, at, 60.0), 900.0, 18.0, "you", 0)
    assert w.high(at) == was and w.peace(p) > 0.9
    w.burst(p, 130.0, 3.0, "you", 0)  # (hardly a scratch)
    assert not w._craters()
    for i in range(20):
        a = w.put_flat(at, 7.0 * (i % 5), 7.0 * (i // 5))
        w.burst(ds.mul(a, w.R + w.high(a)), 900.0, 18.0, "you", 0)
    assert w.high(at) < was - 1.0 and 3 < len(w._craters()) <= 21
    assert w.peace(p) < 0.4 and w.peace(ds.add(p, w.ahead, 900.0)) == 1.0
    n = w.fought(p)
    u.time += 1800.0
    assert w.fought(p) < n * 0.2
    # and a town
    q = ds.mul(town.way, w.R + w.high(town.way))
    before = town.hull
    for _ in range(30):
        w.burst(q, 900.0, 18.0, "you", 0)
    assert town.hull < before - 0.2 and u.trouble(town) > 0.8 and w.high(town.way) == pytest.approx(ds.size(q) - w.R)
    left = town.hull
    u._make(100.0)
    slow, left = town.hull - left, town.hull
    u.you.more["fought"].clear()
    u._make(100.0)
    assert town.hull - left > slow * 3 > 0
    u = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert O.Outland(u, w.body, at=at)._craters() == w._craters()


def test_with_a_stick_for_the_legs_and_one_for_the_body():
    """The body turns without the legs, the legs take it all round, and each side's weapons fire by themselves."""
    _, _, w = land()
    seat(w, "heavy")
    clear(w)
    way = w.hips
    w.by_legs = 0.0
    go(w, 1.0, look=(0.02, 0.0), move=(0.0, 1.0), run=True)                      # turned right, and straight on
    assert ds.dot(way, w.hips) > 0.9999 and w.twist == pytest.approx(-0.6, abs=0.01)
    assert ds.dot(ds.unit(w.vel), w.hips) > 0.99 and w.speed > 3.0
    was = w.twist
    w.by_legs = 1.0
    go(w, 0.5)
    right = ds.cross(way, w.up)
    assert ds.dot(w.hips, right) == pytest.approx(math.sin(0.5 * M.spec("heavy").turn), abs=0.03)
    assert w.twist == pytest.approx(was, abs=0.02)                                  # (the body's gone with them)
    w.by_legs = 0.0
    assert w.arsenal() == ["", "arms", "chest", "shoulders"]

    def fired(sides, armed=""):
        w.cool.clear()
        w.kicks.clear()
        w.sides, w.armed = sides, armed
        w.step(1 / 30)
        w.sides = False, False
        return {k for k, v in w.kicks.items() if v > 0}
    assert fired((True, False)) == {"shoulder.l", "chest"} and fired((False, True)) == {"shoulder.r", "hand.r", "chest"}
    assert fired((True, True), "shoulders") == {"shoulder.l", "shoulder.r"} and fired((True, False), "arms") == set()
    w.by_legs = None
    assert fired((True, True)) == set()                                             # (then it's the buttons' to say)


def test_marking_whoever_comes_at_you():
    _, _, w = land()
    seat(w, "heavy")
    clear(w)
    assert w.mark_next() is None and w.mark_at() is None
    a, b, c = (w.add_mech("light", "reavers", w.put_flat(w.up, x, y)) for x, y in ((0, 200), (160, 0), (-160, 0)))
    face(w, w.mobs[b.id].p)
    seen = [w.mark_next().id for _ in range(4)]
    assert seen[0] == b.id and set(seen[:3]) == {a.id, b.id, c.id} and seen[3] == b.id
    assert math.dist(w.mark_at(), b.p) == pytest.approx(b.size / 2, abs=0.1)
    b.mode = "down"
    assert w.mark_at() is None and w.marked == 0
