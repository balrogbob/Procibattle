"""procibattle.golf: courses, the ball in the air and on the ground, the cup, minigolf, the rules and the planners."""

import json
import math
import random

import numpy as np
import pytest

from procibattle import golf as G
from procibattle import registry


def flat(par=4, theme="parkland", seed=0):
    return G.Hole(seed, par, theme)


@pytest.mark.parametrize("theme", G.THEMES)
def test_holes(theme):
    c = G.course(4, theme)
    assert len(c) == 9 and sum(c.pars) == 36 and c.pars == G.course(4, theme).pars
    for k in range(4):
        h = c.hole(k)
        assert h.par == c.pars[k] and abs(h.length - {3: 150, 4: 340, 5: 475}[h.par]) < 60
        assert h.lie(0.0, 0.0) == "tee" and h.lie(*h.pin) == "green" and h.lie(-500, 0) == "out"
        s = max(h.fair[0] + 12, h.length * 0.6)
        x, z, _ = h.at(s)
        assert h.lie(x, z) in ("fairway", "bunker", "water", "green")
        for b in h.bunkers:
            ring = [h.height(b.x + math.cos(a) * (b.rx + 2), b.z + math.sin(a) * (b.rx + 2)) for a in range(6)]
            assert h.lie(b.x, b.z) == "bunker" and h.height(b.x, b.z) < sum(ring) / 6 - 0.15
        for w, level in h.waters:
            assert h.lie(w.x, w.z) == "water" and h.height(w.x, w.z) < level - 0.5
            ring = [(w.x + math.cos(a) * (w.rx + 9), w.z + math.sin(a) * (w.rz + 9)) for a in np.arange(0, 6.2, 0.4)]
            assert sum(h.height(*p) > level for p in ring) > 12
        steep = [math.hypot(*h.slope(h.green.x + dx, h.green.z + dz)) for dx in range(-6, 7, 3)
                 for dz in range(-6, 7, 3)]
        assert max(steep) < 0.09 and min(steep) < 0.04                  # a green to putt on
        for t in h.trees:
            assert h.fairway(t["x"], t["z"]) > t["crown"] and h.green.d(t["x"], t["z"]) > 3
    for asset, variant, height, *_ in G.GROWTH[theme]:
        top = registry.build(asset, variant, 0).world_mesh().bounds()[1][1]
        assert abs(top - height) < 0.35 * height + 0.3, (asset, variant)


def test_the_ground_is_its_own_mesh():
    h = flat()
    rng = np.random.default_rng(1)
    for u, v in rng.uniform(5, 40, (50, 2)):
        i, j = int(u), int(v)
        fu, fv = u - i, v - j
        q = h.H
        a, b, c, d = q[j, i], q[j, i + 1], q[j + 1, i + 1], q[j + 1, i]
        want = a + (b - a) * fu + (c - b) * fv if fu > fv else a + (c - d) * fu + (d - a) * fv
        assert abs(h.height(h.x0 + u * G.CELL, h.z0 + v * G.CELL) - want) < 1e-6
    L = h.layers(2.0)
    assert set(L) == {"green", "fairway", "bunker", "water", "tee", "waste"}
    assert L["green"].shape == (h.nz, h.nx)
    j, i = round((h.pin[1] - h.z0) / 2), round((h.pin[0] - h.x0) / 2)
    assert L["green"][j, i] < 0


def test_clubs():
    far = [G.carry(c) for c in G.CLUBS if c != "putter"]
    assert far == sorted(far, reverse=True) and 215 < far[0] < 250 and 60 < far[-1] < 90
    for c in ("driver", "iron7", "sand"):
        for power in (0.3, 0.6, 1.0):
            b = G.Ball(G._Flat())
            speed, loft, spin = G._launch(c, G._share(c, power))
            b.hit(speed, loft, 0.0, spin)
            while b.first is None:
                b.step(1 / 60)
            assert abs(b.first[1] - G.carry(c, power)) < 2.5, (c, power)
    b.run()
    assert b.z - b.first[1] < 6 and b.state == "rest"                   # a sand wedge stops
    d = G.Ball(G._Flat())
    d.hit(*G._launch("driver", 1.0)[:2], 0.0, G._launch("driver", 1.0)[2])
    d.run()
    assert 8 < d.z - d.first[1] < 45                                    # a drive runs on


def test_curve_and_wind():
    def land(tilt=0.0, wind=(0.0, 0.0)):
        flat = G._Flat()
        flat.wind = wind
        b = G.Ball(flat)
        s, loft, spin = G._launch("driver", 1.0)
        b.hit(s, loft, 0.0, spin, tilt)
        while b.first is None:
            b.step(1 / 30)
        return b.first
    x, z = land()
    assert abs(x) < 0.01
    assert land(0.2)[0] < -8 and land(-0.2)[0] > 8                      # leaning right turns right: toward -x
    assert land(wind=(0, 6))[1] > z + 8 and land(wind=(0, -6))[1] < z - 10 and land(wind=(6, 0))[0] > 8


