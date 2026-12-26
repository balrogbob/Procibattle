"""The 2D real-time strategy rules: battlefields, the three peoples, orders, fights, sight, missions, the AI, and that
a battle is the same every time (procibattle.warfield, warkinds, warfront and warmind)."""
import json
import re
from pathlib import Path

import pytest

from procibattle import warfield as F
from procibattle import warfront as W
from procibattle.warkinds import BUILDINGS, FACTIONS, ROLES, STUDIES, TRICKS, UNITS, adjust, wrong


def flat(n=56):
    """An empty field, level and dry."""
    f = F.Field(n)
    for i in range(n):
        for x, y in ((i, 0), (i, n - 1), (0, i), (n - 1, i)):
            f.wall[y][x] = "edge"
    f.starts = [(12, 12), (n - 13, n - 13)]
    f.sites = [dict(x=x, y=y, start=True, rich=False) for x, y in f.starts]
    f.nodes = [dict(kind="ore", x=5, y=8 + i, w=2, h=1, rich=False, amount=1500) for i in range(4)]
    f.nodes += [dict(kind="vent", x=11, y=4, w=3, h=3, rich=False, amount=2500)]
    return f


def world(a="compact", b="skarn", field=None, **kw):
    kw.setdefault("last", False)
    kw.setdefault("bases", False)
    w = W.World(field or flat(), [dict(people=a, ore=5000, gas=5000), dict(people=b, ore=5000, gas=5000)], seed=1, **kw)
    for t in w.ever:                                    # (the ground's been seen)
        w.ever[t] = [(1 << w.n) - 1] * w.n
    return w


def run(w, seconds, until=None):
    out = []
    for _ in range(int(seconds / W.DT)):
        w.step()
        out += w.pop_events()
        if until and until():
            break
    return out


# ------------------------------------------------------------------------------------------------ the data


def test_kinds_hang_together():
    for k, s in {**UNITS, **BUILDINGS}.items():
        assert s["people"] in FACTIONS
        assert all(BUILDINGS[n]["people"] == s["people"] for n in s["needs"]), k
        assert all(t in TRICKS for t in s["tricks"])
        if s["unit"]:
            assert k in BUILDINGS[s["at"]]["makes"], k
        else:
            assert all(t in STUDIES for t in s["studies"]) and all(UNITS[m]["at"] == k for m in s["makes"])
    for f, r in ROLES.items():
        assert UNITS[r["worker"]]["worker"] and BUILDINGS[r["home"]]["home"] and BUILDINGS[r["tap"]]["taps"]
        kinds = [k for k, s in UNITS.items() if s["people"] == f]
        assert len(kinds) >= 9 and any(UNITS[k]["air"] for k in kinds) and any(UNITS[k]["detects"] for k in kinds)
        assert BUILDINGS[r["tower"]]["detects"]
    for t, s in TRICKS.items():
        assert s.get("study") is None or s["study"] in STUDIES
        assert any(t in u["tricks"] for u in UNITS.values()), t


def test_nothing_here_differs_between_machines():
    """Lock-step needs every copy of a battle to work out the same numbers: no sines or powers of the machine's own."""
    for name in ("warfront", "warmind"):
        text = (Path(W.__file__).parent / f"{name}.py").read_text()
        assert set(re.findall(r"math\.(\w+)", text)) <= {"sqrt"}, name
        assert "import time" not in text and "hash(" not in text, name


# ------------------------------------------------------------------------------------------------ battlefields


