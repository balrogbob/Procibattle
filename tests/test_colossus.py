"""Mechs the size of ships: colossi, the Bearer, and Genome Corp's Chimera (procibattle.colossus)."""
import json
import math

import pytest

from procibattle import colossus as C
from procibattle import deepspace as ds
from procibattle import genome, mechs, outland, skirmish, universe


def _open(kind="bearer", seed=5):
    """You, out in the open in a ship of a kind, with nobody about."""
    u = universe.Universe(seed)
    c = u._craft(kind, "league", "Test")
    c.place = ""
    u.you.ship, u.you.place = c.id, ""
    sc = skirmish.Scene(u)
    if sc.docked:
        sc.leave()
    sc.ship.at = ds.add(sc.ship.at, (0.0, 9.0e6, 0.0))
    sc.ship.sense()
    sc.movers.clear()
    return u, sc, c


def _run(sc, seconds, **kw):
    out = []
    for _ in range(int(seconds * 20)):
        sc.step(0.05, **kw)
        out += sc.take()
    return out


def test_specs():
    """Each people's is as strong as its own strengths make it, and they aren't listed with the ordinary ships."""
    assert not {"colossus", "bearer", "chimera"} & set(ds.CLASSES)
    u = universe.Universe(1)
    hulls = {}
    for style in C.TRAITS:
        c = u._craft("colossus", style, "x")
        hulls[style] = c.spec()["hull"]
    assert len(set(hulls.values())) > 3
    for who in mechs.PEOPLES:
        s = mechs.spec("colossus", who)
        assert s.health > 50 * mechs.spec("heavy", who).health / 14 and s.tall > 200
    assert mechs.spec("giant", "genome").tall < mechs.spec("colossus").tall


def test_for_sale():
    """At the yards of a people that thinks well of you, both; and nowhere else."""
    u = universe.Universe(3)
    yard = next(p for p in u.places.values() if p.kind == "yard" and p.owner in u.you.likes)
    u.you.likes[yard.owner] = 0.0
    assert "colossus" not in dict(u.for_sale(yard))
    u.you.likes[yard.owner] = 0.8
    got = dict(u.for_sale(yard))
    assert got["colossus"] > 1.5e7 and got["bearer"] > 1e7 and "chimera" not in got


def test_clamps():
    """A Bearer holds one colossus and nothing else; nobody else can; it's let go of, and got back."""
    u, sc, b = _open()
    a, f = u._craft("colossus", "grown", "Oak"), u._craft("fighter", "league", "F")
    k = u._craft("supercarrier", "league", "K")
    assert u.fits(a, b) and not u.fits(f, b) and not u.fits(a, k) and u.fits(f, k)
    assert u.stow(a, b) and not u.fits(u._craft("colossus", "cut", "2"), b)
    assert sc.launch(a)
    _run(sc, 3)
    m = next(m for m in sc.movers.values() if m.craft == a.id)
    assert ds.size(m.last) < 400 and m.ship.spec["stride"] < 10
    _run(sc, 2)
    assert not u.aboard(b)
    v = universe.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert {c.kind for c in v.you.ships} >= {"colossus", "bearer"}


def test_fist():
    """At the controls of one: what's in front of it is hit by hand, and hard; it takes its time over the next."""
    u, sc, c = _open("colossus")
    m = sc._mover("cruiser", "reavers", ds.add(sc.ship.at, ds.mul(sc.ship.ahead, 170.0)), sc.ship.ahead, "Prey")
    m.mode, m.last = "hold", sc.rel(m.ship.at)
    m.spec["shield"], m.shield, whole = 1.0, 0.0, m.hull
    assert sc.fist(0, "league") and m.hull <= whole - 6000
    left = m.hull
    sc.fist(0, "league")
    assert m.hull == left
    assert any(e[:2] == ("fist", 0) for e in sc.take())
    sc.swings[0] = 9.0
    m.ship.at = ds.add(sc.ship.at, ds.mul(sc.ship.ahead, 3000.0))
    m.last = sc.rel(m.ship.at)
    assert not sc.fist(0, "league")


def test_others_close_in():
    """Somebody else's goes for you, and strikes; till then it rides in its Bearer's arms."""
    u, sc, _ = _open("dreadnought")
    b = sc._mover("bearer", "reavers", ds.add(sc.ship.at, (0.0, 0.0, 9000.0)), (0.0, 0.0, -1.0), "B")
    m = sc._mover("colossus", "reavers", ds.add(sc.ship.at, (400.0, 0.0, 9000.0)), (0.0, 0.0, -1.0), "C", lead=b.id)
    assert sc._held(m, b)
    assert ds.size(sc.space.look(b.ship.at, m.ship.at)) < 90
    m.lead, m.mode, m.quarry = 0, "fight", 0
    m.ship.at = ds.add(sc.ship.at, (0.0, 0.0, 1500.0))
    got = _run(sc, 40)
    assert any(e[0] == "fist" and e[1] == m.id for e in got)


def test_fleets():
    """Fleets of a people at war bring one, and what carries it."""
    u = universe.Universe(9)
    u.wars.append("league|combine")
    n = 0
    for _ in range(4000):
        u.step(5.0)
        n += sum("bearer" in a.wing and "colossus" in a.wing for a in u.agents.values())
        if n:
            break
    assert n


