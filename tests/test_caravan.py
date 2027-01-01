"""Friends on the same ground, over the pretend net of test_convoy."""
import math

import pytest

from procibattle import convoy
from procibattle import deepspace as ds
from procibattle import skirmish as K
from test_convoy import Net


def walk(net, kind="camp", off=60.0):
    """Everybody on the ground near a landmark (or in the open), some metres apart."""
    from procibattle import outland as O
    net.lands = []
    body = next(i for i, b in enumerate(net.us[0].system.bodies) if b["kind"] in ("terran", "desert", "barren", "ice"))
    first = None
    for i, u in enumerate(net.us):
        u.undocked()
        if not net.scs or len(net.scs) <= i:
            net.scs.append(K.Scene(u))
        first = first or O.Outland(u, body)
        L = first if i == 0 else O.Outland(u, body)
        if i == 0 and kind:
            net.site = L.caves_near()[0] if kind == "cave" else next(s for s in L.sites_near(L.up, 5) if s.kind == kind)
        d = net.site.d if kind else L.put_flat(L.up, 3000, 3000)
        L.take()
        L.go_to(L.put_flat(d, off + 3.0 * i, off))
        net.lands.append(L)
    return net.lands


def feet(net, seconds, until=lambda: False, dt=1 / 20, **moves):
    out = [[] for _ in net.lands]
    for _ in range(int(seconds / dt)):
        net.now += dt
        net.post()
        for i, L in enumerate(net.lands):
            if i not in net.gone:
                net.scs[i].step(dt)
                if net.cs[i].land is not None:
                    L.step(dt, **moves.get(f"p{i}", {}))
                    out[i] += L.take()
        if until():
            break
    return out


def test_friends_on_the_ground():
    net = Net()
    a, b = walk(net)
    for L in (a, b):
        L.f["health"] = 1e6
    feet(net, 2)
    m = a.mobs[convoy.FRIEND + 1]
    assert m.kind == "friend" and m.friend == 2 and math.dist(m.p, b.p) < 0.5
    feet(net, 2, p1=dict(move=(0, 1), run=True))
    assert math.dist(m.p, b.p) < 1.5 and m.clip == "run"
    some, others = ({i: m for i, m in L.mobs.items() if m.site == net.site.key and m.mode != "down"} for L in (a, b))
    assert len(some) > 2 and set(some) == set(others)
    assert all((some[i].whose < 0) != (others[i].whose < 0) for i in some)
    assert all(math.dist(some[i].p, others[i].p) < 2.5 for i in some)
    c = net.cs[1]
    c.looks({"people": "patched", "role": "pilot"})
    feet(net, 1)
    assert net.cs[0].friends[1].look["people"] == "patched"


def test_whoever_shoots_it_has_it():
    net = Net()
    a, b = walk(net)
    for L in (a, b):
        L.f["health"] = 1e6
    feet(net, 2)
    m = next(m for m in b.mobs.values() if m.kind == "raider" and m.whose == 0)
    money = [u.you.money for u in net.us]
    b.strike(m, m.most + 1)
    out = feet(net, 1)
    assert a.mobs[m.id].mode == "down" == b.mobs[m.id].mode
    assert net.us[1].you.money == money[1] + 60 and net.us[0].you.money == money[0]
    assert any(e[0] == "fell" for e in out[0]) and any(e[0] == "got" for e in out[1])
    left = [m for m in b.mobs.values() if m.site == net.site.key and m.mode != "down" and not m.look.get("empty")]
    for m in left:
        (b if m.whose >= 0 else a).strike((b if m.whose >= 0 else a).mobs[m.id], m.most + 1)
    out = feet(net, 1)
    assert all(net.site.key + "!" in L.f["taken"] for L in (a, b))


