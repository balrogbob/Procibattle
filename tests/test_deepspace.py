"""Flying in deep space: planets that grow without its being seen, momentum, flight assist, the drive, and the pilot."""
import json
import math

import pytest

from procibattle import deepspace as ds


def space(day=0.0):
    home = ds.Body("Tessaly", true=6.3e6, gravity=9.8, air=9000.0, day=day)
    moon = ds.Body("Oon", at=(9e7, 0, 2e7), true=1.8e6, gravity=1.6)
    return ds.Space([home, moon]), home, moon


def test_a_planet_grows_without_being_seen_to():
    """From far off to the ground: the angle it fills never jumps, and grows not much quicker than a ball's."""
    sp, home, _ = space()
    assert home.true / home.small == pytest.approx(ds.SHRINK)
    assert home.radius(2 * home.hi) == pytest.approx(home.small) and home.radius(100.0) == home.true
    h, was = 1.0, home.sight(home.above((1, 2, 3), 1.0))["angle"]
    while h < 4 * home.hi:
        h *= 1.01
        s = home.sight(home.above((1, 2, 3), h))
        loom = math.log(home.seen(h) / home.seen(h / 1.01)) / math.log(1.01)
        assert 0.999 <= loom < 1.5
        assert s["angle"] < was and s["angle"] > was * 0.97
        assert s["scale"] <= 1.0 and ds.size(s["eye"]) == pytest.approx(home.true + s["seen"])
        # the ball drawn (its radius times the scale, that far off) is the one its angle says
        assert math.sin(s["angle"]) == pytest.approx(home.true * s["scale"] / ds.size(s["middle"]), rel=1e-6)
        was = s["angle"]
    for h in (10.0, 5e3, 1e5, 4e6, 2e8):
        assert home.unseen(home.seen(h)) == pytest.approx(h, rel=1e-6)
    far = home.sight(home.above((1, 0, 0), 1e9))["angle"]
    assert far == pytest.approx(math.asin(home.small / (home.small + 1e9)), rel=1e-6)


def test_metres_are_metres_everywhere():
    """What move() goes, look() sees; and the ground is as long as a true planet's."""
    sp, home, moon = space()
    for h in (50.0, 3e3, 2e4, 3e5, 5e6, 4e7):
        at = home.above((0.3, 0.8, -0.5), h)
        for way in ((900.0, 0.0, 0.0), (0.0, -30.0, 40.0), (700.0, 500.0, -800.0)):
            to = sp.move(at, way)
            assert ds.size(ds.sub(sp.look(at, to), way)) < 0.01 * ds.size(way)
    at = home.above((1, 0, 0), 100.0)  # a tenth of the way round, at the ground's own height
    for _ in range(1000):
        n, h = home.up(at)
        at = sp.move(at, ds.mul(ds.unit(ds.cross((0, 0, 1), n)), home.true * 2 * math.pi / 10000))
    n, h = home.up(at)
    assert math.degrees(math.atan2(n[1], n[0])) == pytest.approx(36.0, abs=0.1)
    bend = 1000 * (home.true * 2 * math.pi / 10000) ** 2 / (2 * home.true)  # (each step's straight, the ground isn't)
    assert h == pytest.approx(100.0 + bend, abs=20)
    a, b = home.above((1, 1, 0), 2e5), moon.above((0, 1, 0), 3e5)
    assert sp.look(a, b) == ds.sub(b, a)  # far things are where the chart has them


def test_two_ships_going_down_together_stay_together():
    sp, home, _ = space()
    a = home.above((1, 0, 0), 2e6)
    b = sp.move(a, (0.0, 300.0, 400.0))
    down = (-1.0, 0.0, 0.0)
    was = 500.0
    for _ in range(1990):
        a, b = sp.move(a, ds.mul(down, 1000.0)), sp.move(b, ds.mul(down, 1000.0))
        now = ds.size(sp.look(a, b))
        assert 0.999 * was < now < 1.05 * was < 3000            # (drawn apart, but slowly: see the module doc)
        was = now
    assert home.up(a)[1] == pytest.approx(1e4, rel=0.01)


