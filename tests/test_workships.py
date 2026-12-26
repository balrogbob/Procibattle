"""Ships that work for a living (procibattle.workships): who has what, docks, what's rebuilt, clamps and the police."""
import pytest

from procibattle import colossus, deepspace as ds, drones, fleets, skirmish, universe, workships as W
from procibattle.universe import SHIPS


def space(kind="fighter", *others, seed=5):
    u = universe.Universe(seed)
    c = u._craft(kind, "league", "Mine")
    u.you.ship, u.you.place = c.id, ""
    more = [u._craft(k, "league", f"Other {i}", order="follow") for i, k in enumerate(others)]
    b = u.systems[u.you.system].bodies[0]
    sc = skirmish.Scene(u)
    sc.enter(u.you.system, at=ds.add(b["at"], (0.0, 9.0e7, 0.0)))
    sc.trouble = 1e9
    return u, sc, c, more


def fly(sc, s, until=None):
    for _ in range(int(s * 20)):
        sc.step(0.05)
        if until and until():
            return True
    return False


def at(sc, far):
    return sc.space.move(sc.ship.at, ds.qturn(sc.ship.q, far))


def hulk(sc, kind, far=(0.0, 0.0, 300.0)):
    h = drones.Hulk(sc.next, at(sc, far), sc.ship.vel, kind, "engine", 7, drones.SALVAGE[ds.spec_of(kind)["size"]])
    sc.next += 1
    sc.hulks.append(h)
    return h


def police(u, sc, held="", far=(0.0, 0.0, 2500.0)):
    s = u.system
    a = next((a for a in u.agents.values() if a.job == "police" and a.system == s.id), None)
    a = a or u._new("police", s.owner or "league", [W.POCKET], s.places[0], plan={"home": s.id})
    a.plan["held"] = held
    m = sc._mover(W.POCKET, a.faction, at(sc, far), sc.ship.ahead, a.name, agent=a.id, mode="park")
    m.goal = m.ship.at
    sc._rack_up(m, a)
    u.live.add(a.id)
    return m, a


def test_every_people_has_its_own():
    for f, (m, h, s) in W.WORKS.items():
        assert m in W.MINERS and h in W.FREIGHT and s in W.SALVAGERS, f
        assert W.kind_of(f, "mine") == m
    assert {ds.spec_of(w[0])["size"] for w in W.WORKS.values()} == {"S", "M", "L", "XL"}
    for k in W.ALL:
        assert k in ds.CLASSES and k in SHIPS and k not in list(ds.CLASSES) and k not in list(SHIPS), k
    for some in (W.MINERS, W.FREIGHT, W.SALVAGERS):
        assert [ds.spec_of(k)["size"] for k in some] == ["S", "M", "L", "XL"]
        assert [SHIPS[k][0] for k in some] == sorted(SHIPS[k][0] for k in some)


def test_they_are_about():
    u = universe.Universe(3)
    u.step(400)
    jobs = {}
    for a in u.agents.values():
        jobs.setdefault(a.job, set()).add(a.kind)
        if a.job in ("mine", "trade") and a.faction in W.WORKS:
            assert ds.spec_of(a.kind)["size"] != "S" or len(a.wing) == W.CONVOY or a.kind == "courier"
    owned = [s for s in u.systems if s.owner in W.WORKS]
    assert all(any(a.job == "police" and a.plan["home"] == s.id for a in u.agents.values()) for s in owned)
    assert len(jobs["mine"]) >= 3 and len(jobs["trade"]) >= 3
    assert universe.Universe.from_dict(u.to_dict()).to_dict()["agents"] == u.to_dict()["agents"]


def test_yards_sell_their_own():
    u = universe.Universe(3)
    for p in u.places.values():
        if p.kind == "yard" and p.owner in universe.PEOPLES:
            u.you.likes[p.owner] = 0.9
            sold = [k for k, _ in u.for_sale(p)]
            assert set(W.WORKS[p.owner]) <= set(sold) and W.POCKET in sold
            assert len(sold) == len(set(sold))


def test_lost_warships_come_back():
    u = universe.Universe(3)
    s = next(s for s in u.systems if s.owner == "league")
    a = u._new("patrol", "league", ["corvette", "fighter"], s.places[0], plan={"home": s.id})
    u.lost(a, "reavers")
    assert [e[1] for e in u._wrecks("league")] == ["corvette", "fighter"]
    for _ in range(400):
        u.step(10)
        back = [a for a in u.agents.values() if a.plan.get("worn") and a.faction == "league"]  # (others lose some too)
        if back:
            break
    assert back and back[0].kind in ("corvette", "fighter") and back[0].job == "patrol" and back[0].faction == "league"