def test_they_go_for_whoever_is_nearest():
    net = Net()
    a, b = walk(net, off=160.0)
    feet(net, 1)
    a.go_to(a.put_flat(net.site.d, 200, 200))
    feet(net, 1.5)
    b.go_to(b.put_flat(net.site.d, 14, 14))
    b.f["health"] = 1e6
    feet(net, 25, lambda: b.f["health"] < 1e6 - 5)
    assert b.f["health"] < 1e6 - 5 and a.f["health"] == 100
    # and they're b's to look after by now
    feet(net, 2)
    some = [m for m in b.mobs.values() if m.site == net.site.key and m.mode != "down"]
    assert some and all(m.whose < 0 for m in some)
    # b goes, and comes to them from elsewhere: a has them, if they're nearer a
    a.go_to(a.put_flat(net.site.d, 20, 30))
    a.f["health"] = 1e6
    feet(net, 2)
    net.cs[1].off_ground()
    feet(net, 2)
    here = [m for m in a.mobs.values() if m.site == net.site.key and m.mode != "down"]
    assert {m.id for m in here} == {m.id for m in some if m.mode != "down"} and all(m.whose < 0 for m in here)
    assert convoy.FRIEND + 1 not in a.mobs


def test_somebody_drops_out_on_the_ground():
    net = Net()
    a, b = walk(net)
    for L in (a, b):
        L.f["health"] = 1e6
    feet(net, 2)
    n = {m.id for m in b.mobs.values() if m.site == net.site.key}
    net.gone.add(0)
    net.cs[1].left(0)
    feet(net, 1)
    assert {m.id for m in b.mobs.values() if m.site == net.site.key} == n
    assert all(m.whose < 0 for m in b.mobs.values())


def test_the_ground_itself_is_the_same():
    net = Net()
    a, b = walk(net, "")
    d = a.put_flat(a.up, 30, 30)
    assert a.crater(d, 9.0, 2.5)
    feet(net, 2)
    assert b.high(d) == pytest.approx(a.high(d), abs=0.02) and len(b._craters()) == 1
    d = b.put_flat(b.up, -20, 4)
    assert b.pit(d) == "dug" and b.pit(d) == "dug"
    feet(net, 1)
    assert a.pit_at(d)[1] == pytest.approx(b.pit_at(d)[1])
    from procibattle import deepspace as ds
    down = ds.add(b.p, b.up, -0.6)
    for i in range(4):
        assert isinstance(b.bite(ds.add(down, b.up, -0.9 * i)), dict)
    feet(net, 1)
    assert a.dug() == b.dug() and len(a.dug()) == 4
    assert a.footing(b.p) == pytest.approx(b.footing(b.p), abs=0.02) and a.footing(b.p) < a._face_high(b.up) - 2
    from procibattle.outland import PIECES
    net.us[0].you.pack.update(stone=60, timber=90, metal=60)
    net.us[1].you.pack.update(stone=60, timber=90, metal=60)
    base = a.found("Halfway")
    assert isinstance(base, dict), base
    q = next(q for k in PIECES for x in range(3)
             if not a.fits(base, q := dict(kind=k, x=x, y=0, z=0, turn=0)))
    assert a.build(base, q) == ""
    feet(net, 2.5)
    other, = b.bases()
    assert other["name"] == "Halfway" and other["by"] == 0 and len(other["pieces"]) == 1
    assert b.high(a.up) == pytest.approx(a.high(a.up), abs=0.05)
    n = b.store(other, "timber", 5)
    assert n == 5
    feet(net, 2.5)
    assert base["store"]["timber"] == 5 and b.bases()[0]["store"]["timber"] == 5
    b.unbuild(b.bases()[0], b.bases()[0]["pieces"][0])
    feet(net, 2.5)
    assert not base["pieces"] and not b.bases()[0]["pieces"]


