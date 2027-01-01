"""Pits, caves and diggings, and creatures tamed: procibattle.underground and procibattle.taming, in an Outland."""
import json
import math

import numpy as np
import pytest

from procibattle import deepspace as ds, outland, taming, underground as G, universe

UNIVERSE = universe.Universe(7)


def wild(kinds=("terran", "jungle"), lively=True, u=None):
    """An Outland a good way from any town: (u, land)."""
    u = u or universe.Universe.from_dict(json.loads(json.dumps(UNIVERSE.to_dict())))
    s, i = next((s, i) for s in u.systems for i, b in enumerate(s.bodies) if b["kind"] in kinds)
    land = outland.Outland(u, i, system=s.id)
    c = land.caves_near()
    while not [q for q in c if not q.owner]:
        land.go_to(land.put_flat(land.up, 3000.0, 0.0))
        c = land.caves_near()
    land.go_to(land.put_flat(c[0].d, 0.0, 9.0))
    land.mobs.clear()
    return u, land


def walk(land, to, seconds=40.0, near=1.6):
    """Straight there. Whether you got there."""
    for _ in range(int(seconds * 20)):
        v = ds.sub(to, land.p)
        v = ds.sub(v, ds.mul(land.up, ds.dot(v, land.up)))
        if ds.size(v) < near:
            return True
        land.ahead = ds.unit(v)
        land.step(0.05, move=(0, 1), run=True)
        land.f["health"] = 100.0
    return False


def test_every_cave_can_be_walked_to_its_end():
    for seed in range(24):
        c = G.Cave(seed)
        assert len(c.rooms) >= 4 and len(c.ways) >= len(c.rooms) - 1
        x, y, z = c.way_in
        assert abs(c.floor(x, y + 1, z) - y) < 0.7
        ok, line = {(round(x), round(z)): c.floor(x, y + 1, z)}, [(round(x), round(z))]
        for q in line:  # a metre at a time, up steps no higher than a knee
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p = q[0] + d[0], q[1] + d[1]
                if p in ok:
                    continue
                h = c.floor(p[0], ok[q], p[1], step=0.9, down=3.0)
                if h is not None and c.open(p[0], h, p[1]):
                    ok[p] = h
                    line.append(p)
        for r in c.rooms:
            assert any(math.hypot(p[0] - r[0], p[1] - r[2]) < 2 and abs(h - r[1]) < 1.5 for p, h in ok.items()), seed


def test_the_walls_are_whole_and_face_the_air():
    c, edges = G.Cave(3), {}
    for k in c.chunks:
        a = c.arrays(k)
        p = np.round(a["pos"], 3)
        for t in a["idx"]:
            q = [tuple(p[i]) for i in t]
            for i in range(3):
                e = q[i], q[(i + 1) % 3]
                edges[e] = edges.get(e, 0) + 1
    odd = sum(1 for (a, b), n in edges.items() if edges.get((b, a), 0) != n and a != b)
    assert odd < 0.002 * len(edges), odd  # (no holes: every edge has another side)
    assert not c.stale


def test_digging_opens_the_rock_and_only_some_of_it_is_made_again():
    c = G.Cave(5)
    for k in c.chunks:
        c.arrays(k)
    x, y, z = c.way_in
    while c.air(x, y + 1.2, z) > 0:
        x += 0.2
    assert c.dig((x + 0.6, y + 1.2, z), 1.4) > 2.0
    assert c.air(x + 0.6, y + 1.2, z) > 0.7 and 0 < len(c.stale) <= 4
    d = G.Cave(5, dug=c.dug)
    assert np.allclose(d.f, c.f, atol=0.12)
    assert c.dig((-50.0, 0.0, 0.0), 1.4) == 0.0


def test_down_into_a_cave_and_out_again():
    u, land = wild()
    t = next(t for t in land.things.values() if t.kind == "mouth")
    s = t.site
    out = land.p
    assert land.use(t) == "mouth" and land.cave is not None and land.under is s
    assert land.weather() == ("", 0.0) and land.harsh() == 0.0 and not land.in_shelter()
    assert land.nodes and [k for k, *_ in land.markers()] == ["ship"]
    q = land.cave.rooms[land.cave.ways[0][1]]
    land.mobs.clear()
    for _ in range(40):
        land.step(0.05)
    assert land.on
    assert walk(land, land.of_cave(q[0], q[1], q[2]), near=3.5)
    x, y, z = land.in_cave(land.p)
    assert abs(y - land.cave.floor(x, y + 0.5, z)) < 0.2
    p = land.of_cave(12.0, 9.0, 33.0)
    assert math.dist(land.in_cave(p), (12.0, 9.0, 33.0)) < 1e-3
    assert math.dist(land.surface_way(), s.d) * land.R < 10
    land.come_up()
    assert land.cave is None and math.dist(land.p, out) < 15 and land.on is not None
    assert u.you.tally["cave"] == 1


def test_nobody_walks_through_the_rock():
    u, land = wild()
    land.go_under(next(s for s in land.sites.values() if s.kind == "cave"))
    land.mobs.clear()
    for i in range(12):
        a = i * 0.7
        land.ahead = land._flat(ds.add(ds.mul(land.cave_axes[0], math.sin(a)), land.cave_axes[2], math.cos(a)))
        for _ in range(120):
            land.step(0.05, move=(0.3, 1.0), run=True, jump=i % 3 == 0)
            x, y, z = land.in_cave(land.p)
            assert land.cave.air(x, y + 0.9, z) > 0.0, i


