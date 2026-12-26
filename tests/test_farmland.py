"""The farming rules: every machine at its work, the seasons, the market, and a farm run by its hands for two years."""

import base64
import json
import math
import unittest
import zlib

import numpy as np

from procibattle import farmland, registry
from procibattle.farmland import CROPS, CUT, HAY, IDS, MACHINES, NOTHING, PLOUGHED, SEEDBED, SOWN, STRAW, STUBBLE

DT = 0.05


def rich(seed=1, *names):
    farm = farmland.Farm(seed)
    farm.coins = 100000
    for f in farm.fields:
        f.owned = True
    for n in names:
        farm.deliver(n)
    return farm


def stand(field, crop, grown=1.0):
    field.clear()
    field.soil[:], field.crop[:], field.grown[:] = SOWN, IDS.index(crop), grown
    return field


def work(farm, name, field, puller=None, seed=None, most=700.0):
    """Has a hand do a job: how long it took, or None if it wasn't finished."""
    unit = farm.find(name)
    driver = unit if unit.drives else farm.find(puller or "classic")
    if not unit.drives and unit.by != driver.id:
        farm.at = driver.id
        farm.fetch(unit)
    if seed:
        unit.seed = seed
    farm.bring(driver, field)
    farm.at = 0
    if farm.hire(driver, field) is None:
        return None
    t = 0.0
    while driver.hand is not None and t < most:
        farm.step(DT)
        t += DT
    return t if driver.hand is None else None


def drive(farm, unit, x, z, stop=1.0, most=60.0):
    """Drives by hand to a place, as somebody playing might."""
    farm.at, t = unit.id, 0.0
    while math.dist((unit.x, unit.z), (x, z)) > stop and t < most:
        off = farmland.turned(math.atan2(x - unit.x, z - unit.z) - unit.yaw)
        farm.step(DT, 0.8 if abs(off) < 0.8 else 0.35, max(-1.0, min(1.0, -2 * off)))
        t += DT
    for _ in range(60):
        farm.step(DT)
    return t < most