def test_mechs_and_friends():
    net = Net()
    a, b = walk(net, "")
    q = net.us[1].new_mech("light", "league")
    b.set_down_mech(q)
    feet(net, 2)
    m = next(m for m in a.mobs.values() if m.kind == "mech")
    assert m.look["theirs"] and m.look["side"] == "you" and not a._mechs_near()
    assert b.climb(q)
    feet(net, 3, p1=dict(move=(0, 1)))
    m = a.mobs[convoy.FRIEND + 1]
    assert m.kind == "mech" and m.size > 4 and math.dist(m.p, b.p) < 2.0 and len(
        [m for m in a.mobs.values() if m.kind == "mech"]) == 1
    # an empty one is anybody's
    o = a.add_mech("light", "reavers", a.put_flat(a.up, 20, 0), empty=True)
    b.get_off()
    feet(net, 2)
    t = b.mobs[o.id]
    assert t.whose == 0 and t.look["empty"]
    from procibattle.outland import Thing
    assert b._use_mech(Thing("x", "mech", t.p, "", None, 1, 9.0, dict(mob=t.id))) == "mech"
    feet(net, 2)
    assert o.id not in a.mobs and a.mobs[convoy.FRIEND + 1].kind == "mech"
    # something fierce finds b, and a's program has it
    k = len(net.us[1].mechs)
    f = a.add_mech("heavy", "reavers", a.put_flat(b.up, 60, 0))
    f.look["angry"] = True
    was = b.mech["health"]
    out = feet(net, 25, lambda: b.mech is None or b.mech["health"] < was)
    assert k == len(net.us[1].mechs) and b.mech["health"] < was, f.look
    assert any(e[0] in ("beam", "shot", "fired") and type(e) is convoy.Told for e in out[1]) or b.shells


def test_no_shooting_friends_on_foot():
    for duel in (False, True):
        net = Net(duel=duel)
        a, b = walk(net, "")
        feet(net, 1)
        eye, m = a.eye(), a.mobs[convoy.FRIEND + 1]
        way = ds.unit(ds.sub(ds.add(m.p, a.up, 0.9), eye))
        got, _ = a.ray(eye, way, 50.0)
        assert (got is m) == duel
        a.strike(m, 30.0)
        feet(net, 0.5)
        assert (b.f["shield"] < 60) == duel


def test_down_a_cave_together():
    net = Net()
    a, b = walk(net, "cave", 6.0)
    for L in (a, b):
        L.go_under(L.sites[net.site.key])
        L.f["health"] = 1e6
    feet(net, 2)
    assert a.shared.place == b.shared.place != a.key
    m = a.mobs[convoy.FRIEND + 1]
    assert math.dist(m.p, b.p) < 1.0
    ones, twos = ({i for i, m in L.mobs.items() if not m.friend and not m.pet} for L in (a, b))
    assert ones == twos
    n = len(b.cave.dug)
    for i in range(200):
        x, y, z = b.in_cave(b.p)
        if b.delve(b.of_cave(x + 0.05 * i, y + 1.0, z)) == "dug":
            break
    feet(net, 0.5)
    assert len(b.cave.dug) > n and a.cave.dug == b.cave.dug
    b.come_up()
    feet(net, 1)
    assert convoy.FRIEND + 1 not in a.mobs


def test_nonsense_on_the_ground():
    net = Net()
    a, b = walk(net)
    feet(net, 1)
    c, place, n = net.cs[0], a.shared.place, len(a.mobs)
    t = net.now
    for m in (["me"], ["mv", t, [[1]]], ["mv", "x", []], ["what", t, [[[5, 1, [0, 0, 0], [1, 0, 0]], ["dragon"]]]],
              ["yours", [[1, 2, 3]], []], ["hurt", -5, "x"], ["hurt", "lots", ""], ["land", [{}], []], ["land", 1, 2],
              ["crater", [[1, 2]]], ["pit", [["x"] * 4]], ["bite", [[1, 2, 3]]], ["bite", [["x"] * 4]],
              ["bite", [[1e99] * 4]], ["build", [0, 0, 1], {"kind": "wall"}, 1],
              ["seen", [["shot"]]],
              ["shell", [1], [2], "cannon"], ["cut", [[1, 1, 1, 1]]], ["fell", 1, 0], ["store", [1, 0, 0], "ore", 5],
              ["hear", 1], ["ask", 5]):
        c.hear(1, ["g", place, *m])
    feet(net, 1)
    assert a.f["health"] == 100 and abs(len(a.mobs) - n) < 4