def _land(u, body=None):
    s = u.system
    i = body if body is not None else next(i for i, b in enumerate(s.bodies) if "giant" not in b["kind"])
    return outland.Outland(u, i)


def _dry(land):
    return tuple(map(float, land.ground.dry(land.up))) if land.sea else land.up


def test_set_foot():
    """Let fall on a planet it's a mech for ten to twenty minutes, can't be taken up again, and then it breaks."""
    u, sc, b = _open()
    a = u._craft("colossus", "patched", "Iron")
    land = _land(u)
    q = u.set_foot(a)
    assert a not in u.you.ships and 600 <= q["ends"] - u.time <= 1200
    assert land.drop(q, _dry(land))
    for _ in range(1200):
        land.step(0.05)
        if not land.dropping:
            break
    assert land.on and land.mech is q
    assert not u.stow_mech(q, b) and isinstance(mechs.fits("colossus", "combine", "hand.r"), list)
    old = land.p
    for _ in range(100):
        land.step(0.05, move=(0.0, 1.0))
    assert 20 < math.dist(old, land.p) < 120
    u.time = q["ends"] + 1.0
    land.step(0.05)
    assert land.mech is None and q not in u.mechs and not land.dead
    assert any(e[0] == "wrecked" for e in land.take())


def test_left_standing():
    """One that nobody's in gives way as well."""
    u, _, _ = _open()
    land = _land(u)
    q = u.set_foot(u._craft("colossus", "cut", "Slab"))
    land.go_to(_dry(land))
    land.set_down_mech(q)
    assert any(m.look.get("own") == q["id"] for m in land.mobs.values())
    u.time = q["ends"] + 1.0
    land._mechs_about()
    assert q not in u.mechs and any(e[0] == "gave way" for e in land.take())


def test_chimera():
    """It walks where it stands, flies off the ground, and is the ship again; its arm fires once a minute."""
    u, sc, c = _open("chimera")
    land = _land(u)
    up = _dry(land)
    land.go_to(up)
    u.you.more["ship_way"] = [land.system, land.body, *up]
    q = land.walk_on(c)
    assert land.mech is q
    for _ in range(60):
        land.step(0.05, move=(0.0, 1.0), run=True)
    land.step(0.05, dig=True)
    assert 55 < land.arm_in() <= 60
    got = []
    for _ in range(900):
        land.step(0.05, jump=True)
        got += land.take()
        if any(e[0] == "lifts" for e in got):
            break
    else:
        raise AssertionError("it never got off the ground")
    who, high = land.walk_off()
    assert who is c and high > 200 and not u.mechs and land.mech is None
    assert sc.arm_in() > 0


def test_chimera_in_space():
    """Its shoulders fire by themselves at what they're told; the arm hits hard; a small ship rides on its back."""
    u, sc, c = _open("chimera")
    c.style = "engine"
    m = sc._mover("frigate", "reavers", ds.add(sc.ship.at, ds.mul(sc.ship.ahead, 1500.0)), sc.ship.ahead, "Prey")
    m.mode = "hold"
    sc.target = m.id
    whole = m.hull + m.spec["shield"]
    _run(sc, 6)
    assert m.shield < 1.0 or m.hull < whole
    assert sc.arm_in() == 0
    got = _run(sc, 0.1, beam=True)
    assert any(e[0] == "arm" for e in got) and sc.arm_in() > 59
    for what in C.AIMS:
        u.turrets = what
    with pytest.raises(ValueError):
        u.turrets = "clouds"
    f = u._craft("fighter", "league", "F")
    assert u.stow(f, c) and not u.fits(u._craft("scout", "league", "S"), c)


def test_never_destroyed():
    """Shot to pieces, she's brought in, and whole after a day; she can't be mended, sold or flown meanwhile."""
    u, sc, c = _open("chimera")
    sc.hurt_you(1.0e9)
    sc.hurt_you(1.0e9)
    assert c in u.you.ships and genome.laid(c) and u.ship is not c and c.place
    u.you.place = u.ship.place = c.place
    assert not u.take(c) and not u.sell_ship(c)
    u.you.money = 1e9
    u.pay_mend(c)
    assert genome.laid(c)
    u.step(6.0)
    u.time += ds.DAY
    u.step(6.0)
    assert c.hull == 1.0 and u.take(c)


def test_vault_has_the_third():
    """Where the vault's one is the Chimera, whoever takes it is its pilot, and the old ship comes along."""
    u, sc, old = _open("corvette")
    land = _land(u)
    up = _dry(land)
    land.go_to(up)
    m = land.add_mech("giant", "genome", land.put_flat(up, 0.0, 30.0), "", side="genome", empty=True, vault=True)
    u.you.more["vault"] = ["giant", land.system, land.body, *up]
    t = next(t for t in land._mechs_near() if t.more["mob"] == m.id) if math.dist(m.p, land.p) < 60 else None
    assert t is not None and land._use_mech(t) == "mech"
    assert u.ship.kind == "chimera" and old.order == "follow" and land.mech["kind"] == "giant"
    v = universe.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    land = outland.Outland(v, land.body)
    land._mechs_about()
    assert not v.mechs and v.ship.kind == "chimera"
