"""What hands take hold of in virtual reality, in high detail."""
import math

import numpy as np
import pytest

from procibattle.hifi import controls as C
from procibattle.hifi import surfaces


def _outward(a):
    """How much of a model's surface has its triangles wound the way its normals point."""
    p, n, i = a["pos"], a["nor"], a["idx"]
    q = np.cross(p[i[:, 1]] - p[i[:, 0]], p[i[:, 2]] - p[i[:, 0]])
    return (((q * n[i].mean(1)).sum(1) > 0) * np.linalg.norm(q, axis=1)).sum() / np.linalg.norm(q, axis=1).sum()


@pytest.mark.parametrize("style", list(C.STYLES))
@pytest.mark.parametrize("kind", C.KINDS)
def test_controls(kind, style):
    c = C.make(kind, style)
    assert 100 < c.triangles < 6000
    rest = c.at()
    assert set(rest) == set(c.parts)
    for name, s in c.parts.items():
        a = s.arrays()
        assert np.isfinite(a["pos"]).all() and np.allclose(np.linalg.norm(a["nor"], axis=1), 1, atol=1e-3)
        assert np.abs(a["pos"]).max() < 0.6 and a["mat"][:, 0].max() < len(surfaces.NAMES)
        assert _outward(a) > 0.97, name
    for value, (part, how, axis, lo, hi) in c.moves.items():
        a, b, far = c.at({value: lo})[part], c.at({value: hi})[part], c.at({value: hi * 50 + 9})[part]
        assert not np.allclose(a, b) and np.allclose(b, far)       # it moves, and stops at its end
        assert np.isclose(np.linalg.det(b[:3, :3]), 1)
        assert how in ("turn", "slide") and np.isclose(np.linalg.norm(axis), 1)
    for part, at, way in c.grips:                                    # a bar's there, that a fist goes round
        a = c.parts[part].arrays()
        t = a["pos"][a["idx"]]                                       # places all over it, not only its corners
        w = np.random.default_rng(1).dirichlet((1, 1, 1), (len(t), 40))
        d = np.einsum("nkc,ncx->nkx", w, t).reshape(-1, 3) - at
        along = d @ way
        r = np.linalg.norm(d - np.outer(along, way), axis=1)[np.abs(along) < 0.03]
        assert 0.009 < np.percentile(r, 1) and r.min() < 0.022
    if c.push:
        part, at, r = c.push
        assert abs(c.parts[part].arrays()["pos"][:, 2].min() - at[2]) < 0.004 and 0.01 < r < 0.03


def test_what_moves_carries_what_is_on_it():
    c = C.make("wheel")
    left, right = (g for g in sorted(c.grips, key=lambda g: g[1][0]))
    m = c.at({"turn": 0.5, "push": 0.05})["wheel"]
    a, b = ((m @ np.array([*g[1], 1.0]))[:3] for g in (left, right))
    assert a[1] < b[1] and a[2] == pytest.approx(0.05)
    n = c.at({"turn": 0.5, "push": 0.05, "shift": 0.04})["wheel"]       # sideways whichever way it's turned
    assert np.allclose(n[:3, 3] - m[:3, 3], (0.04, 0, 0)) and np.allclose(n[:3, :3], m[:3, :3])
    assert C.make("throttle").at({"throttle": 0.5})["lever"][2, 1] > 0    # its top goes ahead for more
    _, m, w, h = C.make("screen", size=(0.5, 0.3)).shows
    assert (w, h) == (0.5, 0.3) and m.shape == (4, 4)


@pytest.mark.parametrize("shape", C.SHAPES)
def test_hands(shape):
    a = C.hand(shape, step=0.0035)
    assert 5000 < len(a["idx"]) < 40000 and _outward(a) > 0.97
    lo, hi = a["pos"].min(0), a["pos"].max(0)
    assert 0.08 < hi[1] - lo[1] < 0.14 and -0.25 < lo[2] < -0.15                # a hand's size, its sleeve behind
    if shape == "point":
        tip = a["pos"][a["pos"][:, 2].argmax()]
        assert math.dist(tip, C.TIP) < 0.008
    elif shape == "hold":                                                       # room for a bar in it, held close
        p = a["pos"][np.abs(a["pos"][:, 1]) < 0.03]
        r = np.linalg.norm(p[:, ::2], axis=1)
        assert 0.014 < r.min() < 0.020
        assert all((r[(p[:, ::2] @ w) > 0.8 * r] < 0.030).any() for w in ((1, 0), (-1, 0), (0, 1)))   # on three sides


def test_marks_and_windows():
    for kind in C.MARKS:
        a = C.mark(kind).arrays()
        size = np.ptp(a["pos"], axis=0)
        assert 0.35 < size.max() < 1.3 and (a["mat"][:, 0] == surfaces.INDEX["lit"]).all()
        assert np.ptp(C.mark(kind, size=2.0).arrays()["pos"], axis=0) == pytest.approx(2 * size)
    a = C.window(0.8, 0.5).arrays()["pos"]
    inside = (np.abs(a[:, 0]) < 0.39) & (np.abs(a[:, 1]) < 0.24)
    assert not inside.any()                                                     # nothing over what's shown in it


def test_mistakes():
    for f in (C.make, C.hand, C.mark):
        with pytest.raises(ValueError, match="use one of"):
            f("spoon")


def test_a_cars_wheel_and_whats_round_its_driver():
    c, a = C.make("rim"), C.cabin("league")
    turned = c.at({"steer": 0.5})["rim"]
    left, right = ((turned @ np.array([*g[1], 1.0]))[:3] for g in sorted(c.grips, key=lambda g: -g[1][0]))
    assert left[1] > 0.05 > -0.05 > right[1]                                    # clockwise is right (+X's to the left)
    assert _outward(a) > 0.97 and 1000 < len(a["idx"]) < 9000
    p = a["pos"]
    assert np.linalg.norm(p, axis=1).min() > 0.16                               # room for a head
    ahead = p[(np.abs(p[:, 0]) < 0.45) & (p[:, 2] > 0.3)]
    assert ahead[ahead[:, 1] < 0.1][:, 1].max() < -0.17                         # and the road to be seen
    rim = np.array([(C.WHEEL_AT @ np.array([C.RIM * math.cos(t), C.RIM * math.sin(t), 0, 1.0]))[:3]
                    for t in np.linspace(0, 6.28, 24)])
    near = np.linalg.norm(p[:, None] - rim[None], axis=2).min()
    assert near > 0.05                                                          # and round the wheel for hands
