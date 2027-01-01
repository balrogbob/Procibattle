"""Rooms, corridors, hatches and the rest of what bases are built of: open into each other, and shut to all else."""
import json

import numpy as np
import pytest

from procibattle import hullparts as H, joinery
from procibattle.joinery import Building

COLOURS = {"hull": ("plating", (0.6, 0.62, 0.66)), "inside": ("composite", (0.75, 0.77, 0.8)),
           "dark": ("metal", (0.2, 0.2, 0.22))}


def base():
    b = Building("base", COLOURS)
    b.chamber((0, 0, 0), (6, 3, 5), "hull", "inside")
    b.corridor((6, 0, 0), (7, 2.8, 2.4), "hull", "inside")
    return b


def solid(b, p, doors=True):
    return any(t.shape.holds(p) for t in b.things() if t.shape is not None and (doors or t.hinge is None))


def leaks(b, start, step=0.075, doors=True):
    """Whether air gets from a place to the outside, in steps that are less than a wall's thick (what's as thin as a
    hatch or a pane is taken for thicker)."""
    thin = {b.number(n) for n, c in b.colours.items() if c[0] == "glass"} | {H._N["glass"]}
    planes = [(np.array([f.way for f in p.sides]), np.array([f.far for f in p.sides]) +
               (step / 2 if t.hinge is not None or t.shape.faces[0].look in thin else 0.0), np.array(p.box))
              for t in b.things() if t.shape is not None and (doors or t.hinge is None) for p in t.shape.pieces]
    lo, hi = b.bounds
    lo, n = lo - 0.45 - 1e-3, np.ceil((hi - lo + 0.9) / step).astype(int)
    full = np.zeros(n, bool)
    for ways, far, (a, c) in planes:
        i = np.maximum(0, np.floor((a - lo) / step).astype(int) - 1)
        j = np.minimum(n, np.ceil((c - lo) / step).astype(int) + 2)
        g = np.stack(np.meshgrid(*[lo[k] + step * np.arange(i[k], j[k]) for k in range(3)], indexing="ij"), -1)
        full[i[0]:j[0], i[1]:j[1], i[2]:j[2]] |= (g @ ways.T <= far + 1e-6).all(-1)
    air = np.zeros(n, bool)
    air[tuple(np.round((np.array(start) - lo) / step).astype(int))] = True
    many = 0
    while air.sum() != many:
        many = air.sum()
        for axis in range(3):
            for way in (1, -1):
                for _ in range(8):
                    more = np.roll(air, way, axis)
                    edge = [slice(None)] * 3
                    edge[axis] = 0 if way > 0 else -1
                    more[tuple(edge)] = False
                    air |= more & ~full
    return bool(air[0].any() or air[-1].any() or air[:, 0].any() or air[:, -1].any() or air[..., 0].any() or
                air[..., -1].any())


@pytest.mark.parametrize("name", H.NAMES)
def test_each_can_be_built_painted_and_sent(name):
    b = Building("one", COLOURS)
    size = {"hatch": (1.2, 2.1, 0.25), "lift": (2.4, 6, 2.4), "shaft": (1.2, 4, 1.2), "crawlway": (4, 1.2, 1.2),
            "seat": (0.75, 1.35, 0.8)}.get(name, (4, 2.8, 2.4))
    getattr(b, name)((1, 0.5, 2), size, "hull", "dark", turn=30)
    a = b.solid().arrays()
    assert len(a["idx"]) and np.isfinite(a["pos"]).all()
    lo, hi = b.bounds
    assert (lo > (-4, 0.3, -3)).all() and (hi < (6, 7, 7)).all()
    again = joinery.rebuild(json.loads(json.dumps(joinery.strip(b))))
    assert again.steps == b.steps
    space = {}
    exec(b.text(), space)
    assert space["build"]().steps == b.steps
    m = b.made()
    assert m.model() is not None


def test_a_room_and_a_corridor_are_one_and_hold_air():
    b = base()
    assert not solid(b, (2.8, 1.2, 0)) and not solid(b, (2.9, 1.2, 0))      # (from one into the other)
    assert solid(b, (-2.95, 1.2, 0)) and solid(b, (9.46, 1.2, 0))           # (but not out of them)
    assert not leaks(b, (0, 1.2, 0))
    b.take(0)
    assert solid(b, (2.55, 1.2, 0)) and not leaks(b, (6, 1.2, 0))            # without the room it's shut at that end


def test_round_a_corner_and_through_each_other():
    b = Building("base", COLOURS)
    b.corridor((0, 0, 0), (8, 2.8, 2.4), "hull", "inside")
    b.corridor((2.8, 0, 3), (8.4, 2.8, 2.4), "hull", "inside", turn=90)
    b.corridor((-2, 0, 0), (9, 2.8, 2.4), "hull", "inside", turn=45)
    assert not leaks(b, (0, 1.2, 0))
    for p in ((2.8, 1.2, 0), (2.8, 1.2, 3), (-2, 1.2, 0), (1.5, 1.2, 0)):
        assert not solid(b, p)