class TestLand(unittest.TestCase):
    def test_the_fields_and_yard_are_clear(self):
        for seed in range(6):
            land = farmland.Land(seed)
            for f in land.fields:
                for u in np.linspace(-1, 1, 9):
                    for v in np.linspace(-1, 1, 9):
                        x, z = f.world(u * f.w / 2, v * f.l / 2)
                        self.assertEqual(land.push(x, z, 1.2), (0, 0), (seed, f.name, u, v))
                way = 1 if f.x < 0 else -1
                for k in range(0, 18):                      # and you can drive in from the lane
                    x, z = f.world(way * (f.w / 2 + k), 0)
                    self.assertLess(math.hypot(*land.push(x, z, 1.6)), 1e-6, (seed, f.name, k))
            for n in range(18):
                self.assertEqual(land.push(*land.berth(n)[:2], 1.5), (0, 0), n)
            for x, z, _ in land.spots.values():
                self.assertEqual(land.push(x, z, 1.5), (0, 0))
            for z in range(-150, 170, 3):
                self.assertEqual(land.push(0, z, 2.5), (0, 0), z)
                self.assertAlmostEqual(float(land.height(0, z)), 0, 6)
            self.assertGreater(len(land.props), 120)

    def test_a_plan_of_your_own(self):
        plan = {"fields": [{"title": "The Strip", "side": "yard", "at": 80, "across": 16, "along": 60},
                           {"title": "Big Side", "side": "far", "at": 0, "across": 100, "along": 90, "price": 900,
                            "start": "wheat", "grown": 1.0},
                           {"title": "Low End", "side": "yard", "at": -76, "across": 40, "along": 60,
                            "start": "grass"}],
                "machines": ["utility", "cultivator", "planter"], "season": "autumn", "coins": 50, "herd": 3,
                "crops": ["maize", "wheat"], "weather": "dry", "pace": 15.0}
        self.assertEqual(farmland.problems(plan), [])
        farm = farmland.Farm(4, plan)
        land = farm.land
        self.assertEqual((farm.season, farm.days, farm.coins, farm.herd), ("autumn", 0, 50, 3))
        self.assertEqual([f.owned for f in farm.fields], [True, False, True])
        self.assertEqual(farm.fields[1].state(), "Wheat, ripe")
        self.assertEqual(farm.fields[2].state(), "Grass, fit to mow")
        self.assertEqual(farm.units[farm.at].name, "utility")
        self.assertEqual(farm.units[farm.units[farm.at].towing].name, "cultivator")
        self.assertEqual(farm.sows(farm.find("planter")), ["maize"])
        self.assertIn("combine", farm.offers())
        self.assertNotIn("beet_harvester", farm.offers())
        for f in farm.fields:                               # clear of everything, and with a way in
            for u in np.linspace(-1, 1, 9):
                for v in np.linspace(-1, 1, 9):
                    self.assertEqual(land.push(*f.world(u * f.w / 2, v * f.l / 2), 1.2), (0, 0), (f.title, u, v))
            way = 1 if f.x < 0 else -1
            for k in range(18):
                self.assertLess(math.hypot(*land.push(*f.world(way * (f.w / 2 + k), 0), 1.6)), 1e-6, (f.title, k))
        hour = farm.hour
        farm.step(0.1)
        self.assertAlmostEqual(farm.hour - hour, 0.1 / 15)
        farm.sell("wheat", 2.5)
        farm.sleep()
        again = farmland.Farm.from_dict(farm.to_dict())
        self.assertEqual([(f.title, f.w, f.l, f.owned) for f in again.fields],
                         [(f.title, f.w, f.l, f.owned) for f in farm.fields])
        self.assertEqual((again.days, again.pace, again.tally["sold"]), (1, 15.0, {"wheat": 2.5}))

    def test_what_is_wrong_with_a_plan(self):
        field = {"title": "A", "side": "far", "at": 0, "across": 30, "along": 40}
        for plan, words in (({"season": "monsoon"}, "season"), ({"machines": []}, "machines"),
                            ({"machines": ["plough"]}, "drive"), ({"crops": ["tea"]}, "crops"),
                            ({"crops": ["wheat"], "machines": ["classic", "planter"]}, "planter"),
                            ({"coins": -1}, "coins"), ({"fields": []}, "fields"),
                            ({"fields": [dict(field, price=5)]}, "yours"),
                            ({"fields": [field, dict(field, at=100)]}, "name of its own"),
                            ({"fields": [field, dict(field, title="B", at=50)]}, "within"),
                            ({"fields": [dict(field, side="yard")]}, "yard"),
                            ({"fields": [dict(field, at=160)]}, "edge"),
                            ({"fields": [dict(field, across=300)]}, "across"),
                            ({"fields": [dict(field, start="tarmac")]}, "start")):
            self.assertTrue(any(words in p for p in farmland.problems(plan)), (plan, farmland.problems(plan)))
        self.assertEqual(farmland.problems({}), [])

    def test_everything_on_it_can_be_built(self):
        for asset, variant in {p[:2] for p in farmland.Land(2).props}:
            self.assertIn(variant, registry.get(asset).variants, asset)

    def test_a_wall_pushes_you_out(self):
        land = farmland.Land(1)
        for x, z in ((50.0, 13.0), (16.0, 21.0), (34.0, 15.0)):
            dx, dz = land.push(x, z, 1.0)
            self.assertGreater(math.hypot(dx, dz), 0.3)
            self.assertLess(math.hypot(*land.push(x + dx * 1.001, z + dz * 1.001, 1.0)), 0.05)

    def test_dubins(self):
        rng = np.random.default_rng(4)
        for _ in range(300):
            a, b = [(*rng.uniform(-20, 20, 2), rng.uniform(-3, 3)) for _ in range(2)]
            p = farmland.dubins(a, b, 4.0)
            self.assertLess(math.dist(p[-1][:2], b[:2]), 0.05)
            self.assertLess(abs(farmland.turned(p[-1][2] - b[2])), 0.01)
            self.assertLess(max(math.dist(q[:2], r[:2]) for q, r in zip(p, p[1:])), 0.62)


