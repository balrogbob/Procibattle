"""The one-of-a-kind ships: how good they are, what they can do, and how they come and go."""
import json
import math

import pytest

from procibattle import crew, deepspace as ds, designing, prototypes as P, skirmish
from procibattle.skirmish import Scene
from procibattle.universe import BAYS, PEOPLES, SHIPS, Universe

FAR = 1.0 / 30


def started(kind=None, seed=3):
    """You, out in the open in one of them (or a fighter)."""
    u = Universe(seed, size=8)
    p = u.places[u.you.place]
    if kind:
        u.you.ship = u.grant(kind).id
    sc = Scene(u)
    sc.leave() if hasattr(sc, "leave") else None
    sc.docked, u.you.place, u.ship.place = None, "", ""
    sc.enter(p.system, at=ds.add(p.at, (0.0, 3.0e6, 0.0)))
    sc.trouble = 1e9
    return u, sc


def foe(sc, kind="fighter", at=(0.0, 0.0, 1500.0), **more):
    q = ds.qturn(sc.ship.q, at)
    m = sc._mover(kind, "reavers", sc.space.move(sc.ship.at, q), ds.unit(ds.mul(q, -1)), "Them", angry=True, **more)
    m.last = q
    return m


def run(sc, seconds, **hands):
    for _ in range(int(seconds / FAR)):
        sc.step(FAR, **hands)


def test_one_of_each_and_each_its_own():
    assert len(P.PROTOTYPES) == 18 * 6 + 1
    for k in ds.CLASSES:
        gifts = [P.gift(f"{k}!{f}") for f in PEOPLES]
        assert len(set(gifts)) == 6 and all(g in P.GIFTS for g in gifts), k
    names = [p["name"] for p in P.PROTOTYPES.values()]
    assert len(set(names)) == len(names)
    assert {p["gift"] for p in P.PROTOTYPES.values()} == set(P.GIFTS)
    for k in P.PROTOTYPES:  # (what lands isn't what lands already, and marines have somewhere to be)
        z = ds.CLASSES[ds.base(k)]["size"]
        assert P.gift(k) != "lands" or z not in "SM"
        assert P.gift(k) != "boarders" or z != "S"


