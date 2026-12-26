"""The submarine rules: boats and what they'll bear, sonar, salvage, docks, jobs, the big octopus, saves, and the whole
of the Heron's trail followed by a pilot who can't see."""

import json
import math
import unittest

import numpy as np

from procibattle import fathoms, registry
from procibattle.fathoms import BASES, BOATS, GEAR, SITES, SPECIES, THINGS, WRECKS

DT = 0.1


def out(seed=1, boat="whelk", **gear):
    """A sea with a boat just off the dock, and money."""
    sea = fathoms.Sea(seed)
    sea.coins = 50000
    if boat != "whelk":
        assert sea.buy(boat)
    sea.gear.update(gear)
    sea.undock()
    sea.pop_events()
    return sea


def put(sea, x, z, over=6.0):
    sea.x, sea.z, sea.y = x, z, sea.ground.at(x, z) + over
    sea.v = sea.vy = sea.turn = 0.0
    return sea


def go(sea, pilot, most=500.0, dark=False):
    t = 0.0
    while not pilot.there and t < most and not sea.at:
        if dark:
            sea.lamps = False
        sea.step(DT, *pilot.hands(DT))
        t += DT
    return pilot.there


def face(sea, x, z):
    """Sets the boat down with a place just where its arms reach."""
    far = sea.kind.radius + 1.3
    a = sea.heading
    sea.x, sea.z = x - far * math.sin(a), z - far * math.cos(a)
    sea.y = max(sea.ground.at(sea.x, sea.z), sea.ground.at(x, z)) + 0.3
    sea.v = sea.vy = sea.turn = 0.0


def grab(sea, f):
    """Picks a find up, from whichever side there's room."""
    for k in range(16):
        sea.heading = k * math.tau / 16
        face(sea, f.x, f.z)
        for _ in range(100):
            sea.step(DT, work=True)
            if f.got:
                return True
            if sea.reach() is not f and sea.busy is None:
                break
    return False


def names(sea):
    return [e[0] for e in sea.pop_events()]


class TestSea(unittest.TestCase):
    def test_the_same_from_a_seed(self):
        a, b, c = fathoms.Sea(4), fathoms.Sea(4), fathoms.Sea(5)
        self.assertTrue(np.array_equal(a.ground.h, b.ground.h))
        self.assertEqual([(f.kind, f.x) for f in a.finds()], [(f.kind, f.x) for f in b.finds()])
        self.assertFalse(np.array_equal(a.ground.h, c.ground.h))

    def test_everything_is_where_it_should_be(self):
        for seed in range(1, 9):
            sea = fathoms.Sea(seed)
            for name, (x, y, z) in sea.bases.items():
                self.assertLess(abs(-y - BASES[name].depth), 25, (seed, name))
                a, b = BASES[name].dock
                for u, v, w, d, _ in BASES[name].boxes:             # level under every module
                    self.assertLess(abs(sea.ground.at(x + u, z + v) - y + fathoms.STAND), 1.2, (seed, name))
                self.assertLess(sea.ground.at(x + a, z + b), y + 0.2)
            for s, (_, kind, depth, _, _) in zip(sea.sites, SITES):
                self.assertLess(abs(-s.y - depth), 14, (seed, s.name))
                for x, _, z in sea.bases.values():
                    self.assertGreater(math.hypot(s.x - x, s.z - z), 100)
                self.assertEqual(len(s.finds), len(WRECKS[kind].finds) + bool(s.log))
            for kind, n in (("pearl", 30), ("nodule", 40), ("spring", 8)):
                self.assertGreater(sum(f.kind == kind for f in sea.wild), n, (seed, kind))
            self.assertLess(math.dist((sea.sites[0].x, sea.sites[0].z), sea.bases["reach"][::2]), 420)

    def test_the_first_part_can_be_reached_in_the_first_boat(self):
        limit = BOATS["whelk"].depth
        near = [s for s in SITES if s[2] < limit]
        self.assertGreaterEqual(len(near), 4)
        best = BOATS["plummet"].depth * 1.75
        self.assertGreater(best, BASES["harrow"].depth + 30)
        self.assertLess(BOATS["plummet"].depth, BASES["harrow"].depth)        # (plating is wanted for the last of it)

    def test_the_bases_match_their_models(self):
        for name, B in BASES.items():
            m = registry.build("walkable/seabase", B.kind, B.seed)
            info = m.meta["seabase"]
            self.assertEqual(sorted((q["pos"][0], q["pos"][2], *q["size"], q["height"]) for q in info["modules"]),
                             sorted(tuple(float(v) for v in b) for b in B.boxes), name)
            dock = next(h for h in info["hatches"] if h["kind"] == "dock")
            self.assertEqual((dock["outside"][0], dock["outside"][2]), B.dock)
            self.assertAlmostEqual(dock["outside"][1], fathoms.BERTH)
            self.assertAlmostEqual(info["ground"], -fathoms.STAND)
            self.assertAlmostEqual(math.sin(dock["outside"][3]), 1.0, 3)      # it looks back in along +x

    def test_every_model_there_is(self):
        for T in list(THINGS.values()) + list(SPECIES.values()) + list(WRECKS.values()):
            self.assertIn(T.variant, registry.get(T.asset).variants)
        for B in BOATS.values():
            self.assertIn(B.variant, registry.get("undersea/sub").variants)


