"""The backrooms: chunks that join, can be walked, shift with the clock and are let go of; bases that stay."""
import math

import numpy as np
import pytest

from procibattle import backrooms as B

NAMES = list(B.LEVELS)


def flood(world, chunks):
    """How many separate parts the open cells of some standing chunks make together (doors and gates count as open)."""
    chunks = sorted(chunks)
    free = {(x * B.N + i, z * B.N + j) for x, z in chunks for i, j in zip(*np.nonzero(world.plan(x, z).what == 0))}
    n, left = 0, set(free)
    sizes = []
    while left:
        todo, size = [left.pop()], 0
        while todo:
            a, b = todo.pop()
            size += 1
            for q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if q in left:
                    left.discard(q)
                    todo.append(q)
        n += 1
        sizes.append(size)
    return n, sorted(sizes)[::-1]


def middle(world, c):
    s = B.N * world.cell
    return (c[0] + 0.5) * s, (c[1] + 0.5) * s


@pytest.mark.parametrize("name", NAMES)
def test_everywhere_can_be_reached(name):
    for seed in range(3):
        w = B.World(name, seed=seed, size=2, luck=0.2)
        w.ask("exit")
        w.walk([(5.0, 5.0)])
        n, sizes = flood(w, w.recipes)
        rim = 3 * B.N                                   # (a way cut off by the rim of what stands goes on beyond it)
        inner = [c for c in w.recipes if max(map(abs, c)) < 3]
        whole = flood(w, w.recipes)[1][0]
        assert whole > 0.8 * sum(sizes), (name, seed, sizes[:5], rim)
        for c in inner:
            p = w.plan(*c)
            assert p.parts()[1] == 1, (name, seed, c)


@pytest.mark.parametrize("name", NAMES)
def test_edges_meet(name):
    w = B.World(name, seed=4)
    w.walk([(5.0, 5.0)])
    for x, z in w.recipes:
        p = w.plan(x, z)
        for i in np.flatnonzero(p.edges[1, 0].open):
            assert p.what[B.N - 1, i] == 0
            q = w.plan(x + 1, z)
            if q is not None:
                assert q.what[0, i] == 0 and abs(q.floor[0, i] - p.floor[B.N - 1, i]) < 0.31
        for i in np.flatnonzero(p.edges[0, 1].open):
            assert p.what[i, B.N - 1] == 0
        if not (w.edge(0, x, z).data.get("shut")):
            assert w.edge(0, x, z).open.any()


def walk(world, path):
    for c in path:
        world.walk([middle(world, c)])


def key(world, c):
    p = world.plan(*c)
    return p.what.tobytes() + p.floor.tobytes() + repr(p.lamps).encode() + repr(p.spots).encode()


def test_the_same_seed_and_walk_give_the_same_place():
    path = [(0, 0), (1, 0), (2, 0), (2, 1)]
    a, b = B.World("yellow", seed=9), B.World("yellow", seed=9)
    walk(a, path)
    walk(b, path)
    assert set(a.recipes) == set(b.recipes)
    assert all(key(a, c) == key(b, c) for c in a.recipes)
    c = B.World("yellow", seed=10)
    walk(c, path)
    assert any(key(a, q) != key(c, q) for q in a.recipes)


