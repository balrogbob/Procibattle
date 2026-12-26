"""Marines, boarding pods, and stations that are fought."""
import json
import random

import pytest

from procibattle import boarding as B, crew, deepspace as ds, universe as U
from test_fleets import fly, foe, of, space


def marines(c, n, level=1, start=500):
    c.crew += [crew.Hand(start + i, f"M{i}", "marine", level) for i in range(n)]


def ready(kind="frigate", n=20, level=1, side="reavers"):
    """(universe, scene, a ship beside you whose shields and engines are out)."""
    u, sc, _ = space(flown="frigate")
    marines(u.ship, n, level)
    e = foe(sc, kind, (0, 0, 1500.0))
    e.think, e.wait, e.turrets, e.mode, e.missiles, e.drones, e.sent = 1e9, 1e9, 1e9, "park", 0, 0, 99
    sc.target = e.id
    sc.low = True
    return u, sc, e


def test_first_her_shields_then_her_engines():
    u, sc, e = ready()
    assert sc.boardable(e) == "Her shields are up" and sc.board() is None
    sc.hurt(e, e.shield)
    assert sc.boardable(e) == "Her engines are running" and e.hull == e.spec["hull"]
    sc.hurt(e, e.spec["hull"] * 0.31)
    assert e.out == B.DARK and e.hull > 0.8 * e.spec["hull"] and ("engines", e.id, "R") in sc.events
    assert sc.boardable(e) == "" and sc._spared(e)
    fly(sc, 20)
    assert e.shield == 0.0                                    # (it's dark in there)
    e.ship.at = sc.space.move(sc.ship.at, (0, 0, 9000.0))
    fly(sc, 60)
    assert not e.out and e.shield > 0 and sc.boardable(e) == "Her shields are up"
    u.ship.crew.clear()
    assert sc.boardable(e) == "You've no marines"
    assert sc.boardable(foe(sc, "fighter")) is None


def test_not_aimed_the_hull_goes_first():
    u, sc, e = ready()
    sc.low = False
    sc.hurt(e, e.shield)
    sc.hurt(e, e.spec["hull"] * 0.4)
    assert not e.out and e.hull < 0.61 * e.spec["hull"]


def open_up(sc, e, hull=0.3):
    sc.hurt(e, e.shield)
    sc.hurt(e, e.spec["hull"] * 0.31)
    e.hull = e.spec["hull"] * hull


def test_a_ship_is_taken():
    u, sc, e = ready(n=30, level=3)
    open_up(sc, e)
    r = sc.board()
    assert r and len(r.pods) == 3 and 13 <= len(r.foes) <= 24 and sc.boardable(e) == "They're at it already"
    n, t, e_id = r.was[1], u.time, e.id
    out = fly(sc, 30, lambda: r.state == "breach")
    assert r.state == "breach" and 15 < r.left < 30
    sc.hurt(e, 1e9)                                           # (yours hold back, with your people in her)
    assert e.id in sc.movers and e.shield == 0
    out += fly(sc, 300, lambda: sc.raid is None)
    c = u.you.ships[-1]
    left = sum(h.job == "marine" for h in u.ship.crew)
    assert c.kind == "frigate" and c.prize and c in u.followers() and of(sc, c)
    assert u.time - t > (n + 30 - left) * B.ROUND * 0.9       # somebody every three seconds
    said = [e[2] for e in out if e[0] == "say"]
    assert any("Pods away" in s for s in said) and "She's ours, Captain" in said[-1] and len(said) >= 5
    din = [e[2] for e in out if e[0] == "din" and e[1] == e_id]
    assert din.count("shots") > din.count("blast") > 0        # (and it's heard, through her hull)
    assert any(h.xp > 25 for h in u.ship.crew if h.job == "marine")


def test_some_get_a_call_out():
    """A quarter of those who are killed are heard first; then they're dead, and stay so."""
    cries = dead = 0
    for seed in range(12):
        u, sc, e = ready(n=12)
        open_up(sc, e)
        sc.rng = random.Random(seed)
        sc.board()
        out = fly(sc, 260, lambda: sc.raid is None)
        for i, o in enumerate(out):
            if o[0] == "cry":
                cries += 1
                assert out[i - 1][:2] == ("say", o[1]) and out[i + 1][:2] == ("killed", o[1])
            if o[0] == "killed":
                dead += 1
                assert not any(h.name == o[1] for h in u.ship.crew)
        if not u.ship.crew and out[-1][0] == "raid":
            assert "The marines are gone" in out[-2][2]
    assert dead > 60 and 0.13 < cries / dead < 0.38


