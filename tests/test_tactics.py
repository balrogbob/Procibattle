"""The tactics rules: ground, reach, sight, blows, the elements, missions, the other side's turns, and the band."""

import json

import pytest

from procibattle import tactics as T


def fight(rows, heights=None, kind="rout", foes=("goblin",), heroes=("knight",), theme="meadow", level=1):
    f = T.Field.parse(rows.split(), heights.split() if heights else None, theme, kind)
    band = [T.Unit(0, k, (0, 0)) for k in heroes]
    b = T.Battle(dict(kind=kind, theme=theme, level=level, gang="goblins", seed=1, foes=list(foes)), band, field=f)
    for u in b.units:
        u.awake = True
    return b, b.heroes(), b.foes(0)


def test_every_kind_of_ground_can_be_fought_over():
    for theme in T.THEMES:
        for kind in T.KINDS:
            for seed in range(6):
                f = T.Field(theme, kind, seed)
                assert f.ascii() == T.Field(theme, kind, seed).ascii()
                where = f.spread(f.starts[0])
                assert len(f.starts) >= 6 and len(f.posts) >= 8
                assert all(c in where for c in f.starts + f.posts)
                for c, t in f.things.items():
                    if t["kind"] in ("cage", "engine"):
                        assert any(q in where for q in f.beside(c))
                for c in sorted(where)[seed::12]:               # and nowhere to be stuck
                    assert f.starts[0] in f.spread(c), (theme, kind, seed, c)
    with pytest.raises(ValueError):
        T.Field("moon")
    with pytest.raises(ValueError):
        T.Field("meadow", "picnic")


def test_text_and_back():
    f = T.Field("wood", "rescue", 3)
    g = T.Field.from_dict(json.loads(json.dumps(f.to_dict())))
    assert g.ascii() == f.ascii() and g.height == f.height and g.starts == f.starts and g.marks == f.marks
    with pytest.raises(ValueError):
        T.Field.parse(["..?"])
    with pytest.raises(ValueError):
        T.Field.parse(["..", "..."])


def test_reach_costs_and_heights():
    b, (u,), _ = fight("x....... ........ @bbb....", "00000000 00000000 00000000")
    got = b.reach(u)
    assert got[1, 0] == 2 and got[1, 1] == 2 and max(got.values()) <= u.walk
    b, (u,), _ = fight(".......x @.......", "00000000 03000000")
    assert (1, 0) not in b.reach(u) and (1, 1) in b.reach(u)      # three steps up is a climb too far
    b, (u,), _ = fight(".......x @.......", "00000000 02000000")
    assert (1, 0) in b.reach(u)
    b, (u,), _ = fight(".......x @w......", None)
    assert (1, 0) not in b.reach(u)
    b, (a, c), (g,) = fight("....x @@...", None, heroes=("knight", "archer"))
    assert c.at not in b.reach(a) and (2, 0) in b.reach(a)        # past a friend, but not onto them
    assert g.at not in b.reach(a)


def test_walking_can_be_taken_back_until_something_comes_of_it():
    b, (u,), _ = fight("......x @......", None)
    assert b.move(u, (3, 0)) and u.at == (3, 0) and not b.move(u, (4, 0))
    assert b.undo(u) and u.at == (0, 0) and not u.moved and not b.undo(u)
    assert not b.move(u, (6, 0))
    b.move(u, (3, 0))
    b.use(u, "strike", (4, 0))
    assert not u.acted                                            # nobody there to strike
    kinds = [e[0] for e in b.pop_events()]
    assert kinds.count("walk") == 2 and "back" in kinds


def test_sight_and_cover():
    f = T.Field.parse(["......", "......"])
    assert f.sees((0, 0), (5, 0)) == 1
    f.things[2, 0] = dict(kind="crag", hp=0)
    assert f.sees((0, 0), (5, 0)) == 0
    f.things = {(4, 0): dict(kind="rock", hp=0)}
    assert f.sees((0, 0), (5, 0)) == 0.5 and f.sees((3, 0), (5, 0)) == 1 or f.sees((3, 0), (5, 0)) == 0.5
    f.things = {}
    f.height[0] = [0, 0, 6, 0, 0, 0]
    assert f.sees((0, 0), (5, 0)) == 0
    f.height[0] = [6, 0, 0, 0, 0, 0]
    assert f.sees((0, 0), (5, 0)) == 1