PLAN = {"wrecks": [{"title": "Old Tin Whistle", "kind": "tug", "at": [-60, -200], "letter": "Gone to lunch."},
                   {"title": "Marigold", "kind": "yacht", "at": [120, -380], "known": True},
                   {"title": "The Sulk", "kind": "brig", "at": [300, 250], "guard": True, "letter": "Mind the arms."}],
        "bases": {"reach": [-150, -420]}, "start": "green", "boats": ["drayhorse", "whelk"], "gear": {"hull": 1},
        "coins": 400, "hour": 12, "work": ["carry", "photo"], "shop": False}


class TestPlan(unittest.TestCase):
    def test_a_sea_of_your_own(self):
        self.assertEqual(fathoms.problems(PLAN), [])
        sea = fathoms.Sea(3, PLAN)
        self.assertEqual([(s.name, s.kind, s.log, bool(s.guard)) for s in sea.sites],
                         [("Old Tin Whistle", "tug", 1, False), ("Marigold", "yacht", 0, False),
                          ("The Sulk", "brig", 2, True)])
        self.assertEqual((sea.sites[0].x, sea.sites[0].z, sea.bases["reach"][0]), (-60, -200, -150))
        self.assertEqual((sea.at, sea.boat, sea.coins, round(sea.clock)), ("green", "drayhorse", 400, 12))
        self.assertEqual(sea.limit, 300)
        self.assertNotIn("harrow", sea.bases)
        self.assertEqual({j.kind for js in sea.offers.values() for j in js} - {"carry", "photo"}, set())
        self.assertFalse(sea.buy("hull"))
        self.assertEqual(sea.advice()[0], "")
        sea.undock()
        self.assertIn("Marigold", sea.advice()[0])
        whistle = sea.sites[0]
        put(sea, whistle.x, whistle.z)
        for f in [f for f in whistle.finds if f.kind == "canister"]:
            grab(sea, f)
        self.assertEqual(sea.logs, [1])
        self.assertEqual(sea.letters[1], ("Old Tin Whistle", "Gone to lunch."))
        again = fathoms.Sea.from_dict(json.loads(json.dumps(sea.to_dict())))
        self.assertEqual([s.name for s in again.sites], [s.name for s in sea.sites])
        self.assertEqual((again.logs, again.bases, again.shop), (sea.logs, sea.bases, False))

    def test_without_the_story(self):
        a, b = fathoms.Sea(5), fathoms.Sea(5, {"story": False})
        self.assertEqual(len(b.sites), len(a.sites))
        self.assertFalse(any(s.log for s in b.sites))
        self.assertNotIn("harrow", b.bases)

    def test_what_is_wrong_with_a_plan(self):
        w = {"title": "A", "kind": "tug", "at": [0, 0]}
        for plan, words in (({"start": "harrow"}, "start"), ({"boats": []}, "boats"), ({"gear": {"hull": 9}}, "gear"),
                            ({"gear": {"sails": 1}}, "gear"), ({"coins": -1}, "coins"), ({"work": ["nap"]}, "work"),
                            ({"bases": {"attic": [0, 0]}}, "attic"), ({"wrecks": [dict(w, kind="bus")]}, "kind"),
                            ({"wrecks": [w, dict(w, at=[300, 0])]}, "name of its own"),
                            ({"wrecks": [w, dict(w, title="B", at=[60, 0])]}, "too near A"),
                            ({"wrecks": [w], "bases": {"pit": [100, 0]}}, "too near Pennywhistle Pit"),
                            ({"wrecks": [dict(w, at=[600, 0])]}, "edge")):
            self.assertTrue(any(words in p for p in fathoms.problems(plan)), (plan, fathoms.problems(plan)))
        self.assertEqual(fathoms.problems({}), [])


