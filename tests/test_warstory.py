"""The missions of Skarnfall: every one is there, says who's who, can be won, can be lost, and can be kept."""
import json

import pytest

from procibattle import warmind, warstory
from procibattle.warfront import BUILDINGS, FACTIONS, STUDIES, UNITS, restore

ON_FOOT = ("convoy", "wall")  # those with no base: the bot below walks them


def win(id, level, most=1500):
    """Plays a mission as an ordinary player might, and gives the World."""
    w = warstory.build(id, level)
    a, b = w.field.starts[:2]
    if id not in ON_FOOT:
        w.minds.insert(0, warmind.Mind(0, "hard"))
    while not w.over and w.time < most:
        w.step()
        w.pop_events()
        if id not in ON_FOOT or w.t % 10:
            continue
        us = w.units(0)
        if id == "convoy":
            to = a if w.goals[0].get("done") else b
        else:
            left = sorted((t for t in w.things.values() if t.tag in ("beacon", "vault")), key=lambda t:
                          (t.tag, (t.x - a[0])**2 + (t.y - a[1])**2))
            to = (left[0].x, left[0].y) if left else b
        idle = [u for u in us if not u.orders and not u.foe]
        army = [u.id for u in idle if not u.spec.get("worker")]
        hands = [u.id for u in idle if u.spec.get("worker")]
        if army and (len(army) > len(us) * 0.6 or w.t % 200 == 0):
            w.order(0, army, ["attack", *to])
        if hands:
            w.order(0, hands, ["move", *to])
    return w


def test_what_there_is():
    assert len(warstory.MISSIONS) == 9
    for people in FACTIONS:
        assert sum(m["people"] == people for m in warstory.MISSIONS) == 3
    for m in warstory.MISSIONS:
        w = warstory.build(m["id"])
        side = w.sides[0]
        assert side.people == m["people"] and not side.ai and w.field.theme == m["theme"]
        assert w.goals and all(g["text"] and not g.get("done") for g in w.goals)
        assert w.of(0) and all(w.lit(0, t.x, t.y) for t in w.of(0)), m["id"]
        for s in w.sides:
            for k in s.limit or ():
                what = UNITS.get(k) or BUILDINGS.get(k) or STUDIES[k]
                assert what.get("people") in (None, s.people), (m["id"], k)
    with pytest.raises(ValueError):
        warstory.build("nothing")


@pytest.mark.parametrize("id", [m["id"] for m in warstory.MISSIONS])
def test_can_be_won(id):
    w = win(id, "normal")
    assert w.over and w.won == 0, (id, w.time)
    assert all(g.get("done") for g in w.goals), w.goals


@pytest.mark.parametrize("id", [m["id"] for m in warstory.MISSIONS])
def test_can_be_lost_and_kept(id):
    w = warstory.build(id, "easy")
    for _ in range(60):
        w.step()
    w.pop_events()
    v = restore(json.loads(json.dumps(w.to_dict())))
    for _ in range(100):
        w.step(), v.step()
    assert w.mark() == v.mark()
    for t in v.of(0):  # everything's gone
        v._gone(t, None)
    for _ in range(30):
        v.step()
    assert v.over and v.won != 0, id


def test_harder_is_more():
    for id in ("ridge", "sum", "convoy", "wall"):
        n = [
            sum(
                len(d) > 3 and d[0] == "spawn" and d[1] != 0 and d[3] for s in warstory.build(id, k).story
                for d in s["do"]) + len(warstory.build(id, k).of(1)) for k in warstory.LEVELS
        ]
        assert n[0] < n[1] < n[2], (id, n)