def test_where_a_blow_comes_from():
    b, (u,), (g,) = fight("..x.. ..@.. .....", None, foes=("orc",))
    harm = {}
    for face, name in ((2, "front"), (1, "side"), (0, "behind")):
        g.face = face
        got = b.preview(u, "strike", g.at)
        harm[name] = got[0].harm
        assert any(e.back for e in got) == (name != "behind")
    assert harm["front"] < harm["side"] < harm["behind"]
    g.face = 2
    b.field.height[1][2] = 3
    assert b.preview(u, "strike", g.at)[0].harm > harm["front"]
    b.field.height[1][2], b.field.height[2][2] = 0, 3
    assert b.preview(u, "strike", g.at)[0].harm < harm["front"]


def test_the_preview_is_what_happens():
    """Across a hundred random turns: health after is health before less what was promised."""
    seen = 0
    for seed in range(8):
        band = T.Warband(seed)
        for h in band.heroes:
            h["level"] = 6
        band.ready_up()
        b = band.battle(dict(kind="rout", theme=sorted(T.THEMES)[seed % 5], level=4, seed=seed, pay=1,
                             gang=sorted(T.GANGS)[seed % 4]))
        bot = T.Bot(b)
        for _ in range(8):
            for u in b.heroes():
                got = None if b.over else bot.plan(u)
                if not got or got[1] is None or not u.here:
                    continue
                if got[0] != u.at:
                    b.move(u, got[0])
                if u.at != got[0] or got[1] in ("open",) or T.SKILLS[got[1]]["element"] == "fire":
                    continue                                      # (fire goes on to do more than it says)
                if any(e.unit is None for e in b.preview(u, got[1], got[2])):
                    continue
                want = {}
                hp = {q.id: (q.hp, q.ward) for q in b.units}
                for e in b.preview(u, got[1], got[2]):
                    if e.unit is not None and (e.harm or e.ward) and not (e.push and e.push[-1] in b.field.fire):
                        want[e.unit] = want.get(e.unit, 0) + e.harm
                assert b.use(u, got[1], got[2])
                for q, harm in want.items():
                    if harm > 0:
                        assert q.hp + q.ward == max(0, hp[q.id][0] + hp[q.id][1] - harm) or q.hp == 0, (seed, got)
                        seen += 1
            if b.over:
                break
            b.end_turn()
            while b.foe_step():
                pass
    assert seen > 40


def test_shoves():
    b, (u,), (g,) = fight("..... ..... ..x.. ..@.. .....", "00000 00000 00000 33333 33333")
    b.field.height[2][2] = 3                                      # it stands on the ledge
    e = b.preview(u, "bash", g.at)[0]
    assert e.push == [(2, 3)] and "falls" in e.notes and e.fall == 10
    b.use(u, "bash", g.at)
    assert g.at == (2, 3) or g.down
    b, (u,), (g,) = fight("..w.. ..x.. ..@..", None)
    assert "drenched" in b.preview(u, "bash", g.at)[0].notes
    b, (u,), (g, h) = fight("..x.. ..x.. ..@..", None, foes=("goblin", "goblin"))
    near = g if g.at[1] == 1 else h
    got = b.preview(u, "bash", near.at)
    assert {e.unit for e in got} == {g, h} and not got[-1].push
    b, (u,), (g,) = fight("..... ..... ..x.. ..@..", None, foes=("golem",))
    assert len(b.preview(u, "bash", g.at)[0].push) == 1           # the heavy go half as far


def test_fire_ice_and_lightning():
    b, (u,), (g, h) = fight("~~x~. ~~~~. x~~~. ..... ..@..", None, foes=("goblin", "goblin"), heroes=("mage",))
    b.field.ground[2][0] = b.field.ground[4][2] = "shallow"
    u.skills = ["shock", "frost", "firebolt"]
    got = b.preview(u, "shock", (2, 4))
    assert {e.unit for e in got} == {g, h}
    b.use(u, "frost", (2, 4))
    assert b.field.on((2, 4)) == "ice" and b.field.cost((2, 4)) == 1
    g.at, h.at = (4, 0), (4, 1)
    for _ in range(4):
        b.field.ice and b._elements()
    assert not b.field.ice
    b, (u,), (g,) = fight("..o.. ..x.. ..... ..@..", None, heroes=("mage",))
    b.use(u, "firebolt", g.at)
    kinds = [e[0] for e in b.pop_events()]
    assert "fire" in kinds and (2, 2) in b.field.fire
    b._break((2, 3), 5)
    assert "burst" in [e[0] for e in b.pop_events()] and (2, 3) not in b.field.things
    f = T.Field.parse(["bbb"])
    b.field = f
    b._light((0, 0))
    b._elements()
    assert (1, 0) in f.fire                                       # it creeps through brush


