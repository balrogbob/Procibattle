"""procibattle.shooter: the waves, flying and firing, what hits what, bosses, saving, and whole campaigns."""

import math

import pytest

from procibattle import shooter as S


def play(run, seconds, **kw):
    """Steps a run for a while; the events."""
    out = []
    for _ in range(int(seconds * 60)):
        run.step(1 / 60, **(kw or S.autopilot(run)))
        out += run.pop_events()
    return out


def quiet(**kw):
    """A run with no waves, you on the field."""
    run = S.Run(**kw)
    run.waves, run.boss_at = [], 1e9
    play(run, 3.5, fire=False)
    return run


@pytest.mark.parametrize("theme", S.STAGES)
def test_waves(theme):
    for seed in range(4):
        ws, boss = S.waves(theme, seed)
        assert ws == S.waves(theme, seed)[0] and ws != S.waves(theme, seed + 1)[0]
        assert [w["at"] for w in ws] == sorted(w["at"] for w in ws) and ws[-1]["at"] < boss
        assert {w["kind"] for w in ws} <= set(S.POOLS[theme]) | {"carrier", "turret_pod"}
        assert sum(w["drop"] == "weapon" for w in ws) >= 3
        for w in ws:
            assert all(abs(w["x"] + x) < S.HALF_W for x, _ in w["form"]), w
        assert any(w["kind"] == "turret_pod" for w in ws) == (theme != "space")


@pytest.mark.parametrize("ship", S.SHIPS)
def test_guns_grow(ship):
    done = []
    for power in range(1, S.MAX_POWER + 1):
        run = quiet(ship=ship)
        run.power = power
        run.step(1 / 60, fire=True)
        done.append(sum(s.dmg for s in run.shots) / run.player.cool)
    assert done == sorted(done) and done[-1] > done[0] * 1.8
    run = quiet(ship=ship)
    assert not run.shots


def test_flying():
    run = quiet()
    x, z = run.player.x, run.player.z
    play(run, 0.5, move=(1.0, 0.0), fire=False)
    assert run.player.x > x + 4 and run.player.bank > 0.5 and run.player.z == z
    x = run.player.x
    play(run, 0.2, move=(-1.0, 0.0), fire=False, focus=True)
    assert 0.5 < x - run.player.x < run.top_speed * 0.2 * 0.6
    play(run, 3.0, move=(1.0, 1.0), fire=False)
    assert run.player.x == S.HALF_W - 0.8 and run.player.z == S.HALF_L - 2.0
    x = run.player.x
    run.step(1 / 60, fire=False, nudge=(-50.0, 0.0))                # a finger can't fling it across at once
    assert x - run.player.x <= run.top_speed * 2.0 / 60 + 1e-6


def test_hits_drops_and_score():
    run = quiet(ship="interceptor")
    run.squads[0] = [2, 0, "shield"]
    for x in (0.0, 0.6):
        f = run._spawn("fighter", run.player.x + x, 0.0, squad=0)
        f.t, f.speed, f.cool = 0.0, 0.0, 99.0
    run.mult = 2.5
    events = play(run, 2.0, move=(0.0, 0.0), fire=True)
    kinds = [e[0] for e in events]
    assert kinds.count("kill") == 2 and "wave" in kinds and run.kills == 2
    assert run.score >= 2 * (2 * 120 + 200)
    play(run, 6.0, move=(0.0, 0.0), fire=False)
    assert run.shield == 1 and run.mult > 2.5                       # what they carried came to you


def test_laser_goes_through():
    run = quiet(ship="delta")
    a = run._spawn("carrier", run.player.x, -4.0)
    b = run._spawn("carrier", run.player.x, 4.0)
    for f in (a, b):
        f.speed, f.cool, f.x0 = 0.0, 99.0, f.x
    for _ in range(30):
        run.step(1 / 60, fire=True)
    assert a.flash > 0 or a.hp < 60
    assert b.hp < 60


def test_being_hit():
    run = quiet(ship="gunship")                                     # it has a shield
    lives = run.lives
    run._orb(run.player.x, run.player.z + 1.0, 0.0)
    assert [e[0] for e in play(run, 0.4, fire=False)] == ["shield"] and run.lives == lives and run.shield == 0
    play(run, 1.5, fire=False)
    run.power, run.mult = 4, 6.0
    run._orb(run.player.x, run.player.z + 1.0, 0.0)
    events = play(run, 0.4, fire=False)
    assert ("lost",) == events[0][:1] and (run.lives, run.power, run.mult) == (lives - 1, 3, 3.0)
    play(run, 4.0, fire=False)
    assert run.player.dead <= 0 and run.state == "play"
    run.lives = 1
    run.player.safe = 0.0
    run._orb(run.player.x, run.player.z + 1.0, 0.0)
    assert play(run, 2.0, fire=False)[-1] == ("over",) and run.state == "over"
    t = run.t
    run.step(0.1)
    assert run.t == t                                               # nothing moves once it's over


