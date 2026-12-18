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


def test_shields_soak_then_come_back():
    w = D.new_game(seed=8, races=["robot", "horror"])
    for f in w.factions:
        f.ai = None
    me, foe = w.factions
    frigate = w.spawn("frigate", me, 0, (300.0, 300.0))
    assert frigate.max_shield == pytest.approx(320 * 1.25) and frigate.shield == frigate.max_shield
    hp = frigate.hp
    frigate.hurt(100, None)
    assert frigate.hp == hp and frigate.shield == pytest.approx(300.0) and frigate.soaked == 100
    frigate.hurt(400, None)                      # 300 to break the shield, 100 to the hull
    assert frigate.shield == 0 and frigate.hp == pytest.approx(hp - 100)
    assert ("shield_down", frigate, None) in w.pop_events()
    _run(w, D.SHIELD_DELAY - 0.5)
    assert frigate.shield == 0                   # still waiting
    _run(w, 2.0)
    assert frigate.shield > 0 and any(e[0] == "shield_up" for e in w.pop_events())
    assert w.spawn("leech", foe, 0, (0.0, 0.0)).max_shield == pytest.approx(90 * 0.5)
    assert me.bases()[0].max_shield == pytest.approx(D.BASE["shield"] * 1.25)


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


def _quiet(w):
    for f in w.factions:
        f.ai = None
    return w


def _put(w, kind, owner, planet, slot=None):
    """A finished building, placed directly."""
    slot = next(k for k in range(D.SLOTS) if k not in {b.slot for b in planet.buildings}) if slot is None else slot
    b = D.Building(w, kind, owner, planet, slot)
    b.built, b.hp = True, b.max_hp
    planet.buildings.append(b)
    return b


def test_each_race_has_its_own_ship_and_building():
    w = _quiet(D.new_game(seed=3, races=["human", "furrian", "robot", "horror"]))
    own = {r: (D.RACES[r]["unit"], D.RACES[r]["building"]) for r in D.RACE_NAMES}
    assert len({u for u, b in own.values()}) == 4 and len({b for u, b in own.values()}) == 4
    for f in w.factions:
        unit, building = own[f.race]
        assert not f.can_build(unit) and not f.can_build("frigate")      # hulls to research first
        w.learn(f, "frigate")
        w.learn(f, "own")
        assert f.can_build(unit) and unit in f.unit_kinds() and building in f.building_kinds()
        assert f.can_build("frigate") and "mine" in f.building_kinds()
        for r, (u2, b2) in own.items():
            if r != f.race:
                assert not f.can_build(u2) and not f.can_build(b2)
        f.alloy = f.energy = 9000
        base = f.bases()[0]
        foreign = next(u for r, (u, b) in own.items() if r != f.race)
        assert not w.train(base, foreign)
        assert w.train(base, unit)
        ref = D.surface_ref(f.race, building, seed=2)
        assert ref["asset"] and ref["variant"]
    me = w.player
    builder = me.units(kind="constructor")[0]
    assert not w.order([builder], "build", planet=w.systems[0].planets[0], building="hive")
    assert w.order([builder], "build", planet=w.systems[0].planets[0], building="trade_port")


def test_build_in_a_chosen_slot_and_demolish():
    w = _quiet(D.new_game(seed=4, races=["human", "robot"]))
    me = w.player
    me.alloy = me.energy = 5000
    builder = me.units(kind="constructor")[0]
    planet = w.systems[0].planets[1]
    assert not w.order([builder], "build", planet=planet, building="mine", slot=D.SLOTS)
    assert w.order([builder], "build", planet=planet, building="mine", slot=2)
    assert _run(w, 200, until=lambda: builder.idle())
    b = planet.buildings[0]
    assert b.slot == 2 and b.built
    assert not w.order([builder], "build", planet=planet, building="power", slot=2)   # taken
    a0, e0 = me.alloy, me.energy
    assert w.demolish(b) and not b.alive and planet.buildings == [] and planet.owner is None
    assert me.alloy == pytest.approx(a0 + D.BUILDINGS["mine"]["cost"][0] * 0.5)
    assert not w.demolish(b)
    assert "demolished" in [e[0] for e in w.pop_events()]


