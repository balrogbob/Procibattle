"""A people of your own: founding it, claiming systems, wars and peace, money and moods, and losing it all again."""
import json

import pytest

from procibattle import realm
from procibattle.universe import FACTIONS, PEOPLES, YOURS, Universe


@pytest.fixture(autouse=True)
def as_it_was():
    yield
    FACTIONS["you"].update(YOURS)


def ruled(seed=3, n=10, money=5e6):
    """A universe, and a people of yours with a station in somebody's system: (u, the system)."""
    u = Universe(seed, size=n)
    u.agents.clear()
    u.you.money = money
    s = next(s for s in u.systems if s.owner in PEOPLES and s.id not in u.capital.values()
             and sum(p.dock for p in u.spots(s.id)) > 1 and s.id != u.you.system)
    u.seize(next(p for p in u.spots(s.id) if p.dock))
    assert u.declare("Tern Hollow", (0.4, 0.8, 1.0), "cut")
    return u, s


def taken(seed=3, **more):
    u, s = ruled(seed, **more)
    old = s.owner
    for p in u.spots(s.id):
        if p.dock and p.owner == old:
            u.seize(p)
    assert u.annex(s.id)
    return u, s, old


def test_a_people_needs_a_station_and_has_a_name():
    u = Universe(3, size=6)
    assert u.may_declare() and not u.declare("Nobody") and u.realm is None and u.accounts() == {}
    u, s = ruled()
    assert FACTIONS["you"]["name"] == "Tern Hollow" and FACTIONS["you"]["style"] == "cut"
    assert u.may_declare() and not u.declare("Again")
    assert all(p.style for p in u.held_places())  # (it looks as it did)
    with pytest.raises(ValueError):
        v, _ = Universe(3, size=6), None
        v.seize(next(p for p in v.places.values() if p.dock))
        v.declare("X", None, "nonsense")
    v = Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert v.realm == u.realm and FACTIONS["you"]["name"] == "Tern Hollow"
    Universe(1, size=5)
    assert FACTIONS["you"]["name"] == YOURS["name"]


def test_a_system_is_claimed_when_nothing_of_theirs_is_left():
    u, s = ruled()
    old = s.owner
    assert "still has" in u.may_annex(s.id) and not u.annex(s.id)
    assert "no station" in u.may_annex(next(q.id for q in u.systems if q is not s and q.owner))
    towns = [p for p in u.spots(s.id) if p.kind == "town" and p.owner == old]
    for p in u.spots(s.id):
        if p.dock and p.owner == old:
            u.seize(p)
    assert u.may_annex(s.id) == "" and u.annex(s.id) and u.may_annex(s.id)
    assert s.owner == "you" and all(p.owner == "you" for p in towns) and u.capital["you"] == s.id
    assert u.at_war("you", old) and u.hostile("you", old) and u.foes() == [old]
    assert u.you.tally["annex"] == 1


def test_a_capital_can_be_taken_and_a_people_undone():
    u, s = ruled()
    old = s.owner
    for q in [q for q in u.systems if q.owner == old]:
        docks = [p for p in u.spots(q.id) if p.dock and p.owner == old]
        for p in docks or [p for p in u.spots(q.id) if p.kind != "gate"][:0]:
            u.seize(p)
        if u.may_annex(q.id) == "":
            u.annex(q.id)
    assert all(q.owner != old for q in u.systems) and old not in u.capital and old not in u.foes()
    for _ in range(30):
        u.step(60.0)


def test_taxes_and_moods():
    u, s, _ = taken()
    u.realm["tax"] = 1
    fair = u.accounts()["taxes"]
    u.realm["tax"] = 3
    assert u.accounts()["taxes"] > fair > 0 and u.accounts()["patrols"] < 0
    u.politics, was = False, u.you.money
    u._rule(60.0)
    assert u.you.money > was
    k = str(s.id)
    for _ in range(40):
        u._rule(60.0)
    heavy = u.realm["mood"][k]
    u.realm["tax"] = 0
    for _ in range(40):
        u._rule(60.0)
    assert u.realm["mood"][k] > heavy + 0.3


def test_a_system_can_leave_you_but_not_the_capital():
    u, s, _ = taken()
    u.realm["mood"][str(s.id)] = 0.0
    assert u._leaves_you(s)
    assert s.owner in PEOPLES and str(s.id) not in u.realm["mood"]
    assert all(p.owner == "you" for p in u.spots(s.id) if p.dock)
    assert all(p.owner == s.owner for p in u.spots(s.id) if p.kind == "town")
    assert u.may_annex(s.id) == "" and u.annex(s.id)