def test_graze_and_bomb():
    run = quiet()
    run._orb(run.player.x + 0.9, run.player.z + 3.0, 0.0)
    events = play(run, 0.8, fire=False)
    assert [e[0] for e in events] == ["graze"] and run.grazes == 1 and run.mult > 1.0
    for k in range(30):
        run._orb(k * 0.5 - 7, 5.0, 0.0)
    f = run._spawn("bomber", 5.0, 10.0)
    run.step(1 / 60, fire=False, bomb=True)
    assert not run.orbs and f.hp <= 0 and run.bombs == run.bombs_full - 1 and run.items


@pytest.mark.parametrize("stage", range(4))
def test_bosses(stage):
    run = S.Run(seed=1, ship="striker", stage=stage)
    run.waves, run.boss_at, run.power, run.lives = [], 1.0, 5, 50
    kinds, orbs, xs = set(), set(), []
    for _ in range(60 * 150):
        run.step(1 / 60, **S.autopilot(run))
        kinds |= {e[0] for e in run.pop_events()}
        orbs |= {o.kind for o in run.orbs}
        if run.boss is not None and run.boss.ready:
            xs.append(run.boss.x)
        if run.state != "play":
            break
    assert run.state == ("won" if stage == 3 else "clear"), run.boss.hp
    assert {"boss", "phase", "bossdown"} <= kinds and len(orbs) >= 2
    assert run.boss.phase == len(S.BOSS_PLANS[run.boss.kind]) - 1 and max(xs) - min(xs) > 1.0


def test_the_serpent_bends_as_its_model_does():
    import numpy as np
    from procibattle.mesh import euler
    run = S.Run(stage=1)
    run._boss()
    b = run.boss
    b.x, b.z, b.bend = 0.0, 0.0, [0.1 * (-1) ** k + 0.05 for k in range(S.SEGMENTS)]
    model, at = S.boss_model("serpent"), np.eye(4)
    for k, (x, z, r) in enumerate(run.segments()):
        part = model.parts[f"seg_{k}"]
        local = np.array(euler([0.0, b.bend[k], 0.0]))
        local[:3, 3] = part.offset
        at = at @ local
        middle = at @ np.array([0.0, 0.0, 0.9 * r, 1.0])
        assert math.hypot(middle[0] - x, middle[2] - z) < 0.05, k


def test_same_seed_same_run_and_saves():
    a, b = S.Run(5, "delta"), S.Run(5, "delta")
    play(a, 25)
    play(b, 25)
    assert (a.score, a.player.x, len(a.orbs)) == (b.score, b.player.x, len(b.orbs)) and a.score > 0
    kept = a.save()                                                 # as the stage began
    assert kept["score"] == 0 and kept["stage"] == 0
    a.state = "clear"
    a.power = 4
    a.next_stage()
    c = S.Run.load(a.save())
    assert (c.theme, c.score, c.power, c.state) == ("forest", a.score, 4, "play") and c.waves == a.waves


@pytest.mark.parametrize("ship,level", [("interceptor", "easy"), ("gunship", "normal")])
def test_a_campaign_can_be_won(ship, level):
    run = S.Run(2, ship, level)
    for _ in range(60 * 900):
        run.step(1 / 60, **S.autopilot(run))
        if run.state == "clear":
            run.next_stage()
        elif run.state != "play":
            break
    assert run.state == "won" and run.stage == 3 and run.score > 200_000


def test_endless_goes_round():
    run = S.Run(1, mode="endless", stage=3)
    rank = run.rank
    run.boss_at, run.waves = 0.5, []
    play(run, 1.0)
    run._hurt(run.boss, 1e9)
    assert run.state == "clear"
    run.next_stage()
    assert (run.stage, run.loop, run.theme) == (0, 1, "ocean") and run.rank > rank
    with pytest.raises(ValueError):
        S.Run(ship="kite")


def test_one_more_ship():
    """Run.ask: a game may give one more ship when the last one's gone, and clear_stage() wins the stage."""
    run, said = S.Run(1), []
    run.ask = lambda die, live: said.append((die, live))
    run.lives, run.player.dead = 0, 0.01
    run.step(1 / 60)
    assert said and run.state == "play"
    said[-1][1]()
    run.step(1 / 60)
    assert run.state == "play" and run.lives == 1 and run.player.dead <= 0
    run.clear_stage()
    assert run.state == "clear" and not run.orbs