@pytest.mark.parametrize("players,size", [(2, 56), (2, 72), (2, 88), (3, 80), (4, 96)])
def test_fields_are_fair(players, size):
    for seed in range(4):
        f = F.generate(seed, players, size)
        assert not f.problems() and len(f.starts) == (2 if players == 2 else 4)
        m = f.n - 1
        assert all(f.h[y][x] == f.h[m - y][m - x] and f.wall[y][x] == f.wall[m - y][m - x]
                   for y in range(f.n) for x in range(f.n))
        ore = [sum(k["amount"] for k in f.nodes if k["kind"] == "ore" and abs(k["x"] + k["w"] / 2 - x - 0.5) < 11
                   and abs(k["y"] + k["h"] / 2 - y - 0.5) < 11) for x, y in f.starts]
        assert len(set(ore)) == 1 and ore[0] >= 6 * F.ORE
        w = W.World(f, [dict(people="compact")] * players, bases=False)
        for t in w.ever:
            w.ever[t] = [(1 << f.n) - 1] * f.n
        for s in f.sites:
            assert w.cant_build(0, "command", s["x"] + 0.5, s["y"] + 0.5, pay=False) == "", (seed, s)


def test_field_text():
    f = F.generate(5, 2, 56, "verdant")
    g = F.parse(json.loads(json.dumps(f.to_dict())))
    assert g.text() == f.text() and g.h == f.h and g.starts == f.starts and not g.problems()
    d = f.to_dict()
    d["rows"][3] = "?" * (2 * f.n)
    with pytest.raises(ValueError):
        F.parse(d)
    with pytest.raises(ValueError):
        F.generate(1, 5)


# ------------------------------------------------------------------------------------------------ bases


@pytest.mark.parametrize("people", sorted(FACTIONS))
def test_opening(people):
    """Every people can start up: gather, make workers, room, and a first soldier."""
    w = W.World(F.generate(2, 2, 56), [dict(people=people), dict(people="compact")], seed=2)
    r, me = w.sides[0].roles, w.sides[0]
    base = w.of(0, r["home"])[0]
    assert len(w.of(0, r["worker"])) == 8 and me.cap >= 14
    assert w.make(0, base.id, r["worker"]) == "" and me.ore == 0
    assert w.make(0, base.id, r["worker"]) == "Not enough ore"
    run(w, 60)
    assert me.tally["ore"] > 250 and len(w.of(0, r["worker"])) == 9
    for kind in (r["supply"], r["first"]):
        run(w, 90, lambda: me.ore >= BUILDINGS[kind]["ore"] + 20)
        from procibattle.warmind import Mind
        at = Mind(0)._where(w, me, kind, [base], r)
        worker = next(u for u in w.of(0, r["worker"]) if not u.load)
        assert w.order(0, [worker.id], ["build", kind, *at]) == ""
        run(w, 90, lambda: w.of(0, kind, done=True))
        b = w.of(0, kind, done=True)[0]
        assert b.hp == b.spec["hp"] and b.linked
    run(w, 5)
    assert worker.id in w.things and worker.orders[0][0] == "gather"            # back to work by itself
    kind = b.spec["makes"][0]
    run(w, 60, lambda: me.ore > 120)
    assert w.make(0, b.id, kind) == ""
    w.do(0, dict(do="rally", id=b.id, x=20.0, y=20.0))
    run(w, 40, lambda: w.of(0, kind))
    assert len(w.of(0, kind)) == UNITS[kind]["count"] and w.of(0, kind)[0].orders[0][0] == "attack"


def test_gas_and_working_out():
    w = world()
    w.add(0, "command", 12.5, 12.5)
    k = next(k for k in w.nodes.values() if k.kind == "vent")
    us = [w.add(0, "rigger", 9 + i, 8.5) for i in range(3)]
    assert w.order(0, [u.id for u in us], ["gather", k.id]) == ""
    run(w, 1)
    assert not us[0].orders                             # nothing on it to draw with
    pump = w.add(0, "pump", 12.5, 5.5)
    assert k.tap == pump.id and w.cant_build(0, "pump", 12.5, 5.5) == "There's one there"
    w.order(0, [u.id for u in us], ["gather", k.id])
    gas = w.sides[0].gas
    run(w, 30)
    assert 25 < w.sides[0].gas - gas < 90
    ore = next(k for k in w.nodes.values() if k.kind == "ore")
    ore.amount = 5
    w.order(0, [us[0].id], ["gather", ore.id])
    run(w, 20)
    assert ore.id not in w.nodes and us[0].orders[0][0] == "gather" and us[0].orders[0][1] != ore.id
    assert not w.bar[ore.y][ore.x]