def test_a_hatch_between_two_rooms():
    b = Building("base", COLOURS)
    b.chamber((0, 0, 0), (5, 3, 5), "hull", "inside")
    b.chamber((5, 0, 0), (5, 3, 4), "hull", "inside")
    assert solid(b, (2.45, 1.2, 0)) and solid(b, (2.55, 1.2, 0))
    b.hatch((2.5, H.FLOOR, 0), (1.2, 2.1, 0.25), "inside", "dark", turn=90)
    assert not solid(b, (2.42, 1.2, 0.2), False) and not solid(b, (2.58, 1.2, 0.2), False)
    assert solid(b, (2.5, 1.2, 0.2)) and not leaks(b, (0, 1.2, 0))
    moving = [t for t in b.things() if t.hinge is not None]
    assert len(moving) == 2 and {t.hinge[3] for t in moving} == {"slide"}


def test_an_airlock_lets_nothing_out_while_it_is_shut():
    b = base()
    b.airlock((11.15, 0, 0), (3.4, 2.8, 2.4), "hull", "inside")
    assert not leaks(b, (0, 1.2, 0)) and leaks(b, (0, 1.2, 0), doors=False)
    groups = [t.hinge[4] for t in b.things() if t.hinge is not None]
    assert sorted(groups) == [0, 0, 1, 1]


def test_a_hangar_door():
    b = Building("base", COLOURS)
    b.chamber((0, 0, 0), (12, 8, 6), "hull", "inside")
    b.hangar((0, H.FLOOR, 2.92), (9, 6, 0.5), "hull", "dark")
    assert not leaks(b, (0, 1.2, 0)) and leaks(b, (0, 1.2, 0), doors=False)
    n, some = H.sections(6), [t for t in b.things() if t.hinge is not None]
    assert len(some) == n - 1 and {t.hinge[3:] for t in some} == {("slide", 0)}
    for t in some:                                       # all of them end over the way through
        assert t.shape.box[0][1] + t.hinge[2] > H.FLOOR + 6 * (n - 1) / n - 0.01
        assert t.shape.box[1][1] + t.hinge[2] < H.FLOOR + 6.4


@pytest.mark.parametrize("kind, size", [("round", (0.6, 0.6, 0.3)), ("round", (2, 2, 0.3)), ("wide", (2.4, 1, 0.3)),
                                        ("wall", (5, 2.3, 0.3))])
def test_glass_to_see_out_by(kind, size):
    b = Building("base", COLOURS)
    b.chamber((0, 0, 0), (7, 3, 5), "hull", "inside")
    b.porthole((0, 0.4, 2.42), size, "hull", "inside", kind=kind)
    assert not leaks(b, (0, 1.2, 0))
    at = (0.13, 0.4 + size[1] * 0.45, 0)
    d = b.ray(at, (0, 0, 1))                             # the first thing that way is the pane, and nothing's beyond it
    assert d[3] == 1 and not any(t.shape.holds((at[0], at[1], 2.56)) for t in b.things() if t.step == 0)


def test_up_and_down():
    b = Building("base", COLOURS)
    b.chamber((0, 0, 0), (6, 3, 5), "hull", "inside")
    b.chamber((0, 3, 0), (6, 3, 5), "hull", "inside")
    b.shaft((-1.5, 2.7, 0), (1.2, 0.8, 1.2), "hull", "dark")                  # a way through both floors
    assert not solid(b, (-1.5, 3.1, 0.1)) and not solid(b, (-1.5, 2.9, 0.1))
    b.lift((4.1, 0, 0), (2.4, 6, 2.4), "hull", "inside", storey=3.0)
    for y in (1.2, 4.2):
        assert not solid(b, (2.95, y, 0)) and solid(b, (5.25, y, 0))
    assert not leaks(b, (0, 1.2, 0))
    car = next(t for t in b.things() if t.hinge is not None)
    assert car.hinge[2:4] == (3.0, "lift") and abs(car.shape.box[0][1] - (H.FLOOR - H.CAR)) < 1e-6
    assert H.stops(b.steps[-1]) == [0.0, 3.0]


def test_a_house_stands_in_a_hull():
    b = Building("base", {**COLOURS, "oak": ("boards", (0.4, 0.3, 0.2)), "glass": ("glass", (0.4, 0.5, 0.6))})
    b.chamber((0, 0, 0), (20, 8, 20), "hull", "inside")
    b.wall((0, H.FLOOR, 3), (6, 2.6, 0.2), "oak")
    b.door((0, H.FLOOR, 3), (1, 2.1, 0.2), "oak", "oak")
    b.window((0, 2, -9.92), (3, 2, 0.3), "glass", "hull")
    assert not solid(b, (0.3, 1, 3), False) and not leaks(b, (5, 1.2, 0), 0.14)