class TestBoat(unittest.TestCase):
    def test_steering(self):
        sea = out()
        put(sea, 0, -300, 12)
        sea.heading = 0.0
        z = sea.z
        for _ in range(60):
            sea.step(DT, 1.0)
        self.assertGreater(sea.z, z + 25)
        self.assertGreater(sea.v, 0.85 * sea.kind.speed)
        for _ in range(10):
            sea.step(DT, 1.0, 1.0)
        self.assertLess(sea.heading, -0.2)                          # right is toward -x
        y = sea.y
        for _ in range(30):
            sea.step(DT, 0, 0, 1.0)
        self.assertGreater(sea.y, y + 6)
        for _ in range(400):
            sea.step(DT, 0, 0, 1.0)
        self.assertAlmostEqual(sea.y, fathoms.AFLOAT)
        for _ in range(900):
            sea.step(DT, 0, 0, -1.0)
        self.assertLess(abs(sea.y - sea.ground.at(sea.x, sea.z)), 0.8)

    def test_deeper_than_it_was_built_for(self):
        sea = out()
        s = sea.sites[6]
        put(sea, s.x, s.z, 12)
        sea.heading = 0.0
        self.assertGreater(sea.depth, sea.limit + 20)
        for _ in range(50):
            sea.step(DT)
        self.assertLess(sea.hull, 0.8)
        self.assertIn("creak", names(sea))
        sea.gear["hull"], hull = 3, sea.hull
        for _ in range(50):
            sea.step(DT)
        self.assertEqual(sea.hull, hull)

    def test_crushed_is_not_the_end(self):
        sea = out()
        f = sea.sites[0].finds[0]
        f.got = True
        sea.hold.append(f)
        s, coins = sea.sites[10], sea.coins
        put(sea, s.x, s.z, 12)
        for _ in range(300):
            sea.step(DT)
            if sea.at:
                break
        self.assertEqual(sea.at, "reach")
        self.assertIn("rescued", names(sea))
        self.assertLess(sea.coins, coins)
        self.assertFalse(f.got)                                     # it's lying where the boat was lost
        self.assertLess(math.dist((f.x, f.z), (s.x, s.z)), 20)
        self.assertEqual(sea.hold, [])
        again = fathoms.Sea.from_dict(json.loads(json.dumps(sea.to_dict())))
        self.assertTrue(any(abs(q.x - f.x) < 1e-6 and q.kind == f.kind for q in again.finds()))

    def test_battery_and_air(self):
        sea = out()
        put(sea, 0, -300, 6)
        sea.charge = 0.002
        for _ in range(900):
            sea.step(DT, 1.0)
            if sea.y >= fathoms.AFLOAT:
                break
        self.assertGreaterEqual(sea.y, fathoms.AFLOAT - 0.01)       # it came up by itself
        for _ in range(100):
            sea.step(DT)
        self.assertGreater(sea.charge, 0.2)
        self.assertEqual(sea.air, 1.0)
        self.assertFalse(sea.blowing)
        self.assertIn("out", names(sea))

    def test_a_bump_and_no_way_through_a_wall(self):
        sea = out()
        s = sea.sites[5]
        sea.gear["hull"] = 3
        x, z = s.at(-14.0, 0.0)
        put(sea, x, z, 1.0)
        sea.heading = math.atan2(s.x - x, s.z - z)
        for _ in range(60):
            sea.step(DT, 1.0)
            c, q = math.cos(s.yaw), math.sin(s.yaw)
            a = (sea.x - s.x) * c - (sea.z - s.z) * q
            b = (sea.x - s.x) * q + (sea.z - s.z) * c
            self.assertFalse(abs(a) < s.wreck.half[0] and abs(b) < s.wreck.half[2] and sea.y < s.y + 4)
        self.assertIn("bump", names(sea))
        self.assertLess(sea.hull, 1.0)
        self.assertGreater(sea.hull, 0.8)

    def test_hot_water_rises(self):
        sea = out()
        sea.gear["hull"] = 3
        x, z = sea.vents[0]
        put(sea, x, z, 8)
        y = sea.y
        for _ in range(20):
            sea.step(DT)
        self.assertGreater(sea.y, y + 2)
        self.assertLess(sea.hull, 1.0)
        self.assertIn("hot", names(sea))