def test_carrier_launches_its_wing():
    w = _quiet(D.new_game(seed=5, races=["human", "horror"]))
    me = w.player
    c = w.spawn("carrier", me, 1, (0.0, 0.0))
    _run(w, 60)
    wing = [u for u in me.units(kind="fighter") if u.parent is c]
    assert len(wing) == D.UNITS["carrier"]["wing"]
    assert all(D._dist(u.pos, c.pos) < 200 for u in wing)
    assert "launched" in [e[0] for e in w.pop_events()]
    wing[0].hurt(1e9, None)
    _run(w, D.UNITS["carrier"]["launch"] + 1)
    assert len([u for u in me.units(kind="fighter") if u.parent is c and u.alive]) == D.UNITS["carrier"]["wing"]


def test_mender_repairs_and_leech_drains():
    w = _quiet(D.new_game(seed=6, races=["robot", "horror"]))
    bot, hor = w.factions
    m = w.spawn("mender", bot, 1, (0.0, 0.0))
    hurt = w.spawn("frigate", bot, 1, (60.0, 0.0))
    hurt.hp = hurt.max_hp * 0.5
    _run(w, 5)
    assert hurt.hp > hurt.max_hp * 0.5 and hurt in m.mending
    leech = w.spawn("leech", hor, 3, (0.0, 0.0))
    prey = w.spawn("miner", bot, 3, (50.0, 0.0))
    leech.hp = leech.max_hp * 0.5
    regen = D.RACES["horror"]["regen"] * leech.max_hp * 3
    _run(w, 3)
    assert prey.hp < prey.max_hp
    assert leech.hp > leech.max_hp * 0.5 + regen


def test_prowlers_raid_the_unarmed():
    w = _quiet(D.new_game(seed=7, races=["furrian", "human"]))
    fur, hum = w.factions
    p = w.spawn("prowler", fur, 3, (0.0, 0.0))
    miner = w.spawn("miner", hum, 3, (60.0, 0.0))
    guard = w.spawn("fighter", hum, 3, (-50.0, 0.0))
    guard.dps = 0.0001                 # armed, barely: it shouldn't draw the prowler's fire
    _run(w, 0.5)
    assert p.target is miner
    f = w.spawn("fighter", fur, 3, (0.0, 30.0))
    miner2 = w.spawn("miner", hum, 3, (60.0, 30.0))
    m0, m1 = miner.hp, miner2.hp
    p.order = f.order = None
    f.target = miner2
    p.target = miner
    w.step(0.5)
    hit_p, hit_f = m0 - miner.hp, m1 - miner2.hp
    assert hit_p > hit_f * 1.5        # raid bonus, despite the furrian fighter's own damage


def test_lodge_raises_guards_hive_regrows_foundry_burns_energy():
    w = _quiet(D.new_game(seed=8, races=["furrian", "horror", "robot"]))
    fur, hor, bot = w.factions
    planet = w.systems[fur.bases()[0].system].planets[0]
    lodge = _put(w, "lodge", fur, planet)
    _run(w, D.BUILDINGS["lodge"]["spawn"] * 4 + 2)
    guards = [u for u in fur.units(kind="fighter") if u.parent is lodge]
    assert len(guards) == D.BUILDINGS["lodge"]["keep"]
    hp = w.systems[hor.bases()[0].system].planets[0]
    _put(w, "hive", hor, hp)
    mine = _put(w, "mine", hor, hp)
    mine.hp = mine.max_hp * 0.3
    _run(w, 5)
    assert mine.hp > mine.max_hp * 0.35
    a0, e0 = bot.income()
    _put(w, "foundry", bot, w.systems[bot.bases()[0].system].planets[0])
    a1, e1 = bot.income()
    assert a1 > a0 and e1 < e0


