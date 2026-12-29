"""Going over with the marines: the pod, the fight aboard, and what it costs."""
import json
import math

import pytest

from procibattle import boarding as B, crew, deepspace as ds, outland as O, skirmish, storming as S, universe as U
from procibattle.hifi import habitat, hulls, stations
from test_boarding import marines, open_up, ready
from test_fleets import fly, of, space

DT = 1 / 30


@pytest.fixture(scope="module")
def rooms():
    return {k: habitat.aboard(hulls.make(k, "patched", 0, 0.2)) for k in ("frigate", "corvette", "hauler")}


def away(n=20, level=2, kind="frigate"):
    u, sc, e = ready(kind, n=n, level=level)
    open_up(sc, e)
    r = sc.go_along()
    return u, sc, e, r


def aboard(rooms, n=20, level=2, kind="frigate"):
    u, sc, e, r = away(n, level, kind)
    sc.auto = ("pod", e.id)
    out = fly(sc, 120, lambda: r.state == "fight")
    assert ("storm", e.id) in out
    return u, sc, e, r, sc.go_in(rooms[kind], "reavers")


def play(sc, f, t, hand=None, until=None):
    out = []
    for _ in range(int(t / DT)):
        if hand:
            hand(f)
        f.step(DT)
        out += f.take()
        sc.step(DT)
        out += sc.events
        sc.events.clear()
        if until and until():
            break
    return out


def shooter(f):
    """Somebody who plays it middling well: goes for the nearest, and shoots."""
    foes = sorted((math.dist(o.at, f.at), o.id, o) for o in f.up("theirs"))
    g = O.foot(f.u)
    if not foes:
        return
    d, _, o = foes[0]
    if d < 30 and f.sees(f.at, o.at):
        a, h = f.eye(), o.y + 1.1
        want = math.atan2(o.at[0] - a[0], o.at[1] - a[2]), math.atan2(h - a[1], d)
        f.yaw += math.remainder(want[0] - f.yaw, 2 * math.pi) * 0.2
        f.pitch += (want[1] - f.pitch) * 0.2
        f.shoot(DT, abs(math.remainder(want[0] - f.yaw, 2 * math.pi)) < 0.05)
    else:
        f.shoot(DT, False)
        if g["shield"] > 30 and f.t % 3 < 1.5:
            path = f.path(f.at, o.at)
            if path:
                f.yaw = math.atan2(path[0][0] - f.at[0], path[0][1] - f.at[1])
                f.walk((0.0, 1.0), DT, False)


def test_you_fly_a_pod():
    u, sc, e, r = away()
    old = u.you.ships[0]
    assert sc.podded and u.ship.kind == S.POD and r.you and len(r.mine) == S.WITH and len(r.pods) == 2
    assert of(sc, old) and old.crew and sc.go_along(e) is None and not sc.bail()
    fly(sc, 3)
    assert r.state == "away" and sc.clamped is None
    sc.auto = ("pod", e.id)
    out = fly(sc, 60, lambda: sc.clamped)
    assert ("clamped", e.id) in out and sc.hull == 1.0 and not any(o[0] == "bump" for o in out)
    fly(sc, 1)
    assert r.state == "breach" and r.left > 10                # (longer than anybody likes)
    e.ship.vel = (30.0, 0.0, 0.0)
    was = sc.rel(e.ship.at)
    fly(sc, 5)
    assert math.dist(was, sc.rel(e.ship.at)) < 0.5            # it hangs on
    U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))


def test_too_fast_is_no_way_to_arrive():
    u, sc, e, r = away()
    sc.ship.at = sc.space.move(e.ship.at, (0.0, 0.0, -400.0))
    sc.ship.vel, sc.ship.assist = ds.add(e.ship.vel, (0.0, 0.0, 300.0)), False
    out = fly(sc, 2.5)
    assert any(o[0] == "bump" for o in out) and (sc.hull < 1.0 or sc.suited)


def test_the_others_wait_but_not_for_ever():
    u, sc, e, r = away()
    sc.ship.assist = True
    out = fly(sc, S.PATIENCE + 30, lambda: not r.you)
    assert not r.you and len(r.men) == 11 and any("without you" in o[2] for o in out if o[0] == "say")
    fly(sc, 3)
    assert r.state == "breach" and not sc.within


def test_the_pod_is_shot_down():
    """A chance is left you: you're out there in your suit."""
    u, sc, e, r = away()
    old = u.you.ships[0]
    sc.hurt_you(1e9)
    out = fly(sc, 1)
    assert sc.suited and not r.you and len(r.men) == 11 and len(old.crew) == 11
    assert any(o[0] == "bailed" for o in out) and not any(o[0] in ("died", "slain") for o in out)
    assert not any(c.kind == S.POD for c in u.you.ships) and old in u.you.ships
    assert len(r.pods) == 2


