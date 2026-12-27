"""The ground of whole planets: patches that meet and change size without a jump, hills, coasts, and clearing places."""
import numpy as np
import pytest

from procibattle import space
from procibattle import worldground as wg


@pytest.fixture(scope="module")
def terran():
    return wg.Ground(space.planet("terran", seed=4))


def slope(g, d, over=40.0):
    h, one = g.height(d), np.ones(len(d))
    return np.hypot(g.height(g.along(d, over * one)) - h, g.height(g.along(d, 0 * one, over * one)) - h) / over


def test_ways_along_the_ground(terran):
    d = space.direction(20, 30)
    assert abs(wg.east(d) @ d) < 1e-12 and abs(wg.north(d) @ d) < 1e-12 and wg.north(d)[1] > 0
    assert np.linalg.norm(terran.along(d, 300.0, 400.0) - d) * terran.R == pytest.approx(500.0, rel=1e-3)
    assert np.isfinite(wg.east(np.array([0.0, 1.0, 0.0]))).all()


@pytest.mark.parametrize("kind", ["terran", "desert", "barren", "lava", "ice", "crystal"])
def test_there_are_hills_to_walk(kind):
    g = wg.Ground(space.planet(kind, seed=4))
    d = space.fibonacci(4000)
    d = d[g.height(d) > 5.0]
    s = slope(g, d)
    assert 0.02 < s.mean() < 0.35 and np.quantile(s, 0.95) > 0.08   # neither a table nor a wall
    assert np.quantile(s, 0.5) < 0.3                                # and most of it can be walked
    assert g.height(d).max() < 40000


def test_patches_meet_and_slide_into_the_coarser_one(terran):
    """Fully slid, a patch's vertices lie on its parent's; and neighbours have the same edge."""
    d = terran.dry(space.direction(10, 40))
    f, lv, i, j = max(terran.select(d * (terran.R + terran.stand(d)[0] + 2)), key=lambda k: k[1])
    i, j = i & ~1, j & ~1
    a, b = terran.arrays((f, lv, i, j)), terran.arrays((f, lv, i + 1, j))
    up = terran.arrays((f, lv - 1, i >> 1, j >> 1))
    m = terran.n + 1

    def grid(p, slid=0.0):
        return (p["pos"][:m * m] + slid * p["slide"][:m * m] + p["origin"]).reshape(m, m, 3)

    fine = 1e-6 * a["size"] + 1e-4                                # (what a float32 holds)
    assert np.abs(grid(a)[:, -1] - grid(b)[:, 0]).max() < fine
    half = terran.n // 2
    assert np.abs(grid(a, 1.0)[::2, ::2] - grid(up)[:half + 1, :half + 1]).max() < fine
    mid = (grid(up)[:half + 1, :half] + grid(up)[:half + 1, 1:half + 1]) / 2
    assert np.abs(grid(a, 1.0)[::2, 1::2] - mid).max() < fine
    near, far = terran.morph(a["size"])
    # it has slid all the way before the coarser one is chosen (a patch splits within SPLIT of its size)
    assert near < far <= wg.SPLIT * a["size"] * 2
    assert a["idx"].max() < len(a["pos"]) and all(len(a[k]) == len(a["pos"]) for k in ("nor", "col", "mix", "glow"))
    assert np.allclose(np.linalg.norm(a["nor"], axis=1), 1, atol=1e-3)
    v = a["pos"][a["idx"][:200]].astype(float)
    out = np.einsum("ij,ij->i", np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), v.mean(1) + a["origin"])
    assert (out > 0).all()


def test_every_face_is_seen_from_outside(terran):
    for f in range(6):
        a = terran.arrays((f, 1, 0, 1))
        v = a["pos"][a["idx"][:2 * terran.n ** 2]].astype(float) + a["origin"]
        out = np.einsum("ij,ij->i", np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), v.mean(1))
        assert (out > 0).mean() > 0.999


def test_coasts(terran):
    """Water where the ground's below the sea, sand beside it, and never sea colours inland."""
    d = terran.dry(space.direction(25, 40))
    seen = 0
    for key in terran.select(d * (terran.R + 60000.0)):
        a = terran.arrays(key)
        r = np.linalg.norm(a["pos"].astype(float) + a["origin"], axis=1) - terran.R
        assert (a["sea"] is not None) == bool(r[:(terran.n + 1) ** 2].min() < 1.0)
        if a["sea"] is not None:
            seen += 1
            assert np.allclose(np.linalg.norm(a["sea"][0] + a["origin"], axis=1), terran.R, atol=1.0)
        inland = r > 60
        blue = (a["col"][:, 2] > a["col"][:, 0] + 0.25) & inland
        assert not blue.any()
    assert seen


def test_places(terran):
    g = wg.Ground(terran.planet)
    d = g.dry(space.direction(-15, 100))
    h, up, biome, deep = g.stand(d)
    assert h > 5 and deep == 0 and biome in space.BIOMES and up @ d > 0.9
    a = np.linspace(0, 6.28, 20)
    ring = np.concatenate([g.along(d, np.cos(a) * r, np.sin(a) * r) for r in (10, 40, 59)])
    high = g.flat(d, radius=60, blend=80)
    assert np.abs(g.height(ring) - high).max() < 1e-6
    far = g.along(d, 200.0, 0.0)
    assert g.height(far) == pytest.approx(float(terran.height(far)))
    wet = g.along(d, 0.0, 0.0)
    assert g.flat(wet, 30, 30, height=-50) >= 2.5                  # nothing is built under the sea


def test_the_same_each_time():
    a, b = (wg.Ground(space.planet("arid", seed=9)).arrays((1, 6, 20, 30)) for _ in "ab")
    assert (a["pos"] == b["pos"]).all() and (a["col"] == b["col"]).all()


def test_details_tile():
    p = wg.details(64)
    assert p.shape == (4, 64, 64, 4) and p.dtype == np.uint8
    for a in p.astype(float):
        across = np.abs(np.diff(a[:, :, 3], axis=1)).mean()
        assert np.abs(a[:, 0, 3] - a[:, -1, 3]).mean() < across * 1.6 + 1
        assert 118 < a[:, :, :3].mean() < 138


def test_a_patch_holds_its_water():
    """A patch's radius takes in the sea over it, however deep the floor is: it's by that that it's drawn or left out."""
    g = wg.Ground(space.planet("terran", seed=4))
    d = np.random.default_rng(2).normal(size=(500, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    way = d[int(np.argmin(g.height(d)))]
    keys = sorted(g.select(way * (g.R + 30.0)), key=lambda k: -k[1])[:12]
    seas = 0
    for a in map(g.arrays, keys):
        if a["sea"] is not None:
            seas += 1
            assert np.linalg.norm(a["sea"][0], axis=1).max() <= a["radius"] * 1.0001
    assert seas > 6
