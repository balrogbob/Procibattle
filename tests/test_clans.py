"""Pirate clans: how they grow, what they build in asteroids, and what's had for getting rid of one."""
import json

import pytest

from procibattle import anchorage, clans, deepspace as ds, skirmish
from procibattle.universe import Universe


def grown(stage, seed=3):
    """A universe with a clan that's got so far; nobody else's about."""
    u = Universe(seed)
    for i in list(u.clans)[1:]:
        del u.clans[i]
    i = next(iter(u.clans))
    c = u.clans[i]
    c["hoard"] = 0.0
    while c["stage"] < stage:
        c["ships"], c["hoard"] = clans.FULL[c["stage"]], clans.HOARD[c["stage"] + 1] + 1.0
        u._clans_step(5.0)
    for _ in range(40):
        u._clan_base_step(i, c)
    return u, i, c


def at_base(u, i, off=(0.0, 900.0, 2500.0)):
    p = u.clan_base(i)
    u.you.system, u.you.place = p.system, ""
    sc = skirmish.Scene(u)
    sc.enter(p.system, at=ds.add(p.at, off), ahead=ds.unit(ds.mul(off, -1.0)))
    for _ in range(25):
        sc.step(0.05)
    return sc, p


def test_they_begin_small():
    u = Universe(5)
    assert u.has_clans and len(u.clans) >= 1
    for i, c in u.clans.items():
        home, out = u.clan_fleet(i)
        assert c["stage"] == 1 and 25 <= c["ships"] <= clans.FULL[1] and home + out == c["ships"] and not c["base"]
        assert c["home"] not in u.capital.values() and i in u.clans_near(c["home"])
    raids = [a for a in u.agents.values() if a.job == "raid"]
    assert raids and all(a.plan["clan"] in u.clans for a in raids)


def test_what_they_lose_is_made_good_by_the_week():
    u, i, c = grown(1)
    c["ships"] = 20
    for _ in range(round(clans.WEEK / 5)):
        u._clan_grows(i, c, 5.0)
    assert 24 <= c["ships"] <= 26
    c["ships"] = clans.FULL[1]
    u._clan_grows(i, c, 5.0)
    assert c["ships"] == clans.FULL[1] and c["stage"] == 1


@pytest.mark.parametrize("stage,parts", [(2, {"dock", "turret", "quarters"}), (3, {"capital", "stores"}),
                                         (4, {"factory"}), (5, {"yard"})])
def test_they_build(stage, parts):
    u, i, c = grown(stage)
    p = u.clan_base(i)
    have = {r[0] for r in anchorage.rows(p)}
    assert c["stage"] == stage and p.owner == "reavers" and p.system == c["home"] and parts <= have
    boxes = [q.box for q in anchorage.parts_of(p)]
    assert all(b[0][1] > -60 for b in boxes)
    assert any("clan" in n for _, n in u.news)
    back = Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert back.clans == u.clans and back.clan_base(i).has == json.loads(json.dumps(p.has))


def test_a_shipyard_makes_them_out_of_what_was_robbed():
    u, i, c = grown(5)
    c["ships"], c["hoard"] = 500, 300.0
    for _ in range(round(clans.WEEK / 5)):
        u._clan_grows(i, c, 5.0)
    first = c["ships"]
    assert 505 < first < 560 and c["hoard"] < 60
    c["hoard"] = 8000.0
    for _ in range(round(clans.WEEK / 5)):
        u._clan_grows(i, c, 5.0)
    assert c["ships"] > first + 200


def test_a_small_one_is_worth_a_bounty():
    u, i, c = grown(1)
    c["ships"] = 3
    money = u.you.money
    u.clan_lost(i, 2, "league")
    assert c["ships"] == 3                               # (others never get the last of them)
    u.clan_lost(i, 3, "you")
    assert c["gone"] == "over" and not u.clan_out(i) and u.you.money > money + 1000 and not u.clans_near(c["home"])
    assert c["name"] in u.you.more["clans_beaten"]
    u.time = c["until"] + 1.0
    u._clans_step(5.0)
    assert i not in u.clans and any(k["ships"] < 20 for k in u.clans.values())


