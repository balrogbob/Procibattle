"""Friends in one galaxy: several programs' Universes and Scenes kept the same, over a pretend net that's late."""
import json
import math
import random

import pytest

from procibattle import convoy
from procibattle import deepspace as ds
from procibattle import skirmish as K
from procibattle import universe as U


class Net:
    """Several programs in one: what's sent is JSON, comes late and in order, and only the newest of a key."""

    def __init__(self, n=2, seed=3, late=0.06, quiet=True, duel=False, **more):
        self.now, self.late, self.lines, self.size = 0.0, late, {}, 0
        self.us, self.scs, self.cs = [], [], []
        self.gone, self.rng = set(), random.Random(1)
        for i in range(n):
            u = U.Universe(seed)
            for s in u.systems:
                s.danger = 0.0
            if quiet:
                u.agents = {}
            self.us.append(u)
        for i, u in enumerate(self.us):
            self.cs.append(convoy.Convoy(u, i, range(n), {k: f"P{k}" for k in range(n)}, self.sender(i),
                                         lambda: self.now, duel=duel, **more))

    def sender(self, i):
        def send(m, to=None, key=None):
            text = json.dumps(m, allow_nan=False)
            self.size += len(text)
            for k in range(len(self.us)):
                if k != i and to in (None, k):
                    line = self.lines.setdefault((i, k), [])
                    if key is not None:
                        line[:] = [e for e in line if e[2] != key or e[0] <= self.now]
                    line.append((self.now + self.late * self.rng.uniform(0.7, 1.3), text, key))
        return send

    def fly(self, apart=2000.0):
        """Everybody out in a ship, near each other in the empty part of the first system."""
        for i, u in enumerate(self.us):
            u.undocked()
            u.you.at = ds.add(u.system.bodies[0]["at"], (i * apart, 3.0e7, 0.0))
            sc = K.Scene(u)
            sc.near, sc.ship.vel = [], (0.0, 0.0, 0.0)
            self.scs.append(sc)
        self.run(1.5)
        return self.scs

    def post(self):
        for (i, k), line in self.lines.items():
            while line and line[0][0] <= self.now:
                m = json.loads(line.pop(0)[1])
                if i not in self.gone and k not in self.gone:
                    assert self.cs[k].hear(i, m), m

    def run(self, seconds, until=lambda: False, dt=1 / 20, **hands):
        out = [[] for _ in self.us]
        for _ in range(int(seconds / dt)):
            self.now += dt
            self.post()
            for i, u in enumerate(self.us):
                if i in self.gone:
                    continue
                if self.scs:
                    self.scs[i].step(dt, **hands.get(f"p{i}", {}))
                    out[i] += self.scs[i].take()
                else:
                    u.step(self.cs[i].world(dt))
                    self.cs[i]._galaxy(dt)
            if until():
                break
        return out


def same(net, *skip):
    """What's different between the galaxies, but for what goes on by itself."""
    a, out = net.cs[0], []
    for c in net.cs[1:]:
        for k in a._keys():
            mine, theirs = a._fields(k), c._fields(k)
            if theirs is None:
                out.append((k, "missing"))
                continue
            for f, (v, _) in mine.items():
                w = theirs.get(f, (None, ))[0]
                loose = a._loose(k, f)
                if loose and w is not None and abs(v - w) < abs(v) * 0.05 + 2.0:
                    continue
                if v != w and f not in skip:
                    out.append((k, f, v, w))
        out += [(k, "extra") for k in c._keys() if a._fields(k) is None]
    return out


def stale(net, seconds=4.0):
    """What differs between the galaxies and isn't only on its way: the host hasn't had it so for a while."""
    a, had = net.cs[0], {}
    for _ in range(int(seconds / 0.25)):
        for k in a._keys():
            for f, (v, _) in (a._fields(k) or {}).items():
                had.setdefault((k, f), []).append(v)
        net.run(0.25, dt=0.25)
    out = []
    for e in same(net):
        k, f = e[0], e[1]
        if len(e) < 4 or f in ("t0", "t1"):
            continue
        before, w = had.get((k, f), []), e[3]
        if w in before or isinstance(w, (int, float)) and before and min(before) <= w <= max(before):
            continue
        out.append(e)
    return out


