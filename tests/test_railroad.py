"""Railways that run: lines made from a seed, points and signals, trains that couple, and every kind of duty."""

import math
import random
import unittest

import numpy as np

from procibattle import railroad as R
from procibattle import foley, registry, sfx


def work(shift, dt=1 / 20, limit=900, skill=0.9):
    """The driver works a shift to its end: every event, with when."""
    d, out = R.Driver(shift, skill), []
    while not shift.over and shift.t < limit:
        shift.step(dt, **d.play(dt))
        out += [(shift.t, *e) for e in shift.pop_events()]
    return out


class LineTests(unittest.TestCase):
    def test_every_theme_makes_a_whole_ring(self):
        for theme in R.THEMES:
            for seed in range(3):
                with self.subTest(theme=theme, seed=seed):
                    L = R.Line(seed, theme)
                    self.assertTrue(4300 < L.length < 5600)
                    self.assertGreater(1 / np.abs(L.bend).max(), 110)
                    self.assertLess(np.abs(L.grade).max(), 0.021)
                    self.assertGreater(L.y.min(), 3.5)
                    self.assertEqual((len(L.stations), len(L.works), len(L.yard["roads"])), (4, 2, 3))
                    self.assertTrue(L.tunnels and L.bridges)
                    self.assertEqual(len({s["name"] for s in L.stations}), 4)
                    for v in {v for _, v in L.boards}:
                        self.assertEqual(v % 10, 0)

    def test_the_same_seed_is_the_same_line(self):
        a, b, c = R.Line(5, "fell"), R.Line(5, "fell"), R.Line(6, "fell")
        self.assertTrue(np.array_equal(a.H, b.H) and [s["name"] for s in a.stations] == [s["name"] for s in b.stations])
        self.assertFalse(np.array_equal(a.H, c.H))

    def test_roads_meet_end_to_end(self):
        L = R.Line(2, "shore")
        for p in L.points.values():
            at = [L.roads[r].at(0.0 if e == 0 else 1e9) for r, e in (p.stem, *p.legs)]
            for q in at[1:]:
                self.assertLess(math.dist(at[0], q), 0.15, p.name)
            way = [L.roads[r].heading(0.0 if e == 0 else 1e9) for r, e in (p.stem, *p.legs)]
            for w in way[1:]:
                self.assertLess(abs(math.remainder(w - way[0], R.TAU)), 0.05, p.name)

    def test_the_ground_makes_way_for_the_track(self):
        for theme in R.THEMES:
            L = R.Line(1, theme)
            inside = L.tunnels + [(b["s0"], b["s1"]) for b in L.bridges]
            for r in L.roads.values():
                for s in np.arange(0, r.length, 9.0):
                    x, y, z = r.at(s)
                    if r.kind in ("main", "station") and any(L._to(a - 14, (r.s0 + s) % L.length) < L._to(a, b) + 28
                                                             for a, b in inside):
                        continue
                    for o in (-2.2, 2.2):
                        h = r.heading(s)
                        at = (x + math.cos(h) * o, z - math.sin(h) * o)
                        self.assertLess(L.height(*at), y + 0.02, (theme, r.name, s))
            for a, b in L.tunnels:
                x, y, z = L.ring.at((a + L._to(a, b) / 2) % L.length)
                self.assertGreater(L.height(x, z), y + 6)

    def test_walking_the_ring_comes_back_round(self):
        L = R.Line(0)
        pos = ("st0", 20.0, 1)
        there, left = L.walk(pos, L.length)
        self.assertEqual((there[0], left), ("st0", 0.0))
        self.assertLess(abs(there[1] - 20.0), 1.0)
        back = L.walk(L.walk(pos, 2345.0)[0], -2345.0)[0]
        self.assertEqual(back[0], "st0")
        self.assertAlmostEqual(back[1], 20.0, places=6)
        self.assertGreater(L.walk(("siding0", 30.0, -1), 50.0)[1], 19.9)            # and a buffer stop stops you

    def test_points(self):
        L = R.Line(0)
        n = L.stations[0]
        before = L.walk((n["main"], 0.0, 1), -10.0)[0]
        self.assertEqual(L.walk(before, 30.0)[0][0], "st0")
        L.points["in0"].set = 1
        self.assertEqual(L.walk(before, 30.0)[0][0], "loop0")
        self.assertEqual(L.walk(("st0", 5.0, -1), 30.0, push=True)[0][0], before[0])
        self.assertEqual(L.points["in0"].set, 0)                                    # sprung over from behind