def test_difficulty():
    with pytest.raises(ValueError):
        D.new_game(seed=1, difficulty="brutal")
    inc = {}
    for d in D.DIFFICULTY:
        w = D.new_game(seed=1, races=["human", "human"], difficulty=d)
        assert w.difficulty == d
        inc[d] = (w.factions[0].income()[0], w.factions[1].income()[0])
        if d == "hard":
            assert w.factions[1].ai.need < 1.0
    assert inc["easy"][0] == inc["normal"][0] == inc["hard"][0]        # the player's never changes
    assert inc["easy"][1] < inc["normal"][1] < inc["hard"][1]


def test_unit_cap():
    w = _quiet(D.new_game(seed=2, races=["human", "robot"]))
    me = w.player
    me.alloy = me.energy = 1e6
    for _ in range(D.UNIT_CAP):
        w.spawn("fighter", me, 0, (0.0, 0.0))
    assert not w.train(me.bases()[0], "fighter")


@pytest.mark.parametrize("difficulty", ["easy", "hard"])
def test_ai_personalities_finish(difficulty):
    w = D.new_game(seed=11, races=["horror", "furrian", "robot", "human"], player=None, difficulty=difficulty)
    _run(w, 3600, dt=0.25, until=lambda: w.over)
    assert w.over and w.winner is not None


def test_research_unlocks_hulls_and_parts():
    w = _quiet(D.new_game(seed=9, races=["human", "robot"]))
    me = w.player
    base = me.bases()[0]
    me.alloy = me.energy = 9000
    assert not me.can_build("frigate") and not w.train(base, "frigate")
    assert "cruiser" not in me.techs() and "frigate" in me.techs()          # cruisers need frigates first
    assert w.research(me, "frigate") and not w.research(me, "railgun")     # one at a time
    assert me.research[0] == "frigate" and "frigate" not in me.techs()
    left = me.alloy
    assert w.stop_research(me) and me.alloy > left
    assert w.research(me, "frigate")
    _run(w, D.TECHS["frigate"]["time"] + 1.0)
    assert "frigate" in me.known and me.can_build("frigate") and "cruiser" in me.techs()
    assert ("researched", me, "frigate") in w.pop_events()
    assert w.train(base, "frigate")
    assert not any(p.startswith("railgun") for p in me.parts())
    w.learn(me, "railgun")
    assert "railgun_s1" in me.parts() and "railgun_s2" not in me.parts()
    w.learn(me, "mk2")
    assert "railgun_m2" in me.parts() and "fusion_s2" in me.parts() and me.tier == 2
    w.learn(me, "own")
    assert me.can_build("carrier")


def test_designs_train_with_their_own_numbers():
    from procibattle import shipyard as SY
    w = _quiet(D.new_game(seed=10, races=["human", "horror"]))
    me = w.player
    me.alloy = me.energy = 20000
    base = me.bases()[0]
    d = me.stock("gunship")
    gun = next(s["id"] for s in SY.slots(d) if s["type"] == "weapon")
    railed = SY.fit(d, gun, "railgun_s1")
    assert me.problems(railed) and w.add_design(me, railed) is None         # railguns aren't researched
    w.learn(me, "railgun")
    assert me.problems(railed) == []
    name = w.add_design(me, railed, "Longshot")
    assert name == "Longshot" and me.designs[name]["kind"] == "gunship"
    spec = me.spec(name)
    assert spec["range"] > D.UNITS["gunship"]["range"]                     # railguns reach further
    assert w.add_design(me, railed, "Longshot") == "Longshot 2"            # names stay unique
    assert w.add_design(me, me.stock("frigate")) is None                   # no frigate hulls yet
    assert w.train(base, name) and base.queue == [name]
    _run(w, spec["time"] + 1.0)
    u = next(u for u in me.units(kind="gunship") if u.design == name)
    assert u.range == spec["range"] and u.max_hp == pytest.approx(spec["hp"])


def test_ai_researches_and_refits():
    w = D.new_game(seed=4, races=["furrian", "horror"])
    w.factions[0].ai = D.AI(w, w.factions[0])
    _run(w, 900, dt=0.2, until=lambda: w.over)
    for f in w.factions:
        if f.out:
            continue
        assert "frigate" in f.known and f.tier >= 2
        assert any(d["kind"] == "gunship" for d in f.designs.values())
