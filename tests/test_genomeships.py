"""Genome Corp's ships (procibattle.genomeships): where they are, what they hold, and that they can't be lost."""
import random

import pytest

from procibattle import deepspace as ds
from procibattle import genome, genomeships as G, prototypes, skirmish, universe


def start(seed=5, kind="fighter!genome", hold="fighter"):
    u = universe.Universe(seed)
    c = u.claim(kind, G.STYLE)
    u.you.ship, u.you.place, c.place = c.id, "", ""
    o = u._craft(hold, "league", "Hand") if hold else None
    b = u.systems[u.you.system].bodies[0]
    sc = skirmish.Scene(u)
    sc.enter(u.you.system, at=ds.add(b["at"], (0.0, 9.0e7, 0.0)))
    sc.trouble = 1e9
    return u, sc, c, o


def test_kinds():
    assert len(G.KINDS) == 12 and all(k in ds.CLASSES and k in universe.SHIPS for k in G.KINDS)
    assert not set(G.KINDS) & set(ds.CLASSES.keys())  # (looked up, not listed)
    for k in G.KINDS:
        s, was = ds.CLASSES[k], ds.CLASSES[ds.base(k)]
        assert s["hull"] >= 3 * was["hull"] and s["fast"] > was["fast"] and prototypes.hurts(k) == G.HURTS
        assert genome.is_ship(k) and G.suit(k) == (ds.base(k) in ("scout", "interceptor", "fighter"))
    with pytest.raises(KeyError):
        ds.CLASSES["shuttle!genome"]


def test_two_in_each_galaxy():
    seen = set()
    for seed in range(12):
        u = universe.Universe(seed)
        got = u.strays()
        assert len(got) == 2 and got[0][0] != got[1][0] and got == universe.Universe(seed).strays()
        assert u.vault_at()[1] not in {s for _, s, *_ in got} and all(s for _, s, *_ in got)
        seen |= {k for k, *_ in got}
    assert len(seen) > 6
    u.you.more["genome"] = {"on": False}
    assert u.strays() == [] and u.genome_clue(random.Random(1)) == ""


def test_clues():
    u, r = universe.Universe(3), random.Random(2)
    told = [u.genome_clue(r) for _ in range(12)]
    assert all(told) and len(set(told)) == 12 and u.genome_clue(r) == "" and u.vault_known() == 4
    assert [len(u.stray_lines(i)) for i in (0, 1)] == [4, 4]
    kind, system, body, at, i = u.strays()[0]
    f = next(f for f in skirmish.finds(u, system) if f.kind == "genome")
    assert f.key in u.you.more["signals"] and f.at == at
    again = universe.Universe.from_dict(u.to_dict())
    assert again.strays() == u.strays() and again.stray_known(0) == 4


def test_found_and_claimed():
    u = universe.Universe(4)
    kind, system, body, at, i = u.strays()[0]
    u.you.system, u.you.place, u.ship.system, u.ship.place = system, "", system, ""
    sc = skirmish.Scene(u)
    for _ in range(2):  # (it's there again if you leave it)
        sc.enter(system, at=ds.add(at, (0.0, 600.0, 0.0)))
        sc.trouble = 1e9
        for _ in range(8):
            sc.step(0.1)
        m = next(m for m in sc.movers.values() if m.kind == kind)
        guards = [m for m in sc.movers.values() if m.name == "Warden"]
        assert m.empty and len(guards) == len(G.GUARDS[m.spec["size"]]) and all(sc._foe(g) for g in guards)
        assert f"genome-{i}" not in u.you.found
    c = sc.claim(m, anywhere=True)
    assert c.kind == kind and c.name == G.NAMES[ds.base(kind)] and len(u.strays()) == 1
    assert not [f for f in skirmish.finds(u, system) if f.key == f"genome-{i}"]