def test_a_long_walk_keeps_little():
    w = B.World("garage", seed=1)
    most = 0
    for k in range(60):
        w.walk([middle(w, (k, k // 3))])
        most = max(most, len(w.recipes))
        w.plan(k, k // 3)
    assert most <= (2 * B.KEEP + 1) ** 2
    assert len(w._plans) <= len(w.recipes) and len(w._edges) <= 4 * len(w.recipes) + 4
    assert len(w.version) == len(w.recipes) and len(w.edge_shifts) <= 4 * len(w.recipes)


@pytest.mark.parametrize("name", ["yellow", "tunnels", "hotel"])
def test_it_shifts_with_the_clock(name):
    now = [0.0]
    w = B.World(name, seed=5, clock=lambda: now[0], period=3.0)
    w.walk([middle(w, (0, 0))])
    before = {c: key(w, c) for c in w.recipes}
    walk(w, [(k, 0) for k in range(1, 13)])
    walk(w, [(k, 0) for k in range(12, -1, -1)])
    assert all(key(w, c) == before[c] for c in before)   # within the same period: as it was
    now[0] = 3.1
    w.walk([middle(w, (0, 0))])
    assert all(key(w, c) == before[c] for c in before)   # near, nothing changes, whatever the clock says
    walk(w, [(k, 0) for k in range(1, 5)])               # half of it's let go now
    stood = {c for c in before if c in w.recipes}
    assert 0 < len(stood) < len(before)
    walk(w, [(k, 0) for k in range(3, -1, -1)])
    assert all(key(w, c) == before[c] for c in stood)
    new = [c for c in before if c not in stood]
    assert sum(key(w, c) != before[c] for c in new) > 0.7 * len(new)
    for x, z in w.recipes:                               # and old and new meet: what's open on one side is on the other
        p, q = w.plan(x, z), w.plan(x + 1, z)
        assert p.parts()[1] == 1
        if q is not None:
            for i in np.flatnonzero(p.edges[1, 0].open):
                assert p.what[B.N - 1, i] == 0 and q.what[0, i] == 0 and q.what[1, i] == 0


def test_a_base_stays():
    now = [0.0]
    w = B.World("bricks", seed=6, clock=lambda: now[0], period=2.0)
    w.walk([middle(w, (0, 0))])
    a = w.anchor(*middle(w, (0, 0)), 1)
    base = {c: key(w, c) for c in w.pinned()}
    around = {c: key(w, c) for c in w.recipes if c not in base}
    walk(w, [(0, k) for k in range(1, 15)])
    assert set(base) <= set(w.recipes)
    now[0] = 9.0
    walk(w, [(0, k) for k in range(14, -1, -1)])
    assert all(key(w, c) == base[c] for c in base)
    assert sum(key(w, c) != around[c] for c in around) > len(around) * 0.6
    import json
    kept = json.loads(json.dumps(w.base(a)))             # and put away, and got out again another day
    now[0] = 40.0
    v = B.World("bricks", seed=6, clock=lambda: now[0], period=2.0)
    v.rebuild(kept)
    v.walk([middle(v, (0, 0))])
    assert all(key(v, c) == base[c] for c in base)
    assert flood(v, [c for c in v.recipes if max(map(abs, c)) < 3])[1][0] > 0
    v.lift(v.anchors[0])
    walk(v, [(0, k) for k in range(1, 9)])
    assert not set(base) & set(v.recipes)


def test_what_is_asked_for_is_there():
    for name in B.ORDER:
        level = B.level(name)
        w = B.World(name, seed=2, size=2)
        for kind in ("exit", "work") if level.work else ("exit", ):
            c = w.ask(kind)
            w.walk([middle(w, (0, 0))])
            w.walk([middle(w, c)])
            kinds = [s["kind"] for s in w.plan(*c).spots]
            assert (level.exits if kind == "exit" else level.work) in kinds, (name, kind, kinds)
            w.done(kind, c)
        assert not w.goals
        far = w.ask("exit", 3, meshed=w.recipes)
        walk(w, [(-k, -k) for k in range(12)])
        assert [g["at"] for g in w.lost()] == [far] and not w.goals


def test_hidden_ways():
    w = B.World("yellow", seed=3, luck=1.0)
    w.walk([(1.0, 1.0)])
    kinds = {s["kind"] for c in w.recipes for s in w.plan(*c).spots}
    assert {"funrooms", "poolrooms"} <= kinds
    w = B.World("yellow", seed=3, luck=1.0, ways=("poolrooms", ))
    w.walk([(1.0, 1.0)])
    assert "funrooms" not in {s["kind"] for c in w.recipes for s in w.plan(*c).spots}


def test_each_hidden_way_is_as_likely_as_its_luck_says():
    w, n = B.World("yellow", seed=5, luck=0.006), 160
    got = [w.decide((x, z))["special"] for x in range(-n, n) for z in range(-n, n) if max(abs(x), abs(z)) > 1]
    for kind in ("funrooms", "poolrooms", "street"):
        assert 0.0045 < got.count(kind) / len(got) < 0.0075, kind


@pytest.mark.parametrize("name", ["playrooms", "pools"])
def test_a_way_to_the_hub_has_a_dry_floor_and_room(name):
    for seed in range(8):
        w = B.World(name, seed=seed, size=1)
        w.walk([(1.0, 1.0)])
        c = w.ask("hub")
        p = w.plan(*c)
        s, = [q for q in p.spots if q["kind"] == "hub"]
        x, z = s["cell"]
        assert s["y"] == p.floor[x, z] >= -1e-6 and p.top[x, z] - p.floor[x, z] > 2.9
        dx, dz = s["wall"]
        for far in range(3):                             # one can stand before it, and walk up to it
            for k in (-1, 0, 1):
                i, j = x - dx * far + k * abs(dz), z - dz * far + k * abs(dx)
                assert not 1 <= i < B.N - 1 or not 1 <= j < B.N - 1 or p.free(i, j) and p.floor[i, j] == s["y"]
        assert p.parts()[1] == 1
        assert len(B.build(w, *c)["hard"]["idx"]) > 300


def test_nobody_has_to_jump_to_a_way_to_the_hub():
    """Out of the deepest of the balls, a step at a time, each well under what somebody can climb (0.36)."""
    for seed in range(12):
        w = B.World("playrooms", seed=seed, size=1)
        w.walk([(1.0, 1.0)])
        p = w.plan(*w.ask("hub"))
        s, = [q for q in p.spots if q["kind"] == "hub"]
        over = -1e9 if w.level.over is None else w.level.over
        up, todo = {s["cell"]}, [s["cell"]]
        while todo:                                      # (from the arch, down again)
            x, z = todo.pop()
            for i, j in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                if 0 <= i < B.N and 0 <= j < B.N and (i, j) not in up and p.free(i, j) and p.floor[i, j] > over \
                        and p.floor[x, z] - p.floor[i, j] < 0.355:
                    up.add((i, j))
                    todo.append((i, j))
        rest = [(x, z) for x in range(B.N) for z in range(B.N) if p.free(x, z) and p.floor[x, z] > over]
        assert len(up) > 0.9 * len(rest), seed


def test_the_great_halls_of_the_yellow_level():
    from procibattle.backrooms import yellow
    w = B.World("yellow", seed=7)
    at = next((x, z) for x in range(-20, 20) for z in range(-20, 20) if yellow.hall(w.seed + w.shift, x, z)
              and max(abs(x), abs(z)) > 1)
    side = B.N * w.cell
    w.walk([((at[0] + 0.5) * side, (at[1] + 0.5) * side)])
    p = w.plan(*at)
    assert p.top.max() > 6 and (p.what == 1).sum() < 0.35 * B.N ** 2
    assert p.parts()[1] == 1 and flood(w, w.recipes)[1][0] > 0.9 * sum(flood(w, w.recipes)[1])
    assert not (p.what[14:30, 1] == 1).all() and not w.solid(at[0] * side + 13 * w.cell, (at[1] + 0.5) * side)


@pytest.mark.parametrize("name", NAMES)
def test_meshes_and_light(name):
    w = B.World(name, seed=1)
    w.walk([(5.0, 5.0)])
    b = B.build(w, 0, 0)
    a = b["hard"]
    assert len(a["idx"]) > 300 and a["idx"].max() < len(a["pos"]) and np.isfinite(a["pos"]).all()
    assert np.allclose(np.linalg.norm(a["nor"], axis=1), 1.0, atol=1e-3)
    assert a["mat"][:, 0].max() < len(w.level.looks)
    colour, way = b["light"]
    assert colour.shape == way.shape == (w.level.slices, 64, 64, 4) and colour[..., :3].max() > 60
    x, z, _ = B.start(w)
    assert not w.solid(x, z)


def test_walls_stop_whoever_walks():
    w = B.World("yellow", seed=1)
    w.walk([(5.0, 5.0)])
    x, z, _ = B.start(w)
    rng = np.random.default_rng(0)
    for _ in range(400):
        dx, dz = rng.normal(0, 0.25, 2)
        x, z = w.push(x + dx, z + dz, 0.22)
        w.walk([(x, z)])
        assert not w.solid(x, z)
    way = w.path((x, z), (x + 6.0, z + 6.0)) or w.path((x, z), (x - 6.0, z - 6.0))
    assert all(not w.solid(*q) for q in way)


def test_pictures():
    for name in NAMES:
        shade, relief = B.surfaces.pictures(B.level(name).looks, 64)
        assert shade.shape == relief.shape == (len(B.level(name).looks), 64, 64, 4)
    with pytest.raises(ValueError):
        B.level("nowhere")


def test_sounds():
    from procibattle import sfx
    from procibattle.backrooms import sounds
    for name in sounds.SOUNDS:
        a = sfx.make(name, 1)
        assert np.isfinite(a).all() and 0.2 < abs(a).max() <= 1.0, name
        if name in sounds.LOOPING:
            assert name in sfx.LOOPING and abs(float(a[0]) - float(a[-1])) < 0.35, name
    for k in B.lurkers.KINDS.values():
        assert {k["step"], k["call"], k["hunt"]} <= set(sfx.SOUNDS)
    for level in B.LEVELS.values():
        assert {level.step, level.hum} <= set(sfx.SOUNDS)


def test_lurkers_are_whole():
    for kind in B.lurkers.KINDS:
        s = B.lurkers.body(kind, B.level("hotel").index)
        a = s.arrays()
        for state in ("drift", "hunt"):
            parts = B.lurkers.pose(kind, 1.3, 2.0, state)
            assert len(parts) == int(a["mat"][:, 1].max()) + 1, kind
            assert all(np.isfinite(m).all() and m.shape == (4, 4) for m in parts)


def _room(seed=1):
    w = B.World("garage", seed=seed)
    w.walk([(5.0, 5.0)])
    x, z, yaw = B.start(w)
    return w, x, z, yaw


def test_a_lurker_goes_to_what_it_hears_and_hunts_what_it_sees():
    import math
    w, x, z, yaw = _room()
    ahead = (-math.sin(yaw), -math.cos(yaw))
    one = B.lurkers.Lurker(w, "castor", x + ahead[0] * 5, z + ahead[1] * 5, np.random.default_rng(1))
    one.yaw = yaw                                        # its back to whoever starts there
    away = {"x": x, "z": z, "seen": 0.5, "hidden": True}
    words = one.step(0.05, away, [(x, z, 9.0)])
    assert ("state", "listen") in words
    states = set()
    for _ in range(400):
        states |= {m[1] for m in one.step(0.05, away) if m[0] == "state"}
        if math.hypot(one.x - x, one.z - z) < 1.2:
            break
    assert "seek" in states and "hunt" not in states and math.hypot(one.x - x, one.z - z) < 1.2
    out, caught = {"x": x, "z": z, "seen": 1.0}, False
    one.yaw = math.atan2(one.x - x, one.z - z)
    for _ in range(200):
        caught = caught or ("caught", ) in one.step(0.05, out)
    assert one.state == "hunt" and caught


def test_a_lurker_does_not_know_what_it_cannot():
    w, x, z, yaw = _room(3)
    one = B.lurkers.Lurker(w, "castor", x, z, np.random.default_rng(2))
    far = {"x": x + 60.0, "z": z, "seen": 1.0}
    for _ in range(1200):
        assert not any(m[0] == "caught" or m == ("state", "hunt") for m in one.step(0.05, far))
        assert not w.solid(one.x, one.z)


def test_notes():
    import re
    for name, own in B.notes.LEVEL.items():
        for t in (*own, *B.notes.ANYWHERE):
            assert 20 < len(t) < 220 and re.fullmatch(r"[\w\s.,:;'!?()&-]+", t), t
    assert B.notes.text("yellow", 7) == B.notes.text("yellow", 7)


def test_places_without_a_number():
    """The poolrooms and the playrooms are found, never walked down to; what's waded in lies where the floor's low."""
    assert "pools" not in B.ORDER and "playrooms" not in B.ORDER
    kinds, doors = set(), 0
    for seed in range(3):
        w = B.World("pools", seed=seed)
        w.ask("exit", 2)
        w.walk([(5.0, 5.0)])
        for c in w.recipes:
            p = w.plan(*c)
            kinds.add(p.data["kind"])
            wet, high = w.level.surface(p)
            assert high == w.level.water and wet.any() and (p.floor[wet] < high).all()
            for s in p.spots:
                if s["kind"] == "door":
                    doors += 1
                    assert s["y"] > w.level.water - 0.2
    assert kinds == {"hall", "columns", "doors", "well", "court"} and doors == 3
    x, z = next(((i + 0.5) * w.cell, (j + 0.5) * w.cell) for i in range(-60, 60) for j in range(-60, 60)
                if w.floor((i + 0.5) * w.cell, (j + 0.5) * w.cell) < -2)
    assert w.depth(x, z) > 2 and B.World("yellow", seed=1).depth(1.0, 1.0) == 0.0
    b = B.build(w, *w.at(x, z), lit=False)
    assert len(b["over"]["idx"]) and np.allclose(b["over"]["pos"][:, 1], w.level.water)
    w = B.World("playrooms", seed=2)
    w.ask("exit", 2)
    w.walk([(5.0, 5.0)])
    spots = [s["kind"] for c in w.recipes for s in w.plan(*c).spots]
    assert spots.count("slide") == 1 and "door" in spots
    assert {bool(w.plan(*c).data["great"]) for c in w.recipes} == {True, False}


def test_what_swims_stays_in_the_deep():
    w = B.World("pools", seed=2)
    w.walk([(5.0, 5.0)])
    x, z = next(((i + 0.5) * w.cell, (j + 0.5) * w.cell) for i in range(-60, 60) for j in range(-60, 60)
                if all(w.floor((i + 0.5 + a) * w.cell, (j + 0.5 + b) * w.cell) < -2 for a in (-2, 0, 2)
                       for b in (-2, 0, 2)))
    one = B.lurkers.Lurker(w, "bather", x, z, np.random.default_rng(1))
    far = 0.0
    for k in range(1500):
        one.step(0.05, {"x": x + 30.0, "z": z, "seen": 1.0}, [(x + 30.0, z, 60.0)] if k % 50 == 0 else ())
        far = max(far, abs(one.x - x) + abs(one.z - z))
        assert w.depth(one.x, one.z) >= 0.6 and one.floor == w.level.water
    assert far > 0.5


@pytest.mark.parametrize("first", ["voices", "foley", "sfx", "backrooms", "backrooms.sounds"])
def test_sounds_are_there_whatever_is_imported_first(first):
    import subprocess
    import sys
    code = f"import procibattle.{first}; from procibattle import sfx; assert 'reed_sigh' in sfx.SOUNDS and " \
           "'hum_pools' in sfx.LOOPING"
    subprocess.run([sys.executable, "-c", code], check=True)


def test_one_gets_to_the_playrooms_on_dry_ground():
    """Whenever one comes: out of the balls, with room to walk, and no slide so low that a head's in it."""
    from procibattle.backrooms import playrooms
    for seed in range(40):
        w = B.World("playrooms", seed=seed)
        w.walk([(0.1, 0.1)])
        x, z, _ = B.start(w)
        assert w.floor(x, z) > w.level.balls, seed
        for a in range(8):
            to = x + math.cos(a * math.pi / 4) * 0.4, z + math.sin(a * math.pi / 4) * 0.4
            assert math.dist(w.push(*to, 0.24, w.floor(x, z)), to) < 0.01, (seed, a)
        for c in w.recipes:
            for pts, wide, _ in w.plan(*c).data["slides"]:
                assert min(q[1] for q in pts) - wide >= playrooms.HEAD, (seed, c)


def test_the_deep_of_the_playrooms_can_be_waded_round():
    """Out among the balls there's less and less of a floor, a step at a time; never by a deck, a wall or a doorway."""
    from procibattle.backrooms import playrooms
    deep = 0
    for seed in range(1, 9):
        w = B.World("playrooms", seed=seed)
        for x in range(-2, 3):
            for z in range(-2, 3):
                w.walk([((x + 0.5) * B.N * w.cell, (z + 0.5) * B.N * w.cell)])
                p = w.plan(x, z)
                f, down = p.floor, p.floor < playrooms.PIT - 1e-6
                deep += bool((f < p.level.over).any())
                assert f.min() >= playrooms.DEEP - 1e-6
                for i, j in zip(*np.nonzero(down)):
                    assert 5 <= i < B.N - 5 and 5 <= j < B.N - 5
                    near = np.s_[i - 1:i + 2, j - 1:j + 2]
                    assert np.abs(f[near] - f[i, j]).max() < 0.35 and (p.what[near] == 0).all(), (seed, x, z, i, j)
                    assert f[i - 4:i + 5, j - 4:j + 5].max() < playrooms.BALLS
    assert 20 < deep < 180, deep                         # (in some of them)


def test_nobody_is_led_through_the_deep():
    w = B.World("playrooms", seed=2)
    w.walk([(0.0, 0.0)])
    over = w.level.over
    ways = [w.path((3.0, 3.0), (a, b), 1, 40000, True, True) for a, b in ((16.0, 16.0), (-8.0, 12.0), (3.0, 17.0))]
    assert any(ways) and all(w.floor(*q) > over for way in ways for q in way)
