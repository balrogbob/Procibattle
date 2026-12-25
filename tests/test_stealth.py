"""Stealth: buildings to creep about in, the people who watch them, the jobs, the agency, and the security props."""
import math
import unittest

import numpy as np

from procibattle import registry
from procibattle import stealth as S


def job(key):
    a = S.Agency(3)
    k = [q["key"] for q in S.JOBS].index(key)
    return a._job(S.JOBS[k], 10 + k)


def quiet(key="units", **kw):
    """A job with nobody about."""
    m = S.Mission(dict(job(key), guards=[]), {"coin": 3, "smoke": 2, "mouse": 1, "jammer": 1, "dart": 2}, **kw)
    m.pop_events()
    return m


def guard(m, x, z, yaw=0.0, kind="watch"):
    """Somebody who stands and looks one way."""
    g = S.Guard(len(m.guards), kind, [(x, z, 1e9, None)])
    g.yaw = g.eyes = yaw
    g.t = 1e9
    m.guards.append(g)
    m._g_pause = lambda g, dt: None                             # (and doesn't look about)
    return g


def under_lamp(s):
    """Under the hall's lamp nearest its middle."""
    x, z = s.middle(s.hall)
    q = min((q for q in s.lamps if q.room == s.hall), key=lambda q: math.hypot(q.x - x, q.z - z))
    return q.x, q.z


def types(m):
    return [e["type"] for e in m.pop_events()]


class SiteTest(unittest.TestCase):
    def test_every_job(self):
        """Everything a job needs is there, and can be stood at and used."""
        for spec in S.JOBS:
            m = S.Mission(job(spec["key"]), {})
            s = m.site
            self.assertEqual(len(m.tasks), len(spec["tasks"]) + bool(spec.get("friend")), spec["key"])
            self.assertEqual(len(m.loot), len(spec["loot"]))
            self.assertEqual(len(s.of("camera")), spec.get("cameras", 0), spec["key"])
            self.assertEqual(len(m.guards), len(spec["guards"]))
            self.assertTrue(s.of("fuse") and s.of("vent") and s.of("locker"))
            for g in m.guards:
                for x, z, _, _ in g.route:
                    i, j = s.cell(x, z)
                    self.assertTrue(s.main[j, i], (spec["key"], g.kind))
                far = [math.hypot(q[0] - s.start[0], q[1] - s.start[1]) for q in g.route]
                self.assertGreaterEqual(min(far), S.WAY_IN, (spec["key"], g.kind))
            m.guards = []
            for t in m.tasks + m.loot + s.of("vent") + s.of("locker") + s.of("fuse"):
                i, j = s.cell(t.ax, t.az)
                self.assertTrue(s.main[j, i], (spec["key"], t.kind))
                m.you.x, m.you.z = t.ax, t.az
                self.assertIs(m.target()[1], t, (spec["key"], t.kind))
            if s.cards:
                self.assertTrue(any(d.lock == "card" for d in s.doors))

    def test_contracts(self):
        for seed in range(12):
            j = S.Agency(1)._job(S.contract(seed, 1 + seed % 10), seed)
            m = S.Mission(j, {})
            self.assertEqual(len(m.tasks), len(j["tasks"]) + bool(j.get("friend")), j["venue"])
            self.assertTrue(m.guards)
            self.assertEqual(j, S.Agency(1)._job(S.contract(seed, 1 + seed % 10), seed))

    def test_ways_round(self):
        """Side doors: without them most rooms are dead ends off the hall."""
        plain, more = S.Site("museum", "gallery", 5, side_doors=0.0), S.Site("museum", "gallery", 5, side_doors=1.0)
        self.assertFalse(plain.side)
        self.assertGreater(len(more.side), 5)
        self.assertGreater(len(more.doors), len(plain.doors) + 5)

    def test_cover(self):
        """A long hall has things to crouch behind, and dark stretches between its lamps."""
        s = S.Mission(job("hotel"), {}).site
        self.assertGreaterEqual(len([t for t in s.of("cover") if t.room == s.hall]), 5)
        x0, _, x1, _ = s.rooms[s.hall]["rect"]
        light = [float(s.light[s.cell(x, 0.0)[::-1]]) for x in np.arange(x0 + 1, x1 - 1, 1.0)]
        self.assertGreater(max(light), min(light) + 0.4)

    def test_light(self):
        m = quiet("office")
        s = m.site
        t = s.of("switch")[0]
        room = t.room
        x, z = s.middle(room)
        i, j = s.cell(x, z)
        s.on[room] = True
        lit = float(s.relight()[j, i])
        s.on[room] = False
        self.assertLess(float(s.relight()[j, i]), lit * 0.6)

    def test_paths(self):
        s = quiet("office").site
        a, b = s.start, s.middle(s.usable()[-1]["id"])
        way = s.path(*a, *b)
        x, z = a
        for q in way:
            self.assertTrue(s.straight(x, z, *q))
            x, z = q
        self.assertLess(math.hypot(x - b[0], z - b[1]), 0.4)


