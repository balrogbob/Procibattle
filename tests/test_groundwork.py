"""The ground of a planet, dug into: pits, tunnels, halls, ore, and what's kept of it."""
import json
import math

import numpy as np
import pytest

from procibattle import groundwork, outland
from procibattle import deepspace as ds
from procibattle.universe import Universe

add, mul, unit, size = ds.add, ds.mul, ds.unit, ds.size


def planet(u, kinds=("terran", "desert", "arid", "barren", "tundra", "jungle", "ice")):
    return next((s.id, k) for s in u.systems for k, b in enumerate(s.bodies) if b["kind"] in kinds and b.get("land", True)
                and b["kind"] in outland.VEINS)


def land_on(seed=3, steep=0.0, **kw):
    """Somewhere wild on a planet, away from everybody: level, or by a steep slope."""
    u = Universe(seed)
    system, body = planet(u, **kw)
    u.you.system = system
    g = outland.make_ground(u, system, body)
    d = tuple(g.dry(outland.S.direction(20.0, 70.0), slope=0.1))
    land = outland.Outland(u, body, d, g)
    if steep:
        rng, best = np.random.default_rng(1), None
        at = g.along(np.array(d), rng.uniform(-20000, 20000, 3000), rng.uniform(-20000, 20000, 3000))
        one = np.ones(3000)
        h = g.elevation(at)
        rise = g.elevation(g.along(at, steep * one, 0.0 * one)) - h
        k = int(np.argmax(np.where(h > 20, rise, -1)))
        best = tuple(at[k])
        land.go_to(best)
        e = worldeast(best)
        land.ahead = land._flat(e)
    return u, land


def worldeast(d):
    from procibattle import worldground
    return tuple(worldground.east(np.array(d)))


def rest(land, n=40, **kw):
    for _ in range(n):
        land.step(1 / 30, **kw)


@pytest.fixture(scope="module")
def flat():
    return land_on()


def test_untouched_ground_is_as_it_was(flat):
    u, land = flat
    assert land.delfs == [] and land.dug() == []
    assert land.high(land.up) == land._face_high(land.up)
    assert land.solid(add(land.p, land.up, -1.0)) and not land.solid(add(land.p, land.up, 1.0))


def test_a_pit_lets_you_down():
    u, land = land_on(4)
    rest(land, 5)
    top = size(land.p)
    under = add(land.p, land.up, -0.6)
    got = land.bite(under)
    assert isinstance(got, dict) and sum(got.values()) >= 1
    for i in range(1, 4):
        land.bite(add(under, land.up, -1.0 * i))
    rest(land, 60)
    assert 3.0 < top - size(land.p) < 6.0 and land.on
    assert not land.covered()
    w = land.delfs[0]
    assert len(land.delfs) == 1 and w.mask.any() and w.turn
    some = [w.arrays(k) for k in list(w.stale)]
    some = [a for a in some if a is not None]
    assert some and not w.stale
    for a in some:
        assert len(a["pos"]) == len(a["shut"]) and a["idx"].max() < len(a["pos"]) and np.isfinite(a["pos"]).all()
        assert abs(np.linalg.norm(a["origin"] + a["pos"][0]) - top) < 30
    assert max(a["shut"].max() for a in some) > 0.3


def test_a_tunnel_has_a_roof_and_holds_you():
    u, land = land_on(3, steep=30.0)
    rest(land, 10)
    start, way = land.p, land.ahead
    face = land.high(land.up)
    # straight in, a step at a time, level with your feet
    for i in range(60):
        land.bite(add(add(start, land.up, 1.25), way, 0.9 * i))
    got = land._delf_at(add(add(start, land.up, 1.0), way, 50.0))
    assert got is not None and got[0].air(got[1]) > 0.5
    deep = add(add(start, land.up, 0.6), way, 48.0)
    land.p = deep
    land.up = unit(deep)
    rest(land, 60)
    assert land.covered() and land.on and abs(size(land.p) - size(deep)) < 1.6
    assert land.in_shelter() and land.harsh() == 0.0
    assert land.high(land.up) > size(land.p) - land.R + 3        # (seen from above, the hill's whole)
    was = land.p
    land.ahead = land._flat(mul(way, -1.0))
    rest(land, 150, move=(0.0, 1.0))                     # out again on foot
    assert math.dist(was, land.p) > 8
    land.p, land.up, land.ahead = deep, unit(deep), land._flat(ds.cross(way, unit(deep)))
    rest(land, 60, move=(0.0, 1.0))                      # and not through its side
    assert math.dist(deep, land.p) < 3.0
    assert face is not None


def test_what_is_dug_is_kept_and_comes_out_the_same():
    u, land = land_on(5)
    at = add(land.p, land.up, -0.8)
    for i in range(8):
        land.bite(add(add(at, land.up, -0.9 * i), land.ahead, 0.3 * i))
    rows = json.loads(json.dumps(u.to_dict()))
    v = Universe.from_dict(rows)
    again = outland.Outland(v, land.body, land.up)
    assert again.dug() == land.dug() and len(again.delfs) == 1
    a, b = land.delfs[0], again.delfs[0]
    p = np.random.default_rng(0).uniform(-6, 6, (400, 3)) - (0, 4, 0)
    assert np.allclose(a.face(p), b.face(p), atol=1e-6) and (a.mask == b.mask).all()