def test_the_bodies_leave_each_other_room():
    a, b = ds.Body("A", true=6e6), ds.Body("B", at=(2e7, 0, 0), true=2e6)
    ds.Space([a, b])
    assert a.hi + b.hi < 2e7 - a.small - b.small
    assert ds.Space([]).move((1.0, 2.0, 3.0), (1.0, 1.0, 1.0)) == (2.0, 3.0, 4.0)


def test_without_assist_it_keeps_its_speed():
    sp = ds.Space([])
    s = ds.Ship("fighter", sp, vel=(0.0, 0.0, 100.0))
    s.assist = False
    for _ in range(300):
        s.step(1 / 30)
    assert s.vel == (0.0, 0.0, 100.0) and s.at[2] == pytest.approx(1000.0)
    for _ in range(30):
        s.step(1 / 30, turn=(0, 1, 0))
    assert s.vel == (0.0, 0.0, 100.0) and s.spin[1] > 0.5
    spin = s.spin
    s.step(1 / 30)
    assert s.spin == spin                                       # (it goes on turning too)
    s.assist = True
    for _ in range(300):
        s.step(1 / 30)
    assert s.speed < 0.1 and ds.size(s.spin) < 1e-6


def test_the_ways_it_turns():
    """Nose up, right and rolling right, by what's seen from inside: +X right, +Y up, +Z ahead."""
    for turn, look in (((1, 0, 0), lambda s: s.ahead[1]), ((0, 1, 0), lambda s: s.ahead[0]),
                       ((0, 0, 1), lambda s: -s.right[1])):
        s = ds.Ship("fighter", ds.Space([]), ahead=(0, 0, 1), up=(0, 1, 0))
        assert s.right == pytest.approx((1, 0, 0)) and s.top == pytest.approx((0, 1, 0))
        for _ in range(10):
            s.step(1 / 30, turn=turn)
        assert look(s) > 0.1, turn


@pytest.mark.parametrize("kind", sorted(ds.CLASSES))
def test_every_class_flies(kind):
    s = ds.Ship(kind, ds.Space([]))
    top = s.spec["fast"]
    for _ in range(3000):
        s.step(1 / 20, thrust=(0, 0, 1))
    assert s.speed == pytest.approx(top, rel=0.01)
    pilot = ds.Pilot(s)
    way = ds.unit((-1.0, 0.4, -0.7))
    for _ in range(int(20 * (30 + 8 / s.spec["turn"]))):
        s.step(1 / 20, turn=pilot.aim(way))
    assert ds.dot(s.ahead, way) > 0.9999 and ds.size(s.spin) < 0.01


def test_boost_runs_out_and_comes_back():
    s = ds.Ship("scout", ds.Space([]))
    for _ in range(150):
        s.step(1 / 30, thrust=(0, 0, 1), boost=True)
    assert s.speed > s.spec["fast"] * 1.6 and 0 < s.juice < 0.3
    for _ in range(600):
        s.step(1 / 30, thrust=(0, 0, 1))
    assert s.speed == pytest.approx(s.spec["fast"], rel=0.01) and s.juice == 1.0


def test_planets_pull_and_air_drags():
    sp, home, moon = space()
    assert home.pull(0) == 9.8 and home.pull(home.hi) < 0.1
    s = ds.Ship("fighter", sp, at=moon.above((0, 1, 0), 2000.0))
    s.assist = False
    for _ in range(100):
        s.step(1 / 50)
    assert -ds.dot(s.vel, s.n) == pytest.approx(3.2, rel=0.02) and 2000 - s.height == pytest.approx(3.2, rel=0.05)
    s = ds.Ship("shuttle", sp, at=home.above((0, 1, 0), 60e3), vel=(0.0, -3000.0, 0.0))
    s.assist, hottest = False, 0.0
    while s.height > 1000:
        s.step(1 / 30)
        hottest = max(hottest, s.heat)
    assert 100 < s.speed < 500 and hottest > 0.4 and s.heat < hottest