def test_three_times_or_the_next_size_up():
    size = {k: s["size"] for k, s in ds.CLASSES.items()}
    for kind in P.PROTOTYPES:
        k, s = ds.base(kind), ds.CLASSES[kind]
        was, up = ds.CLASSES[k], P._next(size[k])
        for what in ("hull", "shield"):
            if kind != P.COLONY:
                over = sorted(ds.CLASSES[o][what] for o in size if size[o] == up)
                middle = (over[(len(over) - 1) // 2] + over[len(over) // 2]) / 2 if up else math.inf
                want = min(3 * was[what], middle)
                assert s[what] == round(max(was[what], want))
        assert SHIPS[kind][0] >= SHIPS[k][0] and SHIPS[kind][1] == 4 * SHIPS[k][1]
        assert 1.0 <= P.hurts(kind) <= 3.0
        assert ds.base(kind) == k and kind in ds.CLASSES and kind not in list(ds.CLASSES)
    assert ds.CLASSES["fighter!league"]["hull"] == 1260 and ds.CLASSES["gunship!cut"]["hull"] == 12600
    assert ds.CLASSES.get("fighter!nobody") is None and "tug!league" not in ds.CLASSES
    assert ds.CLASSES["cruiser!aumbrel"]["lands"] and not ds.CLASSES["cruiser!league"]["lands"]


def test_what_they_carry():
    u = Universe(1, size=6)
    c = u.grant("cruiser!league")
    assert u.hangar(c) == (0, 4) and c.bays >= 20 and c.name == "Small Mercies"
    f = [u.grant(k + "!league") for k in ("fighter", "scout", "bomber", "interceptor", "shuttle")]
    assert [u.stow(o, c) for o in f] == [True] * 4 + [False]
    dock = u.grant("carrier!league")
    big = [u.grant(k) for k in ("frigate!league", "destroyer!league", "hauler!league")]
    assert [u.stow(o, dock) for o in big] == [True, True, False]  # two large,
    some = [u.grant(f"{k}!{f}") for k in ("corvette", "gunship") for f in PEOPLES][:7]
    assert [u.stow(o, dock) for o in some] == [True] * 6 + [False]  # and six medium,
    assert u.hangar(dock) == (100, 100) and not u.stow(f[4], dock)
    for o in u.aboard(dock):
        u.unstow(o)
    assert P.room("carrier!league", 12)[0]["S"] == 100  # or a hundred small
    assert crew.wanted("fighter!league")["gunner"] == 1 and crew.wanted("fighter")["gunner"] == 0
    assert u.grant("fighter!grown").bays == 4 and u.grant("carrier!grown").bays == 3 * 3 * BAYS["XL"]
    v = Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert v.craft(c.id).kind == "cruiser!league" and v.exists("cruiser!league") == "you"


def test_foundries_and_hives():
    u = Universe(1, size=6)
    c, d = u.grant("freighter!combine"), u.grant("fighter!grown")
    c.cargo = dict(energy=100.0, iron=30.0, copper=30.0, nickel=30.0, rock=30.0, silica=30.0)
    takes = set(__import__("procibattle.universe", fromlist=["WORKS"]).WORKS["line_construction"][0])
    c.cargo = {g: 40.0 for g in takes}
    u.step(400)
    assert c.cargo["construction"] > 5 and c.cargo["manufacture"] > 5
    assert sum(d.drones.values()) == 4 and set(d.drones) == {"combat drone", "cargo drone"}


def test_they_come_and_go():
    u = Universe(5, size=10)
    a = u.try_out()
    assert a.job == "trial" and P.is_one(a.wing[0]) and u.exists(a.wing[0]) == a.faction
    assert "nobody else has the like" in u.news[-1][1]
    kind = a.wing[0]
    assert kind not in u.missing()
    u.step(6)
    u.lost(a, "you")
    u.step(6)
    assert not u.exists(kind) and kind not in u.missing()  # not yet
    u.time += P.AGAIN
    assert kind in u.missing()
    b = u.try_out(kind)
    b.plan["ends"] = u.time
    u.step(900)
    assert b.id not in u.agents
    out = 0
    for _ in range(40):  # and by themselves, a few at once
        u.step(120)
        n = sum(x.job == "trial" for x in u.agents.values())
        assert n <= P.OUT
        out = max(out, n)
    assert out


def test_one_for_sale_to_a_friend():
    u = Universe(5, size=10)
    found = None
    for f in PEOPLES:
        u.you.likes[f] = 1.0
    for _ in range(12):
        for p in u.places.values():
            if p.kind in ("yard", "citadel") and p.owner in PEOPLES and u.prototype_for_sale(p):
                found = p
        if found:
            break
        u.time += P.OFFER
    kind, price = u.prototype_for_sale(found)
    assert price == SHIPS[kind][1] and kind.endswith(found.owner)
    u.you.place, u.you.system, u.ship.place, u.ship.system = found.id, found.system, found.id, found.system
    u.you.money = price * 2
    c = u.buy_ship(kind)
    assert c.kind == kind and u.you.money == price and u.prototype_for_sale(found) is None
    u.you.likes[found.owner] = 0.2
    u.you.ships.remove(c)
    assert u.prototype_for_sale(found) is None


def test_taken_to_pieces_it_teaches_but_not_that():
    u = Universe(5, size=6)
    p = next(p for p in u.places.values() if p.kind == "yard")
    p.owner = "you"
    c = u.grant("corvette!league", p.id)
    lore = u.you.lore
    assert u.take_apart(c)
    u.step(1.6 * designing.SLIP["M"] + 20)
    assert u.design("corvette") and not u.design("corvette!league") and u.you.lore >= lore + 3 * designing.LEARNT["M"]


def test_the_reavers_live_in_theirs():
    u = Universe(5, size=10)
    u.step(12)
    a = u.colony()
    assert a is not None and a.job == "roam" and u.systems[a.system].owner == "" or a.system != u.you.system
    here = u.systems[a.system]
    assert u.reaving(here) > 1.5 > u.reaving(u.systems[here.gates[0]]) > 1
    was = a.system
    a.plan["till"] = 0.0
    u.step(130)
    assert a.system != was and a.system in u.systems[was].gates  # by itself, and through no gate
    u.lost(a, "you")
    u.step(6)
    assert u.colony() is None and u.reaving(here) < 0.5
    assert ds.CLASSES[P.COLONY]["long"] > 5000 and P.berths(P.COLONY)[1] > 400


def test_your_own_gifts():
    for kind, wait in (("scout!cut", 8), ("scout!league", None), ("fighter", None)):
        u, sc = started(kind if "!" in kind else None)
        assert (sc.gift_wait() is None) == (wait is None)
    u, sc = started("scout!cut")
    was, ahead = sc.ship.at, sc.ship.ahead
    assert sc.use() == "" and ds.dot(sc.space.look(was, sc.ship.at), ahead) == pytest.approx(4000, rel=0.01)
    assert "seconds" in sc.use()
    run(sc, 8.5)
    assert sc.use() == ""


def test_the_veil():
    u, sc = started("scout!aumbrel")
    m = foe(sc)
    run(sc, 2)
    assert m.quarry == 0
    assert sc.use() == "" and sc.unseen(0)
    run(sc, 4)
    assert m.quarry != 0 and sc.in_use() > 15
    sc.step(FAR, fire=True)
    sc.step(FAR)
    assert not sc.unseen(0)
    run(sc, 2)
    assert m.quarry == 0


def test_quiet_ones_get_close():
    u, sc = started("scout!engine")
    m = foe(sc, at=(0.0, 0.0, 6000.0), goal=(1.0, 1.0, 1.0))
    m.mode, m.goal = "park", ()
    run(sc, 2)
    assert m.quarry != 0
    sc.loud = 8.0
    run(sc, 2)
    assert m.quarry == 0


def test_lances_and_storms():
    u, sc = started("fighter!cut")
    m = foe(sc, "corvette", (0.0, 0.0, 2500.0))
    hull = m.hull + m.shield
    assert sc.use() == "" and m.hull + m.shield == pytest.approx(hull - P.LANCE["S"])
    u, sc = started("gunship!combine")
    assert sc.use() == "Nothing in reach" and not sc.gift_wait()
    m = foe(sc, "frigate", (0.0, 0.0, 5000.0))
    racks = u.ship.missiles
    assert sc.use() == "" and sum(b.aim == m.id for b in sc.shots) == 12 and u.ship.missiles == racks


def test_domes_silencers_and_wells():
    u, sc = started("fighter!aumbrel")
    assert sc.use() == ""
    sc.step(FAR)
    sc.hurt_you(1e6)
    assert sc.hull == 1.0 and sc.shield == 1.0
    run(sc, 10.5)
    sc.hurt_you(10)
    assert sc.shield < 1.0
    u, sc = started("interceptor!engine")
    m = foe(sc, "destroyer", (0.0, 0.0, 4000.0))
    assert sc.use() == "" and m.out > 5 and m.shield == 0
    u, sc = started("frigate!engine")
    m = foe(sc, at=(0.0, 0.0, 9000.0))
    run(sc, 0.2)
    m.ship.stride = 1e5
    run(sc, 0.2)
    assert m.id in sc.caught and not m.ship.stride


def test_arcs_leeches_and_clear_skies():
    u, sc = started("interceptor!grown")
    m = foe(sc, at=(0.0, 0.0, 900.0))
    was = m.shield
    run(sc, 0.5)
    assert m.shield < was
    u, sc = started("gunship!grown")
    sc.shield = 0.2
    sc.hurt(foe(sc, "frigate"), 1000.0)
    assert sc.shield == pytest.approx(0.2 + 500.0 / ds.CLASSES["gunship!grown"]["shield"])
    u, sc = started("gunship!engine")
    m = foe(sc, at=(0.0, 0.0, 9000.0))
    sc.shots += [skirmish.Shot((0.0, 0.0, 1500.0), (0.0, 0.0, -10.0), 9.0, 9.0, "reavers", m.id, aim=0, speed=10.0)
                 for _ in range(3)]
    run(sc, 1.5)
    assert not any(b.aim == 0 for b in sc.shots)


def test_menders_heal_each_other():
    u, sc = started("corvette!aumbrel")
    c = u.grant("corvette!league")
    c.order, c.place, c.hull = "follow", "", 0.5
    m = sc._join(c)
    sc.hull = 0.5
    run(sc, 6)
    assert sc.hull > 0.54 and m.hull / m.spec["hull"] > 0.52


def test_rams():
    u, sc = started("bomber!grown")
    m = foe(sc, "corvette", (0.0, 0.0, 60.0))
    m.ship.vel, m.mode = sc.ship.vel, "park"
    sc.ship.vel = ds.add(sc.ship.vel, sc.ship.ahead, 150.0)
    was, whole = sc.hull, m.hull + m.shield
    m.ship.at = sc.space.move(sc.ship.at, ds.mul(sc.ship.ahead, 20.0))
    m.last = sc.rel(m.ship.at)
    sc.shield = 1.0
    sc._bumps(FAR)
    assert m.hull + m.shield < whole and sc.hull == was and sc.shield == 1.0


def test_the_turret():
    u, sc = started("fighter!league")
    side = ds.qturn(sc.ship.q, (1.0, 0.0, 0.0))
    assert sc.use() == "" and sc.manned
    sc.gun = side
    sc.step(FAR, fire=True)
    assert ds.dot(ds.unit(ds.sub(sc.shots[-1].vel, sc.ship.vel)), side) > 0.99
    assert sc.use().endswith("seconds") or not sc.manned
    run(sc, 1)
    if sc.manned:
        assert sc.use() == "" and not sc.manned


def test_decoys():
    u, sc = started("interceptor!aumbrel")
    some = [foe(sc, at=(200.0 * i, 0.0, 2500.0)) for i in range(3)]
    run(sc, 2)
    assert all(m.quarry == 0 for m in some)
    assert sc.use() == ""
    ghosts = [m for m in sc.movers.values() if m.ghost]
    assert len(ghosts) == 3 and all(m.quarry in {g.id for g in ghosts} for m in some)
    sc.hurt(ghosts[0], 1.0, "reavers")
    assert ghosts[0].id not in sc.movers
    run(sc, 21)
    assert not any(m.ghost for m in sc.movers.values())


def test_jumping_without_a_gate():
    u, sc = started("scout!combine")
    c = u.grant("scout!league")
    c.order, c.place = "follow", ""
    to = sc.jumps()[-1]
    assert len(u.route(u.you.system, to)) > 2
    assert sc.use(999) == "That's too far" and sc.use(to) == ""
    assert u.you.system == to and u.ship.system == to and c.system == to and u.systems[to].seen
    sc.step(FAR)
    assert "seconds" in sc.use()


def test_theirs_use_them_too():
    u, sc = started()
    m = foe(sc, "scout!aumbrel", (0.0, 0.0, 2000.0))
    m.mode, m.quarry, m.shield = "fight", 0, 0.0
    for _ in range(600):
        sc._gifts(FAR)
        if sc.unseen(m.id):
            break
    assert sc.unseen(m.id)
    a = u.try_out("scout!combine")
    a.system = u.you.system
    m = foe(sc, "scout!combine", (0.0, 0.0, 2000.0), agent=a.id)
    m.hull *= 0.3
    was = a.system
    for _ in range(int(P.SPOOL / FAR) + 5):
        m.mode = "fight"
        sc._gifts(FAR)
    assert m.id not in sc.movers and a.system != was
    assert any(e[0] == "away" for e in sc.events)


def test_marines_in_armour():
    u, sc = started("corvette!league")
    for i in range(4):
        u.ship.crew.append(crew.Hand(100 + i, "Mar", "marine", 2))
    m = foe(sc, "gunship", (0.0, 0.0, 900.0))
    assert sc.boardable(m) == "Her shields are up"
    m.shield = 0.0
    assert sc.boardable(m) == "" and sc.board(m).men[0][2] == 4
    assert math.isfinite(sc.odds())


def test_a_wait_belongs_to_the_ship_it_was_used_in():
    u, sc = started("scout!cut")
    assert sc.use() == "" and sc.gift_wait() > 5
    u.you.ship = u.grant("bomber!cut").id
    assert sc.gift_wait() == 0
    u.you.ship = u.grant("corvette!cut").id
    assert sc.gift_wait() is None and not sc.in_use()