def test_changing_your_mind():
    u, sc, e, r = away()
    old = u.you.ships[0]
    c = sc.go_home()
    assert c is old and u.ship is old and sc.raid is None and len(old.crew) == 20 and not sc.podded
    assert not any(c.kind == S.POD for c in u.you.ships)
    fly(sc, 1)


def test_the_paths_go_round_things(rooms):
    u, sc, e, r, f = aboard(rooms)
    for room in f.inn.rooms:
        to = f._cell(room.middle)
        at = to[0] * S.STEP, to[1] * S.STEP
        path = f.path(f.at, at)
        assert path or math.dist(f.at, at) < 1, room.name
        last = f.at
        for p in path:
            assert f.inn.floor(*p, 0.2) is not None
            last = p
        assert math.dist(last, at) < 0.5


def test_a_ship_is_stormed(rooms):
    """With a gun in a middling hand, and the marines."""
    u, sc, e, r, f = aboard(rooms, n=24, level=3)
    n, old = r.was[1], u.you.ships[0]
    assert len(f.up("yours")) == S.ABREAST and len(f.up("theirs")) == S.MEET and sc.within
    for o in f.folk:
        assert f.inn.floor(*o.at, 0.2) is not None and (o.side == "yours" or math.dist(o.at, f.at) > 5)
    hull = sc.hull
    sc.hurt_you(1e9)                                          # (nobody shoots at an empty pod)
    assert sc.hull == hull
    out = play(sc, f, 400, shooter, lambda: f.over)
    assert f.over == "won", (r.was, len(r.men), f.theirs_left)
    fell = [o for o in out if o[0] == "fell"]
    assert any(o[2] == "theirs" and o[4] for o in fell) and len([o for o in fell if o[2] == "theirs"]) <= n
    out += play(sc, f, 1)
    c = u.you.ships[-1]
    assert ("ours", e.name) in out and c.kind == "frigate" and c.prize and sc.raid is None
    assert sum(h.job == "marine" for h in old.crew) == len(r.men) < 24
    assert sc.clamped and sc.clamped[0] == of(sc, c).id
    f.at = next(s for s in f.spots if s.what == "helm").at
    assert f.near() == "helm"
    f.at = f.door
    assert f.near() == "pod"
    assert sc.take_helm() is c and u.ship is c and not sc.podded and not sc.within and of(sc, old)
    fly(sc, 2)


def test_and_back_to_your_own(rooms):
    u, sc, e, r, f = aboard(rooms, n=24, level=5)
    for o in list(f.up("theirs")):
        f._hit(o) if o.hits == 1 else [f._hit(o) for _ in range(o.hits)]
    f.theirs = []
    out = play(sc, f, 1)
    assert f.over == "won" and any(o[0] == "won" for o in out)
    assert sc.go_home() is u.you.ships[0] and len(u.you.ships) == 2 and not sc.within


def test_knives_and_grenades(rooms):
    u, sc, e, r, f = aboard(rooms)
    o = f.up("theirs")[0]
    f.folk = [o]
    f.theirs, o.hits, o.at = [], 9, (f.at[0], f.at[1])
    way = next(w for w in ((0, 1), (1, 0), (0, -1), (-1, 0)) if f.sees(f.at, (f.at[0] + w[0] * 4, f.at[1] + w[1] * 4)))
    o.at = f.at[0] + way[0] * 0.8, f.at[1] + way[1] * 0.8
    hand, ahead = (f.at[0], f.y + 1.2, f.at[1]), (way[0], 0.0, way[1])
    assert f.stab(hand, (-way[0], 0.0, -way[1])) is None and f.stab(hand, ahead) is o
    f.stab(hand, ahead)
    assert o.hits == 8 and ("hit", o.id) in f.events                     # (it takes a couple)
    o.at = f.at[0] + way[0] * 4, f.at[1] + way[1] * 4
    u.you.pack["grenade"] = 1
    was = o.hits
    assert f.throw((f.at[0], f.y + 1.4, f.at[1]), (way[0] * 8.0, 2.0, way[1] * 8.0)) and not f.throw()
    for _ in range(int(3 / DT)):
        f._grenades(DT)
    booms = [e for e in f.events if e[0] == "boom"]
    assert len(booms) == 1 and not f.live and o.hits < was and f.clear(booms[0][1][0], booms[0][1][2])