def test_the_drive():
    """It carries without changing the momentum, slows near a planet by itself, and won't start low down."""
    sp, home, moon = space()
    s = ds.Ship("courier", sp, at=home.above((0, 0, 1), 4e5), ahead=(0, 0, 1))
    top = 0.0
    for k in range(900):
        s.step(1 / 30, stride=True)
        assert s.stride == 0 or k > 80                          # (it takes a while to start)
        top = max(top, s.stride)
    assert top > 1e6 and s.speed < 1.0 and s.height > 1e7
    for _ in range(120):
        s.step(1 / 30)
    assert s.stride == 0
    s = ds.Ship("courier", sp, at=home.above((0, 0, 1), 3e6), ahead=(0, 0, -1))
    for _ in range(3000):
        s.step(1 / 30, stride=True)
        if s.held:
            break
        assert s.stride <= max(2000.0, s.height / 2.5)
    assert s.held == "Too low" and 0.8 * s.floor() < s.height <= s.floor()
    for _ in range(200):
        s.step(1 / 30, stride=True, busy=True)
    assert s.stride == 0


def test_from_a_planet_to_its_moon_and_down():
    """The pilot goes round what's in the way, across, and lands."""
    sp, home, moon = space()
    s = ds.Ship("courier", sp, at=home.above((-1, 0, 0), 5e4))    # (the moon's on the other side)
    pilot, t, low = ds.Pilot(s), 0.0, 1e9
    over = moon.above((-0.2, 1, 0.3), 8e3)
    assert sp.blocked(s.at, over) is home and sp.blocked(moon.above((0, 1, 0), 1e6), over) is None
    while t < 400 and (t < 1 or pilot.left > 600 or s.speed > 9):
        s.step(1 / 20, **pilot.fly_to(over, near=500))
        t += 1 / 20
        low = min(low, s.height)
    assert pilot.left < 600 and t < 300 and low > 3000
    ground, spot, t = 1500.0, sp.move(over, (900.0, 0.0, 300.0)), 0.0
    while t < 200 and not s.landed:
        s.step(1 / 20, **pilot.set_down(spot, ground))
        assert s.touch(ground) in ("", "landed")
        t += 1 / 20
    assert s.landed and s.height == pytest.approx(ground + 2) and ds.dot(s.top, s.n) > 0.999
    way = sp.look(s.at, spot)
    assert ds.size(ds.sub(way, ds.mul(s.n, ds.dot(way, s.n)))) < 5
    s.step(1 / 20)
    assert s.landed
    s.step(1 / 20, thrust=(0, 1, 0))
    assert not s.landed


def test_round_the_same_planet():
    """From one side of a planet to the other, never touching it."""
    sp, home, _ = space()
    for way in ((1, 0.2, 0), (0, 1, 0.1), (-0.9, 0.3, 0.3)):
        s = ds.Ship("fighter", sp, at=home.above((1, 0, 0), 5e4))
        pilot, over, t = ds.Pilot(s), home.above(way, 1.2e4), 0.0
        while t < 400 and (t < 1 or pilot.left > 400 or s.speed > 9):
            s.step(1 / 20, **pilot.fly_to(over, near=300))
            assert s.height > 8e3
            t += 1 / 20
        assert pilot.left <= 400 and t < 380, (way, t)


def test_hitting_the_ground():
    sp, home, moon = space()
    s = ds.Ship("fighter", sp, at=moon.above((0, 1, 0), 5.0), vel=(0.0, -40.0, 0.0))
    s.assist, got = False, ""
    while not got:
        s.step(1 / 30)
        got = s.touch(0.0)
    assert got == "hit" and s.blow > 35 and ds.dot(s.vel, s.n) > 0 and not s.landed
    big = ds.Ship("cruiser", sp, at=moon.above((0, 1, 0), 1.0), vel=(0.0, -1.0, 0.0))
    assert big.touch(0.0) == "hit" and not big.landed           # (a cruiser has no feet)


def test_day_and_night():
    """A planet turns, and what's near the ground turns with it: the same ground stays under a ship standing there."""
    sp, home, _ = space(day=600.0)
    s = ds.Ship("fighter", sp, at=home.above((1, 0, 0), 2.0))
    s.landed = True
    under, ahead = home.inside(s.n), home.inside(s.ahead)
    high = ds.Ship("fighter", sp, at=home.above((1, 0, 0), home.hi / 2))
    for _ in range(3000):
        sp.turn(1 / 20)
        s.step(1 / 20)
        high.step(1 / 20)
    assert home.inside(home.up(s.at)[0]) == pytest.approx(under, abs=1e-6)
    assert home.inside(s.ahead) == pytest.approx(ahead, abs=1e-6)
    assert home.up(s.at)[0][0] == pytest.approx(0.0, abs=1e-6)  # (a quarter of the way round)
    assert high.n == pytest.approx((1, 0, 0), abs=1e-6)
    assert home.outside(home.inside((0.6, 0.0, 0.8))) == pytest.approx((0.6, 0.0, 0.8))