class TestMachines(unittest.TestCase):
    def test_they_match_their_models(self):
        for name, m in MACHINES.items():
            meta = registry.build(m.asset, m.variant, 1).meta
            if m.kind == "tractor":
                self.assertAlmostEqual(meta["sockets"]["hitch"]["pos"][2], m.hitch, 2, name)
            elif m.kind in ("tool", "trailer"):
                self.assertAlmostEqual(meta["sockets"]["tongue"]["pos"][2], 0, 2, name)
            for crop in m.crops:
                self.assertEqual(CROPS[crop].cut, name)
        self.assertTrue({c.tool for c in CROPS.values()} | {c.cut for c in CROPS.values()} <= set(MACHINES))

    def test_driving(self):
        farm = farmland.Farm(1)
        t = farm.units[farm.at]
        farm.unhitch()
        t.x, t.z, t.yaw = 0.0, -100.0, 0.0
        for _ in range(200):
            farm.step(DT, 1.0, 0.0)
        self.assertGreater(t.z, -45)
        self.assertAlmostEqual(t.x, 0, 3)
        self.assertAlmostEqual(t.v, MACHINES["classic"].speed, 1)
        for _ in range(20):
            farm.step(DT, 1.0, 1.0)                         # hard right is toward -x, going up the lane
        self.assertLess(t.x, -0.2)
        for _ in range(100):
            farm.step(DT, -1.0, 0.0)
        self.assertLess(t.v, -1)

    def test_keeping_straight(self):
        farm = farmland.Farm(1)
        t, f = farm.units[farm.at], farm.fields[0]
        farm.unhitch()
        t.x, t.z = f.world(4, -14)
        t.yaw = f.turn + 0.25
        for _ in range(100):
            farm.step(DT, 0.6, farm.keep_straight())
        self.assertLess(abs(t.yaw - f.turn), 0.02)
        t.yaw = f.turn + 0.7
        self.assertEqual(farm.keep_straight(), 0)

    def test_a_trailer_follows_and_folds_no_further_than_it_should(self):
        farm = farmland.Farm(1)
        t = farm.units[farm.at]
        farm.fetch(farm.find("trailer"))
        t.x, t.z, t.yaw = 0.0, -100.0, 0.0
        for n in range(400):
            farm.step(DT, 1.0 if n < 300 else -1.0, 0.3 if n < 80 else -0.1)
            w = farm.units[t.towing]
            self.assertLess(math.dist((w.x, w.z), t.point(t.kind.hitch)), 1e-6)
            self.assertLessEqual(abs(farmland.turned(w.yaw - t.yaw)), 1.2501)

    def test_nothing_drives_through_a_barn(self):
        farm = farmland.Farm(1)
        t = farm.units[farm.at]
        farm.unhitch()
        t.x, t.z, t.yaw = 50.0, 0.0, 0.0
        for _ in range(200):
            farm.step(DT, 1.0, 0.0)
        self.assertLess(t.z, 13)
        self.assertIn("bump", {e[0] for e in farm.pop_events()})

    def test_hitching(self):
        farm = farmland.Farm(1)
        t = farm.units[farm.at]
        plough = farm.unhitch()
        self.assertEqual(plough.name, "plough")
        self.assertIs(farm.near(), plough)
        for _ in range(100):
            farm.step(DT, 1.0, 0.0)
        self.assertIsNone(farm.near())
        self.assertFalse(farm.hitch(plough))
        harrow = farm.find("harrow")
        t.x, t.z, t.yaw = harrow.x, harrow.z + 3.5, 0.1
        self.assertTrue(farm.hitch(farm.near()))
        self.assertEqual((t.towing, harrow.by), (harrow.id, t.id))
        self.assertTrue(farm.fetch(plough))
        self.assertEqual((t.towing, harrow.by), (plough.id, None))

    def test_buying_selling_and_hiring(self):
        farm = farmland.Farm(1)
        self.assertIsNone(farm.buy("combine"))
        c = farm.buy("combine", hired=True)
        self.assertEqual((farm.coins, c.hired), (1800 - 160, True))
        self.assertEqual(farm.worth(c), 0)
        before = farm.coins
        farm.sleep()
        self.assertEqual(farm.coins, before - 160)
        self.assertTrue(farm.give_back(c))
        self.assertFalse(farm.give_back(farm.units[farm.at]))   # the last tractor
        farm.coins = 5000
        long = next(f for f in farm.fields if f.name == "long")
        self.assertTrue(farm.buy_field(long) and long.owned and not farm.buy_field(long))
        self.assertTrue(farm.buy_cow())


