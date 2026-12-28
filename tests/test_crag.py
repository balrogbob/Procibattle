"""Cliffs to climb by hand: procibattle.crag."""
import math

import numpy as np
import pytest

from procibattle import crag as C


def test_every_wall_has_a_way_up():
    for seed in range(4):
        for grade in C.GRADES:
            c = C.Crag({"seed": seed, "grade": grade, "tall": 18, "rock": list(C.ROCKS)[(seed + grade) % len(C.ROCKS)]})
            assert c.climb() == c.top, (seed, grade)
            assert c.crystals and C.problems(c.plan()) == []


def test_the_same_seed_is_the_same_wall_and_a_plan_brings_it_back():
    a, b = C.Crag({"seed": 5}), C.Crag({"seed": 5})
    assert (a.stuff == b.stuff).all() and a.holds == b.holds
    again = C.Crag(a.plan())
    assert (again.stuff == a.stuff).all() and again.plan() == a.plan() and again.climb() == again.top
    assert (C.Crag({"seed": 6}).face.shape != a.face.shape) or (C.Crag({"seed": 6}).holds != a.holds)


@pytest.mark.parametrize("rock", list(C.ROCKS))
def test_bare_rock_is_no_way_up(rock):
    c = C.Crag({"seed": 3, "rock": rock, "holds": [], "tall": 12})
    assert c.climb() < 4.0


@pytest.mark.parametrize("kind", list(C.HOLDS))
def test_every_hold_can_be_held(kind):
    c = C.Crag({"seed": 1, "holds": [[0.5, 2.0, kind]], "ledges": [], "bumps": [], "lean": 0.0})
    z = c.out(0.5, 1.9)
    deep = C.HOLDS[kind][2]
    g = c.grip((0.5, 2.0, z + (deep - 0.5) * C.CELL if deep > 0 else z), 0.2)
    assert g is not None and np.linalg.norm(g.at - (0.5, 2.0, z)) < 0.45
    assert g.long == (9.0 if kind == "crimp" else math.inf)
    assert c.grip((0.5, 2.0, z + 1.5)) is None


def test_a_gap_stops_the_climb():
    c = C.Crag({"seed": 2, "tall": 12})
    p = c.plan()
    p["holds"] = [h for h in p["holds"] if not 5.4 < h[1] < 8.0]
    p["ledges"] = []
    assert 3.0 < C.Crag(p).climb() < 8.2


def test_the_mesh_is_closed_and_faces_out():
    c = C.Crag({"seed": 4, "tall": 6, "wide": 4})
    m = c.mesh(0.0)
    a, b, d = (m["pos"][m["idx"][:, k]].astype(float) for k in range(3))
    n = np.cross(b - a, d - a)
    assert (np.einsum("ij,ij->i", n, m["nor"][m["idx"][:, 0]]) > 0).all()
    volume = np.einsum("ij,ij->i", a, np.cross(b, d)).sum() / 6
    assert volume == pytest.approx(c.solid.sum() * C.CELL**3, rel=1e-3)
    assert m["rock"].max() < 6


def test_greedy_makes_few_faces_of_many_cubes():
    m = C.greedy(np.ones((8, 5, 3), int))
    assert len(m["idx"]) == 12
    two = np.ones((8, 5, 3), int)
    two[4:] = 2
    assert len(C.greedy(two)["idx"]) == 12 + 8
    assert len(C.greedy(np.zeros((3, 3, 3), int))["idx"]) == 0


def test_air_is_open_in_front_and_shut_inside():
    c = C.Crag({"seed": 4, "tall": 8})
    a = c.air(2, (0.0, 0.3, 1.0))
    assert a.dtype == np.uint8 and a.shape[3] == 2
    assert a[:, :, -1, 0].mean() > 200 > 60 > a[2:-2, 2:-2, 1, 0].mean()
    assert a[:, :, -1, 1].min() == 255
    assert a[2:-2, -1, 1].min() > 200                # the top of it's in the sun


def test_problems():
    assert C.problems({}) == []
    for bad, word in (({"rock": "cheese"}, "rock"), ({"grade": 6}, "grade"), ({"tall": 200}, "tall"),
                      ({"holds": [[0, 2, "shelf"]]}, "hold 1"), ({"holds": [[9, 2, "jug"]]}, "isn't on the wall"),
                      ({"ledges": [0.2]}, "ledge 1"), ({"bumps": [[0, 3, 1, 9]]}, "bump 1"), ({"tea": 1}, "tea"),
                      ({"crystals": [[0]]}, "crystal 1")):
        assert any(word in p for p in C.problems(bad)), bad
    with pytest.raises(ValueError):
        C.Crag({"grade": 9})
