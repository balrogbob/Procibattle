"""Docks that bring ships in themselves, and send them out."""
import pytest

from procibattle import berthing, deepspace as ds, skirmish, universe


def scene(kind="", seat=0):
    u = universe.Universe(5)
    if kind:
        u.ship.kind = kind
    sc = skirmish.Scene(u)
    sc.berth = seat
    sc.movers.clear()
    return u, sc, u.places[u.you.place]


def fly(sc, until, seconds=300.0, dt=1 / 20):
    """[(stage, where in the station, which way the nose points)] and the events, till it's so."""
    p, path, events = sc.u.places["0.0"], [], []
    for _ in range(int(seconds / dt)):
        sc.step(dt)
        sc.movers.clear()
        events += sc.take()
        if sc.tow:
            q = ds.qmul(tuple(a * b for a, b in zip(sc.turned(p), (1, -1, -1, -1))), sc.ship.q)
            path.append((sc.tow.stage, sc.inside(p), berthing._heading(q)))
        if until():
            return path, events
    raise AssertionError("never")


def far(path):
    return max(ds.size(ds.sub(a[1], b[1])) for a, b in zip(path, path[1:]))


@pytest.mark.parametrize("seat", (0, 1))
def test_out_and_in(seat):
    u, sc, p = scene(seat=seat)
    shape = skirmish.SHAPES[p.kind]
    (w, h, d), long = shape["bay"], sc.ship.spec["long"]
    sc.leave(led=True)
    assert sc.tow and sc.tow.out and not sc.docked
    path, events = fly(sc, lambda: sc.tow is None)
    assert [e[0] for e in events if e[0] in ("tow", "cast", "docked")] == ["tow", "cast"]
    assert list(dict.fromkeys(s for s, *_ in path)) == ["up", "out"] and far(path) < 3.0
    assert sc.inside(p)[2] - long / 2 > shape["mouth"] and 15 < ds.size(sc.ship.vel) < 40
    sc.asked, sc.auto = p.id, ("dock", p.id)
    path, events = fly(sc, lambda: sc.docked)
    assert [e[0] for e in events if e[0] in ("tow", "cast", "docked")] == ["tow", "docked"]
    assert list(dict.fromkeys(s for s, *_ in path)) == ["in", "turn", "down"] and far(path) < 3.0
    x, y, z, _ = shape["pads"][seat]
    assert ds.size(ds.sub(sc.inside(p), (x, y + sc.ship.spec["long"] * 0.13 + 0.8, z))) < 0.1
    for stage, at, _ in path:                            # (never through a wall, and all through the field first)
        assert abs(at[0]) + long / 2 < w / 2 and abs(at[1]) < h / 2 and at[2] - long / 2 > shape["mouth"] - d
        assert at[2] + long / 2 < shape["mouth"]
    turns = [a for s, _, a in path if s == "turn"]
    each = [abs(b - a) for a, b in zip(turns, turns[1:])]
    mid = [v for v in each[len(each) // 4:-len(each) // 4] if v < 3]
    assert max(mid) - min(mid) < 1e-6 and abs(mid[0] * 20 - berthing.TURN[0]) < 0.1      # (at one rate, like a machine)
    assert abs(path[-1][2]) < 1e-6


def test_big_ones_go_alongside():
    u, sc, p = scene("freighter" if ds.CLASSES.get("freighter", {}).get("size") not in ("S", "M") else "cruiser")
    sc.new_ship()
    assert sc.ship.spec["size"] not in "SM"
    shape, long = skirmish.SHAPES[p.kind], sc.ship.spec["long"]
    sc.leave(led=True)
    path, _ = fly(sc, lambda: sc.tow is None)
    assert far(path) < 8.0
    sc.asked, sc.auto = p.id, ("dock", p.id)
    path, events = fly(sc, lambda: sc.docked, 900.0)
    assert ("docked", p.id) in events and ds.size(ds.sub(sc.inside(p), sc.quay(p))) < 0.1
    for stage, at, _ in path:
        if stage == "turn":                              # (clear of it, whichever way her tail goes)
            assert abs(at[0]) - long / 2 > shape["arms"]


def test_hands_off_and_what_ends_it():
    u, sc, p = scene()
    sc.leave(led=True)
    sc.step(0.05, thrust=(1.0, 1.0, 1.0), turn=(1.0, 1.0, 1.0), boost=True, stride=True)
    assert sc.tow and sc.may_walk() and not sc.ship.stride and ds.size(sc.ship.vel) < 5
    sc.enter(u.you.system)
    assert sc.tow is None
    u, sc, p = scene()
    sc.leave(led=True)
    sc.ship.at = ds.add(sc.ship.at, (0.0, 30000.0, 0.0))
    sc.step(0.05)
    assert sc.tow is None and ds.size(sc.inside(p)) > 20000      # (she's been put elsewhere: it lets go)
    u, sc, p = scene()
    sc.leave()                                           # (without it: behind the field, and flying)
    assert sc.tow is None and sc.inside(p)[2] < skirmish.SHAPES[p.kind]["mouth"] and ds.size(sc.ship.vel) > 10


@pytest.mark.parametrize("kind", sorted(skirmish.SHAPES))
def test_room_to_turn(kind):
    """Whatever the dock and the ship, it's turned between the walls wherever it can be."""
    u, sc, p = scene()
    p.kind, (w, _, d) = kind, skirmish.SHAPES[kind]["bay"]
    for name, c in ds.CLASSES.items():
        if c["size"] not in "SM":
            continue
        for seat in range(len(skirmish.SHAPES[kind]["pads"])):
            sc.ship.spec, sc.berth = dict(c), seat
            hover, _ = sc.berth_at(p)
            if c["long"] + 8 < w:
                assert abs(hover[0]) + c["long"] / 2 < w / 2, (kind, name)
            if c["long"] + 8 < d:
                assert skirmish.SHAPES[kind]["mouth"] - d < hover[2] - c["long"] / 2 and \
                    hover[2] + c["long"] / 2 < skirmish.SHAPES[kind]["mouth"], (kind, name)


def test_steady():
    for t, k in ((0, 0.0), (3, 0.5), (6, 1.0)):
        assert abs(berthing.steady(t, 6) - k) < 1e-9
    every = [berthing.steady(i / 100, 6) for i in range(601)]
    assert all(b >= a for a, b in zip(every, every[1:])) and max(b - a for a, b in zip(every, every[1:])) < 0.0019
