"""A colossus made into a base: procibattle.strongholds."""
import json
import math

import pytest

from procibattle import deepspace as ds
from procibattle import mechs, outland, strongholds as H, universe
from procibattle.hifi import giants, habitat

STYLES = ("league", "patched", "aumbrel", "grown", "cut", "engine")


def _stand(style="league", seed=5, supplies=True):
    """(universe, land, the colossus you're in), out in the country."""
    u = universe.Universe(seed)
    s = u.system
    i = next(i for i, b in enumerate(s.bodies) if "giant" not in b["kind"])
    land = outland.Outland(u, i)
    way = tuple(map(float, land.ground.dry(land.up))) if land.sea else land.up
    for n in range(60):  # clear of everybody
        d = land.put_flat(way, math.cos(n * 2.4) * 400 * (1 + n), math.sin(n * 2.4) * 400 * (1 + n))
        if (not land.sea or land.high(d) > 6) and all(math.dist(p.way, d) * land.R > 900 for p in land.towns):
            break
    land.go_to(d)
    q = u.set_foot(u._craft("colossus", style, "Old Oak"))
    q["at"] = [land.system, land.body, *land.up]
    land.sites.clear()
    land.set_down_mech(q)
    if supplies:
        u.ship.cargo.update({g: float(n) for g, n in H.COST.items()})
    return u, land, q


def _into(land, q):
    land.mech = q
    land.vel = (0.0, 0.0, 0.0)


def _founded(style="league", seed=5):
    u, land, q = _stand(style, seed)
    _into(land, q)
    p = land.settle_giant()
    assert p is not None, land.may_settle()
    u._strongholds_step(H.RAISING + 1)
    land.layout(p)
    return u, land, p


def test_what_it_takes():
    """A colossus, and supplies out of any of your ships' holds; and not on top of a town."""
    u, land, q = _stand(supplies=False)
    assert "takes a colossus" in land.may_settle()
    _into(land, q)
    assert "Short of" in land.may_settle() and land.settle_giant() is None
    u.ship.cargo["construction"] = 30.0
    other = u._craft("freighter", "league", "Second")
    other.cargo.update(construction=30.0, manufacture=20.0)
    assert land.may_settle() == ""
    p = land.settle_giant()
    assert p.owner == "you" and p.kind == "town" and p.built == 0.0 and q not in u.mechs and land.mech is None
    assert "construction" not in u.ship.cargo or u.ship.cargo["construction"] == 0
    assert other.cargo["construction"] == pytest.approx(20) and other.cargo["manufacture"] == pytest.approx(0)
    assert any(e[0] == "stronghold" for e in land.take()) and "Too near" in (_into(land, dict(q)) or land.may_settle())


def test_from_a_wreck():
    """One that gave way lies there until something's made of it, over a save too."""
    u, land, q = _stand()
    u.time = q["ends"] + 1.0
    land._mechs_about()
    assert q not in u.mechs and len(u.fallen) == 1
    for _ in range(40):
        land.step(30.0 / 40)
    m = next(m for m in land.mobs.values() if m.look.get("fallen"))
    m.down = 4000.0
    land.step(0.05)
    assert m.id in land.mobs
    v = universe.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    again = outland.Outland(v, land.body, land.up)
    again.sites.clear()
    again.step(0.05)
    assert any(m.look.get("fallen") for m in again.mobs.values())
    again.sites.clear()
    assert again.may_settle() == ""
    p = again.settle_giant()
    assert p.has["frame"] == "league" and not v.fallen and not any(m.look.get("fallen") for m in again.mobs.values())


def test_it_gives_way_with_you_in_it():
    """Being thrown out of it isn't the end of it either."""
    u, land, q = _stand()
    _into(land, q)
    land._lose_mech("its own weight")
    assert len(u.fallen) == 1 and land.fallen_near() is not None and land.may_settle() == ""


