"""Shots that can be met with a blade (procibattle.warding)."""
import math

import pytest

np = pytest.importorskip("numpy")

from procibattle import deepspace as ds, outland as O, storming as S, warding  # noqa: E402
from test_outland import land  # noqa: E402
from test_storming import DT, aboard, rooms  # noqa: E402,F401


class Range(warding.Warded):
    """Somebody who's shot at from 12 metres away."""

    def __init__(self):
        self.at, self.events, self.hurts, self.paid = (0.0, 1.1, 0.0), [], [], []

    def _middles(self):
        return self.at, ds.add(self.at, (0.0, 0.5, 0.0))

    def _stands(self, by):
        return (0.0, 1.1, 12.0) if not self.paid else None

    def _paid(self, by):
        self.paid.append(by)

    def hurt(self, n, by):
        self.hurts.append((n, by))

    def shot(self, hit=True):
        return self._looses((0.0, 1.3, 11.5), self.at, hit, 9.0, "them", 4, "theirs")

    def go(self, t, walks=(0.0, 0.0, 0.0)):
        for _ in range(round(t / DT)):
            self.at = ds.add(self.at, walks, DT)
            self._come(DT)
        return [e[0] for e in self.events]


def test_at_once_without_a_blade():
    r = Range()
    assert not r.shot() and not r.incoming and not r.events


def test_on_its_way():
    r = Range()
    r.ward = lambda was, now: None
    assert r.shot()
    r.go(0.3)
    assert len(r.incoming) == 1 and not r.hurts
    r.go(0.5)
    assert r.hurts == [(9.0, "them")] and not r.incoming


def test_wide_ones_go_by():
    r = Range()
    r.ward = lambda was, now: None
    r.shot(False)
    assert r.go(1.0) == ["loosed", "spent"] and not r.hurts


def test_stepping_aside_helps_and_walking_on_does_not():
    for turns, hits in ((True, 0), (False, 1)):
        r = Range()
        r.ward = lambda was, now: None
        r.go(0.2, (2.5, 0.0, 0.0))
        r.shot()
        r.go(1.0, (-2.5, 0.0, 0.0) if turns else (2.5, 0.0, 0.0))
        assert len(r.hurts) == hits


def test_blocked_and_parried():
    for what, paid in (("block", []), ("parry", [4])):
        r = Range()
        r.ward = lambda was, now: what if min(was[2], now[2]) < 0.6 else None
        r.shot()
        assert ("stopped" in r.go(2.0)) and not r.hurts and r.paid == paid and not r.incoming


def test_putting_it_away_leaves_what_is_on_its_way():
    r = Range()
    r.ward = lambda was, now: "block"
    r.shot()
    r.ward = None
    r.go(1.0)
    assert len(r.hurts) == 1


def test_aboard(rooms):  # noqa: F811
    _, _, _, _, f = aboard(rooms)
    foe = f._their(3, (f.at[0], f.at[1]))
    f.folk = [foe]
    x, z = f.at
    f.sees = lambda a, b: True
    way = (math.sin(f.yaw), math.cos(f.yaw))
    foe.at = x + way[0] * 5, z + way[1] * 5
    f.rng.random = lambda: 0.0                           # (they don't miss)
    health = lambda: O.foot(f.u)["health"] + O.foot(f.u)["shield"]  # noqa: E731
    f.ward, was, hits = lambda a, b: "parry", health(), foe.hits
    f._fires(foe, f, 5.0)
    assert len(f.incoming) == 1
    for _ in range(30):
        f._come(DT)
    assert health() == was and foe.hits == hits - 1 and not f.incoming
    f.ward = None
    f._fires(foe, f, 5.0)
    assert health() < was and not f.incoming
    assert S.Melee.ward is None


def test_on_a_planet():
    _, _, w = land()
    w.mobs.clear()
    m = w._mob("raider", w.put(w.up, 10.0, 0.0), 3, 60.0)
    m.name, w.hidden = "Raider", lambda a, b: False
    w.rng.random = lambda: 0.0
    w.ward = lambda was, now: "parry"
    a, seen = ds.add(m.p, w.up, 1.4), w.meant(ds.add(m.p, w.up, 1.4))
    assert w._looses(a, seen[0], True, 5.0, m.name, m.id, m.kind)
    health, shield = m.health, w.f["shield"]
    for _ in range(60):
        w._come(DT)
    assert m.health < health and w.f["shield"] == shield and not w.incoming


def test_its_names_are_its_own():
    _, _, w = land()
    mine = [n for n in vars(warding.Warded) if not n.startswith("__")]
    for n in mine:
        assert n not in vars(w) and sum(n in vars(k) for k in type(w).__mro__) == 1, n
        assert sum(n in vars(k) for k in S.Melee.__mro__) == 1, n