class SceneryTests(unittest.TestCase):
    def test_every_line_has_its_country(self):
        for n, theme in enumerate(R.THEMES):
            with self.subTest(theme=theme):
                L = R.Line(n, theme)
                got = L.scenery(trees=400)
                kinds = {(a, v, seed, tuple(sorted(kw.items()))) for a, v, seed, *_, kw in got["places"]}
                kinds |= {(a, v, seed, ()) for a, v, seed in got["plants"]}
                self.assertGreater(len(kinds), 20)
                for a, v, seed, kw in kinds:
                    self.assertTrue(registry.build(a, v, seed, **dict(kw)).world_mesh().tris, (a, v))
                self.assertEqual(got["plants"], R.Line(n, theme).scenery(trees=400)["plants"])

    def test_nothing_grows_on_the_track(self):
        for n, theme in enumerate(R.THEMES):
            L = R.Line(n + 4, theme)
            got = L.scenery(trees=600)
            self.assertGreater(sum(map(len, got["plants"].values())), 300)
            tracks = np.concatenate([r.P[:, (0, 2)] for r in L.roads.values()])
            things = [(x, z) for v in got["plants"].values() for x, _, z, *_ in v] + \
                [(x, z) for x, _, z, *_ in got["beasts"]] + [(x, z) for x, _, z, *_ in got["poles"]]
            for x, z in things:
                self.assertGreater(np.hypot(tracks[:, 0] - x, tracks[:, 1] - z).min(), 2.2, theme)

    def test_farmland_beside_the_line(self):
        for theme in R.THEMES:
            L = R.Line(6, theme)
            got = L.scenery(trees=400)
            self.assertEqual(len(got["fields"]) > 3, theme in R.FARMED, theme)
            tracks = np.concatenate([r.P[:, (0, 2)] for r in L.roads.values()])
            for f in got["fields"]:
                self.assertIn(f["work"], R.FARMING)
                c, s = np.cos(f["turn"]), np.sin(f["turn"])
                dx, dz = tracks[:, 0] - f["x"], tracks[:, 1] - f["z"]
                on = (abs(dx * c - dz * s) < f["w"] / 2 + 4) & (abs(dx * s + dz * c) < f["l"] / 2 + 4)
                self.assertFalse(on.any(), theme)
                for what, x, y, z, _ in f["gear"]:
                    self.assertTrue(L._on_field(f, x, z), what)
                    self.assertAlmostEqual(y, L.height(x, z))
                    kit, v = what if "/" in what[0] else ("farming/tractor", what[0])
                    self.assertIn(v, registry.get(kit).variants)
                for v in got["plants"].values():
                    self.assertFalse(any(L._on_field(f, p[0], p[2]) for p in v))

    def test_people_wait_on_the_platforms(self):
        L = R.Line(2)
        folk = L.scenery(trees=10)["folk"]
        self.assertEqual({f[4] for f in folk}, set(range(len(L.stations))))
        for x, y, z, _, n in folk:
            sx, sy, sz, _ = L.beside(L.stations[n]["s"])
            self.assertLess(math.hypot(x - sx, z - sz), R.PLATFORM)
            self.assertTrue(0.8 < y - sy < 1.8, y - sy)

    def test_track_pieces_without_their_own_track(self):
        for v in ("buffer_stop", "level_crossing", "girder_bridge", "viaduct", "tunnel_portal"):
            full, bare = (registry.build("railway/track", v, 1, bare=b).world_mesh() for b in (False, True))
            self.assertLess(len(bare.tris), len(full.tris), v)
        low, tall = (registry.build("railway/track", "viaduct", 1, height=h).world_mesh().bounds()[0][1]
                     for h in (5.0, 20.0))
        self.assertAlmostEqual(low - tall, 15.0, delta=0.6)