class TestFields(unittest.TestCase):
    def test_from_stubble_to_a_crop(self):
        farm = rich()
        f = farm.fields[0]
        for tool, soil in (("plough", PLOUGHED), ("harrow", SEEDBED), ("drill", SOWN)):
            self.assertIsNotNone(work(farm, tool, f), tool)
            self.assertGreater((f.soil == soil).mean(), 0.995, tool)
        self.assertEqual(f.growing(), "wheat")
        farm.sleep(4)
        self.assertGreater(f.grown.min(), 0.5)
        self.assertIsNone(work(farm, "plough", f))          # it won't spoil a growing crop
        farm.sleep(1)
        self.assertGreaterEqual(f.grown.min(), 1)
        self.assertIn("ripe", f.state())

    def test_a_cultivator_does_both(self):
        farm = rich(1, "cultivator", "row_crop")
        f = farm.fields[2]
        self.assertIsNotNone(work(farm, "cultivator", f, "row_crop"))
        self.assertTrue((f.soil == SEEDBED).all())

    def test_seasons_are_kept(self):
        farm = rich(1, "planter")
        f = farm.fields[0]
        f.soil[:] = SEEDBED
        farm.day = 7                                        # autumn: too late for maize
        self.assertIsNone(work(farm, "planter", f, most=40.0))
        self.assertIn(("season", "maize"), farm.pop_events())
        self.assertFalse(f.crop.any())
        for name, c in CROPS.items():
            self.assertTrue(set(c.seasons) <= set(farmland.SEASONS), name)
            self.assertLess(c.days, 7)                      # sown on time, it's ripe before the winter

    def test_harvest_cart_and_bale(self):
        farm = rich(1, "combine", "utility", "baler", "bale_trailer")
        f = stand(farm.fields[0], "wheat")
        due = float(f.bears().sum())
        cart, comb = farm.find("utility"), farm.find("combine")
        farm.at = cart.id
        farm.fetch(farm.find("trailer"))
        farm.bring(cart, f)
        farm.bring(comb, f)
        farm.at = 0
        self.assertIsNotNone(farm.hire(comb, f))
        self.assertIsNotNone(farm.hire(cart, f))
        for _ in range(8000):
            farm.step(DT)
            if cart.hand is None and comb.hand is None:
                break
        self.assertAlmostEqual(farm.store["wheat"], due, delta=0.05)  # (a little is lost as the tank fills)
        self.assertTrue((f.soil == STUBBLE).all())
        self.assertGreater((f.lying == STRAW).mean(), 0.99)
        self.assertIsNotNone(work(farm, "baler", f))
        self.assertAlmostEqual(len(farm.bales), f.size / farmland.BALE, delta=1.5)
        n = len(farm.bales)
        self.assertIsNotNone(work(farm, "bale_trailer", f))
        self.assertEqual((farm.store["straw"], farm.bales), (n, []))

    def test_every_harvester_cuts_its_own(self):
        for name in ("combine", "maize_combine", "beet_harvester"):
            for crop in CROPS:
                if crop == "grass":
                    continue
                farm = rich(1, name)
                f = stand(farm.fields[0], crop)
                farm.find(name).kind.hold, hold = 99, farm.find(name).kind.hold
                try:
                    done = work(farm, name, f, most=300)
                finally:
                    MACHINES[name].hold = hold
                self.assertEqual(done is not None, crop in MACHINES[name].crops, (name, crop))
                self.assertEqual(farm.find(name).load > 0, done is not None)

    def test_rain_stops_the_combine(self):
        farm = rich(1, "combine")
        stand(farm.fields[0], "wheat")
        c = farm.find("combine")
        farm.day = next(d for d in range(3, 40) if farm.weather(d)[0] == "rain")
        farm.hour = farm.weather()[1] + 0.5
        farm.bring(c, farm.fields[0])
        farm.at, c.on = c.id, True
        c.yaw += -math.pi / 2 if farm.fields[0].x > 0 else math.pi / 2
        c.yaw += math.pi
        for _ in range(100):
            farm.step(DT, 1.0, 0.0)
        self.assertEqual(c.load, 0)
        self.assertIn("wet", {e[0] for e in farm.pop_events()})

    def test_hay(self):
        farm = rich(1, "mower", "tedder", "baler", "utility")
        f = stand(farm.fields[1], "grass")
        self.assertIsNotNone(work(farm, "mower", f))
        self.assertGreater((f.lying == CUT).mean(), 0.99)
        self.assertIsNotNone(work(farm, "tedder", f))
        self.assertIsNone(work(farm, "baler", f))           # still damp, so no hand will start on it
        t = farm.find("classic")
        farm.at, t.on = t.id, True
        t.x, t.z = f.x, f.z
        for _ in range(40):
            farm.step(DT, 1.0, 0.0)
        self.assertIn("damp", {e[0] for e in farm.pop_events()})
        farm.sleep()
        self.assertFalse((f.lying == CUT).any())
        self.assertGreater((f.lying == HAY).mean(), 0.6)
        self.assertIsNotNone(work(farm, "baler", f))
        self.assertTrue(farm.bales and all(b[0] == "hay" for b in farm.bales))
        self.assertEqual(int((f.lying != NOTHING).sum()), 0)
        self.assertEqual(f.growing(), "grass")              # and it grows again

    def test_fertiliser_and_waiting_too_long(self):
        farm = rich(1, "fertiliser")
        f = stand(farm.fields[0], "wheat", 0.1)
        plain = CROPS["wheat"].crop * f.size
        self.assertIsNotNone(work(farm, "fertiliser", f))
        f.grown[:] = 1.0
        self.assertAlmostEqual(float(f.bears().sum()), plain * 1.33, delta=plain * 0.02)
        self.assertIsNone(work(farm, "fertiliser", f))      # once is enough
        f.grown[:] = 1 + (CROPS["wheat"].hold + 2) / CROPS["wheat"].days
        self.assertAlmostEqual(float(f.bears().sum()), plain * 1.33 * 0.64, delta=plain * 0.02)

    def test_other_peoples_fields(self):
        farm = farmland.Farm(1)
        f = next(f for f in farm.fields if not f.owned)
        t = farm.units[farm.at]
        self.assertIsNone(farm.hire(t, f))
        t.x, t.z = f.x, f.z
        t.on = True
        for _ in range(60):
            farm.step(DT, 1.0, 0.0)
        self.assertFalse((f.soil == PLOUGHED).any())
        self.assertIn(("not yours", f), farm.pop_events())