class TestSalvage(unittest.TestCase):
    def test_everything_at_every_wreck_comes_up(self):
        for seed in (1, 2):
            sea = out(seed, "plummet", hull=3, torch=1)
            sea.guards = []
            for s in sea.sites:
                for f in s.finds:
                    sea.hold, sea.bags, sea.charge, sea.air, sea.hull = [], 2, 1.0, 1.0, 1.0
                    self.assertTrue(grab(sea, f), (seed, s.name, f.kind))
                self.assertEqual(s.left, 0)
            self.assertEqual(sorted(sea.logs), list(range(1, 8)))
            self.assertIn("harrow", sea.known)

    def test_what_the_arms_cannot_do(self):
        sea = out()
        s = sea.sites[0]
        anchor = next(f for f in s.finds if f.kind == "anchor")
        sea.bags = 0
        self.assertFalse(grab(sea, anchor))
        self.assertIn(("cannot", "bags", anchor), sea.pop_events())
        sea.bags, coins = 1, sea.coins
        self.assertTrue(grab(sea, anchor))
        self.assertEqual((sea.bags, sea.coins), (0, coins + THINGS["anchor"].value))
        box = next(f for q in sea.sites for f in q.finds if f.kind == "strongbox")
        sea.gear["hull"] = 3
        self.assertFalse(grab(sea, box))
        sea.gear["torch"] = 1
        self.assertTrue(grab(sea, box))
        sea.hold = [box] * 4
        case = next(f for f in s.finds if f.kind == "case")
        self.assertEqual(sea.refuses(case), "full")

    def test_no_arms_no_salvage(self):
        sea = out(boat="skipjack")
        f = sea.sites[0].finds[0]
        face(sea, f.x, f.z)
        self.assertIsNone(sea.reach())

    def test_sonar(self):
        sea = out()
        s = sea.sites[1]
        self.assertFalse(s.known)
        put(sea, s.x + 100, s.z, 10)
        self.assertTrue(sea.ping())
        self.assertFalse(sea.ping())                                # not again at once
        self.assertTrue(s.known)
        self.assertFalse(s.seen)
        self.assertIn("echo", names(sea))
        self.assertTrue(all(c[5] > sea.t for c in sea.contacts))
        self.assertTrue(any(c[0] == "wreck" for c in sea.contacts))
        self.assertGreater(sea.chart.sum(), 20)

    def test_photographs(self):
        sea = out()
        for kind in ("reef", "crab", "lobster", "glow", "shark"):
            sea.gear["hull"], sea.lamps, sea.hull = 3, True, 1.0
            shoal = next(s for s in sea.shoals if s.kind == kind)
            x, y, z, _ = sea.animals(shoal)[0]
            sea.heading = 0.0
            sea.x, sea.z, sea.y = x, z - 7.0, y - 1.0
            coins = sea.coins
            self.assertIn(kind, (sea.snap(), kind) if sea.photos.get(kind) else (sea.snap(),), kind)
            self.assertGreater(sea.coins, coins)
        sea.heading = math.pi
        sea.x, sea.y, sea.z = 0.0, -3.0, -630.0
        self.assertIsNone(sea.snap())