def test_a_pit_and_diggings_of_your_own():
    u, land = wild()
    d = land.put_flat(land.up, 30.0, 12.0)
    was, n = land.high(d), 0
    while True:
        got = land.pit(d)
        n += 1
        if got != "dug":
            break
    assert got == "way" and n == math.ceil(G.DEEP / G.PIT)
    assert was - land.high(d) > 4.5
    assert abs(land.high(d) - float(land.ground.height(np.array([d]))[0])) < 0.4  # (as it's drawn)
    assert land.pit(d) == ""
    s = next(s for s in land.sites.values() if s.owner == "you")
    land.go_under(s)
    assert land.cave.own and len(land.cave.rooms) == 1 and not land.nodes
    x, y, z = land.in_cave(land.p)
    for i in range(6):
        assert land.delve(land.of_cave(x, y + 1.0, z + 1.5 + i * 0.8)) in ("dug", "")
    assert walk(land, land.of_cave(x, y, z + 5.0), 6.0)
    v = universe.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    again = outland.Outland(v, land.body, at=land.surface_way(), system=land.system)
    assert abs(again.high(d) - land.ground.height(np.array([d]))[0]) < 0.4
    t = next(s for s in again.sites.values() if s.owner == "you")
    again.go_under(t)
    assert len(again.cave.dug) == len(land.cave.dug) > 3


def test_not_in_somebody_s_street():
    u, land = wild()
    land.ground.flat(np.array(land.put_flat(land.up, 50.0, 0.0)), radius=20, blend=10)
    assert land.pit(land.put_flat(land.up, 50.0, 0.0)) == ""


def test_the_cutter_digs_what_it_points_at():
    u, land = wild()
    land.nodes.clear()
    land.things.clear()
    land.go_to(land.put_flat(land.up, 40.0, 0.0))
    land.nodes.clear()
    was = dict(u.you.pack)
    for _ in range(40):
        land.nodes.clear()
        land.mobs.clear()
        land.pitch = -1.0
        land.step(0.05, dig=True)
    assert land.dug() and land.delfs and sum(u.you.pack.values()) > sum(was.values())
    assert any(e[0] == "dug" for e in land.take())


def beast(land, plan="runner", size=1.8, bold=0.1, at=6.0):
    s = outland.Species("0:0:0", "Tessel", plan, 3, size, bold, 1, "warm", False)
    return land._beast(s, land.put(land.up, 0.0, -at))


def test_a_creature_is_fed_and_comes_along_and_carries_you():
    u, land = wild()
    m = beast(land)
    assert land.likes(m.species) == "fibre"
    u.you.pack.clear()
    assert not land.feed(m)
    u.you.pack["fibre"] = 20
    land.calm = 9.0
    for _ in range(200):
        land.step(0.05)
        if math.dist(m.p, land.p) < 3.0:
            break
    assert math.dist(m.p, land.p) < 3.6  # (it came to see)
    for _ in range(land.wants(m.species)):
        t = next(t for t in land._beasts_near() if t.kind == "beast")
        assert land.use(t) == "fed"
    assert len(land.pets) == 1 and u.you.tally["tame"] == 1
    p = land.pets[0]
    mine = land.pet_mob(p)
    walk(land, land.put(land.up, 30.0, 0.0), 12.0)
    assert math.dist(mine.p, land.p) < 9
    walk(land, land.pet_mob(p).p, 5.0, near=2.0)
    t = next(t for t in land._beasts_near() if t.kind == "pet")
    assert land.use(t) == "mount" and land.riding and land.mount is land.pet_mob(p)
    a = land.p
    for _ in range(60):
        land.step(0.05, move=(0, 1), run=True)
    assert math.dist(a, land.p) > 25 and math.dist(land.mount.p, land.p) < 1.5
    assert land.f["skiff"] is None
    land.get_off()
    assert not land.riding and land.mount is None
    assert land.tell(p, "rest") and land.pet_mob(p) is None
    assert land.tell(p, "stay") and land.pet_mob(p) is not None
    v = universe.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    again = outland.Outland(v, land.body, at=land.up, system=land.system)
    assert again.pet_mob(again.pets[0]).name == p["name"]
    land.free(p)
    assert not land.pets
    with pytest.raises(ValueError):
        land.tell(p, "sing")


def test_they_fight_for_you_and_follow_you_down():
    u, land = wild()
    m = beast(land, "brute", 2.2, 0.3, 4.0)
    u.you.pack["meat"] = 20
    while not land.pets:
        assert land.feed(m)
    foe = land._mob("raider", land.put(land.up, 0.0, -14.0), 1, 70.0, name="Reaver")
    foe.mode = "fight"
    for _ in range(400):
        land.f["health"] = 100.0
        land.step(0.05)
        if foe.mode == "down":
            break
    assert foe.mode == "down"
    land.go_under(next(s for s in land.sites.values() if s.kind == "cave"))
    land.step(0.6)
    assert land.pet_mob(land.pets[0]) is not None


def test_only_so_many():
    u, land = wild()
    u.you.pack["fibre"] = 100
    for i in range(taming.MOST + 1):
        m = beast(land, bold=0.0, at=3.0 + i)
        for _ in range(land.wants(m.species)):
            land.feed(m)
    assert len(land.pets) == taming.MOST
    assert sum(p["order"] == "follow" for p in land.pets) == taming.WITH_YOU
    assert not land.tell(land.pets[-1], "follow")