def test_you_die_in_there(rooms):
    u, sc, e, r, f = aboard(rooms, n=2, level=1)
    out = play(sc, f, 240, until=lambda: f.over)              # you stand there
    assert f.over == "lost" and any(o[0] == "slain" for o in out)
    out += fly(sc, 0.2)
    assert ("slain", e.name) in out and sc.raid is None and not any(o[0] == "died" for o in out)


def test_the_last_one_standing(rooms):
    """With the marines gone it isn't over."""
    u, sc, e, r, f = aboard(rooms, n=3, level=1)
    for o in f.up("yours"):
        f._hit(o)
    play(sc, f, 0.5)
    assert not r.men and not f.over and sc.raid is r
    f.theirs = []
    for o in f.up("theirs"):
        o.hits = 1
        f._hit(o)
    out = play(sc, f, 0.5)
    assert f.over == "won" and any("nobody else left" in o[2] for o in out if o[0] == "say")


def test_falling_back(rooms):
    u, sc, e, r, f = aboard(rooms)
    play(sc, f, 5)
    left = len(r.men)
    c = sc.go_home()
    assert c is u.you.ships[0] and sc.raid is None and len(c.crew) == left and e.id in sc.movers


def test_the_other_decks_fight_too(rooms):
    u, sc, e, r, f = aboard(rooms, n=60, level=2)
    f.theirs += [2] * 40
    rest, theirs = len(f.rest), len(f.theirs)
    assert rest == 60 - S.WITH - (S.ABREAST - S.WITH)
    out = play(sc, f, 30)
    assert len(f.rest) < rest and len(f.theirs) < theirs and out


def test_a_station(rooms):
    u, sc, _ = space(flown="cruiser")
    p = min((p for p in u.spots() if p.dock and p.kind != "citadel"), key=lambda p: B.GARRISON[p.kind])
    sc.ship.at = sc.space.move(p.at, (0.0, 0.0, 2500.0))
    sc.near = [p]
    marines(u.ship, 90, 5)
    m = sc.besiege(p)
    m.turrets = 1e9
    fly(sc, 0.2)
    m.shield = 0.0
    r = sc.go_along()
    sc.auto = ("pod", m.id)
    fly(sc, 200, lambda: r.state == "fight")
    assert r.state == "fight"
    f = sc.go_in(stations.make(p.kind, p.looks, p.seed % 3, 0.2).inside(), p.owner)
    assert all(f.path(f.at, r.middle) or f._cell(r.middle) is None for r in f.inn.rooms if r.name != "bay")
    play(sc, f, 10, shooter)
    f.theirs = []
    for o in f.up("theirs"):
        o.hits = 1
        f._hit(o)
    play(sc, f, 1)
    assert f.over == "won" and p.owner == "you" and sc.clamped[0] == p.id
    assert sc.go_home() is u.you.ships[0] and not sc.podded
    fly(sc, 1)
    assert ds.size(sc.ship.vel) < 1e4


# ------------------------------------------------------------------ from inside
def moored(kind="outpost", men=30, level=3, seed=4, likes=0.4):
    """(universe, scene, the station): docked there in the Marauder."""
    u = U.Universe(seed)
    p = next(p for p in u.places.values() if p.kind == kind and p.owner in U.PEOPLES)
    c = u.ship
    c.kind, c.style = "marauder", "patched"
    c.crew = [crew.Hand(300 + i, f"R{i}", "marine", level) for i in range(men)]
    u.you.likes[p.owner] = likes
    u.you.system, c.system, u.you.place, c.place = p.system, p.system, p.id, p.id
    sc = skirmish.Scene(u)
    assert sc.docked == p.id
    return u, sc, p


@pytest.fixture(scope="module")
def outpost():
    return stations.make("outpost", "league", 0, 0.2).inside()


def test_there_is_one_marauder():
    u = U.Universe(4)
    assert "marauder" in ds.CLASSES and "marauder" not in list(ds.CLASSES) and "marauder" in U.SHIPS
    s = ds.spec_of("marauder")
    assert s["size"] == "M" and s["lands"] and crew.BERTHS["marauder"][1] == 30
    p = u.marauder_at()
    assert p.kind in ("port", "yard") and p.id == U.Universe.from_dict(u.to_dict()).marauder_at().id
    others = [q for q in u.places.values() if q.kind in ("port", "yard") and q is not p]
    assert not any("marauder" in dict(u.for_sale(q)) for q in others)
    u.you.likes[p.owner], u.you.money = 0.2, 2e6
    u.you.system, u.you.place = p.system, p.id
    c = u.buy_ship("marauder")
    assert c.kind == "marauder" and c.place == p.id and u.marauder_at() is None
    assert "marauder" not in dict(u.for_sale(p))
    u.you.ships.remove(c)
    assert u.marauder_at() is not None  # (lost: somebody has her)