def test_what_a_dock_takes():
    assert W.fits_dock("salvager", "frigate") is (ds.spec_of("frigate")["size"] in "SM" and
                                                  ds.spec_of("frigate")["long"] <= 1.25 *
                                                  ds.spec_of("salvager")["long"])
    assert W.fits_dock("wrecker", "fighter") and not W.fits_dock("wrecker", "freighter")
    assert W.fits_dock("reclaimer", "cruiser") and not W.fits_dock("freighter", "fighter")
    u, sc, c, _ = space("salvager")
    h = hulk(sc, "fighter", (0.0, 0.0, 3000.0))
    assert sc.salvage() is h and sc.may_take(h) == "Closer" and not sc.take_in(h)
    h.at = at(sc, (0.0, 0.0, 200.0))
    assert not sc.may_take(h) and sc.take_in(h) and h not in sc.hulks
    assert c.dock["kind"] == "fighter" and c.dock["style"] == "engine" and sc.salvage() is None


def test_cut_up():
    u, sc, c, _ = space("salvager")
    u.dock_take(c, "corvette", "league")
    assert u.dock_work(c, "scrap") == "" and u.dock_work(c, "scrap")
    long = u.dock_time(c)
    u.step(long + 20)
    assert not c.dock and c.load == pytest.approx(W.TONNES["M"], abs=0.5)
    assert c.cargo["scrap"] > c.cargo["parts"] > c.cargo["circuits"] > 0
    with pytest.raises(ValueError):
        u.dock_work(c, "paint")


def test_rebuilt():
    u, sc, c, _ = space("salvager")
    u.dock_take(c, "fighter", "grown", 12)
    assert u.dock_lacks(c) and u.dock_work(c, "rebuild")
    c.cargo.update({g: n + 1 for g, n in u.dock_needs(c).items()})
    assert not u.dock_lacks(c) and u.dock_work(c, "rebuild") == ""
    assert fly(sc, u.dock_time(c) + 12, lambda: not c.dock)
    fly(sc, 1.5)
    o = u.you.ships[-1]
    new = universe.Craft(0, "fighter", "grown", "New", 0)
    assert (o.kind, o.style, o.paint, o.worn) == ("fighter", "grown", 12, W.REBUILT)
    for k in ("hull", "shield", "fast", "stride", "agile"):
        assert o.spec()[k] == pytest.approx(new.spec()[k] * 0.8)
    assert o.hurts == pytest.approx(new.hurts * 0.8) and o.room == new.room * 0.8 and o.worth() < new.worth()
    assert any(m.craft == o.id for m in sc.movers.values()) and any(e[0] == "raised" for e in sc.events)
    v = universe.Universe.from_dict(u.to_dict())
    assert v.craft(o.id).worn == 0.8


def test_an_empty_one_is_made_whole():
    u, sc, c, _ = space("salvager")
    m = sc._empty("interceptor", "reavers", at(sc, (0.0, 0.0, 200.0)), 0.3)
    assert sc.salvage() is m and sc.take_in(m) and c.dock["whole"] and m.id not in sc.movers
    c.cargo.update({g: n for g, n in u.dock_needs(c).items()})
    u.dock_work(c, "rebuild")
    u.step(u.dock_time(c) + 10)
    assert u.you.ships[-1].worn == 1.0 and u.you.ships[-1].kind == "interceptor"


def test_one_of_yours_salvages():
    u, sc, _, (c,) = space("corvette", "salvager")
    assert not u.can(u.ship, "salvage") and sc.command("salvage", c) == [c]
    hulk(sc, "fighter", (1500.0, 0.0, 2500.0))
    assert fly(sc, 120, lambda: c.dock)
    assert c.dock["work"] == "scrap"  # (she'd nothing to rebuild it with)


def test_only_salvagers_have_their_drones():
    u = universe.Universe(3)
    u.you.money, c = 1e8, u.ship
    c.drones.clear()
    c.kind = "freighter"
    assert c.bays and not u.buy_drone(W.DRONE)
    c.kind = "salvager"
    assert u.buy_drone(W.DRONE) and c.flights == {"salvage drone:scrap": 1}
    assert drones.CUTS[W.DRONE] == max(drones.CUTS.values())


def test_clamps():
    u, sc, c, (a, b) = space(W.POCKET, "fighter", "corvette")
    assert u.hangar(c) == (0, 4) and u.fits(a, c) and not u.fits(b, c)
    assert u.stow(a, c)
    sc._follow()
    places = [colossus.hold_of(W.POCKET, i)[0] for i in range(4)]
    assert len(set(places)) == 4 and sorted(p[0] for p in places)[:2] == [-14.0, -14.0]