def test_nobody_digs_in_a_town_or_the_sea():
    u = Universe(3)
    p = next(p for p in u.places.values() if p.kind == "town" and not p.has.get("city"))
    u.you.system = p.system
    land = outland.Outland(u, p.body, p)
    assert isinstance(land.bite(add(land.p, land.up, -0.5)), str) and not land.dug()
    u, land = land_on(3)
    u.turn("caves", False)
    assert isinstance(land.bite(add(land.p, land.up, -0.5)), str)


def test_planets_have_ores_of_their_own():
    some = {tuple(groundwork.ores_of(k, s)) for k in ("terran", "ice", "lava") for s in range(20)}
    assert len(some) > 12 and all(len(set(q)) == 3 for q in some)
    assert all(g in outland.ITEMS for q in some for g in q)
    u, land = land_on(6)
    own = set(groundwork.ores_of(land.kind, land.info["seed"]))
    found = set()
    for i in range(12):
        land.go_to(land.put_flat(land.up, 400.0, 0.0))
        found |= {n.kind for n in land.nodes.values()}
    assert own & found
    land.bite(add(land.p, land.up, -0.5))
    w = land.delfs[0]
    lodes = w.lodes_by((0.0, -40.0, 0.0), 45.0)
    assert lodes and {q.good for q in lodes} <= own | {"ore"}
    q = next(q for q in lodes if q.r > 1.5)
    got = land.bite(tuple(w.out(q.at)[0].tolist()))
    assert got.get(q.good, 0) >= 1


def test_a_base_under_a_mountain():
    u, land = land_on(3, steep=90.0)
    rest(land, 10)
    u.you.pack["stone"] = 100
    start, way = land.p, land.ahead
    land.p = add(add(start, way, 60.0), land.up, 0.0)
    row = land._hollow(add(land.p, land.up, 1.5), (1.5, 1.5, 62.0), way)
    land._cut(row)
    land.up = unit(land.p)
    rest(land, 15)
    assert land.covered()
    b = land.found("Under")
    assert isinstance(b, dict) and b["under"], b
    assert not any(math.dist(f[0], b["way"]) * land.R < 5 for f in land.ground.flats)
    x = add(land.p, land.right(), 8.0)
    w, q = land._delf_at(add(x, land.up, 3.0))
    assert w.air(q) > 0.5                                # (there's a hall)
    wall = dict(kind="floor", x=1, y=0, z=1, r=0)
    assert land.build(b, wall) == ""
    rest(land, 20)
    assert abs(size(land.p) - land.R - b["high"]) < 0.3 and land.covered()
    land.p = add(land.p, land.right(), 9.0)
    land.ahead = land._flat(land.right())
    rest(land, 5)
    assert land.room() == ""
    again = outland.Outland(Universe.from_dict(json.loads(json.dumps(u.to_dict()))), land.body, land.up, land.ground)
    assert again.bases()[0]["under"] and len(again.dug()) == len(land.dug())


def test_mobs_stand_on_what_is_there():
    u, land = land_on(4)
    w = mul(land.up, land.R + land.high(land.up) - 0.6)
    for i in range(5):
        land.bite(add(w, land.up, -0.9 * i))
    assert land.footing(add(land.p, land.up, 0.2)) < land._face_high(land.up) - 3
    a, b = add(land.p, land.up, 1.0), add(land.p, land.up, -3.0)
    assert not land.hidden(a, b) and land.hidden(a, add(b, land.ahead, 6.0))


def test_it_is_quick():
    import time
    u, land = land_on(4)
    t = time.time()
    for i in range(20):
        land.bite(add(add(land.p, land.up, -1.0), land.ahead, 0.9 * i))
    each = (time.time() - t) / 20
    w = land.delfs[0]
    keys, t = list(w.stale), time.time()
    for k in keys:
        w.arrays(k)
    a = (time.time() - t) / len(keys)
    t = time.time()
    for _ in range(100):
        land.step(1 / 30, move=(0.0, 1.0))
    s = (time.time() - t) / 100
    print(f"bite {each * 1000:.1f} ms, block {a * 1000:.1f} ms of {len(keys)}, step {s * 1000:.1f} ms")
    assert each < 0.2 and a < 0.2 and s < 0.1


def test_canyons_are_deep_and_dry():
    from procibattle import space, worldground
    for kind in ("arid", "terran"):
        g = worldground.Ground(space.planet(kind, seed=4))
        rng = np.random.default_rng(2)
        d = rng.normal(size=(60000, 3))
        d /= np.linalg.norm(d, axis=1)[:, None]
        h, c = g.elevation(d), g.canyon(d)
        some = c > 0.9
        if g.sea:
            some &= h > 5
        assert 0.002 < some.mean() < 0.12, (kind, some.mean())
        if not g.sea:
            continue
        was = h + 0.0
        assert was[some].min() > 5.0                     # (the sea stays out)
    at = d[some][0]
    x = np.linspace(-6000, 6000, 2400)
    line = g.elevation(g.along(at, x, 0 * x))
    assert line.max() - line.min() > 200 and np.abs(np.diff(line)).max() < 30