def test_putts_and_the_cup():
    class Green(G._Flat):
        pin = (0.0, 4.0)

        def lie(self, x, z):
            return "green"

    def putt(speed, aim=0.0):
        b = G.Ball(Green())
        b.hit(speed, 0.0, aim)
        return b.run()
    assert putt(G.putt_speed(4.3)).state == "holed"
    short = putt(G.putt_speed(3.0))
    assert short.state == "rest" and abs(short.z - 3.0) < 0.1
    fast = putt(G.putt_speed(14.0))
    assert fast.state == "rest" and fast.z > 7 and ("lip",) in fast.events
    wide = putt(G.putt_speed(4.3), 0.03)
    assert wide.state == "rest" and not wide.events


def test_trees_water_and_out():
    h = next(h for k in range(30) for h in [G.Hole(k, 4, "parkland")] if h.waters)
    t = next(t for t in h.trees if t["trunk"] and h.lie(t["x"], t["z"] - 4) == "rough" and t["foot"] > 1.5)
    b = G.Ball(h, t["x"], t["z"] - 4)
    b.hit(30.0, 0.05, 0.0)
    b.step(0.4)
    assert any(e[0] == "tree" for e in b.events) and b.vz < 0           # straight back off the trunk
    r = G.Round(G.course(0), [G.Player("a")])
    r.hole = h
    w = h.waters[0][0]
    for x, z, why in ((w.x, w.z, "water"), (h.bounds[0] + 1, 60.0, "out")):
        b = r.balls[0] = G.Ball(h, *h.at(h.length * 0.45)[:2])
        r.strokes[0], r.state, r.done[0] = 1, "moving", False
        b.hit(20.0, 0.5, 0.0)
        b.x, b.y, b.z, b.vx, b.vz = x, h.height(x, z) + 0.1, z, -9.0, 0.0
        b.vy = -1.0
        while r.state == "moving":
            r.step(1 / 30)
        events = r.pop_events()
        assert ("drop", why) in events and r.strokes[0] == 2 and r.state == "aim"
        assert r.lie() in ("rough", "fairway", "tee")


def test_a_true_shot_beats_a_poor_one():
    r = G.Round(G.course(2), [G.Player("a")])
    assert r.lie() == "tee" and r.suggest() == "driver" and "driver" in r.clubs()
    a, b = r.launch("driver", 1.0, 0.0), r.launch("driver", 1.0, 0.0, 1.0)
    assert b["speed"] < a["speed"] and b["aim"] < a["aim"] and b["tilt"] > 0 and a["tilt"] == 0
    path = r.preview("driver", 1.0, r.bearing())
    assert len(path) > 50 and max(p[1] for p in path) > 15
    x, z = path[-1][0], path[-1][2]
    assert abs(math.hypot(x, z) - G.carry("driver")) < 25
    b = r.balls[0]
    b.place(*[c + 1 for c in (r.hole.bunkers[0].x, r.hole.bunkers[0].z)] if r.hole.bunkers else r.hole.at(200)[:2])
    if r.lie() == "bunker":
        assert "wood3" not in r.clubs() and "driver" not in r.clubs()


@pytest.mark.parametrize("kind", G.MINI)
def test_mini_holes(kind):
    for seed in (0, 1, 2):
        h = G.mini_hole(kind, seed)
        assert not h.solid(*h.tee) and not h.solid(*h.pin)
        assert 3 < h.way(*h.tee) < 25                                   # there's a way round to the cup
        for a in range(12):                                             # and nothing gets out, however hard it's hit
            b = G.MiniBall(h, t=a * 0.37)
            b.hit(G.MINI_FAST, 0.0, a * math.tau / 12 + 0.1)
            while b.moving:
                b.step(0.05)
                assert (round(b.x / G.LANE), round(b.z / G.LANE)) in h.cells
            assert not h.solid(b.x, b.z, G.BALL * 0.5), (seed, a, b.x, b.z)


def test_mini_things_that_move():
    h = G.mini_hole("windmill")
    m = h.movers[0]
    through = []
    for k in range(20):                                                 # the sails let some through, by the moment
        b = G.MiniBall(h, 0.0, 2.6, t=k * 0.05)
        b.hit(3.0, 0.0, 0.0)
        while b.moving and b.z < 5.4 and b.vz > 0:
            b.step(1 / 60)
        through.append(b.z > 5.3)
    assert 4 < sum(through) < 18
    b = G.MiniBall(h, t=0.0)
    assert abs(b.sail(m)) < 1e-6
    h = G.mini_hole("ramp")
    b = G.MiniBall(h)
    b.hit(2.0, 0.0, 0.0)
    b.run()
    assert b.z < 3.6                                                    # rolled back down
    b = G.MiniBall(h)
    b.hit(5.2, 0.0, 0.0)
    b.run()
    assert b.z > 5 and b.y > 0.4


