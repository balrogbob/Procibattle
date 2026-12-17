"""procibattle.dominion: the map, orders, lanes, mining, building, production, combat, races, the AI."""

import pytest

from procibattle import dominion as D


def _run(w, seconds, dt=0.1, until=None):
    for _ in range(int(seconds / dt)):
        w.step(dt)
        if until is not None and until():
            return True
    return False


def test_map():
    w = D.new_game(seed=5, races=["human", "robot"])
    assert len(w.systems) == 4 and len(w.lanes) == 5
    for s in w.systems:
        assert len(s.planets) == 2 and s.field is not None and s.lagrange is not None
        assert set(s.gates) == set(w.neighbours(s.index))
        for p in s.planets:
            assert p.variant in D.HABITABLE and p.free() == D.SLOTS
        assert max(abs(v) for v in s.field.pos) < D.SYSTEM_RADIUS
    assert w.route(0, 0) == [] and all(w.route(0, k)[-1] == k for k in (1, 2, 3))
    homes = [s.index for s in w.systems if s.owner is not None]
    assert homes == [0, 2]
    me = w.player
    assert me is w.factions[0] and me.ai is None and w.factions[1].ai is not None
    assert len(me.units()) == 6 and len(me.units(kind="miner")) == 2 and len(me.bases()) == 1
    assert me.look["ships"]["frigate"]["params"]["style"] == "plated"
    assert w.factions[1].look["ships"]["frigate"]["params"]["style"] == "lattice"


def test_same_seed_same_game():
    a = D.new_game(seed=9, races=["furrian", "horror", "human"], player=None)
    b = D.new_game(seed=9, races=["furrian", "horror", "human"], player=None)
    _run(a, 120)
    _run(b, 120)
    assert a.summary() == b.summary()
    assert [(u.kind, round(u.pos[0], 3)) for u in a.units] == [(u.kind, round(u.pos[0], 3)) for u in b.units]


def test_bad_input():
    with pytest.raises(ValueError):
        D.new_game(races=["human"])
    with pytest.raises(ValueError):
        D.new_game(races=["human", "elf"])
    w = D.new_game()
    with pytest.raises(ValueError):
        w.train(w.player.bases()[0], "dreadnought")
    with pytest.raises(ValueError):
        w.order(w.player.units(), "dance")


def test_mining_and_income():
    w = D.new_game(seed=1, races=["human", "horror"])
    me = w.player
    for f in w.factions:
        f.ai = None
    a0 = me.alloy
    _run(w, 90)
    assert me.mined > 0 and me.alloy > a0 + 2.0 * 90 * 0.9
    field = w.systems[0].field
    assert field.alloy < D.FIELD_ALLOY


def test_train_queue_and_cancel():
    w = D.new_game(seed=2, races=["human", "horror"])
    me, base = w.player, w.player.bases()[0]
    w.factions[1].ai = None
    a0 = me.alloy
    assert w.train(base, "fighter") and me.alloy == a0 - 70
    assert w.cancel(base) and me.alloy == a0 and not base.queue
    me.alloy = me.energy = 100000
    for _ in range(D.BASE["queue"]):
        assert w.train(base, "fighter")
    assert not w.train(base, "fighter")
    n = len(me.units())
    _run(w, D.UNITS["fighter"]["time"] * 2 + 1)
    assert len(me.units()) == n + 2 and len(base.queue) == D.BASE["queue"] - 2
    poor = w.factions[1]
    poor.alloy = poor.energy = 0
    assert not w.train(poor.bases()[0], "cruiser")


def test_jump_through_a_lane():
    w = D.new_game(seed=3, races=["human", "horror"])
    for f in w.factions:
        f.ai = None
    me = w.player
    ship = me.units(kind="gunship")[0]
    far = w.route(0, 1)
    assert far == [1]
    assert w.order([ship], "move", system=1, pos=(0.0, 300.0))
    crossed = []
    assert _run(w, 120, until=lambda: (crossed.append(ship.lane is not None) or ship.system == 1 and ship.idle()))
    assert any(crossed)
    assert abs(ship.pos[0]) < 30 and abs(ship.pos[1] - 300.0) < 30
    events = [e[0] for e in w.pop_events()]
    assert "jumped" in events and "arrived" in events