def test_building_by_hand_and_by_itself():
    w = world("compact", "lattice")
    w.add(0, "command", 12.5, 12.5)
    a, b = w.add(0, "rigger", 20.5, 20.5), w.add(0, "rigger", 20.5, 22.5)
    assert w.order(0, [a.id], ["build", "depot", 22.5, 20.5]) == ""
    run(w, 5)
    d = w.of(0, "depot")[0]
    k = d.built
    w.order(0, [a.id], ["move", 30, 30])                # nobody's at it: it waits
    run(w, 5)
    assert d.built < k + 0.02 < 1
    assert w.order(0, [b.id], ["mend", d.id]) == ""     # somebody else takes it up
    run(w, 25)
    assert d.done and w.sides[0].cap == 23
    w.add(1, "core", 40.5, 40.5)
    m = w.add(1, "mote", 36.5, 36.5)
    w.order(1, [m.id], ["build", "beacon", 34.5, 34.5])
    run(w, 3)
    w.order(1, [m.id], ["move", 45, 30])                # it finishes itself
    run(w, 20)
    assert w.of(1, "beacon")[0].done
    ore = w.sides[0].ore
    d.hp = d.spec["hp"]
    assert w.do(0, dict(do="salvage", id=d.id)) == "" and w.sides[0].ore == ore + 75 and d.id not in w.things
    assert not w.bar[20][22]


def test_why_not():
    w = world()
    base = w.add(0, "command", 12.5, 12.5)
    assert w.cant_make(0, base, "trooper") == "It can't make that"
    b = w.add(0, "barracks", 22.5, 22.5)
    assert w.cant_make(0, b, "lancer") == "Needs an armoury"
    assert w.cant_build(0, "works", 30, 30) == ""
    assert w.cant_build(0, "airfield", 30, 30) == "Needs a machine works"
    assert w.cant_build(0, "depot", 22.5, 22.5) == "Something's in the way"
    assert w.cant_build(0, "command", 9.5, 9.5) in ("Something's in the way", "Too close to the ore")
    assert w.cant_build(0, "pump", 30, 30) == "It has to stand on a vent"
    assert w.cant_build(0, "clutch", 30, 30) == "That can't be built"
    w.sides[0].ore = 10
    assert w.cant_build(0, "depot", 30, 30) == "Not enough ore"
    w.sides[0].ore = 5000
    w.sides[0].limit = ["depot"]
    assert w.make(0, b.id, "trooper") == "Not on this battlefield"
    assert w.order(1, [b.id], ["move", 3, 3]) == "It's gone"
    assert w.do(0, dict(do="dance", id=b.id)) == "That can't be done"
    assert w.order(0, [], ["move", 3, 3]) == "It's gone"
    for junk in (["move"], ["move", "a", 2], ["build", "depot"], ["trick"], ["trick", "surge", "x"], [], ["gather"],
                 ["kill"], ["patrol", 1]):
        u = w.of(0, "rigger") or [w.add(0, "rigger", 30, 30)]
        assert w.order(0, [u[0].id], junk), junk
        run(w, 0.3)


def test_supply_and_queue():
    w = world()
    base = w.add(0, "command", 12.5, 12.5)
    s = w.sides[0]
    for i in range(5):
        assert w.make(0, base.id, "rigger") == ""
    assert w.make(0, base.id, "rigger") == "It has enough to do" and s.used == 5
    ore = s.ore
    assert w.do(0, dict(do="undo", id=base.id)) == "" and s.ore == ore + 50 and len(base.queue) == 4
    w.add(0, "paragon", 30, 30)
    w.add(0, "paragon", 34, 30)
    run(w, 0.5)
    assert s.used == 16 and w.make(0, base.id, "rigger") == "Not enough supply"