class SensesTest(unittest.TestCase):
    def setUp(self):
        self.m = quiet("units")
        s = self.m.site
        self.x, self.z = under_lamp(s)
        s.on[s.hall] = True
        s.relight()

    def see(self, dist, gait="sneak", yaw=90.0, seconds=0.5, kind="watch"):
        m = self.m
        m.guards = []
        g = guard(m, self.x, self.z, yaw, kind)
        m.you.x, m.you.z, m.you.gait = self.x + dist, self.z, gait
        for _ in range(int(seconds * 30)):
            m._guard(g, S.TICK)
        return g.aware

    def test_sight(self):
        self.assertGreater(self.see(3), self.see(7))            # nearer is plainer
        self.assertGreater(self.see(5, "walk"), self.see(5))    # so is walking upright
        self.assertEqual(self.see(4, yaw=270.0), 0.0)           # not behind them
        self.assertEqual(self.see(14), 0.0)
        s = self.m.site
        lit = self.see(5)
        s.on[s.hall] = False
        s.relight()
        self.assertLess(self.see(5), lit * 0.6)                 # the dark hides you

    def test_cover_and_smoke(self):
        s = self.m.site
        self.assertTrue(s.clear(self.x, self.z, self.x + 5, self.z, None, True))
        i, j = s.cell(self.x + 4.2, self.z)
        s.low[j - 1:j + 2, i] = True                            # something waist-high, just in front of you
        self.assertFalse(s.clear(self.x, self.z, self.x + 5, self.z, None, True))
        self.assertTrue(s.clear(self.x, self.z, self.x + 5, self.z, None, False))
        s.low[j - 1:j + 2, i] = False
        s.smoke = [(self.x + 2.5, self.z, 1.5)]
        self.assertFalse(s.clear(self.x, self.z, self.x + 5, self.z, s.solid()))
        s.smoke = []

    def test_doors_and_sound(self):
        """A shut door stops sight and most of a sound."""
        m = self.m
        s = m.site
        d = next(d for d in s.doors if d.along == "x" and d.kind == "door" and s.hall in d.rooms and d.lock is None)
        a, b = (d.x, d.z - 1.0), (d.x, d.z + 1.0)
        self.assertFalse(s.clear(*a, *b, s.solid()))
        shut = s.hears(s.spread(*a, 12.0), *b)
        d.open = 1.0
        self.assertTrue(s.clear(*a, *b, s.solid()))
        self.assertLess(s.hears(s.spread(*a, 12.0), *b), shut - 1.5)

    def test_hearing(self):
        m = self.m
        g = guard(m, self.x, self.z, 270.0)
        m.noise(self.x + 1.0, self.z, S.LOUD["sneak"], "step")
        self.assertEqual(g.aware, 0.0)
        m.noise(self.x + 5, self.z, S.LOUD["run"], "step")
        self.assertEqual(g.state, "look")
        self.assertIn("huh", types(m))

    def test_lands(self):
        m = quiet()
        y, s = m.you, m.site
        for a in range(0, 360, 15):                             # never past its reach, never through a wall
            dx, dz = math.sin(math.radians(a)), math.cos(math.radians(a))
            x, z = m.lands("coin", (y.x + dx * 40, y.z + dz * 40))
            self.assertLessEqual(math.hypot(x - y.x, z - y.z), S.GADGETS["coin"]["reach"] + 1e-6)
            self.assertTrue(s.clear(y.x, y.z, x, z, m._solid), a)
        to = m.lands("coin", (y.x + 1.0, y.z))
        m.throw("coin", (y.x + 1.0, y.z))
        self.assertEqual((m.toys[0]["x"], m.toys[0]["z"]), to)
        self.assertEqual(len(s.fan(y.x, y.z, 0, 40, 0.0)), 4)   # somebody who sees nothing at all

    def test_coin(self):
        m = self.m
        g = guard(m, self.x, self.z, 270.0)
        m.you.x, m.you.z = self.x + 5, self.z
        self.assertTrue(m.throw("coin", (self.x + 7, self.z)))
        self.assertEqual(m.kit["coin"], 2)
        m.you.place = m.site.of("locker")[0]                    # (or they'd see you on the way)
        for _ in range(90):
            m.step(S.TICK)
        self.assertEqual(g.state, "look")
        self.assertGreater(g.goal[0], self.x + 5)

    def test_spotted_and_caught(self):
        m = self.m
        m.kit = {}
        guard(m, self.x, self.z, 90.0)
        m.you.x, m.you.z = self.x + 4, self.z
        for _ in range(400):
            m.step(S.TICK)
        got = types(m)
        self.assertTrue({"huh", "spotted", "caught", "lost"} <= set(got), got)
        self.assertTrue(m.over and not m.won)
        m.retry()                                               # back to the start
        self.assertFalse(m.over)
        self.assertEqual((m.you.x, m.you.z), m.site.start)
        self.assertEqual(m.tries, 1)

    def test_smoke_saves_you(self):
        m = self.m
        g = guard(m, self.x, self.z, 90.0)
        m.you.x, m.you.z = self.x + 0.6, self.z
        g.state, g.sees, g.seen, g.since, g.aware, g.t = "chase", True, (m.you.x, m.you.z), 0.0, 1.0, 0.0
        m.step(S.TICK * 2)
        self.assertFalse(m.over)
        self.assertEqual(m.kit["smoke"], 1)
        self.assertEqual(g.state, "daze")