def test_one_galaxy():
    net = Net(quiet=False)
    net.run(400, dt=0.25)
    assert net.us[0].time == pytest.approx(1000, abs=1) and net.us[1].time == pytest.approx(1000, abs=1)
    bad = stale(net)                                     # (everybody works out the trade themselves, between being told)
    assert not [e for e in bad if not e[1].startswith("stock")] and len(bad) < 40, bad[:20]
    assert not [e for e in same(net) if e[1] == "missing"][3:]
    assert net.size / 400 < 9000  # (bytes a second)
    a, b = net.us
    where = [math.dist(a.where(x), b.where(b.agents[i])) for i, x in a.agents.items() if i in b.agents]
    assert sorted(where)[len(where) // 2] < 1e5


def test_what_a_friend_does_to_it():
    net = Net()
    a, b = net.us
    p = next(p for p in b.spots(0) if p.dock)
    b.you.place = p.id
    b.you.money = 1e6
    g = max(p.stock, key=p.stock.get)
    was = p.stock[g]
    n = b.buy(g, 8)
    assert n > 0
    q = next(q for q in b.spots(0) if q.dock and q is not p)
    b.seize(q)
    net.run(8, dt=0.1)
    assert a.places[q.id].owner == "you" and a.places[p.id].stock[g] == pytest.approx(was - n, abs=8)
    assert a.you.likes["league"] == pytest.approx(b.you.likes["league"], abs=0.02)
    assert not same(net)
    a.wars.append("league|you")
    net.run(3, dt=0.1)
    assert b.at_war("you", "league")
    place = b._place(b.systems[1], "outpost", "Far Light", (1e6, 2e6, 3e6), "you", 0)
    assert place.id not in a.places
    net.run(3, dt=0.1)
    assert a.places[place.id].name == "Far Light" and place.id in a.systems[1].places
    assert a.places[place.id].at == (1e6, 2e6, 3e6)


def test_works_and_what_comes_in():
    net = Net(seed=1)
    a, b = net.us
    p = next(p for p in b.spots(0) if p.works and p.owner != "you")
    p.works[0][2] = "you"
    net.run(3, dt=0.1)
    assert a.places[p.id].works[0][2] == "#1"
    for q in a.places.values():
        for g in q.stock:
            q.stock[g] = q.room[g] * 0.5
    had, mine = b.you.money, a.you.money
    net.run(400, dt=0.25)
    assert b.you.money > had and a.you.money == mine
    a._comes_in(100)
    assert a.you.money == mine + 50
    had = b.you.money
    net.run(8, dt=0.25)
    assert b.you.money >= had + 50
    assert net.cs[0].give(1, 1000) and a.you.money == mine - 950
    assert not net.cs[0].give(1, 1e12) and not net.cs[0].give(5, 1)


def test_you_see_each_other():
    net = Net()
    a, b = net.fly()
    m = next(m for m in a.movers.values() if m.friend == 2)
    assert m.side == "you" and m.name == net.us[1].ship.name and m.whose == 1 and not a._foe(m)
    assert ds.size(a.rel(b.ship.at)) == pytest.approx(ds.size(m.last), rel=0.05)
    net.run(4, p1=dict(thrust=(0, 0, 1)))
    assert ds.size(b.ship.vel) > 50
    assert math.dist(m.ship.at, b.ship.at) < 25 and ds.dot(m.ship.ahead, b.ship.ahead) > 0.99
    net.run(8, p1=dict(turn=(0.4, 0.6, 0), thrust=(0, 0, 1)))
    assert math.dist(m.ship.at, b.ship.at) < 40 and ds.dot(m.ship.ahead, b.ship.ahead) > 0.93
    b.hull = 0.4
    net.run(1)
    assert m.hull / m.spec["hull"] == pytest.approx(0.4, abs=0.02)
    f = net.cs[0].friends[1]
    assert f.system == 0 and f.ship == net.us[1].ship.name and f.hull == pytest.approx(0.4, abs=0.01)
    p = next(p for p in net.us[1].spots(0) if p.dock)
    b._arrive(p)
    net.run(2)
    assert not [m for m in a.movers.values() if m.friend] and f.place == p.id


def test_a_fight_together():
    """The one who's come upon flies the foe; whoever shoots it down has the kill."""
    net = Net()
    a, b = net.fly()
    foe, = a.ambush(["fighter"], 3000.0)
    foe.nerve = True
    net.run(1)
    m = b.movers[foe.id]
    assert m.whose == 0 and m.kind == "fighter" and b._foe(m) and math.dist(m.ship.at, foe.ship.at) < 60
    b.hurt(m, m.spec["shield"] + 5)
    net.run(0.5)
    assert foe.shield < foe.spec["shield"] * 0.2 and foe.hull < foe.spec["hull"]
    foe.quarry = net.cs[1]._id(0)
    kills = [u.you.tally.get("kill", 0) for u in net.us]
    b.hurt(m, 9999)
    out = net.run(1)
    assert foe.id not in a.movers and foe.id not in b.movers
    assert [u.you.tally.get("kill", 0) for u in net.us] == [kills[0], kills[1] + 1]
    assert any(e[0] == "boom" and type(e) is convoy.Told for e in out[1])
    assert any(e[0] == "boom" and type(e) is not convoy.Told for e in out[0])
    assert sum(len(h.hulks) for h in (a, b)) == 2


def test_foes_go_for_friends_too():
    net = Net()
    a, b = net.fly()
    foe, = a.ambush(["gunship"], 1500.0)
    a.space.move(foe.ship.at, (0, 0, 0))
    foe.quarry, foe.hull = convoy.FRIEND + 1, 1e6
    foe.spec["hull"] = 1e6
    seen = []

    def hurt():
        foe.quarry, foe.mode = convoy.FRIEND + 1, "fight"
        seen.append(len(b.shots))
        return b.shield < 0.9 or b.hull < 1
    net.run(40, hurt)
    assert (b.shield < 0.9 or b.hull < 1) and max(seen) > 0
    assert all(s.sham for s in b.shots if s.by == foe.id)


def test_no_shooting_each_other_unless_it_is_agreed():
    for duel in (False, True):
        net = Net(duel=duel)
        a, b = net.fly(400.0)
        m = next(m for m in a.movers.values() if m.friend)
        for _ in range(12):
            way = ds.unit(m.last)
            a.shots.append(K.Shot((0, 0, 0), ds.mul(way, 1500.0), 1.0, 30.0, "you", 0))
        net.run(1)
        assert (b.shield < 1.0) == duel, duel


def test_going_away():
    """What somebody flew is flown by whoever's still there."""
    net = Net(3)
    a, b, c = net.fly()
    foe, = a.ambush(["corvette"], 4000.0)
    net.run(1)
    a._arrive(next(p for p in net.us[0].spots(0) if p.dock))
    net.run(1)
    has = [s for s in (b, c) if s.movers[foe.id].whose < 0]
    assert len(has) == 1 and foe.id not in a.movers
    k = net.scs.index(has[0])
    other = c if has[0] is b else b
    assert other.movers[foe.id].whose == k
    net.gone.add(k)
    for i, v in enumerate(net.cs):
        if i != k:
            v.left(k)
    net.run(1)
    assert other.movers[foe.id].whose < 0 and len([m for m in other.movers.values() if m.friend]) == 0


def test_empty_ships_and_what_is_adrift():
    net = Net()
    a, b = net.fly()
    e = a._empty("fighter", "league", a.space.move(b.ship.at, (0, 0, 120.0)), 0.8, style="aumbrel")
    a.drop(a.space.move(b.ship.at, (0, 0, 20.0)), (0, 0, 0), "metal", 3)
    net.run(1.5)
    assert b.movers[e.id].empty and not a.pods and not b.pods
    c = b.claim(b.movers[e.id], True)
    assert c is not None and c in net.us[1].you.ships and c.style == "aumbrel"
    net.run(2)
    assert e.id not in a.movers
    m = next(m for m in a.movers.values() if m.whose == 1 and not m.friend)
    assert m.kept and m.side == "you" and m.name == c.name
    assert a.u.shared.take(m) is False


def test_agents_are_real_once():
    net = Net(quiet=False)
    a, b = net.us
    p = max(a.spots(0), key=lambda p: len(a.about(p.at, 60000)))
    for i, u in enumerate(net.us):
        u.undocked()
        u.you.at = ds.add(p.at, (3000.0 * i, 9000.0, 5000.0))
        net.scs.append(K.Scene(u))
    net.run(60, dt=0.1)
    for s, u in zip(net.scs, net.us):
        some = [m.agent for m in s.movers.values() if m.agent and not m.part and m.whose < 0]
        assert len(some) == len(set(some))
    mine, theirs = ({m.agent for m in s.movers.values() if m.agent and m.whose < 0} for s in net.scs)
    assert not mine & theirs and mine | theirs
    ids = [{m.id for m in s.movers.values() if not m.friend and ds.size(m.last) < 40000} for s in net.scs]
    assert len(ids[0] ^ ids[1]) <= 3, ids
    assert net.size / 60 < 60000


def test_back_again():
    net = Net()
    a, b = net.us
    a.places[a.systems[0].places[0]].owner = "reavers"
    net.lines.clear()
    net.run(1.5, dt=0.1)
    net.lines.clear()  # (all of that was lost)
    for c in net.cs:
        c.back(1)
    net.run(6.5, dt=0.1)
    assert not same(net)


def test_fallen_in_a_storm():
    """Dying aboard somebody's station, with friends about: you wake in a harbour, and it goes on."""
    from procibattle.outland import foot
    net = Net()
    a, b = net.fly()
    foot(a.u)["health"] = 0.0
    a._fallen("a reaver")
    kinds = [e[0] for e in a.events]
    assert "died" in kinds and "slain" not in kinds
    assert a.u.you.place in a.u.places and foot(a.u)["health"] >= 40
    assert a.storm is None and a.raid is None and a.clamped is None
    net.run(1.5)
    assert not net.us[1].you.place  # (nothing's happened to anybody else)


def test_whose_shot_it_was():
    net = Net()
    a, b = net.fly()
    for credit, said in ((None, 3), (1, 4)):
        m = a._empty("fighter", "reavers", a.space.move(a.ship.at, (0, 0, 900.0)), 0.5)
        m.empty = False
        a.events.clear()
        a.credit = credit
        a._dies(m, "you")
        a.credit = None
        assert [len(e) for e in a.events if e[0] == "boom"] == [said]
    f = next(m for m in a.movers.values() if m.friend)
    assert a.stand_of(f) == "friend"


def test_nonsense():
    net = Net()
    a, b = net.fly()
    c, was = net.cs[0], json.dumps(net.us[0].to_dict())
    n = len(a.movers)
    for m in ([], ["mv"], ["mv", 0, "x", []], ["gx", [["a1", [["hull", "no", 0]]]]], ["what", [[1, 2, 3]]], ["_new"],
              ["hit", convoy.FRIEND, "x", "you", 0], ["gx", [["p0.0", [["owner", "nobody", 0], ["system", 999, 0]]]]],
              ["shots", 0, 0, [[1]]], ["give", -5], ["give", "lots"], ["owed", 1e99], ["ids", 0], ["sign", "x", 1],
              ["gx", [["a99999", {"job": "trade", "system": 0}]]], ["seen", 0, [["boom", ["x", 1, 2]]]], None, "mv",
              ["what", [[77, 1, "no such ship", "league", "X", 0, 0, 0, "", 1, [1, 1, 1], -1, "", "", "", 0, 1, 1]]],
              ["won", "nobody", "fighter", ""], ["yours", 0, [], [], 0], ["gx", [["*m", [["secret", 1, 0]]]]]):
        c.hear(1, m)
    assert not c.hear(7, ["give", 5])
    assert json.dumps(net.us[0].to_dict()) == was and len(a.movers) == n
    net.run(1)


def test_alone_again():
    net = Net()
    a, b = net.fly()
    net.cs[0].end()
    assert net.us[0].shared is None and type(net.us[0].live) is set
    a.step(0.05)
    assert not [m for m in a.movers.values() if m.friend]
    U.Universe.from_dict(json.loads(json.dumps(net.us[0].to_dict())))
