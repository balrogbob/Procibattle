"""Ships in a base's own hangar: what fits, in and out, doors, by hand, and getting out and in again."""
import json

import pytest

from procibattle import deepspace as ds, hangaring as G, hideout as H, skirmish as K

from test_perching import by_a_big_one, run


def based(kind="fighter", door=(18.0, 8.0, 0.6), hall=(24.0, 11.0, 34.0), turn=0, deep=0.0, seed=4, more=None,
          how="shielded"):
    """You, over a big rock, and a base on it with a hangar: (u, scene, rock, its Base)."""
    u, sc, k = by_a_big_one(seed, kind)
    w, t = sc.work_on(k), sc.rock_turned(k)
    way = ds.unit(ds.qback(t, sc.space.look(k.at, sc.ship.at)))
    at = ds.mul(way, w._out(way) - deep)
    q = ds.facing(ds.unit(ds.cross(way, (0.3, 0.2, 1.0))), way)
    b = sc.found_base(k, at, q, "den", free=True)
    B = b.building
    B.chamber((0, 0, 0), hall, "hull", "inside", turn=turn)
    z = hall[2] / 2 - 0.1
    spot = {0: (0, 0.2, z), 90: (z, 0.2, 0), 180: (0, 0.2, -z)}[turn]
    B.hangar(spot, door, "hull", "steel", turn=turn, kind=how)
    if more:
        more(B)
    sc.base_done(k)
    return u, sc, k, b


def housed(**kw):
    u, sc, k, b = based(**kw)
    why, plan = sc.may_house()
    assert why == "" and plan is not None
    assert sc.house(plan)
    return u, sc, k, b


def out_of_walls(sc, k, b, g):
    """Whether her hull's clear of the doorposts, the hall's walls and the rock."""
    wide, up, tall, half = sc.girth()
    at, _, q = sc._seen_from(k, g)
    for x, y, z in ((e * a * wide, c, d * half) for a, d in ((1, -0.6), (1, 0.6), (0.35, -1), (0.35, 1))
                    for e in (-1, 1) for c in (0.3 - tall, up)):
        p = ds.add(at, ds.qturn(q, (x, y, z)))
        if p[2] < -0.5:
            assert g.holds(p, 0.01), (p, g)
        elif p[2] < 0.5:
            assert abs(p[0]) < g.wide / 2 and 0 <= p[1] < g.high, (p, g)
        elif p[2] < 60:
            assert sc.work_on(k).at([g.out(p)])[0] > -0.2, p


@pytest.mark.parametrize("turn", (0, 90, 180))
def test_a_gate_is_where_its_door_is(turn):
    u, sc, k, b = based(turn=turn)
    g, = G.gates(b)
    assert (g.wide, g.high) == (18.0, 8.0)
    assert g.low == pytest.approx((-11.85, 0.0, -33.75), abs=0.02) and g.top[0] == pytest.approx(11.85)
    assert g.holds(g.of(b.out((0, 2, 0)))) and not g.holds(g.of(b.out((0, 2, 30))))
    b.building.hangar((0, 0.2, 0), (6, 5, 0.4), "hull", "steel")     # (one in the middle of a room leads nowhere)
    assert len(G.gates(b)) == 1


@pytest.mark.parametrize("kind, door, hall, turn", (
    ("fighter", (18.0, 8.0, 0.6), (24.0, 11.0, 34.0), 0), ("interceptor", (18.0, 8.0, 0.6), (24.0, 11.0, 34.0), 90),
    ("corvette", (44.0, 20.0, 0.9), (54.0, 24.0, 96.0), 0), ("gunship", (44.0, 20.0, 0.9), (54.0, 24.0, 96.0), 180)))
def test_in_and_out(kind, door, hall, turn):
    u, sc, k, b = housed(kind=kind, door=door, hall=hall, turn=turn)
    g, seen, was, most = G.gates(b)[0], [], None, 0.0
    for _ in range(60 * 90):
        sc.step(1 / 60)
        w = sc.setting
        if w is None:
            break
        if w.stage not in seen:
            seen.append(w.stage)
        if w.stage != "over":
            out_of_walls(sc, k, b, g)
            if was is not None:
                most = max(most, ds.size(ds.sub(w.last, was)) * 60)
            was = w.last
    small = kind != "gunship"                            # (that one's too long to be turned in there)
    assert seen == ["over", "wait", "in", *(["turn"] if small else []), "down"] and most < 20
    assert ("housed", "den") in sc.events and sc.housed is not None and sc.housed[1] is g
    at, _, q = sc._seen_from(k, g)
    assert at[1] == pytest.approx(g.low[1] + sc.girth()[2], abs=0.02)
    assert ds.qturn(q, (0, 0, 1))[2] == pytest.approx(1.0 if small else -1.0, abs=1e-3)
    assert run(sc, 12, lambda: not sc._ajar) and sc.hull == 1.0       # (and the door's shut behind her)
    seen = []
    sc.step(1 / 60, thrust=(0, 1, 0))
    assert sc.setting is not None and sc.perched is None
    for _ in range(60 * 60):
        sc.step(1 / 60)
        if sc.setting is None:
            break
        out_of_walls(sc, k, b, g)
        if sc.setting.stage not in seen:
            seen.append(sc.setting.stage)
    assert seen == ["wait", "up", "out", *([] if small else ["turn"])]
    assert ("aloft", "den") in sc.events and size_out(sc, k, g) > 19
    assert ds.dot(sc.ship.vel, sc.ship.ahead) > 5 and sc.hull == 1.0
    assert run(sc, 20, lambda: not sc._ajar) and sc.setting is None and sc.hull == 1.0


def size_out(sc, k, g):
    return sc._seen_from(k, g)[0][2]