def test_others_launch_from_theirs():
    u, sc, _, _ = space("destroyer")
    m = sc._mover(W.POCKET, "reavers", at(sc, (0.0, 0.0, 6000.0)), sc.ship.ahead, "Raid")
    fly(sc, 6)
    mine = [f for f in sc.movers.values() if f.berth >= 0]
    assert len(mine) == 4 and m.rack == [None] * 4 and all(f.side == "reavers" and f.lead == m.id for f in mine)


def test_the_law():
    u, sc, _, _ = space("destroyer")
    m, a = police(u, sc)
    f = a.faction
    u.you.likes[f] = 0.0
    assert m.law and [bool(e) for e in m.rack] == [True, True, True, False] and not sc._foe(m)
    u.crime(f, 5000)
    assert u.wanted(f) and u.fine(f) == 5000 and sc._foe(m)
    fly(sc, 6)
    assert m.mode == "fight" and m.quarry == 0 and sum(o.law for o in sc.movers.values()) == 4
    assert not m.rack[W.CELL]
    u.you.money = 6000
    assert sc.settle(f) and u.you.money == 1000 and not u.wanted(f) and not sc._foe(m)
    u.crime(f)
    u.step(W.WANTED + 5)
    assert not u.wanted(f)


def test_got_one():
    u, sc, _, _ = space("destroyer")
    m, a = police(u, sc)
    for i in range(12):
        e = sc._mover("fighter", "reavers", at(sc, (0.0, 0.0, 5000.0)), sc.ship.ahead, "Rat")
        sc._dies(e, a.faction)
        if m.rack[W.CELL]:
            break
        sc.hulks.clear()
    assert m.rack[W.CELL][0] == "fighter" and a.plan["held"] == "fighter" and not sc.hulks
    assert any(e[0] == "caught" for e in sc.events) and sc.police() is m
    e = sc._mover("fighter", "reavers", at(sc, (0.0, 0.0, 5000.0)), sc.ship.ahead, "Rat")
    sc._dies(e, a.faction)
    assert sc.hulks  # (there's only room for one)
    sc._dies(m, "reavers")
    assert any(o.empty and o.kind == "fighter" for o in sc.movers.values())


def test_a_bribe():
    u, sc, c, _ = space("destroyer")
    m, a = police(u, sc, "bomber")
    f = a.faction
    u.you.likes[f] = 0.2
    price = sc.bribe_price(m)
    assert 0.1 < price / SHIPS["bomber"][1] < 0.35
    u.you.money = price - 1
    assert sc.bribe(m) is None
    u.you.money = price * 3
    assert sc.bribe_chance(m, 1.5) > sc.bribe_chance(m) > sc.bribe_chance(m, 0.6)
    sc.rng.random = lambda: 0.0
    got = sc.bribe(m)
    assert got.kind == "bomber" and got.style == "patched" and got.hull < 0.5 and u.you.money == price * 2
    assert m.rack[W.CELL] is None and sc.police() is None and sc.bribe(m) is None
    assert any(o.craft == got.id for o in sc.movers.values())
    m.rack[W.CELL] = ("fighter", "patched", 1)
    was = u.regard(f)
    sc.rng.random = lambda: 0.999
    assert sc.bribe(m) == "" and u.wanted(f) and u.regard(f) < was and sc._foe(m) and m.rack[W.CELL]


def test_murder_is_a_crime():
    u, sc, _, _ = space("destroyer")
    u.shot("league", "freighter")
    assert u.wanted("league") and u.fine("league") == W.FINES["M"]
    u.shot("reavers", "fighter")
    assert not u.wanted("reavers")


def test_miners_dig():
    assert W.digs("strip miner") == W.digs("miner") == 5.0 and W.digs("fighter") == 1.0
    assert "salvage" in fleets.TASKS


@pytest.mark.parametrize("kind", W.ALL)
def test_how_they_look(kind):
    from procibattle.hifi import habitat, hulls
    for style in ("league", "aumbrel", "grown", "cut", "engine", "patched"):
        s = hulls.make(kind, style, 0, 0.3)
        p = s.body.arrays()["pos"]
        long = ds.spec_of(kind)["long"]
        assert 0.8 * long < p[:, 2].max() - p[:, 2].min() < 1.25 * long and abs(p).max() < long, style
        assert s.engines and s.docks and s.lofts and len(s.turrets) >= SHIPS[kind][3]
        assert bool(s.guns) == bool(SHIPS[kind][2])  # (one on either side counts once)
        assert ("gear" in s.parts) == ds.spec_of(kind)["lands"]
    assert habitat.aboard(hulls.make(kind, "league", 0, 0.3)).rooms
