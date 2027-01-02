"""Landing on asteroids: the big ones have a pull, and a place flat enough to stand on."""
import json
import math
import time

import pytest

from procibattle import deepspace as ds, perching as P, skirmish as K, universe as U

from test_rockwork import belt

UP = (0.0, 1.0, 0.0)


def by_a_big_one(seed=4, kind=None, clear=120.0):
    """You, level, a little way off a big rock's face."""
    u, sc, _ = belt(seed)
    if kind:
        c = u._craft(kind, "human", "Trial")
        u.you.ship = c.id
        sc.new_ship()
    k = max(sc.rocks, key=lambda r: r.size)
    assert k.size >= P.BIG
    sc.u.systems[sc.system].danger = 0
    way = ds.unit((0.5, 0.7, -0.4))
    w = sc.work_on(k)
    sc.ship.at = sc.space.move(k.at, ds.qturn(sc.rock_turned(k), ds.mul(way, w._out(way) + clear)))
    sc.ship.vel = (0.0, 0.0, 0.0)
    sc.step(1 / 60)
    return u, sc, k


def run(sc, seconds, until=lambda: False, **kw):
    for _ in range(int(seconds * 60)):
        sc.step(1 / 60, **kw)
        if until():
            return True
    return False


def landed(**kw):
    u, sc, k = by_a_big_one(**kw)
    assert sc.may_alight() == ("", k)
    assert sc.alight()
    assert run(sc, 90, lambda: sc.perched is not None)
    return u, sc, k


def test_only_big_rocks_pull():
    rock = lambda n: K.Rock(("b", 0, 0, 0, 0), (0.0, 0.0, 0.0), n, 3, "ore", 1.0)
    assert P.pull_of(rock(P.BIG - 1)) == 0
    assert 0.3 < P.pull_of(rock(P.BIG)) < P.pull_of(rock(600)) <= P.PULL[1]


def test_up_is_out():
    u, sc, k = by_a_big_one()
    w = sc.work_on(k)
    for way in ((1, 0, 0), (0.2, -0.9, 0.3), (-0.5, 0.5, 0.7)):
        way = ds.unit(way)
        up = P.up_at(k, w, ds.mul(way, w._out(way)))
        assert ds.dot(up, way) > 0.6 and abs(ds.size(up) - 1) < 1e-6


@pytest.mark.parametrize("kind", [None, "courier", "gunship"])
def test_she_lands_herself_and_lifts_off(kind):
    u, sc, k = by_a_big_one(kind=kind)
    if sc.ship.spec["size"] not in "SM" or not sc.ship.spec["lands"]:
        pytest.skip("not one that lands")
    t = time.perf_counter()
    assert sc.alight()
    assert time.perf_counter() - t < 2.0
    w, low, last, most = sc.work_on(k), 1e9, sc.ship.at, 0.0
    for _ in range(90 * 60):
        sc.step(1 / 60)
        most = max(most, ds.size(sc.space.look(last, sc.ship.at)) * 60)
        last = sc.ship.at
        low = min(low, sc.off_face(k)[0])
        if sc.perched is not None:
            break
    assert sc.perched is k and low > 0.5 and most < 60.0
    kinds = [e[0] for e in sc.events]
    assert "settling" in kinds and "perched" in kinds and "bump" not in kinds
    tall, up = P._tall(sc.ship), ds.qturn(sc.rock_turned(k), P.up_at(k, w, sc.off_face(k)[1]))
    assert ds.dot(sc.ship.top, up) > math.cos(P.STEEP + 0.35)
    foot = sc.space.move(sc.ship.at, ds.mul(sc.ship.top, -tall))
    assert abs(sc.off_face(k, foot)[0]) < 1.5
    at, q = sc.ship.at, sc.ship.q                        # (and there she stays)
    run(sc, 5)
    assert ds.size(sc.rel(at)) < 1e-3 and sc.ship.q == pytest.approx(q)
    assert sc.hull == 1.0 and not sc.ship.landed
    assert run(sc, 3, lambda: sc.perched is None, thrust=(0.0, 1.0, 0.0))
    run(sc, 3, thrust=(0.0, 1.0, 0.0))
    assert sc.off_face(k)[0] > tall + 5 and sc.perched is None and ("lifted", k.key) in sc.events


def test_hands_take_her_back():
    u, sc, k = by_a_big_one()
    sc.alight()
    run(sc, 1.0, thrust=(0.0, 0.0, 1.0))                 # (whoever still has hold of it as she begins)
    assert sc.setting is not None
    run(sc, 1.0, thrust=(0.0, 0.0, 1.0))
    assert sc.setting is None and sc.perched is None


def test_why_not():
    u, sc, k = by_a_big_one()
    sc.ship.vel = (0.0, P.FAST * 1.5, 0.0)
    assert sc.may_alight()[0]
    sc.ship.vel = (0.0, 0.0, 0.0)
    sc.ship.spec = dict(sc.ship.spec, lands=False)
    assert "big" in sc.may_alight()[0] and not sc.alight()
    u, sc, k = belt(4)
    sc.rocks = [k for k in sc.rocks if k.size < P.BIG]
    assert sc.may_alight()[1] is None


def test_kept():
    u, sc, k = landed()
    at, q = sc.ship.at, sc.ship.q
    u2 = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    sc2 = K.Scene(u2)
    run(sc2, 3)
    assert sc2.perched is not None and sc2.perched.key == k.key
    assert ds.size(sc2.rel(at)) < 0.01 and sc2.ship.q == pytest.approx(q, abs=1e-6)


def test_a_walk_from_her():
    u, sc, k = landed()
    at = sc.ship.at
    assert sc.may_walk() == "" and sc.walk_out()
    assert sc.suited and sc.perched is None and sc.walked is not None
    run(sc, 20)
    assert ds.size(sc.space.look(at, sc.walked.ship.at)) < 0.2
    assert sc.walk_in(True)
    run(sc, 1)
    assert sc.perched is k and ds.size(sc.rel(at)) < 0.3


def test_gone_from_it_and_back_in():
    u, sc, k = landed()
    sc.ship.at = sc.space.move(sc.ship.at, (0.0, 400.0, 0.0))
    run(sc, 0.2)
    assert sc.perched is None


def test_flown_down_by_hand():
    u, sc, k = by_a_big_one()
    spot = sc.find_spot(k, sc.off_face(k)[1])
    t, tall = sc._stilled(k), P._tall(sc.ship)
    ground, up, _ = spot
    sc.ship.at = sc.space.move(k.at, ds.qturn(t, ds.add(ground, up, tall + 4.0)))
    sc.ship.q = ds.facing(ds.unit(ds.cross(ds.qturn(t, up), (0.3, 0.2, 1.0))), ds.qturn(t, up))
    sc.ship.vel, sc.ship.assist = (0.0, 0.0, 0.0), False
    assert run(sc, 30, lambda: sc.perched is not None)   # (nothing but the rock's own pull)
    assert sc.hull == 1.0


def test_its_face_is_hard():
    u, sc, k = by_a_big_one()
    sc.ship.q = ds.facing(ds.unit(sc.rel(k.at)), UP)
    sc.ship.vel = ds.mul(sc.ship.ahead, 60.0)
    low = 1e9
    for _ in range(600):
        sc.step(1 / 60, thrust=(0.0, 0.0, 1.0))
        low = min(low, sc.off_face(k)[0])
    assert low > 0 and sc.perched is None