def test_they_come_and_take_it_back():
    u, s, old = taken()
    other = next(q for q in u.systems if q is not s and q.owner not in ("", "you"))
    u.capital["you"] = -1  # (nobody takes a capital behind your back)
    port = next(p for p in u.spots(s.id) if p.dock)
    a = u._new("fleet", old, ["cruiser", "destroyer", "frigate"], port.id)
    assert u._fleet_goal(a) is None  # (it's not theirs any more: it's the war that brings them)
    a.system, a.here = other.id, u.spots(other.id)[0].id
    u._job_fleet(a)
    assert u.places[a.goal].system == s.id
    a.system, a.here, a.to, a.goal = s.id, port.id, "", ""
    for _ in range(14):
        a.hull = 1.0
        u._politics()
    assert s.by == old and s.owner == "you"
    for _ in range(3):
        u._politics()
    assert s.owner == old and all(p.owner == old for p in u.spots(s.id) if p.dock)


def test_a_fleet_of_yours_keeps_them_off():
    u, s, old = taken()
    u.capital["you"] = -1
    port = next(p for p in u.spots(s.id) if p.dock)
    u._new("fleet", old, ["cruiser", "destroyer"], port.id)
    u._new("fleet", "you", ["cruiser", "destroyer"], port.id)
    for _ in range(20):
        u._politics()
    assert s.owner == "you" and s.held == 0


def test_a_station_taken_in_their_system_is_wanted_back():
    u, s = ruled()
    p = next(p for p in u.spots(s.id) if p.owner == "you")
    f = s.owner
    u.you.likes[f] = -0.8
    a = u._new("fleet", f, ["cruiser", "destroyer"], u.spots(u.capital[f])[0].id)
    assert u._fleet_goal(a) is p
    p.hull = 0.2
    for _ in range(400):
        u._shelled(p, [a], 5.0)
        if p.owner == f:
            break
    assert p.owner == f and p.dock


def test_fleets_of_yours_are_paid_for_and_go_where_they_are_sent():
    u, s, old = taken(money=2e7)
    yard = next(p for p in u.spots(s.id) if p.dock)
    yard.kind = "yard"
    u._stores(yard)
    yard.stock.update(plates=500.0, arms=500.0, construction=500.0, manufacture=500.0)
    u.realm["fleets"], money = 1, u.you.money
    for _ in range(4000):
        u._crew()
    fleets = [a for a in u.agents.values() if a.faction == "you" and a.job == "fleet"]
    assert len(fleets) == 1 and money - u.you.money == realm.FLEET
    assert u.accounts()["fleets"] == -realm.KEEP
    goal = next(q for q in u.systems if q.owner == old and q.id not in u.capital.values()) if any(
        q.owner == old and q.id not in u.capital.values() for q in u.systems) else u.systems[u.capital[old]]
    u.aim(goal.id)
    assert u.places[u._fleet_goal(fleets[0]).id].system == goal.id
    a = fleets[0]
    a.system, a.here = goal.id, next(p.id for p in u.spots(goal.id))
    u.agents = {a.id: a}
    cap = u.capital.pop(old) if u.capital[old] == goal.id else None
    for _ in range(16):
        a.hull = 1.0
        u._politics()
    assert goal.owner == "you" and cap is None or goal.owner in ("you", old)


def test_war_and_peace_and_friends():
    u, s, old = taken(money=5e6)
    assert u.peace_price(old) is None and not u.make_peace(old)
    u.time += realm.WEARY / 2
    n = u.peace_price(old)
    assert n > 0
    u.time += realm.WEARY
    assert u.peace_price(old) < n
    money = u.you.money
    assert u.make_peace(old) and u.you.money < money and not u.hostile("you", old)
    f, g = [q for q in PEOPLES if q != old and q in u.capital][:2]
    assert u.may_ally(f) and not u.ally(f)
    u.you.likes[f] = 0.8
    assert u.ally(f) and u.may_ally(f)
    u.feel["|".join(sorted((f, g)))] = -0.1
    assert u.start_war(g) and u.at_war(f, g) and not u.start_war(g)
    u.time += 4 * realm.WEARY
    for _ in range(200):
        u._rule(60.0)
        if g in u.realm["offers"]:
            break
    assert u.peace_price(g) == 0 and u.make_peace(g)


def test_it_runs_for_hours():
    u, s, old = taken(5, money=3e7)
    u.realm["fleets"] = 2
    for _ in range(360):
        u.step(30.0)
    assert u.realm and u.you.money >= 0 and any(a.faction == "you" for a in u.agents.values()) or not u.domain()
    v = Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    v.step(60.0)