# ------------------------------------------------------------------------------------------------ getting about


def test_going_round():
    f = flat()
    for y in range(5, 50):
        f.wall[y][28] = "rock"
    w = world(field=f)
    us = [w.add(0, "trooper", 20 + i % 3, 25 + i // 3) for i in range(9)]
    w.order(0, [u.id for u in us], ["move", 36, 27])
    run(w, 40)
    assert all(((u.x - 36) ** 2 + (u.y - 27) ** 2) ** 0.5 < 4 and not u.orders for u in us)
    for i, u in enumerate(us):                          # and nobody stands in anybody
        assert all((u.x - v.x) ** 2 + (u.y - v.y) ** 2 > 0.4 for v in us[i + 1:])
    w.order(0, [us[0].id], ["move", 30, 25])
    w.order(0, [us[0].id], ["move", 40, 25], queue=True)
    run(w, 3)
    assert len(us[0].orders) == 2 or us[0].x > 30
    run(w, 20)
    assert abs(us[0].x - 40) < 0.5
    k = w.add(0, "kestrel", 20, 25)
    w.order(0, [k.id], ["move", 36, 25])
    run(w, 5)
    assert k.x > 30                                     # over the wall
    w.order(0, [us[1].id], ["move", 28.5, 27.5])        # into a wall: as near as may be
    run(w, 20)
    assert not us[1].orders and abs(us[1].x - 29.5) < 1


def test_shut_in():
    f = flat()
    for i in range(20, 27):
        for x, y in ((i, 20), (i, 26), (20, i), (26, i)):
            f.wall[y][x] = "rock"
    w = world(field=f)
    u, v = w.add(0, "trooper", 23.5, 23.5), w.add(0, "trooper", 35, 23)
    w.order(0, [u.id, v.id], ["move", 30, 23.5])
    run(w, 15)
    assert 21 <= u.x < 26 and not u.orders
    w.order(0, [v.id], ["move", 23.5, 23.5])
    run(w, 15)
    assert not v.orders and not (20 < v.x < 27 and 20 < v.y < 27)
    b = w.add(0, "depot", v.x, v.y)                     # built over: put out of the way
    assert not w.bar[int(v.y)][int(v.x)] and b.id in w.things


def test_follow_patrol_hold():
    w = world()
    a, b = w.add(0, "trooper", 20, 30), w.add(0, "skiff", 24, 30)
    w.order(0, [a.id], ["follow", b.id])
    w.order(0, [b.id], ["patrol", 40, 30])
    run(w, 6)
    assert b.x > 28
    run(w, 6)
    assert a.x > 25 and b.orders[0][0] == "patrol"
    c = w.add(0, "breacher", 30, 45)
    w.order(0, [c.id], ["hold"])
    f = w.add(1, "spitter", 30, 40.5)
    run(w, 3)
    assert abs(c.y - 45) < 0.2 and f.id in w.things and c.orders == [["hold"]]


# ------------------------------------------------------------------------------------------------ fighting


def test_damage():
    w = world()
    a, brute = w.add(0, "lancer", 20, 20), w.add(1, "brute", 25, 20)
    nip = w.add(1, "nipper", 25, 24)
    gun = a.weapon
    assert w.damage(a, gun, brute) == 12 + 7 - 2 and w.damage(a, gun, nip) == 12
    w.sides[0].known["weapons"] = 2
    w.sides[1].known["plating"] = 1
    assert w.damage(a, gun, nip) == 12 + 2 - 1
    w.lv[20][25] = 2
    assert w.damage(a, gun, brute) == (12 + 7 + 4) * 0.75 - 3               # uphill


def test_who_can_hit_whom():
    w = world("lattice", "skarn")
    gnat, sentinel, shard = w.add(1, "gnat", 25, 20), w.add(0, "sentinel", 24, 20), w.add(0, "shard", 20, 20)
    nip = w.add(1, "nipper", 20, 22)
    run(w, 0.5)
    assert not w._can_hit(sentinel, gnat) and w._can_hit(shard, gnat) and not w._can_hit(shard, nip)
    assert w.order(0, [sentinel.id], ["kill", gnat.id]) == ""
    run(w, 0.5)
    assert not sentinel.orders or sentinel.orders[0][0] != "kill"


def test_high_ground_hides():
    f = flat()
    for y in range(1, 55):
        for x in range(30, 55):
            f.h[y][x] = 2.0
    f.cliffs()
    w = world(field=f)
    low, high = w.add(0, "trooper", 26, 20), w.add(1, "spitter", 31, 20)
    run(w, 1)
    assert not w.sees(0, high) and low.hp < 45 or w.sees(1, low)
    eye = w.add(0, "warden", 28, 20)                    # until something flies over
    run(w, 1)
    assert w.sees(0, high) and eye.id in w.things


def test_hidden():
    w = world("lattice", "compact")
    s, t = w.add(0, "shade", 20, 20), w.add(1, "trooper", 24, 20)
    run(w, 0.5)
    assert not w.sees(1, s) and w.sees(0, t)
    assert w.order(1, [t.id], ["kill", s.id]) == "There's nothing there"
    w.add(1, "turret", 26.5, 22.5)
    run(w, 1)
    assert w.sees(1, s) and s.shield < 80


def test_tricks():
    w = world("compact", "skarn")
    t = w.add(0, "trooper", 20, 20)
    assert w.order(0, [t.id], ["trick", "surge"]) == "That has to be studied first"
    w.sides[0].known.update(surge=1, anchor=1)
    v = w.pace(t)
    assert w.order(0, [t.id], ["trick", "surge"]) == "" and w.pace(t) > v * 1.4 and t.hp == 37
    assert w.order(0, [t.id], ["trick", "surge"]) == "Not yet"
    tank, far = w.add(0, "bastion", 20, 30), w.add(1, "brute", 31, 30)
    w.order(1, [far.id], ["hold"])
    w.add(0, "warden", 29, 34)
    w.order(0, [tank.id], ["trick", "anchor"])
    run(w, 5)
    assert tank.mode == "anchor" and far.hp < 215 and abs(tank.x - 20) < 0.1
    w.order(0, [tank.id], ["move", 15, 30])             # up, and off
    run(w, 6)
    assert tank.mode == "" and tank.x < 17
    ship = w.add(0, "paragon", 28, 40)
    ship.energy = 150
    crowd = [w.add(1, "nipper", 36 + i % 3 * 0.7, 40 + i // 3 * 0.7) for i in range(9)]
    w.order(1, [c.id for c in crowd], ["hold"])
    assert w.order(0, [ship.id], ["trick", "broadside", 36.7, 40.7]) == "" and ship.energy < 151
    run(w, 6)
    assert not [c for c in crowd if c.id in w.things]


def test_skarn_tricks():
    w = world("skarn", "compact")
    lurch = w.add(0, "lurch", 20, 20)
    men = [w.add(1, "trooper", 25 + i * 0.8, 20) for i in range(3)]
    w.order(1, [m.id for m in men], ["hold"])
    assert lurch.weapon is None and w.order(0, [lurch.id], ["trick", "burrow"]) == ""
    run(w, 4)
    assert lurch.mode == "burrow" and sum(m.hp < 45 for m in men) >= 2 and not w.sees(1, lurch) and lurch.hp == 130
    wisp, hurt = w.add(0, "wisp", 20, 24), w.add(0, "brute", 22, 26)
    wisp.energy, hurt.hp = 120, 50
    assert w.order(0, [wisp.id], ["trick", "mend", hurt.id]) == ""
    run(w, 7)
    assert hurt.hp > 135
    far = w.add(1, "strider", 26, 27)
    w.order(1, [far.id], ["hold"])
    v = w.pace(far)
    wisp.energy = 100
    w.order(0, [wisp.id], ["trick", "mire", far.x, far.y])
    run(w, 2)
    assert w.pace(far) == v * 0.5
    for i in range(3):                                  # sent at somebody, a lurch digs in by itself, and comes up
        w.things.pop(men[i].id, None)
    w.things.pop(far.id)
    foe = w.add(1, "trooper", 38, 20)
    w.order(0, [lurch.id], ["attack", 45, 20])
    run(w, 30)
    assert foe.id not in w.things and lurch.mode == "" and lurch.x > 40


def test_lattice_tricks():
    w = world("lattice", "compact")
    a = w.add(0, "arcer", 20, 20)
    w.sides[0].known["step"] = 1
    w.add(0, "eye", 24, 20)
    run(w, 0.5)
    assert w.order(0, [a.id], ["trick", "step", 26, 20]) == ""
    run(w, 0.2)
    assert abs(a.x - 26) < 0.1 and w.order(0, [a.id], ["trick", "step", 20, 20]) == "Not yet"
    m = w.add(0, "mirror", 25, 22)
    m.energy = 120
    w.order(0, [m.id], ["trick", "aegis", a.id])
    run(w, 0.5)
    assert a.shield == 140
    run(w, 13)
    assert a.shield == 80
    big, foe = w.add(0, "monolith", 30, 20), w.add(1, "paragon", 36, 20)
    big.energy = 150
    run(w, 0.4)
    w.order(0, [big.id], ["trick", "unmake", foe.id])
    run(w, 0.3)
    assert foe.hp < 265
    anvil, tank = w.add(0, "anvil", 20, 40), w.add(1, "bastion", 24, 40)
    before = anvil.shield
    w._hurt(anvil, 38.0, tank)
    assert before - anvil.shield == 12                  # heavy shells mean little to it


def test_medics_and_mending():
    w = world()
    hurt, medic = w.add(0, "breacher", 20, 20), w.add(0, "medic", 22, 20)
    hurt.hp = 40
    run(w, 6)
    assert hurt.hp > 80 and medic.foe == hurt.id
    tank, rig = w.add(0, "bastion", 30, 30), w.add(0, "rigger", 32, 30)
    tank.hp, ore = 60, w.sides[0].ore
    assert w.order(0, [rig.id], ["mend", tank.id]) == ""
    run(w, 40)
    assert tank.hp == 175 and 5 < ore - w.sides[0].ore < 60


def test_links_and_mat():
    w = world("lattice", "skarn")
    w.add(0, "core", 12.5, 12.5)
    near, far = w.add(0, "forge", 20.5, 12.5), w.add(0, "forge", 40.5, 12.5)
    w.add(0, "beacon", 28.5, 12.5)
    assert near.linked and not far.linked
    end = w.add(0, "beacon", 34.5, 19.5)
    assert end.linked and far.linked
    w.make(0, near.id, "sentinel")
    w.do(0, dict(do="out", id=near.id, at=end.id))
    run(w, 30)
    assert abs(w.of(0, "sentinel")[0].x - 34.5) < 3     # it comes out at the far beacon
    for b in w.of(0, "beacon"):
        w._gone(b, None)
    assert not far.linked
    w.make(0, near.id, "sentinel"), w.make(0, far.id, "sentinel")
    run(w, 10)
    assert near.queue[0][1] > far.queue[0][1] * 1.8
    h = w.add(1, "heart", 40.5, 40.5)
    nip = w.add(1, "nipper", 40.5, 45.5)
    assert w.pace(nip) == UNITS["nipper"]["speed"] * 1.25
    nip.hp, h.hp = 10, 500
    run(w, 10)
    assert nip.hp > 20 and h.hp > 505


def test_shots_land():
    """A shell can be walked out from under, and a rocket can't."""
    w = world()
    tank, t = w.add(0, "bastion", 20, 20), w.add(1, "nipper", 26, 20)
    w.shots.append(dict(by=tank.id, owner=0, x=20.0, y=20.0, px=20.0, py=20.0, on=t.id, tx=26.0, ty=20.0, v=13.0,
                        kind="bastion", shot="shell", mode="", air=False))
    tank.ready = 10 ** 6
    w.order(1, [t.id], ["move", 26, 30])
    run(w, 1)
    assert t.hp == 38
    k = w.add(0, "lancer", 20, 28)
    run(w, 3)
    assert t.id not in w.things or t.hp < 38
    assert k.kind == "lancer"


# ------------------------------------------------------------------------------------------------ the whole


def test_same_every_time_and_kept():
    """Two copies stay the same, and so does one that's saved, sent through JSON and taken up again."""
    def new():
        return W.World(F.generate(3, 2, 56), [dict(people="skarn", ai="hard"), dict(people="lattice", ai="normal")],
                       seed=3)
    a, b = new(), new()
    for _ in range(3000):
        a.step(), b.step()
    assert a.mark() == b.mark() and any(t.spec["unit"] and not t.spec.get("worker") for t in a.things.values())
    c = W.restore(json.loads(json.dumps(a.to_dict())))
    assert c.mark() == a.mark()
    for i in range(1500):
        a.step(), b.step(), c.step()
        assert a.mark() == b.mark() == c.mark(), i


def test_levels_mean_something():
    wins = 0
    for seed, (hard, easy) in enumerate((("compact", "skarn"), ("skarn", "lattice"), ("lattice", "compact"))):
        w = W.World(F.generate(seed + 20, 2, 56), [dict(people=hard, ai="hard"), dict(people=easy, ai="easy")],
                    seed=seed)
        while not w.over and w.time < 1500:
            w.step()
            w.events.clear()
        wins += w.won == 0
    assert wins == 3


def test_four_and_teams():
    w = W.World(F.generate(4, 4, 80), [dict(people="compact", ai="hard", team=0), dict(people="skarn", ai="easy",
            team=1),
                                       dict(people="lattice", ai="hard", team=0), dict(people="skarn", ai="easy",
                                               team=1)])
    assert w.teams == [0, 1] and w.ally(0, 2)
    while not w.over and w.time < 1800:
        w.step()
        w.events.clear()
    assert w.won == 0


def test_leaving_and_winning():
    w = W.World(F.generate(1, 2, 56), [dict(people="compact"), dict(people="skarn")])
    assert not w.over
    w.do(1, dict(do="leave"))
    assert w.over and w.won == 0 and ("over", 0) in w.pop_events()
    assert w.make(0, w.of(0, "command")[0].id, "rigger") == "It's over"


def test_story():
    story = [
        dict(when=dict(time=1), do=[["say", "Ferrant", "Here they come."], ["spawn", 1, "nipper", 4, 30, 20,
                                                                          ["attack", 20, 20], "wave"]]),
        dict(when=dict(gone="wave", count=4), do=[["goal", "hold", True], ["give", 0, 100, 0], ["flag", "held"]]),
        dict(when=dict(flag="held", inside=[45, 45, 4]), do=[["win", 0]]),
        dict(when=dict(time=2), again=5, do=[["light", 0, 45, 45, 5, 2]])]
    w = world(story=story, goals=[dict(id="hold", text="Hold the line", done=None)])
    men = [w.add(0, "breacher", 18 + i, 20) for i in range(4)]
    ore = w.sides[0].ore
    e = run(w, 25)
    assert ("say", "Ferrant", "Here they come.") in e and ("goal", "hold", True) in e and w.goals[0]["done"]
    assert w.sides[0].ore == ore + 100 and not w.over
    w.order(0, [men[0].id], ["move", 45, 45])
    run(w, 25)
    assert w.over and w.won == 0


def test_quick_enough():
    """A crowded battle is worked out many times faster than it happens, for a phone's sake."""
    import time
    w = world(field=F.generate(2, 2, 72))
    for i in range(80):
        w.add(0, "trooper", 26 + i % 10 * 0.8, 30 + i // 10 * 0.8)
        w.add(1, "nipper", 44 + i % 10 * 0.8, 36 + i // 10 * 0.8)
    for s in (0, 1):
        w.order(s, [u.id for u in w.units(s)], ["attack", 36, 36])
    t = time.process_time()
    run(w, 20)
    assert time.process_time() - t < 6.0


def test_drawn():
    """A field drawn by hand: fair on both sides, playable, and the same after a trip through text."""
    f = F.blank(64, "ash")
    b = F.Brush(f, 2)
    b.ground(14, 14, 11, 2)
    assert b.base(14, 14) and not b.base(16, 14)
    assert f.problems()[0] == "start 2 can't be reached"             # (it's on a cliff, with no way down)
    b.road([(14, 14), (20, 32), (32, 32)], 2.5)
    assert f.problems() == []
    b.bar(44, 22, 4, "pool")
    assert b.deposit(30, 44, "vent") and not b.deposit(31, 44, "ore")
    assert b.base(46, 14, False, 6, rich=True) and len(f.sites) == 4
    n = f.n
    assert all(f.h[y][x] == f.h[n - 1 - y][n - 1 - x] for y in range(n) for x in range(n))
    assert all(f.wall[y][x] == f.wall[n - 1 - y][n - 1 - x] for y in range(n) for x in range(n))
    assert F.parse(json.loads(json.dumps(f.to_dict()))).text() == f.text()
    assert b.lift(46, 14) and len(f.sites) == 2 and not b.lift(46, 14)
    w = W.World(f, [dict(people="compact"), dict(people="skarn", ai="easy")])
    for _ in range(100):
        w.step()
    assert w.sides[1].tally["ore"] >= 0 and not w.over
    four = F.Brush(F.blank(80, "rust"), 4)
    assert four.base(14, 14) and len(four.f.starts) == 4 and four.f.players == 4
    with pytest.raises(ValueError):
        F.Brush(f, 3)
    with pytest.raises(ValueError):
        b.bar(20, 20, 2, "custard")


def test_changed_kinds():
    """A game's own changes to what there is, and back again."""
    was = {k: dict(v) for k, v in W.KINDS.items()}
    try:
        adjust({"trooper": {"hp": 99, "dmg": 20, "title": "Guard"}, "depot": {"ore": 60}})
        t, gun = UNITS["trooper"], was["trooper"]["weapon"]
        assert (t["hp"], t["weapon"]["dmg"], t["title"]) == (99, 20, "Guard")
        assert t["weapon"]["range"] == gun["range"] and BUILDINGS["depot"]["ore"] == 60
        adjust({"rigger": {"speed": 4}})
        assert UNITS["trooper"] == was["trooper"] and UNITS["rigger"]["speed"] == 4
        for bad in ({"depot": {"dmg": 3}}, {"cow": {}}, {"rigger": {"hp": 0}}, {"rigger": {"unit": 0}},
                    {"depot": {"speed": 2}}, {"rigger": {"title": " "}}):
            assert wrong(bad)
            with pytest.raises(ValueError):
                adjust(bad)
        assert UNITS["rigger"]["speed"] == 4                        # (what's wrong changes nothing)
    finally:
        adjust()
    assert W.KINDS == was


def test_story_of_several():
    """A story's step for when a whole team's gone, not just one of it."""
    w = W.World(F.blank(56), [dict(people="compact", team=0), dict(people="compact", team=0),
                              dict(people="skarn", team=1)], bases=False, last=False,
                story=[dict(when={"lost": [0, 1]}, do=[["win", 1]])])
    a, b = w.add(0, "trooper", 20, 20), w.add(1, "trooper", 24, 20)
    for _ in range(12):
        w.step()
    del w.things[a.id]
    for _ in range(12):
        w.step()
    assert not w.over
    del w.things[b.id]
    for _ in range(12):
        w.step()
    assert w.over and w.won == 1