class TestOctopus(unittest.TestCase):
    def near(self, lamps):
        sea = out(1, "plummet", hull=3)
        g = sea.guards[0]
        put(sea, g.x + 26, g.z, 3)
        sea.lamps = lamps
        return sea, g

    def test_it_leaves_the_dark_alone(self):
        sea, g = self.near(False)
        for _ in range(300):
            sea.step(DT)
        self.assertEqual(g.state, "home")

    def test_it_comes_for_a_light_and_lets_go_in_the_dark(self):
        sea, g = self.near(True)
        for _ in range(200):
            sea.step(DT)
            if g.state == "holding":
                break
        self.assertEqual(g.state, "holding")
        x, hull = sea.x, sea.hull
        for _ in range(40):
            sea.step(DT, 1.0)
        self.assertLess(abs(sea.x - x), 8)                          # there's no pulling away
        self.assertLess(sea.hull, hull)
        sea.lamps = False
        for _ in range(45):
            sea.step(DT)
        self.assertEqual(g.state, "sulking")
        self.assertIn("free", names(sea))


class TestBase(unittest.TestCase):
    def test_docking_and_selling(self):
        sea = out()
        self.assertEqual(sea.berth(), "reach")
        put(sea, sea.x - 60, sea.z, 8)
        self.assertEqual(sea.berth(), "")
        self.assertEqual(sea.dock(), "")
        sea.charge = 0.4
        self.assertTrue(go(sea, fathoms.Pilot.home(sea, "reach")))
        self.assertEqual(sea.dock(), "reach")
        self.assertEqual(sea.charge, 1.0)
        finds = [f for f in sea.sites[4].finds if f.kind == "amphora"][:3]
        sea.hold, coins = list(finds), sea.coins
        self.assertEqual(sea.sell(), 180)
        self.assertEqual((sea.coins, sea.hold), (coins + 180, []))
        self.assertGreater(sea.price("amphora", "green"), sea.price("amphora", "reach"))
        self.assertGreater(sea.price("engine", "pit"), sea.price("engine", "reach"))

    def test_the_shipyard(self):
        sea = fathoms.Sea(1)
        self.assertFalse(sea.buy("skipjack"))
        sea.coins = 100000
        for boat in ("skipjack", "drayhorse", "plummet"):
            self.assertTrue(sea.buy(boat))
            self.assertEqual(sea.boat, boat)
            self.assertFalse(sea.buy(boat))
        for g, (_, prices, _) in GEAR.items():
            for _ in prices:
                self.assertTrue(sea.buy(g))
            self.assertFalse(sea.buy(g))
        while sea.buy("bag"):
            pass
        self.assertEqual(sea.bags, BOATS["plummet"].bags)
        self.assertTrue(sea.take("whelk"))
        self.assertEqual(sea.bags, BOATS["whelk"].bags)
        sea.hull, sea.coins = 0.2, 10
        self.assertTrue(sea.repair())
        self.assertGreaterEqual(sea.hull, 0.5)
        self.assertEqual(sea.coins, 0)

    def test_every_kind_of_job(self):
        done = set()
        for seed in range(1, 12):
            sea = fathoms.Sea(seed)
            sea.gear["hull"] = 1
            for _ in range(3):
                sea._offer("reach")
                for job in list(sea.offers["reach"]):
                    if job.kind in done or job not in sea.offers["reach"]:
                        continue
                    if sea.at != "reach":
                        sea._moored("reach")
                    sea.jobs, sea.hold, sea.charge, sea.air, sea.hull = [], [], 1.0, 1.0, 1.0
                    self.assertTrue(sea.accept(job))
                    self.assertTrue(sea.advice() is not None)
                    self.assertTrue(self.do(sea, job), (seed, job.kind, job.text))
                    done.add(job.kind)
        self.assertEqual(done, {"carry", "photo", "sample", "mend", "survey", "probe"})

    def do(self, sea, job):
        n, coins = sea.tally["jobs"], sea.coins
        sea.undock()
        self.assertIsNotNone(sea.advice()[1])
        if job.kind == "carry":
            sea._moored("reach")
            put(sea, *sea.moor(job.to)[0:3:2], 1.0)
            sea.at = ""
            sea.dock()
        elif job.kind == "photo":
            for shoal in [s for s in sea.shoals if s.kind == job.what]:
                for x, y, z, _ in sea.animals(shoal):
                    if sea.tally["jobs"] == n:
                        sea.heading, sea.x, sea.y, sea.z = 0.0, x, y - 1.0, z - 5.0
                        sea.snap()
        elif job.kind == "survey":
            for x, z, _ in job.spots:
                put(sea, x, z)
                sea.cool = 0.0
                sea.ping()
        elif job.kind == "sample":
            for f in [f for f in sea.wild if f.kind == job.what][:job.n]:
                sea.charge = sea.hull = 1.0
                self.assertTrue(grab(sea, f))
            sea._moored("reach")
            sea.at = ""
            sea.dock()
        else:
            x, z, _ = job.spots[0]
            face(sea, x, z)
            self.assertIs(sea.reach(), job)
            for _ in range(80):
                sea.step(DT, work=True)
            if job.kind == "probe":
                self.assertEqual(job.done, 1)
                sea._moored("reach")
                sea.at = ""
                sea.dock()
        return sea.tally["jobs"] == n + 1 and sea.coins >= coins + job.pay

    def test_saved_and_read_again(self):
        sea = out(3)
        sea.gear["hull"] = 2
        self.assertTrue(grab(sea, next(f for f in sea.sites[0].finds if f.kind == "case")))
        self.assertTrue(grab(sea, next(f for f in sea.sites[0].finds if f.log)))
        sea.ping()
        sea.undock()
        d = json.loads(json.dumps(sea.to_dict()))
        again = fathoms.Sea.from_dict(d)
        self.assertEqual(json.loads(json.dumps(again.to_dict())), d)
        self.assertEqual([f.kind for f in again.hold], ["case"])
        self.assertEqual(again.sites[0].left, sea.sites[0].left)
        self.assertTrue(again.sites[1].known)
        for q in (sea, again):
            q.v = q.vy = q.turn = 0.0
            for _ in range(30):
                q.step(DT, 1.0, 0.3, 0.2)
        self.assertAlmostEqual(sea.x, again.x, 1)