class TestMarket(unittest.TestCase):
    def test_prices_drift_and_a_glut_lowers_them(self):
        farm = rich()
        for what in (*[c for c in CROPS if c != "grass"], "hay", "straw"):
            seen = []
            for farm.day in range(40):
                seen.append(farm.price(what))
            base = CROPS[what].price if what in CROPS else farmland.BALES[what]
            self.assertTrue(base * 0.7 < min(seen) < max(seen) < base * 1.3)
            self.assertGreater(max(seen) / min(seen), 1.15)
        farm.orders = []
        before = farm.price("beet")
        farm.sell("beet", 20)
        self.assertLess(farm.price("beet"), before * 0.85)
        farm.sleep(12)
        self.assertLess(farm.flood.get("beet", 0), 1)

    def test_an_order_pays_better(self):
        farm = rich()
        farm.orders = [dict(what="wheat", n=5, got=0.0, by=9, who="the mill", why="", price=200, thanks=100)]
        price = farm.price("wheat")
        self.assertAlmostEqual(farm.sell("wheat", 3), 600)
        self.assertAlmostEqual(farm.sell("wheat", 3), 400 + 100 + price)
        self.assertEqual((farm.orders, farm.tally["orders"]), ([], 1))
        farm.orders = [dict(what="wheat", n=5, got=0.0, by=0, who="the mill", why="", price=200, thanks=100)]
        farm.pop_events()
        farm.sleep()
        self.assertIn("late", {e[0] for e in farm.pop_events()})

    def test_tipping_by_hand(self):
        farm = rich()
        t, w = farm.units[farm.at], farm.find("trailer")
        farm.fetch(w)
        w.load, w.crop = 4.0, "wheat"
        self.assertTrue(farm.bring(t, "merchant"))
        self.assertEqual(farm.spot(*w.point(-3)), "merchant")
        coins = farm.coins
        for _ in range(30):
            farm.step(DT)
        self.assertEqual(w.load, 4.0)                       # not until you say
        t.on = True
        for _ in range(80):
            farm.step(DT)
        self.assertEqual((w.load, t.on), (0, False))
        self.assertGreater(farm.coins, coins + 300)
        tipped = [e for e in farm.pop_events() if e[0] == "tipped"]
        self.assertEqual(tipped[0][2:4], ("merchant", "wheat"))
        self.assertAlmostEqual(tipped[0][4], farm.coins - coins, 3)

    def test_cows_eat_hay(self):
        farm = rich()
        farm.herd, farm.store["hay"] = 4, 3
        coins = farm.coins
        farm.sleep()
        fed = farm.coins - coins
        self.assertEqual(farm.store["hay"], 1)
        farm.sleep()
        self.assertLess(farm.coins - coins - fed, fed)      # half fed

    def test_never_stuck(self):
        """With nothing in the bank there's still a crop to sow, and a combine to cut it with."""
        farm = farmland.Farm(3)
        farm.coins, f = -farmland.CREDIT, farm.fields[0]
        f.soil[:] = farmland.SEEDBED
        for seed, sown in (("rape", False), ("wheat", True)):
            drill = farm.find("drill")
            drill.seed, farm.day, farm.hour = seed, 0, 8.0
            t = farm.units[farm.at]
            farm.coins += 10
            self.assertTrue(farm.fetch(drill))
            t.x, t.z, t.yaw = f.x, f.z - 12, 0.0
            t.on = True
            for _ in range(200):
                farm.step(DT, 0.8, 0.0)
            self.assertEqual(bool((f.soil == farmland.SOWN).any()), sown, seed)
            farm.unhitch(t)
        self.assertIsNone(farm.buy("mower"))
        self.assertIsNotNone(farm.buy("combine", hired=True))

    def test_weather(self):
        farm = farmland.Farm(3)
        kinds = [farm.weather(d)[0] for d in range(240)]
        self.assertTrue(all(kinds.count(k) > 8 for k in ("clear", "cloud", "rain", "snow")))
        self.assertTrue(all(farmland.season(d) == "winter" for d in range(240) if kinds[d] == "snow"))

    def test_kept(self):
        farm = rich(4, "combine")
        stand(farm.fields[0], "rape", 0.4)
        farm.bales = [["hay", 1.0, 2.0, 0.1]]
        farm.sleep()
        d = json.loads(json.dumps(farm.to_dict()))
        self.assertLess(len(json.dumps(d)), 60000)
        back = farmland.Farm.from_dict(d)
        self.assertEqual(json.loads(json.dumps(back.to_dict())), d)
        self.assertEqual(back.fields[0].state(), farm.fields[0].state())
        coins = back.coins
        back.step(DT)
        self.assertEqual((back.coins, back.pop_events()), (coins, []))