def test_watching():
    b, (u,), (g,) = fight("x....... ........ ........ ........ ....@...", None, heroes=("archer",))
    u.skills.append("watch")
    assert b.use(u, "watch", u.at)
    b.end_turn()
    hp = g.hp
    while b.foe_step():
        pass
    assert g.hp < hp or g.down
    assert "watch" not in u.status


def test_mending_wards_and_rallies():
    b, (c, k, d), _ = fight("....x ..... @@@..", None, heroes=("cleric", "knight", "bard"))
    assert not b.targets(c, "heal")
    k.hp = 10
    k.status["poison"] = 3
    b.use(c, "heal", k.at)
    assert k.hp > 10 and "poison" not in k.status
    b.wait(k)
    assert b.use(d, "rally", k.at) and not k.acted and d.acted
    c.acted = False
    c.skills.append("ward")
    b.use(c, "ward", k.at)
    full = k.ward
    b._hurt(k, 5)
    assert k.ward == full - 5
    b._hurt(k, 500)
    assert k.down and b.lost == 1


def test_missions_end_as_they_should():
    b, (u,), (g,) = fight("x...... ....... .....!. ...@...", None, kind="seize")
    b.move(u, (5, 1)) or b.move(u, (4, 1))
    u.at = (5, 1)
    b.end_turn()
    assert b.over and b.won
    b, (u,), _ = fight("x...... ....... ...K... ...@...", None, kind="rescue")
    b.use(u, "open", (3, 1))
    folk = next(q for q in b.units if q.kind == "folk")
    assert folk.at == (3, 1) and not b.over
    u.at, folk.at = (0, 0), (3, 0)
    b.end_turn()
    assert folk.gone and b.over and b.won
    b, (u,), _ = fight("x...... ....... ...K... ...@...", None, kind="rescue")
    b.use(u, "open", (3, 1))
    b._hurt(next(q for q in b.units if q.kind == "folk"), 99)
    assert b.over and not b.won
    b, (u,), _ = fight("x...... ....... ...E... ...@...", None, kind="wreck")
    b._break((3, 1), 99)
    assert b.over and b.won
    b, (u,), (g,) = fight("x...... ....... ...!... ...@...", None, kind="hold")
    b.waves = []
    g.at = (3, 1)
    g.skills = []
    b.end_turn()
    while b.foe_step():
        g.at = (3, 1)
    assert b.over and not b.won
    b, _, _ = fight("x...... ....... ......@", None)
    b.give_up()
    assert b.over and not b.won and not b.move(b.units[0], (5, 0))


def test_a_mission_can_say_who_comes_and_when():
    rows = ["x.x..", ".....", ".....", ".....", "..@.."]
    f = T.Field.parse(rows)
    job = dict(kind="hunt", theme="meadow", level=2, gang="goblins", seed=1, limit=3, waves=[[2, ["wolf", "bat"]]],
               foes=[dict(kind="orc", level=4, title="Old Tusk", boss=True), "goblin"])
    b = T.Battle(job, [T.Unit(0, "knight", (0, 0), 3)], field=f)
    boss, small = b.foes(0)
    assert (boss.title, boss.level, boss.boss, boss.at) == ("Old Tusk", 4, True, f.posts[0])
    assert (small.kind, small.level, small.boss) == ("goblin", 2, False)
    for u in b.units:
        u.hp = u.full = 9999
    b = T.Battle.from_dict(json.loads(json.dumps(b.to_dict())))       # (what's still to come is saved too)
    b.pop_events()
    b.end_turn()
    while b.foe_step():
        pass
    new = next(e[1] for e in b.pop_events() if e[0] == "wave")
    assert [u.kind for u in new] == ["wolf", "bat"] and not b.waves
    more = b.join(dict(kind="ogre", level=5), b.heroes()[0].at)
    assert more.level == 5 and T.apart(more.at, b.heroes()[0].at) <= 3 and b.who(more.at) is more
    for _ in range(2):
        b.end_turn()
        while b.foe_step():
            pass
    assert b.over and not b.won and "time" in b.reason