class DoingTest(unittest.TestCase):
    def hold(self, m, seconds):
        for _ in range(int(seconds * 30) + 2):
            m.step(S.TICK, use=True)
        m.step(S.TICK * 2, use=False)

    def test_sleep_drag_and_stow(self):
        m = quiet("units")
        s = m.site
        t = s.of("locker")[0]
        m.you.x, m.you.z = t.ax, t.az
        g = guard(m, t.ax, t.az, 0.0)
        behind = next(p for p in [(t.ax + math.sin(a) * 0.7, t.az + math.cos(a) * 0.7) for a in np.arange(0, 6.3, 0.4)]
                      if s.free[s.cell(*p)[::-1]] and s.clear(*p, t.ax, t.az))
        m.you.x, m.you.z = behind
        g.yaw = g.eyes = S.bearing(*behind, t.ax, t.az)
        self.assertEqual(m.target()[0], "sleep")
        self.hold(m, 0.6)
        self.assertFalse(g.up)
        self.assertEqual(m.slept, 1)
        m._do("drag", g)
        m.you.x, m.you.z = t.ax, t.az
        self.assertEqual(m.target()[0], "stow")
        self.hold(m, 0.7)
        self.assertTrue(g.stowed)
        before = g.asleep
        m.step(1.0)
        self.assertEqual(g.asleep, before)                      # nobody wakes in there
        self.assertNotEqual((m.target() or [0])[0], "hide")

    def test_found(self):
        """Somebody who comes across a sleeper wakes them, and looks for you."""
        m = quiet("units")
        s = m.site
        x, z = under_lamp(s)
        a, b = guard(m, x, z, 90.0), guard(m, x + 4, z, 0.0)
        m._sleep(b)
        m.step(0.1)
        self.assertEqual(a.state, "search")
        self.assertLess(b.asleep, 6)
        self.assertEqual(m.alarms, 1)

    def test_locks(self):
        m = quiet("units")
        s = m.site
        d = next(d for d in s.doors if d.lock == "key")
        side = -1 if s.main[s.cell(d.x, d.z - 0.7)[::-1]] else 1
        m.you.x, m.you.z = (d.x, d.z + 0.7 * side) if d.along == "x" else (d.x + 0.7 * side, d.z)
        self.assertEqual(m.target()[:2], ("pick", d))
        self.hold(m, 2.7)
        self.assertIsNone(d.lock)
        self.assertGreater(d.open, 0)
        self.assertIn("picked", types(m))

    def test_card_from_inside(self):
        """A card keeps you out, never in."""
        m = quiet("lab")
        s = m.site
        d = next(d for d in s.doors if d.lock == "card")
        n = (0, 1) if d.along == "x" else (1, 0)
        for k in (-1, 1):
            m.you.x, m.you.z = d.x + n[0] * k * 0.8, d.z + n[1] * k * 0.8
            i, j = s.cell(m.you.x, m.you.z)
            self.assertEqual(m.lets(d), int(s.room_of[j, i]) == d.inner)
        m.cards = 1
        self.assertTrue(m.lets(d))

    def test_vent_and_locker(self):
        m = quiet("units")
        s = m.site
        v = s.of("vent")[0]
        o = s.things[v.other]
        m.you.x, m.you.z = v.ax, v.az
        self.hold(m, 0.6)
        self.assertTrue(m.hidden)
        for _ in range(400):
            m.step(S.TICK)
        self.assertIs(m.you.place, o)
        self.hold(m, 0.1)
        self.assertFalse(m.hidden)
        self.assertLess(math.hypot(m.you.x - o.ax, m.you.z - o.az), 0.5)

    def test_cameras_and_console(self):
        m = quiet("office")
        s = m.site
        c = s.of("camera")[0]
        a = math.radians(c.yaw)
        x, z = s.nearest(c.x + math.sin(a) * 3, c.z + math.cos(a) * 3, s.main)
        m.you.x, m.you.z, m.you.gait = x, z, "walk"
        for _ in range(400):
            m.step(S.TICK)
        self.assertIn("camera", types(m))
        t = s.of("console")[0]
        m.you.x, m.you.z = t.ax, t.az
        self.hold(m, 2.1)
        self.assertTrue(m.cams_off)
        m.step(0.1)
        self.assertFalse(c.live)

    def test_friend(self):
        m = quiet("jail")
        s = m.site
        t = m.tasks[0]
        m.you.x, m.you.z = t.ax, t.az
        for d in s.doors:
            d.lock = None if d.lock == "key" else d.lock
        self.hold(m, 1.1)
        self.assertTrue(m.friend and m.ready)
        b = S.Bot(m)
        for _ in range(3000):
            b.step(1 / 15)
            if m.over:
                break
        self.assertTrue(m.won)
        self.assertLess(math.hypot(m.friend.x - m.you.x, m.friend.z - m.you.z), 5.1)

    def test_dog(self):
        m = quiet("units")
        s = m.site
        hall = s.rooms[s.hall]["rect"]
        x, z = (hall[0] + hall[2]) / 2, (hall[1] + hall[3]) / 2
        g = guard(m, x, z, 270.0, "dog")
        m.kit["biscuit"] = 1
        m.you.x, m.you.z = x + 6, z
        m.throw("biscuit", (x + 3, z))
        for _ in range(450):
            m.step(S.TICK)
        self.assertTrue(g.friend)
        self.assertIn("friend", types(m))

    def test_checkpoint(self):
        m = quiet("gallery")
        t = m.tasks[0]
        m.you.x, m.you.z = t.ax, t.az
        self.hold(m, t.hold)
        self.assertTrue(t.done)
        m.kit["coin"] = 0
        m.retry()
        self.assertTrue(m.tasks[0].done)
        self.assertEqual(m.kit["coin"], 3)
        self.assertIn(m.tasks[0], m.site.things)
        m.retry(start=True)
        self.assertFalse(m.tasks[0].done)