class TogetherTest(unittest.TestCase):
    def test_coming_and_going(self):
        farm = farmland.Farm(3)
        first = farm.units[farm.at]
        u = farm.visit("ann")
        self.assertTrue(u.guest and u.drives and u is not first)        # there's one tractor: she's brought her own
        self.assertIs(farm.visit("ann"), u)
        spare = farm.deliver("utility")
        self.assertIs(farm.visit("ben"), spare)
        self.assertFalse(farm.take("ben", u))
        self.assertFalse(farm.take("ben", first))
        self.assertFalse(farm.give_back(spare))                         # he's in it
        self.assertFalse(farm.give_back(u))
        plough = farm.units[first.towing]
        farm.coins = 1000
        self.assertFalse(farm.fetch(plough, u))                         # nor is a plough taken from behind anybody
        farm.unhitch(first)
        self.assertTrue(farm.fetch(plough, u))
        kept = farm.to_dict()
        self.assertNotIn(u.id, [q["id"] for q in kept["units"]])
        again = farmland.Farm.from_dict(json.loads(json.dumps(kept)))
        self.assertIsNone(again.units[plough.id].by)
        self.assertIn(u.id, farmland.Farm.from_dict(farm.to_dict(True)).units)
        farm.leave("ann")
        farm.leave("ben")
        self.assertNotIn(u.id, farm.units)
        self.assertIsNone(plough.by)
        self.assertIn(spare.id, farm.units)
        self.assertEqual(farm.driven, {farm.at})

    def test_two_at_once_and_a_copy_of_it(self):
        """A visitor ploughs where they say they've driven, and a farm somewhere else is told of it."""
        farm = rich(2)
        far = farmland.Farm.from_dict(json.loads(json.dumps(farm.to_dict(True))))
        farm.marks = []
        plough = next(u for u in farm.units.values() if u.name == "plough")
        farm.unhitch(farm.units[plough.by])
        u = farm.visit("ann")
        self.assertTrue(farm.fetch(plough, u))
        f = farm.fields[0]
        x, z = f.world(0, -f.l / 2 - 4)
        u.x, u.z, u.yaw, u.on = x, z, f.turn, True
        for k in range(400):
            a = k * 0.12
            if k % 2 == 0:                                              # (she's heard from every other moment)
                farm.lead("ann", x + math.sin(f.turn) * a, z + math.cos(f.turn) * a, f.turn, 2.4, 0.0)
            farm.step(DT)
            if k % 7 == 0:
                far.change(json.loads(json.dumps(farm.changes())))
        far.change(farm.changes())
        done = (f.soil == PLOUGHED).sum()
        self.assertGreater(done, 30 * MACHINES["plough"].width * 0.7)
        self.assertLess(done, 48 * MACHINES["plough"].width * 1.6)
        for a, b in zip(farm.fields, far.fields):
            for g, _ in farmland.Field.GRIDS:
                np.testing.assert_allclose(getattr(a, g), getattr(b, g), rtol=1e-5, err_msg=f"{a.name} {g}")
        for bad in ([[], {"moon": ""}], [[], {f.name: "AAAA"}], [["x"], {}], 7, [[], {f.name: farm.changes()}]):
            with self.assertRaises((ValueError, KeyError, TypeError, zlib.error)):
                far.change(bad)
        kept = far.fields[0].to_dict()
        n = far.fields[0].size
        for g, raw in (("crop", b"\xc8" * n), ("soil", b"\x01" * (n + 1)), ("soil", bytes(10 ** 7)), ("lying", b"")):
            with self.assertRaises(ValueError):
                far.fields[0].restore(dict(kept, **{g: base64.b64encode(zlib.compress(raw)).decode()}))
        self.assertEqual(far.fields[0].to_dict(), kept)

    def test_the_day_goes_on(self):
        farm = farmland.Farm(4)
        farm.visit("ann")
        farm.lead("ann", 1.0, 1.0, 0.0, 0.0, 0.0)
        farm.marks = []
        farm.sleep()
        self.assertEqual(farm.days, 1)
        self.assertTrue(farm.changes()[0])