def test_going_up():
    """There's the giant and its power at first; then docks, shops and works, with people about."""
    u, land, q = _stand()
    _into(land, q)
    p = land.settle_giant()
    first = [b.kind for b in land.layout(p).places]
    assert "giant" in first and "shop" not in first and not any(k.startswith("pad") for k in first)
    assert "aren't up" in u.may_make_there(p, "tank")
    land.step(0.05)
    u.step(H.RAISING + 30.0)
    assert p.built == 1.0
    for _ in range(40):
        land.step(0.05)
    kinds = [b.kind for b in land.layout(p).places]
    assert kinds.count("pad dock") == 1 and kinds.count("pad") == 2 and kinds.count("shop") == 2 and "yard" in kinds
    assert any(t.kind == "door" and t.more.get("town") == p.id for t in land.things.values())
    assert max(abs(land.high(land.put_flat(p.way, *b.at)) - p.has["high"]) for b in land.layout(p).places) < 0.5


def test_works():
    """Vehicles stand outside when they're done; small ships are yours, and nothing bigger's built."""
    u, land, p = _founded()
    assert "Short of" in u.may_make_there(p, "tank")
    p.stock.update(construction=100.0, manufacture=100.0)
    assert u.make_there(p, "tank") and u.make_there(p, "builder") and u.make_there(p, "shuttle")
    assert p.stock["construction"] < 90 and len(p.slips) == 3
    assert not u.make_there(p, "destroyer")
    ships = len(u.you.ships)
    u.step(400.0)
    assert [m["kind"] for m in u.mechs] == ["tank", "builder"] and len(u.you.ships) == ships + 1
    c = u.you.ships[-1]
    assert c.kind == "shuttle" and c.place == p.id
    for m in u.mechs:
        assert m["who"] == "league" and 100 < math.dist(m["at"][2:], p.way) * land.R < 260
        spot = ds.mul(tuple(m["at"][2:]), land.R)
        for b in land.layout(p).places:
            at = ds.mul(land.put_flat(p.way, *b.at), land.R)
            assert math.dist(spot, at) > b.r * 0.6, (m["kind"], b.kind)


def test_nobody_buys_its_supplies():
    """Traders have what else it makes, and leave what it builds with."""
    u, land, p = _founded()
    p.stock.update(construction=150.0, manufacture=150.0)
    for _ in range(20):
        got = u.deal(p, 100.0, "league")
        assert got is None or got[0] not in H.COST
    u.step(1500.0)
    assert p.stock["construction"] == 150.0 and p.stock["manufacture"] == 150.0


def test_berths():
    """A ship of medium size has the dock, two small ones the pads, and the rest wait."""
    u, land, p = _founded()
    for k in ("scout", "fighter", "corvette", "courier", "shuttle"):
        c = u._craft(k, "league", k)
        c.system, c.place = p.system, p.id
    got = land.berths(p)
    assert sorted((b.kind, c.kind) for b, c in got) == [("pad", "fighter"), ("pad", "scout"), ("pad dock", "corvette")]
    assert land.free_berth(p, "S") is None and land.free_berth(p, "M") is None


def test_saved():
    """It's there when the game's opened again, on the same ground, and a save from before has none."""
    u, land, p = _founded("grown", 7)
    p.stock.update(construction=50.0, manufacture=50.0)
    u.make_there(p, "light")
    d = json.loads(json.dumps(u.to_dict()))
    v = universe.Universe.from_dict(d)
    q = v.places[p.id]
    assert H.is_one(q) and q.built == 1.0 and q.slips[0][0] == "vehicle" and v.strongholds() == [q]
    again = outland.Outland(v, land.body, land.up)
    assert again.high(q.way) == pytest.approx(land.high(p.way), abs=0.01)
    assert len(again.layout(q).places) == len(land.layout(p).places)
    assert universe.Universe(1).strongholds() == []


def test_layout():
    """Nothing stands in anything else, whoever's it was."""
    for style in STYLES:
        for seed in (0, 1):
            t = habitat.stronghold(style, seed)
            for i, a in enumerate(t.places):
                for b in t.places[i + 1:]:
                    assert math.dist(a.at, b.at) > (a.r + b.r) * 0.86, (style, a.kind, b.kind)
                assert math.hypot(*a.at) + a.r < H.FLAT + 10


def test_kneeling():
    """The giant's on the ground, and lower than it stood."""
    for style in STYLES:
        m, _ = giants.mech("colossus", style, 0.3)
        s = habitat.make("giant", style, 0, 0.3)
        lo, hi = s.body.bounds()
        assert lo[1] > -12 and 120 < s.high < m.height * 1.05
        assert max(s.size) / 2 < 110
    assert mechs.spec("colossus").tall > 150