class TrainTests(unittest.TestCase):
    def setUp(self):
        self.line = R.Line(1)

    def shift(self, kind="free", engine="tank", **kw):
        kw.setdefault("traffic", 0)
        return R.Shift(self.line, R.duty(self.line, kind, 0, engine), engine, **kw)

    def test_the_models_are_as_long_as_the_rules_say(self):
        for E in R.ENGINES.values():
            for c in E.cars("loco_blue"):
                self.assertAlmostEqual(registry.build(c.asset, c.variant, 1, **c.params).meta["length"], c.length, 2)
        for v in R.STOCK:
            c = R.stock(v)
            self.assertAlmostEqual(registry.build(c.asset, v, 1, **c.params).meta["length"], c.length, 2)

    def test_power_and_brakes(self):
        s = self.shift()
        for _ in range(200):
            s.step(0.05, 1.0)
        fast = s.you.v
        self.assertTrue(3 < fast < 12)
        t = s.t
        while s.you.v > 0:
            s.step(0.05, -1.0)
        self.assertTrue(4 < s.t - t < 20)
        heavy = self.shift()
        heavy.you.cars += [R.stock("hopper") for _ in range(6)]
        for _ in range(200):
            heavy.step(0.05, 1.0)
        self.assertLess(heavy.you.v, fast * 0.6)

    def test_reversing_only_at_a_stand(self):
        s = self.shift()
        s.you.v = 3.0
        self.assertFalse(s.reverse())
        s.you.v = 0.0
        self.assertTrue(s.reverse())
        a = s.you.pos[1]
        for _ in range(100):
            s.step(0.05, 0.5)
        self.assertLess(s.you.v, 0)
        self.assertLess(s.you.pos[1], a)

    def test_wet_rails_slip(self):
        s = self.shift(engine="shunter")
        s.weather = "snow"
        for _ in range(120):
            s.step(0.05, 1.0)
        self.assertIn("slips", s.marks)

    def test_a_driver_without_a_fireman_shovels(self):
        L = R.Line(1)
        s = R.Shift(L, R.duty(L, "free", 1), fireman=False)
        for _ in range(400):
            s.step(0.1, 1.0)
        low = s.fire
        self.assertLess(low, 0.75)
        self.assertTrue(s.stoke())
        self.assertGreater(s.fire, low)
        while s.stoke():
            pass
        self.assertGreater(s.fire, 0.97)
        self.assertFalse(R.Shift(L, R.duty(L, "free", 1), "diesel").stoke())

    def test_coupling_and_leaving_wagons(self):
        L = self.line
        s = self.shift("goods")
        W = L.works[s.duty.fetch]
        wagons = s.rakes[1]
        s.you.pos = (W["siding"], wagons.pos[1] + s.you.length + 3.0, 1)
        n, long = len(wagons.cars), wagons.length
        s.reverse()
        while len(s.you.cars) == 1:
            s.step(0.05, 0.25 if s.you.v > -0.8 else 0.0)
            self.assertLess(s.t, 60)
        self.assertEqual((len(s.you.cars), s.rakes), (1 + n, [s.you]))
        self.assertTrue(s.you.cars[0].engine)
        while s.you.v:
            s.step(0.05, -1.0)
        self.assertTrue(s.uncouple(1))
        self.assertEqual((len(s.you.cars), len(s.rakes)), (n, 2))
        self.assertLess(s.rakes[1].length, long)
        end = L.walk(s.you.pos, -s.you.length)[0]
        self.assertAlmostEqual(end[1] - s.rakes[1].pos[1], 0.02, 3)

    def test_too_fast_into_wagons_or_buffers_ends_it(self):
        for what in ("wagons", "buffers"):
            s = self.shift("goods")
            W = self.line.works[s.duty.fetch]
            if what == "buffers":
                del s.rakes[1]
            s.you.pos = (W["siding"], 150.0, 1)
            s.way, s.you.v = -1, -8.0
            while not s.over and s.t < 60:
                s.step(0.05, 0.3)
            self.assertTrue(s.failed and what in s.failed, s.failed)
            self.assertEqual(s.result()["stars"], 0)

    def test_a_signal_at_danger_stops_you(self):
        s = self.shift("free")
        s.owner[s.duty.start] = "other9"
        self.assertEqual(s.signal()[0], "danger")
        while "spad" not in s.marks and s.t < 60:
            s.step(0.05, 0.5)
        self.assertEqual(s.marks.get("spad"), 1)
        for _ in range(600):
            s.step(0.05, 0.0)
        st = self.line.stations[s.duty.start]
        self.assertEqual(s.you.pos[0], st["main"])
        self.assertLess(s.you.pos[1], st["starter"])                                # set back behind it
        s.owner[s.duty.start] = None
        s.step(0.05, 0.0)
        self.assertEqual(s.signal()[0], "clear")

    def test_doors_only_at_the_platform(self):
        s = self.shift("local")
        self.assertTrue(s.doors())
        self.assertFalse(s.doors())                                                 # they're still getting on
        for _ in range(60):
            s.step(0.05, 1.0)
        self.assertEqual(s.you.v, 0)                                                # no power with the doors open
        while s.boarding > 0:
            s.step(0.05, 0.0)
        self.assertTrue(s.doors())
        s.you.pos = (s.you.pos[0], 60.0, 1)
        self.assertFalse(s.doors())

    def test_a_crossing_wants_the_whistle(self):
        for blow in (False, True):
            s = self.shift("free")
            s.owner = ["you"] * 4
            s.you.pos = self.line.walk(("st1", 0.0, 1), -260.0)[0]
            s.you.v = 12.0
            closed = False
            for _ in range(420):
                s.step(0.05, 0.1)
                closed |= s.closed(0)
                if blow and s.t < 5:
                    s.whistle()
            self.assertTrue(closed)
            self.assertEqual(s.marks.get("silent", 0), 0 if blow else 1)