def test_a_bot_can_finish_every_kind_on_every_ground():
    won = n = 0
    for theme in T.THEMES:
        for kind in T.KINDS:
            band = T.Warband(n)
            band.stage = 4
            for h in band.heroes:
                h["level"] = 5
            band.ready_up()
            b = band.battle(dict(kind=kind, theme=theme, level=3, gang=T.THEMES[theme]["gangs"][0], seed=n, pay=100))
            while not b.over and b.round < 30:
                T.Bot(b).turn()
                while b.foe_step():
                    pass
                cells = [u.at for u in b.units if u.here]
                assert len(set(cells)) == len(cells)              # never two to a cell
            assert b.over, (theme, kind)
            won, n = won + b.won, n + 1
    assert won > n * 0.7


def test_a_fight_saved_in_the_middle_goes_on_the_same():
    band = T.Warband(5)
    b = band.battle(band.offers()[0])
    T.Bot(b).turn()
    b.foe_step()
    c = T.Battle.from_dict(json.loads(json.dumps(b.to_dict())))
    for x in (b, c):
        for _ in range(6):
            while x.foe_step():
                pass
            if not x.over:
                T.Bot(x).turn()
    assert b.to_dict() == c.to_dict()


def test_the_band():
    band = T.Warband(2)
    assert len(band.heroes) == 4 == len(band.going()) and band.may_learn(band.heroes[0]) == 0
    b = band.battle(band.offers()[0])
    b.units[0].down = True
    b._finish(True, "so")
    b.taken = 50
    gold = band.gold
    got = band.settle(b)
    assert band.gold == gold + got["pay"] + 50 and band.stage == 1 and got["hurt"] == [band.heroes[0]["name"]]
    assert len(band.going()) == 3 and not band.pick(band.heroes[0]["name"]) or band.heroes[0] not in band.fit()
    h = band.heroes[1]
    h["level"] = 4
    assert band.may_learn(h) == 2 and band.learn(h, "aimed") and not band.learn(h, "aimed")
    assert not band.learn(h, "rage") and band.may_learn(h) == 1
    band.gold = 5000
    atk = band.unit(h).atk
    assert band.improve(h, "weapon") and band.unit(h).atk == atk + 2 and not band.improve(h, "weapon")
    charm = band.on_sale()[0]
    assert band.buy(charm) and band.wear(h, charm) and not band.charms and band.wear(h, None) and band.charms == [charm]
    who = band.strangers()[0]
    assert band.hire(who) and len(band.heroes) == 5 and not band.hire(who)
    again = T.Warband.from_dict(json.loads(json.dumps(band.to_dict())))
    assert again.to_dict() == band.to_dict() and again.offers() == band.offers()
    band.mortal = True
    b = band.battle(band.offers()[0])
    lost = b.units[0].hero
    b.units[0].down = True
    b.give_up()
    assert lost in band.settle(b)["fallen"] and lost not in [h["name"] for h in band.heroes] and band.stage == 1


def test_the_road():
    band = T.Warband(9)
    for n in range(T.STAGES + 3):
        jobs = band.offers()
        assert jobs == band.offers()
        assert (len(jobs) == 1) == (n % 4 == 3) or n >= T.STAGES or n == 0
        b = band.battle(jobs[-1])
        assert len(b.foes(0)) >= 2
        b._finish(True, "so")
        assert band.settle(b)["crowned"] == (n == T.STAGES - 1)
        band.ready_up()
    assert band.crowned and band.stage == T.STAGES + 3


def test_every_skill_and_foe_is_whole():
    kinds = {"blow", "shot", "spell", "aid"}
    for k, s in T.SKILLS.items():
        assert s["kind"] in kinds and s["about"] and s["lo"] <= s["hi"], k
        assert s["status"] is None or s["status"][0] in T.STATUS, k
    for k, c in T.CLASSES.items():
        assert set(c["starts"] + c["learns"]) <= set(T.SKILLS), k
    for k, f in T.FOES.items():
        assert set(f["skills"]) <= set(T.SKILLS), k
    for g in T.GANGS.values():
        assert set(g) <= set(T.FOES)