def test_a_round():
    r = G.Round(G.course(3, holes=3), [G.Player("You"), G.Player("Wren", "steady"), G.Player("Ode", "casual")])
    turns, names = [], set()
    saved = None
    for _ in range(20000):
        if r.state == "over":
            break
        if r.state == "aim":
            turns.append((r.k, r.turn, r.distance()))
            if len(turns) == 9:                                         # saved and loaded, it's the same round
                saved = json.loads(json.dumps(r.save()))
                back = G.Round.load(saved)
                assert (back.turn, back.strokes, back.k, back.done) == (r.turn, r.strokes, r.k, r.done)
                assert abs(back.distance() - r.distance()) < 1e-6 and back.suggest() == r.suggest()
                assert G.plan(back) == G.plan(r)
            r.strike(**G.plan(r))
        elif r.state == "card":
            r.next_hole()
        r.step(1 / 20)
        names |= {e[0] for e in r.pop_events()}
    assert r.state == "over" and saved and {"strike", "bounce", "holed", "turn", "hole", "over"} <= names
    assert [t[1] for t in turns[:3]] == [0, 1, 2]                       # everyone off the tee, then the furthest
    assert all(len(p.scores) == 3 for p in r.players)
    assert r.total(0) == sum(r.players[0].scores) and r.to_par(0) == r.total(0) - 12
    assert [r.to_par(i) for i in r.leaders()] == sorted(r.to_par(i) for i in range(3))
    with pytest.raises(RuntimeError):
        r.strike("iron7", 1.0, 0.0)


def _play(course, skill):
    r = G.Round(course, [G.Player("a", skill)])
    while r.state != "over":
        if r.state == "aim":
            r.strike(**G.plan(r))
        elif r.state == "card":
            r.next_hole()
        r.step(1 / 20)
    return r.to_par(0)


def test_players_are_as_good_as_they_say():
    sharp = [_play(G.course(5, t), "sharp") for t in ("links", "highland")]
    casual = [_play(G.course(5, t), "casual") for t in ("links", "highland")]
    assert max(sharp) <= 0 and -4 <= min(casual) and sum(casual) > sum(sharp) + 6, (sharp, casual)


def test_minigolf_rounds():
    c = G.mini_course(4)
    assert len(c) == 9 and len(set(c.theme)) == 9 and len(G.mini_course(4, 18)) == 18
    sharp, casual = _play(c, "sharp"), _play(c, "casual")
    assert sharp <= 0 and sharp <= casual <= 16
    r = G.Round(c, [G.Player("a"), G.Player("b")])
    r.strike("putter", 0.2, math.pi / 2)
    while r.state == "moving":
        r.step(1 / 30)
    assert r.turn == 0                                                  # one plays the hole out before the next
    for _ in range(6):
        r.strike("putter", 0.05, 0.0)
        while r.state == "moving":
            r.step(1 / 30)
    assert ("gave_up", 7) in r.pop_events() and r.turn == 1
    assert G.Round.load(r.save()).course.theme == c.theme


@pytest.mark.parametrize("mini", (False, True))
def test_a_round_followed_from_elsewhere(mini):
    """Two copies of a round: one plays, the other sees the same strokes and is told how each ended."""
    def make():
        c = G.mini_course(4) if mini else G.course(5, "links", 3)
        return G.Round(c, [G.Player("a", "steady"), G.Player("b", "casual")])
    r, copy = make(), make()
    rng = random.Random(3)
    for n in range(300):
        if r.state == "card":
            assert copy.state == "card" and [p.scores for p in r.players] == [p.scores for p in copy.players]
            if n > 60 or r.k + 1 >= len(r.course):
                break
            r.next_hole()
            copy.next_hole()
        shot = (r.suggest(), rng.uniform(0.3, 1.0), r.bearing() + rng.gauss(0, 0.2), rng.uniform(-1, 1))
        copy.hold, copy.t = True, r.t
        r.strike(*shot)
        copy.strike(*shot)
        while r.state == "moving":
            r.step(1 / 60)
        while copy.state == "moving":
            copy.step(1 / 24)                                   # (another frame rate)
        assert copy.state == "held"
        copy.settle(*r.fell)
        assert r.save() == copy.save()
    assert n > 10


def test_score_names():
    assert [G.score_name(s, 4) for s in (1, 2, 3, 4, 5, 6, 9)] == [
        "Hole in one", "Eagle", "Birdie", "Par", "Bogey", "Double bogey", "+5"]