def test_a_marauder_has_a_cockpit_and_quarters():
    for style in ("patched", "aumbrel", "grown", "cut", "engine"):
        ship = hulls.make("marauder", style, 0, 0.2)
        rooms = {r.kind for r in habitat.aboard(ship).rooms}
        assert {"cockpit", "quarters"} <= rooms, style


def test_who_may_storm(outpost):
    u, sc, p = moored()
    assert sc.may_storm() == ""
    keep, u.ship.crew = u.ship.crew, []
    assert "no marines" in sc.may_storm() and sc.storm_within(outpost) is None
    u.ship.crew, u.ship.kind = keep, "corvette"
    assert sc.may_storm() is None  # (it takes the Marauder)
    u.ship.kind, p.owner = "marauder", "you"
    assert sc.may_storm() is None


@pytest.mark.parametrize("likes", (0.0, 0.4, 1.0))
def test_they_never_forgive_it(outpost, likes):
    u, sc, p = moored(likes=likes)
    assert not u.hostile("you", p.owner)
    f = sc.storm_within(outpost)
    assert u.hostile("you", p.owner) and u.you.likes[p.owner] <= likes - 0.5 + 1e-9
    assert f is sc.storm and sc.within and not sc.podded and f.chief in f.up("theirs")
    assert math.dist(f.chief.at, f.door) > 15 and f.path(f.door, f.chief.at)


def test_the_chief_falls_and_its_yours(outpost):
    u, sc, p = moored()
    f, owner = sc.storm_within(outpost), p.owner
    likes = u.you.likes[owner]
    f.chief.hits = 1
    f._hit(f.chief, True)
    f.step(0.05)
    assert f.over == "won" and ("chief", f.chief.name) in f.take()
    sc.step(0.05)
    assert p.owner == "you" and sc.raid is None and u.you.likes[owner] == likes
    assert sc.go_home() is u.ship and sc.docked == p.id and not sc.within and len(u.ship.crew) == 30


def test_falling_back_up_the_ramp(outpost):
    u, sc, p = moored()
    sc.storm_within(outpost)
    assert sc.go_home() is u.ship and not sc.docked and not sc.within and sc.raid is None
    assert p.owner != "you" and not sc.ask(p)


def test_dying_in_there_is_the_end(outpost):
    u, sc, p = moored()
    f = sc.storm_within(outpost)
    f.hurt(900.0, "a guard")
    sc.step(0.05)
    assert f.over == "lost" and any(e[0] == "slain" for e in sc.take())


def test_nothing_stands_where_the_ship_does(outpost):
    u, sc, p = moored()
    shut = lambda at: at[0] > 3.0  # noqa: E731
    f = sc.storm_within(outpost, shut=shut)
    assert not any(shut((a * S.STEP, b * S.STEP)) for a, b in f.ways)


def test_low_and_round_corners(rooms):
    """Kneeling, you're harder to hit; what you're behind stops shots; and round a corner there's a head to see."""
    f = aboard(rooms)[-1]
    foe = f.up("theirs")[0]
    y, hits = f.y, []
    f.hurt = lambda n, by="": hits.append(n)
    foe.at, d = f.at, 6.0

    def rate(**how):
        f.low, f.lean, f.cover = how.get("low", 0.0), how.get("lean", (0.0, 0.0)), how.get("cover")
        hits.clear()
        f.events.clear()
        f.rng.seed(4)
        for _ in range(1500):
            f._fires(foe, f, d)
        return len(hits)
    up, down = rate(), rate(low=0.7)
    assert 0.45 * up < down < 0.65 * up
    assert min(e[2][1] for e in f.events) < y + 0.7  # (they aim lower)
    behind = lambda a, b: (1.0, 2.0, 3.0) if b[1] < y + 0.9 else None  # noqa: E731  (a crate)
    assert rate(cover=behind) == up and rate(low=0.7, cover=behind) == 0
    assert all(e[2] == (1.0, 2.0, 3.0) for e in f.events)
    assert f.eye()[1] == pytest.approx(y + 0.92)
    f.low, f.sees = 0.0, lambda a, b: b != f.at  # (a wall in front of you, not of what's a step aside)
    assert f.spied((0.0, 0.0)) == 0
    peek = rate(lean=(0.4, 0.0))
    assert f.spied((0.0, 0.0)) == 1 and 0.35 * up < peek < 0.65 * up