class PlanTest(unittest.TestCase):
    """Jobs laid out by hand."""

    def test_by_hand(self):
        j = job("gallery")
        usual = S.Mission(j)
        s = usual.site
        outs = [d.id for d in s.doors if d.way_out]
        rooms = [r["id"] for r in s.usable() if not s._way(r["id"])]
        x, z = s.middle(rooms[1])
        other = next(k for k in outs if k != s.way_in.id)
        own = dict(j, door=other, rounds=[None, [[x, z], [x + 1.0, z]]], cameras=[rooms[0], rooms[2]],
                   lamps={rooms[1]: False, s.hall: False}, side_doors=0.0)
        own["tasks"] = [dict(j["tasks"][0], room=rooms[2])]
        self.assertEqual(S.problems(own), [])
        m = S.Mission(own)
        self.assertEqual(m.site.way_in.id, other)
        self.assertEqual(m.site.side, [])
        self.assertEqual(m.tasks[0].room, rooms[2])
        self.assertEqual([t.room for t in m.site.of("camera")], [rooms[0], rooms[2]])
        self.assertFalse(m.site.on[rooms[1]] or m.site.on[m.site.hall])
        self.assertEqual(len(m.guards[1].route), 2)
        self.assertLess(math.hypot(m.guards[1].x - x, m.guards[1].z - z), 1.5)
        self.assertEqual(len(m.guards), 3)

    def test_problems(self):
        j = job("pub")
        self.assertEqual([S.problems(job(q["key"])) for q in S.JOBS], [[]] * len(S.JOBS))
        for word, change in (("no such place", {"venue": ("tavern", "moon", 1)}), ("nothing to do", {"tasks": []}),
                             ("no such guard", {"guards": ["ogre"]}), ("guards should", {"guards": ["watch"] * 10}),
                             ("cameras should", {"cameras": 9}), ("round should", {"rounds": [[[1, 2, 3]]]}),
                             ("a pedestal", {"tasks": [dict(j["tasks"][0], at="moon")]})):
            got = S.problems(dict(j, **change))
            self.assertTrue(any(word in q for q in got), (word, got))

    def test_keeping(self):
        """A night's saved in the middle, and gone on with."""
        import json
        j = job("gallery")
        m = S.Mission(j, {"coin": 3, "dart": 1})
        t = m.tasks[0]
        t.done, m.found, m.loot[0].done, m.spotted, m.t = True, 1, True, 1, 77.0
        m.you.x, m.you.z = m.site.middle(t.room)
        m._sleep(m.guards[0])
        m.guards[1].state = "chase"
        m._do("fuse", m.site.of("fuse")[0])
        m.kit["coin"] = 1
        d = json.loads(json.dumps(m.to_dict()))
        n = S.Mission(j).restore(d)
        self.assertEqual(json.loads(json.dumps(n.to_dict())), d)
        self.assertTrue(n.tasks[0].done and n.loot[0].done and not n.site.on[n.site.hall])
        self.assertEqual((n.spotted, n.t, n.kit), (1, 77.0, {"coin": 1, "dart": 1}))
        self.assertFalse(n.guards[0].up)
        self.assertEqual(n.guards[1].state, "pause")
        for _ in range(60):
            n.step(S.TICK)
        n.retry()
        self.assertTrue(n.tasks[0].done)
        n.retry(start=True)
        self.assertFalse(n.tasks[0].done)


