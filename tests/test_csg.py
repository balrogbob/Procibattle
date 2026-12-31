"""Solids cut out of each other: what's seen of them has to close round what's solid, exactly."""
import math
import random

import pytest

from procibattle import csg


def matrix(at=(0, 0, 0), turn=0.0, tilt=0.0, size=(1, 1, 1)):
    a, b = math.radians(turn), math.radians(tilt)
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    r = [[ca, sa * sb, sa * cb], [0, cb, -sb], [-sa, ca * sb, ca * cb]]
    return [[r[i][k] * size[k] for k in range(3)] + [at[i]] for i in range(3)] + [[0, 0, 0, 1]]


def whole(s, loose=1e-3):
    """Its faces have as much inside them as its pieces, and no side of it's open."""
    seen = sum(f.far * f.area for f in s.faces) / 3
    assert seen == pytest.approx(s.volume, abs=loose), (seen, s.volume)
    for k in range(3):
        assert sum(f.way[k] * f.area for f in s.faces) == pytest.approx(0, abs=loose)
    for f in s.faces:
        assert len(f.points) > 2 and all(abs(sum(a * b for a, b in zip(f.way, p)) - f.far) < 1e-4 for p in f.points)
        assert f.normals is None or len(f.normals) == len(f.points)


L = 0
SHAPES = {
    "box": lambda: csg.box((1, 1, 1), L), "frustum": lambda: csg.box((1, 1, 1), L, top=(0.5, 0.2), shift=(0.1, 0.2)),
    "roof": lambda: csg.box((1, 1, 1), L, top=(1.0, 0.0)), "wedge": lambda: csg.wedge((1, 1, 1), L),
    "pyramid": lambda: csg.pyramid((1, 1, 1), L), "spire": lambda: csg.pyramid((1, 1, 1), L, 7),
    "can": lambda: csg.can(0.5, 0.5, 1, 16, L), "cone": lambda: csg.can(0.5, 0, 1, 16, L),
    "ball": lambda: csg.ball((1, 1, 1), L, 12, 8), "dome": lambda: csg.ball((1, 0.5, 1), L, 12, 8, half=True),
    "torus": lambda: csg.torus(0.4, 0.1, L, sides=14, around=8), "tube": lambda: csg.tube(0.5, 0.4, 1, L, sides=14),
    "arch": lambda: csg.tube(0.5, 0.4, 0.3, L, arc=180), "pie": lambda: csg.tube(0.5, 0.0, 0.3, L, arc=90),
    "stairs": lambda: csg.stairs((1, 1, 1), 5, L),
    "slab": lambda: csg.slab([(0, 0), (1, 0), (1, 0.4), (0.5, 0.4), (0.5, 1), (0, 1)], 0.5, L)}
VOLUMES = {"box": 1.0, "wedge": 0.5, "pyramid": 1 / 3, "stairs": 0.6, "slab": 0.35, "roof": 0.5}


@pytest.mark.parametrize("name", SHAPES)
def test_each_shape_is_whole(name):
    s = SHAPES[name]()
    whole(s)
    assert s.volume > 0.02 and s.box[0][1] == pytest.approx(0, abs=1e-6)       # (on the floor)
    if name in VOLUMES:
        assert s.volume == pytest.approx(VOLUMES[name])
    m = s.moved(matrix((3, 1, -2), 40, 20, (2, 1, 0.5)))
    whole(m)
    assert m.volume == pytest.approx(s.volume)
    m = s.moved(matrix(size=(-1, 1, 1)))                 # (in a mirror: still the right way out)
    whole(m)
    assert m.volume == pytest.approx(s.volume)


@pytest.mark.parametrize("seed", range(40))
def test_any_two_of_them(seed):
    rng = random.Random(seed)
    names = rng.choices(list(SHAPES), k=2)
    a = SHAPES[names[0]]()
    b = SHAPES[names[1]]().moved(matrix([rng.uniform(-0.4, 0.4) for _ in "xyz"], rng.uniform(0, 360),
                                        rng.uniform(-60, 60), [rng.uniform(0.5, 1.3) for _ in "xyz"]))
    got = csg.cut(a, b), csg.join(a, b), csg.common(a, b)
    for s in got:
        whole(s)
    assert got[0].volume + b.volume == pytest.approx(got[1].volume, abs=1e-3)
    assert got[0].volume + got[2].volume == pytest.approx(a.volume, abs=1e-3)
    for _ in range(300):
        p = [rng.uniform(-0.9, 0.9), rng.uniform(-0.5, 1.5), rng.uniform(-0.9, 0.9)]
        u, v = a.holds(p), b.holds(p)
        assert [s.holds(p) for s in got] == [u and not v, u or v, u and v], (names, p)


@pytest.mark.parametrize("seed", range(40))
def test_on_a_grid_where_sides_lie_in_each_other(seed):
    """What a builder does all the time: boxes that touch, flush with each other, cut and joined again and again."""
    rng = random.Random(seed)

    def some():
        size = [rng.randint(1, 4) for _ in "xyz"]
        at = [rng.randint(0, 3) for _ in "xyz"]
        return csg.box(size, rng.randint(1, 3)).moved(matrix((at[0] + size[0] / 2, at[1], at[2] + size[2] / 2)))
    s = some()
    cells = {(x, y, z) for x in range(8) for y in range(8) for z in range(8)}
    full = {c for c in cells if s.holds([v + 0.5 for v in c])}
    for _ in range(7):
        b, how = some(), rng.choice(("cut", "join", "join", "common" if len(full) > 30 else "join"))
        theirs = {c for c in cells if b.holds([v + 0.5 for v in c])}
        full = full - theirs if how == "cut" else full | theirs if how == "join" else full & theirs
        s = getattr(csg, how)(s, b)
        whole(s)
        assert s.volume == pytest.approx(len(full), abs=1e-3), how
        area = sum((x + i, y + j, z + k) not in full for x, y, z in full
                   for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))
        assert sum(f.area for f in s.faces) == pytest.approx(area, abs=1e-3), how        # (nothing twice)


def test_what_a_cut_looks_like():
    wall = csg.box((4, 3, 0.2), "brick")
    plain = csg.cut(wall, csg.box((1, 2, 1), None), "brick")
    assert {f.look for f in plain.faces} == {"brick"}
    white = csg.cut(wall, csg.box((1, 2, 1), "white"))
    assert sum(f.area for f in white.faces if f.look == "white") == pytest.approx(0.2 * (2 + 2 + 1))
    assert len(white.pieces) == 3


def test_what_cannot_be():
    for bad in ([(0, 0), (1, 0)], [(0, 0), (1, 1), (1, 0), (0, 1)], [(0, 0), (1, 0), (2, 0)]):
        with pytest.raises(ValueError):
            csg.slab(bad, 1, 0)
    assert csg.cut(csg.box((1, 1, 1), 0), csg.box((2, 2, 2), 0)).box is None