def test_too_few():
    u, sc, e = ready(n=4)
    open_up(sc, e)
    sc.board()
    out = fly(sc, 200, lambda: sc.raid is None)
    assert ("raid", "lost", e.id) in out and e.id in sc.movers and not u.ship.crew
    assert any("The marines are gone" in e[2] for e in out if e[0] == "say")


def test_the_shields_come_back_too_soon():
    u, sc, e = ready()
    open_up(sc, e)
    r = sc.board()
    e.out, e.shield = 0.0, e.spec["shield"]
    out = fly(sc, 30, lambda: sc.raid is None)
    assert r.state == "away" and ("raid", "back", e.id) in out and len(u.ship.crew) == 20


def test_the_odds():
    """Level for level and head for head it's even, but for being at home."""
    u, sc, _ = space(flown="frigate")

    def won(a, la, b, lb):
        n = 0
        for i in range(200):
            sc.rng = random.Random(i)
            c = U.Craft(1, "cruiser", "league", "X", 0)
            marines(c, a, la)
            r = B.Raid(0, "", [[c, h, h.level] for h in c.crew], [lb] * b, "")
            while r.men and r.foes:
                sc._falls(r)
            n += not r.foes
        return n / 200

    assert won(10, 1, 10, 1) < 0.35 and 0.12 < won(100, 1, 100, 1) < 0.5
    assert won(5, 5, 20, 1) > 0.5 and won(20, 1, 5, 5) < 0.25


def test_a_station_shoots_back_and_is_taken():
    u, sc, _ = space(flown="cruiser")
    p = min((p for p in u.spots() if p.dock and p.kind != "citadel"), key=lambda p: B.GARRISON[p.kind])
    old, looks = p.owner, p.looks
    sc.ship.at = sc.space.move(p.at, (0.0, 0.0, 6000.0))
    sc.near = [p]
    marines(u.ship, 110, 4)
    m = sc.besiege(p)
    assert m and sc.target == m.id and not sc._foe(m) and sc.besiege(p) is m
    fly(sc, 1)
    sc.hurt(m, 10.0)
    fly(sc, 9)
    sc.hurt(m, 10.0)
    assert sc._foe(m) and u.you.likes[old] < -0.2
    out = fly(sc, 12)
    assert any(e[0] in ("shield", "hull") for e in out)
    sc.low = True  # (to be taken, not blown up)
    sc.hurt(m, 1e12)
    assert m.hull > 0 and sc.boardable(m).startswith("Get within")
    sc.ship.at = sc.space.move(p.at, (0.0, 0.0, 2500.0))
    m.turrets = 1e9
    fly(sc, 0.2)
    m.shield = 0.0
    assert sc.board()
    out = fly(sc, 500, lambda: p.owner == "you")
    assert p.owner == "you" and ("seized", p.name, p.id) in out and p.looks == looks and not sc.raid
    assert m.id not in sc.movers and not u.hostile("you", "you") and u.standing("you") == "in charge"
    assert sc.ask(p) and u.board(p) == []
    money, g = u.you.money, next(g for g, n in p.stock.items() if n > 5)
    assert u.take_on(p, g, 3)[0] == 3 and u.hand_over(p, g, 3)[0] == 3 and u.you.money == money
    u.step(300)
    u2 = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert u2.places[p.id].owner == "you" and u2.places[p.id].looks == looks


def test_traders_pay_you_dues():
    u = U.Universe(3)
    ps = [p for p in u.places.values() if p.dock and p.market]
    for p in ps:
        u.seize(p)
    money = u.you.money
    for _ in range(200):
        u.step(5)
    assert u.you.money > money and u.you.tally["dues"] > 0


def test_pointing_at_one():
    u, sc, _ = space(flown="fighter")
    p = next(p for p in u.spots() if p.dock)
    sc.near = [p]
    sc.ship.at = sc.space.move(p.at, ds.mul(sc.ship.ahead, -9000.0))
    assert sc.station_ahead() is p
    p.owner = "you"
    assert sc.station_ahead() is None and sc.besiege(p) is None


@pytest.mark.parametrize("kind", sorted(B.GARRISON))
def test_every_station_can_be_fought(kind):
    s = ds.spec_of(kind)
    assert s["hull"] > 0 and s["size"] in ("L", "XL", "XXL")