def test_a_suit():
    u, sc, c, o = start()
    other = u._craft("interceptor", "league", "Wrong")
    assert not u.fits(other, c) and u.fits(o, c)
    bare, guns = dict(sc.ship.spec), prototypes.hurts(c.kind)
    assert u.stow(o, c) and u.rider(c) is o and u.clamped_on(c) == [o] and u.hangar(c) == (1, 1) and guns == 4.0
    sc.step(0.05)
    assert sc.ship.spec["fast"] > bare["fast"] and sc.ship.spec["push"][0] > bare["push"][0]
    assert sc.ship.spec["shield"] > bare["shield"]
    foe = sc._mover("corvette", "reavers", sc.space.move(sc.ship.at, ds.mul(sc.ship.ahead, 700.0)), (0, 1, 0), "Foe")
    foe.mode, foe.empty = "hold", 0.0
    foe.shield, sc.target = 1e9, foe.id
    sc.events.clear()
    sc.step(0.05, fire=True)
    kinds = [e[0] for e in sc.events]
    assert kinds.count("beams") == 2 and "fire" in kinds and foe.shield < 1e9  # hers, and what it holds'
    assert len([s for s in sc.shots if s.side == "you"]) == o.guns[0]
    # let go of
    assert sc.switch(o) and u.ship is o and u.rider(c) is None
    sc.step(0.05)
    m = next(m for m in sc.movers.values() if m.craft == c.id)
    assert ds.size(m.last) > 20 and m.spec["fast"] == pytest.approx(bare["fast"])
    # and back in its arms, from the fighter
    assert sc.switch(c) and u.ship is c and o.aboard == c.id
    sc.step(0.05)
    assert sc.ship.spec["fast"] > bare["fast"]


def test_a_suit_alone_and_in_company():
    u, sc, c, o = start(hold=None)
    sc.events.clear()
    sc.step(0.05, fire=True)
    kinds = [e[0] for e in sc.events]
    assert kinds.count("beams") == 2 and "fire" not in kinds and not sc.shots
    a, b = u._craft("scout!genome", G.STYLE, "Axon"), u._craft("scout", "league", "Hand")
    m = sc._join(a)
    was = m.hurts
    assert u.stow(b, a)
    sc.step(0.05)
    assert m.hurts > was and m.spec["shield"] > 5 * 260


def test_docks_outside():
    u, sc, c, _ = start(kind="corvette!genome", hold=None)
    small = [u._craft("interceptor", "league", f"I{i}") for i in range(5)]
    assert [u.stow(o, c) for o in small] == [True] * 4 + [False]
    assert u.clamped_on(c) == small[:4] and not u.fits(u._craft("corvette", "league", "Big"), c)
    places = {G.hold_of(c.kind, i)[0] for i in range(4)}
    assert len(places) == 4
    assert sc.launch(small[2])
    for _ in range(30):
        sc.step(0.05)
    m = next(m for m in sc.movers.values() if m.craft == small[2].id)
    assert m.ship.at and u.clamped_on(c) == [small[0], small[1], small[3]]
    big = u._craft("carrier!genome", G.STYLE, "Phylum")
    assert u.hangar(big)[1] == 28


def test_never_lost():
    u, sc, c, o = start()
    u.stow(o, c)
    sc.step(0.05)
    sc.hurt_you(1e9)
    assert c in u.you.ships and o in u.you.ships and genome.laid(c) and u.ship is not c
    assert u.mend(c) < 5000 and u.patch(c) == 0.0 and u.may_take_apart(c)
    for _ in range(3):
        u.time += ds.DAY / 2
        u.step(5.0)
    assert c.hull == 1.0
    m = sc._join(c) if not c.place else None
    host = u._craft("carrier", "league", "Home")
    c.place = host.place = ""
    c.system = host.system = u.you.system
    assert m is None and u.stow(c, host)
    u._gone(host)
    assert c in u.you.ships and host not in u.you.ships and genome.laid(c) and not c.aboard


def test_not_sold():
    u, sc, c, o = start()
    p = next(p for p in u.places.values() if p.dock)
    other = u._craft("scout", "league", "Mine")
    u.you.ship = other.id
    u.you.system = other.system = c.system = p.system
    u.you.place = other.place = c.place = p.id
    assert u.sell_ship(c) == 0.0 and c in u.you.ships
    for p in u.places.values():
        assert not [k for k, _ in u.for_sale(p) if G.is_one(k)]


def test_models():
    """Each builds; a suit's own guns are ahead of it and its arms reach down, and what's docked outside is clear."""
    np = pytest.importorskip("numpy")
    from procibattle.hifi import hulls
    for k in G.KINDS:
        s = hulls.make(k, G.STYLE, 1, 0.3)
        p = s.body.arrays()["pos"]
        assert s.engines and s.docks and np.isfinite(p).all()
        if G.suit(k):
            assert len(s.guns) >= 2
            assert p[:, 1].min() < -0.2 * s.long
            continue
        for i in range(G.OUTSIDE):  # (nothing of hers where a small ship's body goes)
            (x, y, z), _ = G.hold_of(k, i)
            near = (abs(p[:, 0] - x) < 1.3) & (abs(p[:, 1] - y) < 1.3) & (abs(p[:, 2] - z) < 7.0)
            assert not near.any(), k
            assert abs(x) - 6 > 0 and (np.linalg.norm(p - (x, y, z), axis=1) < 9.0).any()  # (but its arm's there)
