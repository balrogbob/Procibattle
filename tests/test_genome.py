"""Genome Corp's machines: found, flown, leapt with, shot to pieces, and whole again a day later."""
import math

import pytest

from procibattle import barrage, genome, mechs
from procibattle import deepspace as ds
from procibattle import universe as U
from procibattle.outland import Outland
from test_machines import clear, face, go, land, seat


def ours(kind):
    u, _, w = land()
    clear(w)
    return u, w, seat(w, kind, "genome")


def test_there_is_one_and_it_can_be_found():
    kinds = set()
    for seed in range(1, 9):
        u = U.Universe(seed)
        kind, system, body, way = u.vault_at()
        assert u.vault_at() == (kind, system, body, way) and "giant" not in u.systems[system].bodies[body]["kind"]
        kinds.add(kind)
    assert len(kinds) > 1
    for i in range(genome.CLUES):
        assert u.vault_clue() == u.vault_lines()[i]
    assert u.vault_clue() == "" and u.systems[system].name in u.vault_lines()[1]
    v = u.you.more["vault"]
    v[0] = "heavy"
    w = Outland(u, body, way, system=system)
    w.step(1 / 30)
    if ds.size(ds.sub(u.vault_at()[3], way)) > 1e-6:  # (it was under the sea: there's dry land near)
        w.go_to(u.vault_at()[3])
        w.step(1 / 30)
    s = next(s for s in w.sites.values() if s.kind == "vault")
    m = next(m for m in w.mobs.values() if m.look.get("vault"))
    assert m.look["who"] == "genome" and sum(o.kind == "warden" for o in w.mobs.values()) == 6
    for o in [o for o in w.mobs.values() if o.kind == "warden"]:
        del w.mobs[o.id]
    w.p, w.up = m.p, ds.unit(m.p)
    t = next(t for t in w._mechs_near() if t.more["mob"] == m.id)
    assert w._use_mech(t) == "mech" and w.mech["who"] == "genome" and not w.mech["stolen"]
    assert u.vault_at() is None and not u.vault_lines() and s.key in w.sites
    v2 = U.Universe.from_dict(u.to_dict())
    assert v2.vault_at() is None and v2.mechs[0]["who"] == "genome"
    q = U.Universe(3)
    q.you.more["genome"] = {"on": False}
    assert q.vault_at() is None


def test_nobody_deals_in_them():
    u, w, q = ours("heavy")
    p = next(p for p in u.places.values() if u.mechs_for_sale(p))
    assert all(who != "genome" for _, who, _ in u.mechs_for_sale(p)) and u.sell_mech(q, p) == 0 and q in u.mechs
    q["health"] = 0.5
    assert u.mend_mech(q) == 0 and q["health"] == 0.5
    with pytest.raises(ValueError):
        mechs.spec("tank", "genome")
    assert mechs.fits("light", "genome", "shoulder.l") and "naval lance" in mechs.fits("heavy", "genome", "hand.l")


def test_the_light_one_flies_for_as_long_as_you_like():
    u, w, q = ours("light")
    go(w, 40, jump=True)
    high = ds.size(w.p) - w.R - w.high(w.up)
    assert high > 300 and w.flying
    go(w, 120)
    assert abs(ds.size(w.p) - w.R - w.high(w.up) - high) < 250 and w.flying  # (the ground's not flat)
    a = w.p
    go(w, 20, move=(0, 1), run=True)
    assert math.dist(a, w.p) > 2000
    w.pitch = -1.0
    go(w, 90, move=(0, 1))
    assert w.on and not w.flying and q["health"] == 1.0


def test_the_heavy_one_leaps():
    u, w, q = ours("heavy")
    a, top = w.p, 0.0
    for _ in range(12):
        go(w, 0.5, jump=True, move=(0, 1))
        top = max(top, ds.size(w.p) - w.R - w.high(w.up))
    assert 60 < top < genome.LEAP * 1.3 and w.capacitor < 0.3
    go(w, 12)
    assert w.on and q["health"] == 1.0 and 60 < math.dist(a, w.p) < 700
    go(w, 31)
    assert w.capacitor == 1.0


def test_it_comes_apart_and_grows_back():
    u, w, q = ours("heavy")
    w.hurt(3000, "a shell")
    assert q["health"] == 1.0 and 0.3 < q["guard"] < 0.6  # its shields
    while q["health"] > 0.45:
        w.hurt(1000, "a shell")
    assert q["lost"] == ["arm.l", "head"] and w.mech is q
    n = len(u.mechs)
    w.hurt(1e6, "a shell")
    assert w.mech is None and len(u.mechs) == n and q["health"] == 0 and "leg.l" in q["lost"]
    m = next(m for m in w.mobs.values() if m.look.get("own") == q["id"])
    assert m.mode == "down" and not w.climb(q)
    assert any("whole again in 24" in t.name for t in w._mechs_near())
    u.step(ds.DAY * 0.6)
    assert q["health"] == 0
    u.step(ds.DAY * 0.45)
    assert q["health"] == 1.0 and not q["lost"]
    w._mechs_about()
    assert w.climb(q)


def test_nobody_in_it():
    """One you've left standing is shot at: it's the same."""
    u, w, q = ours("light")
    w.get_off()
    m = next(m for m in w.mobs.values() if m.look.get("own") == q["id"])
    w.strike(m, m.most * 0.6)
    assert q["lost"] == ["mount.l", "arm.l"]
    w.strike(m, 1e9)
    assert q in u.mechs and q["health"] == 0 and genome.back_in(u, q) == ds.DAY


def test_once_a_day():
    u, w, q = ours("heavy")
    foe = w.add_mech("heavy", "reavers", w.put_flat(w.up, 0.0, 120.0), empty=True)
    for _ in range(3):  # (it takes a while to turn round)
        face(w, ds.add(foe.p, ds.unit(foe.p), 5.0))
        go(w, 1.5)
    face(w, ds.add(foe.p, ds.unit(foe.p), 5.0))
    ev = go(w, 1.0, dig=True)
    assert w.gun > 0.3 and not any(e[0] == "beam" for e in ev)
    go(w, 1.0)
    assert w.gun == 0  # let go of
    ev = go(w, 3.0, dig=True)
    assert any(e[0] == "beam" and e[3] == "great beam" for e in ev) and foe.mode == "down"
    assert genome.gun_in(u, q) > ds.DAY * 0.9
    assert not any(e[0] == "beam" and e[3] == "great beam" for e in go(w, 4.0, dig=True))


def test_a_ship_out_of_the_sky():
    from procibattle import skirmish
    u, w, q = ours("heavy")
    sc = skirmish.Scene(u)
    b = sc.space.bodies[w.body + 1]
    sc.docked = None
    sc.ship.at, sc.ship.landed = b.above(b.outside(ds.unit(ds.add(w.up, w.ahead, 0.4))), 2.0e5), False
    sc.ship.sense()
    at = b.above(b.outside(ds.unit(ds.add(w.up, w.right(), 0.002))), 6.0e4)
    m = sc._mover("dreadnought", "reavers", at, (0.0, 0.0, 1.0), "Something big")
    way = ds.unit(ds.sub(barrage.where(sc, w, m.ship.at), w.p))
    assert barrage.skyward(sc, w, w.p, ds.unit(ds.add(way, w.right(), 0.04)), kills=False) is None
    assert barrage.skyward(sc, w, w.p, way) is m and m.hull <= 0