def test_what_foes_look_like_exists():
    from procibattle import registry
    for k, f in T.FOES.items():
        assert f["asset"][1] in registry.get(f["asset"][0]).variants, k


# --------------------------------------------------------------------------- two bands against each other


def rivals(seed=2, theme="meadow", level=4):
    picks = [{"cls": c} for c in ("knight", "archer", "mage", "rogue")]
    return T.Battle(dict(kind="rout", level=level, seed=seed, theme=theme, limit=20), T.company(picks, level, 1),
                    field=T.Field.even(theme, seed), rivals=T.company(picks, level, 2))


def test_even_ground_is_the_same_from_either_end():
    for theme in T.THEMES:
        for seed in range(4):
            f = T.Field.even(theme, seed)

            def turn(c, f=f):
                return f.w - 1 - c[0], f.d - 1 - c[1]
            assert f.posts == [turn(c) for c in f.starts]
            assert {turn(c): t["kind"] for c, t in f.things.items()} == {c: t["kind"] for c, t in f.things.items()}
            assert all((f.h(c), f.on(c)) == (f.h(turn(c)), f.on(turn(c))) for c in f._cells())
            assert set(f.posts) <= set(f.spread(f.starts[0]))
            assert f.ascii() == T.Field.even(theme, seed).ascii()


def test_a_company_for_one_battle():
    band = T.company([{"cls": "mage", "skills": ["blink"]}, {"cls": "bard"}], 5, 3)
    assert band[0].skills == ["spark", "firebolt", "blink", "frost"] and len(band[1].skills) == 4
    assert band[0].title != band[1].title
    for bad in ([], [{"cls": "wolf"}], [{"cls": ["mage"]}], [{"cls": "mage", "skills": ["blink"] * 2}],
                [{"cls": "mage", "skills": ["guard"]}], [{"cls": "mage", "skills": ["blink", "gust", "frost"]}],
                [{"cls": "mage"}] * 7, "mage"):
        with pytest.raises((ValueError, TypeError)):
            T.company(bad, 5)
    for level in (0, 99, 2.5, True, None):
        with pytest.raises(ValueError):
            T.company([{"cls": "mage"}], level)


def test_rivals_take_turns():
    b = rivals()
    assert all(u.awake for u in b.units) and (len(b.heroes()), len(b.heroes(1))) == (4, 4)
    theirs = b.heroes(1)[0]
    far = next(c for c in b.reach(theirs) if c != theirs.at)
    assert not b.move(theirs, far)                              # it isn't their turn
    b.end_turn()
    assert (b.side, b.round) == (1, 1)
    assert b.move(theirs, far) and b.undo(theirs)
    ours = b.heroes()[0]
    assert not b.move(ours, next(c for c in b.reach(ours) if c != ours.at))
    b.end_turn()
    assert (b.side, b.round) == (0, 2)


def test_rivals_fight_it_out_the_same_at_both_ends():
    for seed, theme in enumerate(list(T.THEMES)[:4]):
        a = rivals(seed, theme)
        b = T.Battle.from_dict(json.loads(json.dumps(a.to_dict())))
        for _ in range(60):
            if a.over:
                break
            T.Bot(a).turn()
            T.Bot(b).turn()
            assert json.dumps(a.to_dict()) == json.dumps(b.to_dict())
            b = T.Battle.from_dict(json.loads(json.dumps(b.to_dict())))
        assert a.over and (a.round > a.limit or bool(a.heroes()) == a.won)


def test_how_rivals_can_end_it():
    for side in (0, 1):
        b = rivals()
        b.give_up(side)
        assert (b.over, b.won) == (True, side == 1)
    b = rivals()                                                # out of time: whoever's in better shape
    b.heroes()[0].hp = 1
    for _ in range(2 * b.limit):
        b.end_turn()
    assert (b.over, b.won) == (True, False)
    b = rivals()                                                # everybody at once: whoever's turn it was
    for u in b.units[1:]:
        u.down = True
    b.units[0].hp = 1
    b._hurt(b.units[0], 5)
    assert (b.over, b.won) == (True, True)