class DutyTests(unittest.TestCase):
    def test_the_driver_works_every_duty(self):
        for theme, kind, engine in (("vale", "local", "tank"), ("shore", "express", "express"),
                                    ("canyon", "goods", "shunter"), ("fell", "goods", "diesel"),
                                    ("fell", "local", "tank"), ("vale", "sort", "tank")):
            with self.subTest(theme=theme, kind=kind):
                L = R.Line(3, theme)
                s = R.Shift(L, R.duty(L, kind, 1 if kind != "sort" else 0, engine), engine)
                events = work(s)
                r = s.result()
                self.assertTrue(s.over and not s.failed, (s.task(), events[-6:]))
                self.assertGreaterEqual(r["stars"], 2, r)
                self.assertGreater(r["pay"], 0)
                self.assertFalse(set(s.marks) & {"spad", "missed", "fast", "silent", "overrun"}, s.marks)

    def test_other_trains_go_round_and_never_meet_you_on_the_line(self):
        for seed in range(3):
            L = R.Line(seed)
            s = R.Shift(L, R.duty(L, "free", seed), seed=seed)
            d, came = R.Driver(s), 0
            while s.t < 700:
                s.step(0.1, **d.play(0.1))
                came += sum(e[0] == "arrived" for e in s.pop_events())
                self.assertFalse(s.failed, s.failed)
                on = [r for r, _, _ in L.spans(s.you.pos, s.you.length) if L.roads[r].kind == "main"]
                for o in s.others:
                    self.assertFalse(set(on) & {r for r, _, _ in L.spans(o.pos, o.length)}, s.t)
            self.assertGreaterEqual(came, 2)

    def test_sorting_plans(self):
        cost, moves = R.sort_plan(((1, 2, 3), (4, 5), ()), (3, 2, 2), 3, (3, 2, 1))
        self.assertEqual(moves[-1][0], "push")
        self.assertGreater(cost, 5)
        self.assertEqual(R.sort_plan(((1, 2), (), ()), (3, 2, 2), 3, (1, 2)), (0, []))
        L = R.Line(0)
        d = R.duty(L, "sort", 2)
        self.assertEqual((len(d.wagons), len(d.want), d.par), (8, 5, None))

    def test_quick_plans_work(self):
        for n in range(6):
            d = R.duty(R.Line(0), "sort", 2 + 3 * n)
            roads, held = [tuple(r) for r in d.sides], ()
            cost, moves = R.sort_plan(roads, d.holds, d.head, d.want, quick=True)
            for what, a, k in moves:
                if what == "pull":
                    held, roads[a] = held + roads[a][:k], roads[a][k:]
                else:
                    held, roads[a] = held[:len(held) - k], held[len(held) - k:] + roads[a]
                self.assertTrue(len(held) <= d.head and len(roads[a]) <= d.holds[a])
            self.assertEqual(roads[0], tuple(d.want))
            self.assertLess(cost, 60)

    def test_the_driver_takes_over_a_yard_half_done(self):
        L = R.Line(0)
        for n in range(12):                                         # someone else's idea of shunting, then the driver
            with self.subTest(n=n):
                s = R.Shift(L, R.duty(L, "sort", n))
                rng, t = random.Random(n), 0.0
                while s.t < 40 + 15 * n and not s.over:
                    if t <= 0:
                        t = rng.uniform(3, 12)
                        handle = rng.choice((0.3, 0.3, -1.0))
                        if s.you.v == 0:
                            rng.choice((s.reverse, s.throw, s.uncouple, s.reverse))()
                    t -= 0.05
                    s.step(0.05, handle if abs(s.you.v) < 1.0 else -0.3)
                self.assertFalse(s.failed)
                work(s, limit=1500)
                self.assertTrue(s.over and s.sorted(), (s.task(), [s.order(r) for r in L.yard["roads"]]))

    def test_the_driver_takes_over_going_backwards(self):
        L = R.Line(3)
        for kind in ("local", "goods"):
            s = R.Shift(L, R.duty(L, kind, 1))
            s.reverse()
            for _ in range(100):
                s.step(0.05, 0.4)
            work(s)
            self.assertTrue(s.over and not s.failed, s.task())

    def test_duties_can_be_done_in_the_time(self):
        L = R.Line(4)
        for kind in ("local", "express"):
            d = R.duty(L, kind, 3)
            self.assertEqual(d.due, sorted(d.due))
            self.assertLess(d.due[-1], 640)
            self.assertLessEqual(sum(c.length for c in d.cars) + 20, R.PLATFORM)

    def test_a_career(self):
        c = R.Career(9)
        L = R.Line(c.line_seed("vale"), "vale")
        self.assertEqual([k for k, _ in c.offers(L)], list(R.DUTIES))
        for _ in range(5):
            c.book("local", "vale", dict(stars=3, pay=90, renown=15, failed=False))
        self.assertIn("shore", c.lines)
        self.assertFalse(c.buy("diesel"))
        self.assertTrue(c.buy("shunter"))
        d = R.Career.from_dict(c.to_dict())
        self.assertEqual((d.engine, d.day, d.lines), ("shunter", 6, c.lines))

    def test_a_line_to_a_plan(self):
        for n, kinds in enumerate((["station", "station", "works"], ["station"] * 6 + ["yard"],
                                   ["works", "station", "works", "station", "yard"],
                                   ["station", "works"] * 5)):
            goods = iter(sorted(R.GOODS))
            sites = [{"kind": k, "name": f"Place {i}" if i % 2 else "",
                      **({"works": next(goods)} if k == "works" else {})} for i, k in enumerate(kinds)]
            plan = {"title": "The Hobwick Loop", "sites": sites, "features": ["gorge"], "hills": 4 * n, "speed": 60}
            with self.subTest(kinds=kinds):
                self.assertEqual(R.problems("vale", plan), [])
                L = R.Line(n, "vale", plan)
                self.assertEqual((L.title, len(L.stations), len(L.works), bool(L.yard)),
                                 ("The Hobwick Loop", kinds.count("station"), kinds.count("works"), "yard" in kinds))
                named = [q["name"] for q in L.stations + L.works + [L.yard] * bool(L.yard)]
                self.assertEqual(sum(q.startswith("Place") for q in named), len(kinds) // 2)
                self.assertEqual(list(L.features), ["gorge"])
                self.assertFalse(L.tunnels)
                self.assertLessEqual(L.limit.max(), 60 * R.KMH + 1e-6)
                L.scenery(100)
                D = R.duty(L, "local", 1, stops=[1, 0], start=0, cars=2, hour=9.0, weather="clear")
                self.assertEqual((D.stops, len(D.cars), D.hour, D.weather), ([1, 0], 2, 9.0, "clear"))
                S = R.Shift(L, D)
                work(S, limit=1500)
                self.assertTrue(S.over and not S.failed, S.failed)
                self.assertEqual([c["station"] for c in S.calls], [1, 0])

    def test_goods_and_a_yard_as_told(self):
        sites = [{"kind": "station"}, {"kind": "works", "works": "mine"}, {"kind": "station"}, {"kind": "yard"},
                 {"kind": "works", "works": "harbour", "name": "Port Marl"}]
        L = R.Line(4, "canyon", {"sites": sites})
        for fetch, leave, count in ((0, 1, 1), (1, 0, 99)):
            D = R.duty(L, "goods", 2, fetch=fetch, leave=leave, wagons=count)
            self.assertEqual(len(D.wagons), min(count, R.most_wagons(L, fetch, leave)))
            self.assertIn("Port Marl", D.text)
            S = R.Shift(L, D, traffic=0)
            work(S, limit=2000)
            self.assertTrue(S.over and not S.failed, (S.failed, S.stage))
        D = R.duty(L, "sort", sides=[[2, 1], [3], []], want=[1, 2, 3])
        self.assertEqual((D.sides, D.want, len(D.wagons)), (((2, 1), (3,), ()), [1, 2, 3], 3))
        S = R.Shift(L, D)
        work(S, limit=1500)
        self.assertTrue(S.over and S.sorted())
        with self.assertRaises(ValueError):
            R.duty(R.Line(1, "vale", {"sites": sites[:3]}), "sort")

    def test_what_is_wrong_with_a_plan(self):
        st, works = {"kind": "station"}, {"kind": "works", "works": "farm"}
        for plan, word in (({"sites": [st, works, works]}, "two stations"), ({"sites": [st, st]}, "3 to"),
                           ({"sites": [st, st, {"kind": "works"}]}, "works should"), ({"hills": 90}, "hills"),
                           ({"sites": [st, st, {"kind": "yard"}, {"kind": "yard"}]}, "one yard"),
                           ({"sites": [dict(st, name="A"), dict(st, name="A"), works]}, "same name"),
                           ({"features": ["volcano"]}, "features"), ({"sites": [st, st, {"kind": "moon"}]}, "site"),
                           ({"wings": 2}, "only")):
            self.assertTrue(any(word in q for q in R.problems("vale", plan)), (plan, R.problems("vale", plan)))
        self.assertEqual(R.problems("vale", {}), [])
        self.assertTrue(R.problems("moon", {}))

    def test_a_shift_goes_on_from_where_it_was_kept(self):
        import json
        for kind, first in (("local", 90), ("goods", 330), ("sort", 60)):
            with self.subTest(kind=kind):
                L = R.Line(3)
                S = R.Shift(L, R.duty(L, kind, 1), traffic=1)
                D = R.Driver(S)
                while S.t < first:
                    S.step(0.05, **D.play(0.05))
                kept = json.loads(json.dumps(S.to_dict()))
                L = R.Line(L.seed, L.theme)
                T = R.Shift(L, R.duty(L, kind, 1), traffic=1).restore(kept)
                self.assertEqual((T.t, T.stage, T.you.pos, len(T.rakes)), (S.t, S.stage, S.you.pos, len(S.rakes)))
                self.assertEqual(json.loads(json.dumps(T.to_dict())), kept)
                work(T, limit=1500)
                self.assertTrue(T.over and not T.failed, (T.failed, T.stage))

    def test_train_sounds(self):
        for n in foley.TRAIN_SOUNDS:
            x = sfx.make(n)
            self.assertTrue(0.4 < np.abs(x).max() <= 1.0 and np.abs(x[-40:]).max() < 0.05, n)


if __name__ == "__main__":
    unittest.main()
