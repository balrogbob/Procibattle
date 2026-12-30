"""Fights in space (procibattle.skirmish): what your turrets shoot at."""
from procibattle import deepspace as ds, skirmish, universe


def _scene(kind):
    u = universe.Universe(7)
    u.ship.kind = kind
    sc = skirmish.Scene(u)
    sc.movers.clear()
    return sc


def _foe(sc, z, name):
    return sc._mover("fighter", "reavers", ds.add(sc.ship.at, (0.0, 0.0, z)), (0.0, 0.0, 1.0), name, angry=True)


def _shot_at(sc):
    """Which of them the turrets' next shots go at."""
    seen = []
    sc._turret = lambda s, n, foes, *a: seen.append({m.id for m in foes}) or 0.0
    sc.turrets = 0.0
    sc._mine_guns(0.1, False, False, False)
    return seen[0]


def test_turrets_keep_to_your_target():
    sc = _scene("corvette")
    a, b = _foe(sc, 900.0, "Near"), _foe(sc, 2500.0, "Far")
    sc.target = b.id
    assert _shot_at(sc) == {a.id, b.id}                 # whoever's nearest
    assert sc.turret_lock() == b.id and _shot_at(sc) == {b.id}
    sc.target = a.id
    assert _shot_at(sc) == {b.id}                       # (kept to, whatever you aim at yourself)
    assert sc.turret_lock() == a.id and _shot_at(sc) == {a.id}
    assert sc.turret_lock() is None and _shot_at(sc) == {a.id, b.id}


def test_turrets_let_go_of_one_thats_gone():
    sc = _scene("corvette")
    a, b = _foe(sc, 900.0, "Near"), _foe(sc, 2500.0, "Far")
    sc.target = b.id
    sc.turret_lock()
    b.ship.at = ds.add(sc.ship.at, (0.0, 0.0, 20000.0))
    assert a.id in _shot_at(sc) and sc.locked == b.id   # out of reach: the others, till it's back
    del sc.movers[b.id]
    assert _shot_at(sc) == {a.id} and sc.locked is None


def test_no_turrets_nothing_to_keep():
    sc = _scene("fighter")
    sc.target = _foe(sc, 900.0, "Near").id
    assert not sc.u.ship.guns[1] and sc.turret_lock() is None


def test_a_way_out_of_dying():
    """Universe.ask: a game may offer a way out of it, and nothing's settled till that's said."""
    said = []
    sc = _scene("corvette")
    sc.u.ask = lambda die, live: said.append((die, live))
    sc.docked, sc.safe, sc.bail = None, {}, lambda *a: False
    sc.hurt_you(1e9)
    sc.hurt_you(1e9)
    assert len(said) == 1 and sc.doomed and not any(e[0] == "died" for e in sc.events)
    said.pop()[1]()                                     # bought back
    assert not sc.doomed and sc.hull == 0.5 and sc.shield == 1.0
    sc.hurt_you(1e9)
    said.pop()[0]()                                     # or not
    assert not sc.doomed and any(e[0] == "died" for e in sc.events)