def test_no_spikes_in_her_way():
    """What stands on the rock is gone where it'd reach into a room, or the lane before the door: and the rest isn't."""
    u, sc, k = by_a_big_one()
    w = sc.work_on(k)
    crystals = lambda: len(w.skin()["idx"]) - 2 * int((~w.hidden).sum())         # noqa: E731
    was, i = crystals(), 0
    tip = max(w._spikes[i], key=lambda p: ds.size(ds.sub(tuple(p), tuple(w._feet[i]))))
    assert was > 0 and ds.size(ds.sub(tuple(tip), tuple(w._feet[i]))) > 12
    sc.dig_rock(k, tuple(map(float, tip)), 0.0, ((3.0, 3.0, 3.0), (1.0, 0.0, 0.0, 0.0)))
    assert 0 < was - crystals() < was * 0.2


def test_what_does_not_fit():
    for kind, door, hall, says in (("corvette", (18.0, 8.0, 0.6), (24.0, 11.0, 34.0), "narrow"),
                                   ("interceptor", (16.0, 5.0, 0.6), (24.0, 11.0, 34.0), "low"),
                                   ("corvette", (44.0, 20.0, 0.9), (54.0, 24.0, 40.0), "short")):
        u, sc, k, b = based(kind, door, hall)
        why, plan = sc.may_house()
        assert plan is None and says in why and not sc.house()
    u, sc, k = by_a_big_one()
    assert sc.may_house() == ("", None)


def test_what_stands_in_the_way():
    u, sc, k, b = based(more=lambda B: B.box((0, 0.2, 6), (22, 3, 2), "hull"))
    assert "in the way" in sc.may_house()[0]
    u, sc, k, b = housed(more=lambda B: B.box((-9, 0.2, -12), (3, 2, 4), "hull"))      # (there's room beside that)
    assert run(sc, 90, lambda: sc.perched is not None)
    b.building.box((0, 0.2, 15), (16, 4, 1), "hull")     # (and now somebody's shut her in)
    sc.events.clear()
    sc.step(1 / 60, thrust=(0, 1, 0))
    assert sc.events[0][0] == "kept" and sc.perched is k
    u, sc, k, b = based(deep=40.0)
    assert "rock before" in sc.may_house()[0]


def test_hands_have_her_back_before_the_door():
    u, sc, k, b = housed()
    run(sc, 3)
    sc.step(1 / 60, thrust=(0, 0, 1))
    assert sc.setting is None and ("lifted", k.key) in sc.events and sc._ajar
    u, sc, k, b = housed()
    assert run(sc, 60, lambda: sc.setting.stage == "in")
    run(sc, 1, thrust=(0, 0, 1))
    assert sc.setting is not None


def before(sc, k, g, far, vel):
    t = sc.rock_turned(k)
    s = sc.ship
    s.at = sc.space.move(k.at, ds.qturn(t, g.out((0.5, 3.0, far))))
    s.q, s.vel = ds.qunit(ds.qmul(t, ds.qmul(g.q, G.IN))), ds.qturn(t, ds.qturn(g.q, (0.0, 0.0, -vel)))
    s.sense()


def test_flown_in_by_hand():
    u, sc, k, b = based()
    g, = G.gates(b)
    sc._door_to(k.key, g.step, 1.0)
    before(sc, k, g, 24.0, 8.0)
    assert run(sc, 1, lambda: sc._door(k.key, g.step) > 0.2)
    run(sc, 3, lambda: sc._door(k.key, g.step) > G.OPEN or before(sc, k, g, 24.0, 8.0))
    assert run(sc, 6, lambda: sc.setting is not None, thrust=(0, 0, 0.5))
    assert sc.setting.stage == "in" and run(sc, 40, lambda: sc.housed) and sc.hull == 1.0
    u, sc, k, b = based()                                # (and it's shut)
    before(sc, k, G.gates(b)[0], 20.0, 8.0)
    run(sc, 4)
    assert sc.setting is None and size_out(sc, k, G.gates(b)[0]) > 5


def test_out_of_her_and_in_again():
    u, sc, k, b = housed()
    assert run(sc, 90, lambda: sc.perched is not None)
    g, her = G.gates(b)[0], u.ship
    assert sc.may_walk() == "" and sc.walk_out()
    at = sc._seen_from(k, g)[0]
    assert g.holds(at) and at[1] == pytest.approx(g.low[1] + 1.0, abs=0.01)
    was = sc.walked.ship.at
    sc.strolls(k, ds.qback(sc.rock_turned(k), sc.space.look(k.at, sc.ship.at)), (0, 0, 0), sc.ship.q)
    run(sc, 2)
    assert ds.size(sc.space.look(was, sc.walked.ship.at)) < 0.1
    assert sc.walk_in() and u.ship is her
    sc.step(1 / 60)
    assert sc.housed is not None
    assert sc.unhouse() == "" and run(sc, 40, lambda: sc.setting is None) and sc.hull == 1.0


def test_kept():
    u, sc, k, b = housed()
    assert run(sc, 90, lambda: sc.perched is not None)
    u = type(u).from_dict(json.loads(json.dumps(u.to_dict())))
    new = K.Scene(u)
    run(new, 2)
    assert new.housed is not None and new.housed[0].name == "den"


def test_the_game_has_the_doors():
    u, sc, k, b = based()

    class Man:
        at, told = 0.0, []

        def share(self, key, step):
            return self.at

        def send(self, key, step, to):
            self.told.append(to)

    sc.doorman = m = Man()
    sc.house()
    assert m.told == [1.0] and not run(sc, 60, lambda: sc.setting.stage == "in")
    m.at = 1.0
    assert run(sc, 1, lambda: sc.setting.stage == "in") and run(sc, 40, lambda: sc.housed) and m.told == [1.0, 0.0]


assert H and G