def test_a_ship_can_be_kept():
    sp, home, _ = space()
    s = ds.Ship("bomber", sp, at=home.above((0, 1, 1), 3e4), vel=(10.0, 0.0, 5.0))
    for _ in range(20):
        s.step(1 / 30, thrust=(0.2, 0, 1), turn=(0.3, 0.5, 0))
    t = ds.Ship.from_dict(json.loads(json.dumps(s.to_dict())), sp)
    for _ in range(20):
        s.step(1 / 30, thrust=(0, 0, 1))
        t.step(1 / 30, thrust=(0, 0, 1))
    assert t.at == s.at and t.q == s.q and t.vel == s.vel


def test_water():
    """Slowly into the sea does no harm, fast costs shield and hull, and the deeper it is the slower she goes."""
    from procibattle import skirmish, universe
    assert [ds.sea_pace(d) for d in (0, 9999, 10001, 19999, 20001, 40000)] == [50, 50, 30, 30, 15, 15]
    assert ds.splash(50) == 0 < ds.splash(120) < 0.1 < ds.splash(300) < 0.5 < 1 < ds.splash(520)

    def sea(speed, floor=-30000.0):
        sc = skirmish.Scene(universe.Universe(seed=3))
        b = next(b for b in sc.space.bodies[1:] if b.air)
        sc.docked, s = "", sc.ship
        sc.near, sc.trouble = [], 1e9
        n = ds.unit((0.3, 0.8, 0.5))
        s.at, s.landed, s.stride = b.above(n, 60.0), False, 0.0
        s.sense()
        s.vel, s.q = ds.mul(s.n, -speed), ds.facing(ds.mul(s.n, -1.0), (1.0, 0.0, 0.0))
        sc.ground = lambda body, way: (floor, body.outside(way), 0.0)
        return sc, s

    def go(sc, s, seconds, ahead):
        seen, fast = [], 0.0
        for _ in range(int(seconds * 30)):
            s.step(1 / 30, thrust=(0.0, 0.0, ahead))
            sc._bumps(1 / 30)
            seen += sc.take()
            fast = max(fast, s.speed) if s.deep else fast
        return seen, fast

    sc, s = sea(30.0)
    seen, fast = go(sc, s, 20, 0.1)
    assert [e[0] for e in seen] == ["splash"] and sc.hull == 1.0 and sc.shield == 1.0 and s.deep > 60
    assert s.limit() == (0.0, "Under water")
    seen, fast = go(sc, s, 20, 1.0)
    assert 45 < s.speed <= 50.5
    s.at = s.body.above(s.n, -10500.0)
    s.sense()
    go(sc, s, 4, 1.0)
    assert 26 < s.speed <= 30.5
    s.at = s.body.above(s.n, -20500.0)
    s.sense()
    go(sc, s, 4, 1.0)
    assert 13 < s.speed <= 15.5
    s.vel, s.at = ds.mul(s.n, 40.0), s.body.above(s.n, -20.0)
    s.q = ds.facing(s.n, (1.0, 0.0, 0.0))
    s.sense()
    seen, _ = go(sc, s, 3, 1.0)
    assert [e[0] for e in seen] == ["surfaced"] and s.height > 0 and not s.deep  # and up and out of it again
    sc, s = sea(200.0)
    seen, _ = go(sc, s, 1.5, 0.0)
    assert seen[0][0] == "splash" and 180 < seen[0][1] < 220
    assert sc.shield < 1.0 and sc.hull > 0.5 and s.speed < 75  # hurt, not killed, and stopped soon
    sc, s = sea(14.0, -40.0)  # the bottom's hard, and can be landed on
    s.q = ds.facing((s.n[1], -s.n[0], 0.0), s.n)
    for _ in range(900):
        s.step(1 / 30, thrust=(0.0, -0.02 if s.height > -30 else -0.01, 0.0))
        sc._bumps(1 / 30)
        if s.landed:
            break
    assert s.landed and -41 < s.height < -30 and sc.hull == 1.0
