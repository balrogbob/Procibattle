"""Ships that take themselves off the ground."""
import pytest

from procibattle import deepspace as ds, liftoff, skirmish, universe


def standing(kind=""):
    """(the universe, a Scene, its ship): she stands on a planet, on flat ground."""
    u = universe.Universe(5)
    u.ship.kind = kind or u.ship.kind
    sc = skirmish.Scene(u)
    sc.movers.clear()
    i = next(i for i, b in enumerate(sc.space.bodies[1:]) if not b.star)
    sc.ground = lambda body, way: (100.0, way, None)
    sc.ship.tall = 2.0
    sc.set_down(i, ds.unit((0.3, 0.8, 0.4)), 100.0, 2.0)
    return u, sc, sc.ship


def go(sc, seconds, dt=1 / 30, **hands):
    """[(how high, how fast up, how her nose points)] and the events."""
    path, events, s = [], [], sc.ship
    for _ in range(int(seconds / dt)):
        sc.step(dt, **hands)
        sc.movers.clear()
        events += [e[0] for e in sc.take()]
        path.append((s.height - 102.0, ds.dot(s.vel, s.n), ds.dot(s.ahead, s.n), ds.dot(s.top, s.n)))
    return path, events


@pytest.mark.parametrize("kind", [k for k, c in ds.CLASSES.items() if c["lands"] and c["size"] in "SML"][::4])
def test_up(kind):
    u, sc, s = standing(kind)
    assert s.landed and sc.lift_off() and not sc.lift_off() and not s.landed and not sc.landed
    r = sc.rising
    path, events = go(sc, liftoff.WIND + r.long + 0.1)
    assert [e for e in events if e in ("rising", "aloft", "landed")] == ["rising", "aloft"] and sc.rising is None
    assert all(abs(h) < 1e-3 for h, *_ in path[:int(liftoff.WIND * 30) - 1])             # (the engines first)
    steps = [b[0] - a[0] for a, b in zip(path, path[1:])]
    assert min(steps) > -1e-3 and max(steps) < 1.2                                       # (never a jump)
    assert max(abs(b - a) for a, b in zip(steps, steps[1:])) < 0.1
    assert abs(path[-4][0] - r.top) < 1.0 and 0.08 < path[-4][2] < 0.12 and path[-4][3] > 0.99
    path, events = go(sc, 6.0)                           # (nobody asks anything of her: she stops, and stays up)
    assert abs(path[-1][1]) < 0.2 and abs(path[-1][0] - r.top) < 2.0 and "landed" not in events


def test_yours_sooner():
    """Once she's clear, whoever wants her has her, as fast as she was; not before."""
    u, sc, s = standing()
    sc.lift_off()
    r = sc.rising
    path, events = go(sc, liftoff.WIND + 0.5, thrust=(0.0, 0.0, 1.0), turn=(0.0, 1.0, 0.0))
    assert sc.rising is r and "aloft" not in events and ds.size(ds.sub(s.vel, ds.mul(s.n, path[-1][1]))) < 1e-6
    while sc.rising:
        was = path[-1]
        path, _ = go(sc, 1 / 30, thrust=(0.0, 0.0, 1.0))
    assert r.clear - 0.1 < path[-1][0] < r.top * 0.7 and was[1] > 4 and abs(path[-1][1] - was[1]) < 1.0
    path, _ = go(sc, 2.0, thrust=(0.0, 0.0, 1.0))
    assert ds.dot(s.vel, s.ahead) > 20 and path[-1][0] > r.clear


def test_elsewhere():
    """Put somewhere else meanwhile, she isn't brought back; and she doesn't take off from where she doesn't stand."""
    u, sc, s = standing()
    sc.lift_off()
    go(sc, 1.0)
    s.at = s.body.above(s.n, 5000.0)
    path, events = go(sc, 0.5)
    assert sc.rising is None and "aloft" not in events and abs(path[-1][0] - 4898.0) < 30
    assert not sc.lift_off()


def test_taken_gently():
    """Had sooner, with no more than a turn of her nose: she doesn't stop dead."""
    u, sc, s = standing()
    sc.lift_off()
    while sc.rising:
        path, _ = go(sc, 1 / 30, turn=(0.0, 0.5, 0.0))
    fast = [path[-1][1]] + [go(sc, 1 / 30, turn=(0.0, 0.5, 0.0))[0][-1][1] for _ in range(120)]
    assert fast[0] > 4 and max(a - b for a, b in zip(fast, fast[1:])) < 0.06 * fast[0] and abs(fast[-1]) < 0.3


def test_level_for_landing():
    """Nose up or on one side, she's level by the time her feet are down; not while somebody turns her."""
    for turn in (0.0, 0.4):
        u, sc, s = standing()
        s.landed, sc.landed, s.at = False, "", s.body.above(s.n, 130.0)
        s.q = ds.qunit(ds.qmul(s.q, ds.qabout(ds.unit((1.0, 0.3, 0.8)), 0.3)))
        s.sense()
        tops = []
        while not s.landed and len(tops) < 900:
            tops += [p[3] for p in go(sc, 1 / 30, thrust=(0.0, -0.1, 0.0), turn=(0.0, turn, 0.0))[0]]
        if turn:
            assert tops[10] < 0.97
        else:
            assert s.landed and tops[0] < 0.97 and tops[-2] > 0.9999 and max(b - a for a, b in zip(tops, tops[1:])) < 0.01