@pytest.mark.parametrize("what", ["bounty", "base"])
def test_a_base_is_yours_for_the_asking(what):
    u, i, c = grown(3)
    p, money = u.clan_base(i), u.you.money
    c["yours"] = c["lost"] = 40
    u.clan_lost(i, c["ships"], "you")
    assert u.rewards() == [i] and u.reward(i)["base"] is p
    assert u.take_reward(i, what) and not u.rewards() and not u.take_reward(i, what)
    if what == "base":
        assert p.owner == "you" and p.kind == anchorage.KIND and u.you.money == money
        assert u.free_slots(p, "factory") and not u.may_join(p, "factory", u.free_slots(p, "factory")[0])
    else:
        assert p.owner != "you" and p.owner != "reavers" and u.you.money == money + clans.BOUNTY[3]


def test_without_its_base_it_is_a_small_one_again():
    u, i, c = grown(4)
    p, n = u.clan_base(i), c["ships"]
    u.ruin(p, "you")
    u._clans_step(5.0)
    assert c["stage"] == 1 and not c["base"] and 0 < c["ships"] < 0.8 * n
    for _ in range(60):
        u._clans_step(60.0)
    assert clans.FULL[1] <= c["ships"] < 0.8 * n


def test_at_the_base():
    u, i, c = grown(3)
    sc, p = at_base(u, i)
    k = sc.rock_of(p)
    assert k is not None and k.size >= clans.BIG[0]
    assert sc.den_near() == (i, p)
    b = sc.base_on(k)
    assert b is not None and b.by == p.name and len(b.building.steps) > 10
    w = sc.work_on(k)
    assert float(w.face([b.door(w)])[0]) > 1.0           # (there's a way in from outside)
    assert b.air.kind((-1.5, -7.0, 0.0)) == "chamber" and b.air.kind((-1.5, -3.0, 0.0)) == "shaft"
    # it stands on the rock: its foot is at the face
    foot = sc.in_rock(k, sc.rel(sc.spot(p, (0.0, -anchorage.neck(p), 0.0))))
    assert abs(float(w.face([foot])[0])) < 12.0
    # fought, it sends out what it has
    before = c["ships"]
    m = sc.besiege(p)
    m.angry, m.calm = True, 0.0
    for _ in range(60):
        m.calm = 0.0
        sc.hull = 1.0
        sc.step(0.05)
    those = [o for o in sc.movers.values() if o.side == "reavers" and not o.fort and not o.into and not o.agent]
    assert those and all(o.quarry == 0 for o in those)
    sc.hurt(those[0], 1e9)
    assert c["ships"] == before - 1 and c["yours"] >= 1
    # and when it's yours, so are the rooms in the rock
    u.seize(p)
    sc._dens()
    assert sc.base_on(k).by == ""


def test_nobody_lies_in_wait_where_there_are_none():
    u, i, c = grown(1)
    sc = skirmish.Scene(u)
    far = next(s.id for s in u.systems if i not in u.clans_near(s.id) and not s.inside)
    sc.enter(far, at=(4e8, 4e8, 4e8))
    assert sc.ambush() == [] and sc.ambush(["fighter"])
    sc.enter(c["home"], at=(4e8, 4e8, 4e8))
    assert len(sc.ambush()) >= 2


def test_without_the_feature_they_come_from_nowhere():
    u = Universe(3, plan={"off": ["clans"]})
    assert not u.has_clans and not u.clans
    raids = [a for a in u.agents.values() if a.job == "raid"]
    assert raids and not any("clan" in a.plan for a in raids)
    old = Universe(3).to_dict()
    del old["you"]["more"]["clans"]                      # (one kept from before there were any)
    assert Universe.from_dict(old).clans