class TestTrail(unittest.TestCase):
    """The whole story, sailed from place to place by the Pilot."""

    def test_to_the_grey_lady(self):
        sea = out(2, "plummet", hull=1, torch=1)
        for n in range(1, 8):
            text, at = sea.advice()
            self.assertIn("canister", text)
            s = next(s for s in sea.sites if s.log == n)
            self.assertLess(math.dist((at[0], at[2]), (s.x, s.z)), 1)
            self.assertTrue(s.known or n == 1)
            sea.charge = sea.air = sea.hull = 1.0
            home = sea.at or "out"
            self.assertTrue(go(sea, fathoms.Pilot(sea, s.x, s.z, stop=22.0), dark=s.guard), (n, home))
            f = next(f for f in s.finds if f.log)
            sea.lamps = False
            self.assertTrue(grab(sea, f), s.name)
            sea.lamps = True
            put(sea, sea.x, sea.z, 14)
        text, at = sea.advice()
        self.assertEqual(text, "Dock at Harrow Deep")
        sea.charge = sea.air = sea.hull = 1.0
        self.assertTrue(go(sea, fathoms.Pilot.home(sea, "harrow"), dark=True))
        self.assertEqual(sea.dock(), "harrow")
        for n in range(3):
            self.assertEqual(len(sea.read(n)), 2)
        self.assertIn("singing", names(sea))
        sea.undock()
        self.assertIn("Grey Lady", sea.advice()[0])
        sea.lamps = False
        x, y, z, _ = sea.animals(sea.lady)[0]
        sea.heading, sea.x, sea.y, sea.z = 0.0, x, y, z - 20.0
        self.assertEqual(sea.snap(), "lady")
        self.assertEqual(sea.rescue("hull"), None)
        self.assertEqual(sea.at, "reach")

    def test_the_pilot_from_base_to_base(self):
        for seed in (1, 3):
            sea = out(seed, "skipjack")
            for base in ("green", "pit", "reach"):
                sea.charge = sea.air = 1.0
                self.assertTrue(go(sea, fathoms.Pilot.home(sea, base)), (seed, base))
                self.assertGreater(sea.hull, 0.8, (seed, base))
                self.assertEqual(sea.dock(), base)
                sea.undock()


if __name__ == "__main__":
    unittest.main()