class AgencyTest(unittest.TestCase):
    def test_business(self):
        a = S.Agency(5)
        jobs = a.offers()
        self.assertEqual([jobs[0]["key"], jobs[1]["key"]], ["pub", None])
        m = a.mission(jobs[0])
        for t in m.tasks + m.loot:
            t.done = True
        m.found = len(m.loot)
        m._finish(True, "")
        money = a.money
        got = a.settle(m)
        self.assertEqual((got["stars"], got["first"], got["gentle"]), (3, True, True))
        self.assertEqual(a.money, money + jobs[0]["pay"] * 3 // 2 + sum(t.price for t in m.loot))
        self.assertEqual(a.offers()[0]["key"], "church")
        self.assertEqual(a.again()[0]["key"], "pub")
        a.money = 1000
        self.assertTrue(a.buy("shoes") and not a.buy("shoes"))
        while a.buy("coin"):
            pass
        self.assertEqual(a.kit["coin"], S.GADGETS["coin"]["most"])
        self.assertTrue(a.buy("satchel") and a.buy("coin"))
        b = S.Agency.from_dict(a.to_dict())
        self.assertEqual(vars(a), vars(b))

    def test_bot(self):
        """It can be done, and often is."""
        won = 0
        for key in ("pub", "church", "units", "office"):
            m = S.Mission(job(key), {"coin": 3, "smoke": 1}, (), "easy")
            b = S.Bot(m)
            while not m.over and m.t < 300:
                b.step(1 / 15)
            won += m.won
        self.assertGreaterEqual(won, 3)


class PropsTest(unittest.TestCase):
    def test_props(self):
        a = registry.get("security/prop")
        for v in a.variants:
            m = registry.build("security/prop", v, 1)
            self.assertGreater(len(m.world_mesh().tris), 20)
            self.assertEqual(m.meta["atlas"], "civic")
            joints = m.meta.get("joints", [])
            self.assertEqual(bool(joints), v in ("camera", "safe", "locker", "vent", "fuse_box"), v)

    def test_sneak(self):
        from procibattle import figure
        m = registry.build("characters/modern", "civilian", 1)
        c = figure.clips(m, ["sneak", "walk"])
        tops = {k: max(f.world_mesh().bounds()[1][1] for f in q["models"]) for k, q in c.items()}
        self.assertLess(tops["sneak"], tops["walk"] * 0.9)
        for f in c["sneak"]["models"]:
            self.assertLess(abs(f.world_mesh().bounds()[0][1]), 0.05)


if __name__ == "__main__":
    unittest.main()