class TestYears(unittest.TestCase):
    """A careful farmer with hired hands, buying as they can: does it pay, and does anything ever get stuck?"""

    def run_farm(self, seed, days):
        farm = farmland.Farm(seed)
        worth = []

        def harvest(f, crop):
            name = CROPS[crop].cut
            hired = farm.find(name) or farm.buy(name, hired=True)
            if hired is None:
                return
            comb, cart = hired, farm.find("classic")
            farm.at = cart.id
            self.assertTrue(farm.find("trailer").by == cart.id or farm.fetch(farm.find("trailer")))
            farm.bring(cart, f)
            farm.bring(comb, f)
            farm.at = 0
            farm.hire(comb, f)
            farm.hire(cart, f)
            while (comb.hand or cart.hand) and farm.hour < 21:
                farm.step(DT)
            farm.dismiss(comb)
            farm.dismiss(cart)
            farm.at = cart.id
            if hired.hired and hired.load <= 0:
                farm.give_back(hired)

        while farm.day < days:
            for f in [f for f in farm.fields if f.owned]:
                crop = f.growing()
                if crop == "grass":
                    continue
                if crop:
                    if f.can("reap").mean() > 0.25 and not farm.falling():
                        harvest(f, crop)
                    continue
                if farm.season == "winter" or farm.hour > 17:
                    continue
                for tool in ("plough", "harrow", "drill"):
                    if tool == "drill":
                        farm.find("drill").seed = "wheat" if farm.season in ("spring", "autumn") else "rape"
                    if f.can(MACHINES[tool].job).mean() > 0.5 and farm.hour < 18:
                        self.assertIsNotNone(work(farm, tool, f), (tool, f.name, farm.date()))
                farm.at = farm.find("classic").id
            for what in list(farm.store):
                farm.collect(what)
            for name in ("long", "miller"):
                f = next(f for f in farm.fields if f.name == name)
                if not f.owned and farm.coins > f.price + 900:
                    farm.buy_field(f)
            self.assertGreater(farm.coins, -farmland.CREDIT, farm.date())
            self.assertTrue(farm.advice()[0])
            worth.append(round(farm.coins + sum(f.price for f in farm.fields if f.owned)))
            farm.at = farm.find("classic").id
            farm.sleep()
        return farm, worth

    def test_two_years(self):
        for seed in (1, 5):
            farm, worth = self.run_farm(seed, 24)
            self.assertGreater(worth[11], 1700, worth)
            self.assertGreater(worth[-1], 3800, worth)
            self.assertLess(worth[-1], 30000, worth)


if __name__ == "__main__":
    unittest.main()