def test_build_on_a_planet_and_a_base():
    w = D.new_game(seed=4, races=["robot", "human"])
    for f in w.factions:
        f.ai = None
    me = w.player
    me.alloy = me.energy = 5000
    builder = me.units(kind="constructor")[0]
    planet = w.systems[0].planets[0]
    assert w.order([builder], "build", planet=planet, building="mine")
    assert _run(w, 200, until=lambda: builder.idle())
    assert planet.owner is me and planet.buildings[0].built and planet.buildings[0].kind == "mine"
    inc = me.income()[0]
    assert inc > 2 * D.BASE["alloy"]                  # the mine counts (robots mine 1.2x)
    other = w.factions[1]
    assert not w.order(other.units(kind="constructor"), "build", planet=planet, building="power")
    site = w.systems[1].lagrange
    assert w.order([builder], "build", site=site)
    assert _run(w, 300, until=lambda: site.base is not None and site.base.built)
    assert w.systems[1].owner is me and len(me.bases()) == 2


def test_combat_and_destruction():
    w = D.new_game(seed=6, races=["human", "horror"])
    for f in w.factions:
        f.ai = None
    me, foe = w.factions
    home = foe.bases()[0]
    fleet = [w.spawn("cruiser", me, home.system, (home.pos[0] + 250, home.pos[1])) for _ in range(6)]
    assert w.order(fleet, "attack", target=home)
    assert _run(w, 300, until=lambda: not home.alive)
    assert home.site.base is None and me.killed >= 1
    kinds = [e[0] for e in w.pop_events()]
    assert "destroyed" in kinds
    assert not w.order(fleet, "attack", target=fleet[0])        # not your own


def test_bases_and_defences_shoot_back():
    w = D.new_game(seed=7, races=["human", "furrian"])
    for f in w.factions:
        f.ai = None
    me, foe = w.factions
    base = me.bases()[0]
    raider = w.spawn("fighter", foe, base.system, (base.pos[0] + 60, base.pos[1]))
    assert _run(w, 30, until=lambda: not raider.alive)
    assert base.target is None or not base.target.alive


def test_races_differ():
    w = D.new_game(seed=8, races=["furrian", "robot", "horror", "human"])
    fur, bot, hor, hum = w.factions
    f = {f.race: f.units(kind="frigate") or [w.spawn("frigate", f, 0, (0, 0))] for f in w.factions}
    assert f["furrian"][0].speed > f["human"][0].speed > f["robot"][0].speed
    assert f["robot"][0].max_hp > f["human"][0].max_hp > f["furrian"][0].max_hp
    assert hor.cost(*D.UNITS["frigate"]["cost"])[0] < hum.cost(*D.UNITS["frigate"]["cost"])[0]
    s = f["horror"][0]
    s.hp = s.max_hp * 0.5
    w.step(1.0)
    assert s.hp > s.max_hp * 0.5
    assert all(r in D.RACES and D.RACES[r]["about"] for r in D.RACE_NAMES) and len(D.RACE_NAMES) == 4


@pytest.mark.parametrize("races", [["human", "horror"], ["furrian", "robot", "human"],
                                   ["robot", "furrian", "horror", "human"]])
def test_ai_plays_to_a_finish(races):
    w = D.new_game(seed=2, races=races, player=None)
    _run(w, 3600, dt=0.2, until=lambda: w.over)
    assert w.over and w.winner is not None and not w.winner.out
    assert all(f.out for f in w.factions if f is not w.winner)
    assert w.winner.buildings() or len(w.winner.bases()) >= 1
