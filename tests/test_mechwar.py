"""Mechs at war: the ground they fight over, how they move, shoot and break, every kind of job, and the company."""

import math
import random
import unittest

import numpy as np

from procibattle import icons, mechfield, mechframe, mechwar as W, registry
from procibattle.kits import mechs

DT = 1 / 30


def job(kind="raid", rank=1, theme="moor", seed=3, **more):
    j = W.Company(seed)._job(kind, theme, rank, random.Random(seed))
    j.update(more)
    return j


def quiet(chassis="raptor", kind="shakedown", **fit):
    """A battle with nobody in it but you."""
    b = W.Battle(job(kind), W.new_mech(chassis, **fit))
    b.units[:] = [b.mech]
    b.goals, b.plot = [], iter(lambda: None, 0)
    return b


def play(b, limit=600):
    a, seen = W.Autopilot(b), []
    while not b.over and b.t < limit:
        b.step(DT, **a.drive(DT))
        seen += b.pop_events()
    return seen


class FieldTests(unittest.TestCase):
    def test_every_country_and_job_can_be_crossed(self):
        for theme in mechfield.THEMES:
            for kind in mechfield.LAYOUTS:
                with self.subTest(theme=theme, kind=kind):
                    f = mechfield.Field(theme, kind, 5)
                    s = f.site("start")[0]
                    for q in f.sites[1:]:
                        self.assertTrue(f.path((s.x, s.z), (q.x, q.z - q.r * 0.75), 3.0, strict=True))
                    self.assertGreater(len(f.trees), 30)
                    self.assertGreater(len(f.rocks), 8)

    def test_what_stands_there_is_as_big_as_its_model(self):
        for name, (asset, variant, (x0, x1, z0, z1), h, _) in mechfield.PLANS.items():
            if name == "mast":                                  # its stays are thin air
                continue
            lo, hi = registry.build(asset, variant, 0).world_mesh().bounds()
            for got, want in ((x0, lo[0]), (x1, hi[0]), (z0, lo[2]), (z1, hi[2])):
                self.assertLess(abs(got - want), 1.7, (name, got, want))
            self.assertLess(h, hi[1] + 0.6, name)
        for look in mechfield.THEMES.values():
            for row in look["trees"] + look["rocks"]:
                self.assertIn(row[1], registry.get(row[0]).variants)

    def test_a_person_gets_through_a_gate_and_a_mech_does_not(self):
        f = mechfield.Field("moor", "recover", 2)
        for y in f.site("yard"):
            a, b = (y.x, y.z - 30), (y.x, y.z - 2.5)
            self.assertIsNotNone(f.path(a, b, 0.6, strict=True))
            self.assertIsNone(f.path(a, b, 3.0, strict=True))
            x, z = f.push(y.x, y.z - y.half, 0.55)              # in the gateway
            self.assertLess(math.hypot(x - y.x, z - y.z + y.half), 0.01)
            was = y.x, y.z - y.half - 4
            for k in range(200):                                # a mech leaning on it stays outside
                was = f.push(was[0], was[1] + 0.2, 2.6, was=was)
            self.assertLess(was[1], y.z - y.half)

    def test_lines_of_sight(self):
        f = mechfield.Field("moor", "raid", 1)
        b = next(b for b in f.boxes if b.name == "bunker")
        y = b.y + 3
        a, c = (b.x - 20, y, b.z), (b.x + 20, y, b.z)
        self.assertFalse(f.sees(a, c))
        far, what = f.ray(a, (1, 0, 0), 40)
        self.assertIs(what, b)
        self.assertAlmostEqual(far, 20 - b.hx, delta=0.01)
        f.wreck(b)
        self.assertIsNot(f.ray(a, (1, 0, 0), 40)[1], b)
        far, what = f.ray((b.x, b.y + 50, b.z), (0, -1, 0))
        self.assertEqual(what, "ground")
        self.assertAlmostEqual(far, 50, delta=0.1)

    def test_height_agrees_with_the_landscape(self):
        f = mechfield.Field("fell", "hunt", 4)
        rng = random.Random(1)
        for _ in range(50):
            x, z = rng.uniform(-200, 200), rng.uniform(-200, 200)
            self.assertAlmostEqual(f.ground(x, z), float(f.land.height_at(x, z)), places=4)


class MachineTests(unittest.TestCase):
    def test_every_fit_is_something_the_kit_can_show(self):
        for name, c in W.CHASSIS.items():
            with self.subTest(name=name):
                self.assertGreaterEqual(W.room(W.new_mech(name)), 0)
                m = registry.build("mech/walker", name, 0, right=c["right"], left=c["left"], back=c["back"]) \
                    if not c.get("fixed") else registry.build("mech/walker", name, 0)
                hi = m.world_mesh().bounds()[1]
                self.assertLess(abs(hi[1] - c["h"]), 1.2)
                if name in W.STRIDE and m.meta["rig"]["legs"]:
                    self.assertAlmostEqual(m.meta["rig"]["stride"], W.STRIDE[name], delta=0.06)
        for w in W.WEAPONS:
            self.assertTrue(w == "none" or w in mechs.ARMS, w)
        for w in W.BACKS:
            self.assertTrue(w == "beam" or w in mechs.BACKS, w)
        for s in W.SUITS:
            self.assertIn(s, registry.get("armour/suit").variants)

    def test_walks_the_way_it_is_told(self):
        b = quiet()
        u = b.you
        for yaw, move, want in ((0.0, (0, 1), (0, 1)), (0.0, (1, 0), (-1, 0)), (math.pi / 2, (0, 1), (1, 0)),
                                (0.0, (0, -1), (0, -1))):
            u.x, u.z, u.yaw, u.v = b.field.site("start")[0].x, b.field.site("start")[0].z, yaw, 0.0
            x, z = u.x, u.z
            for _ in range(45):
                b.step(DT, move=move, look=(yaw, 0.0))
            d = math.hypot(u.x - x, u.z - z)
            self.assertGreater(d, 3.0)
            self.assertGreater(((u.x - x) * want[0] + (u.z - z) * want[1]) / d, 0.8)
            self.assertLess(abs(W._turn(u.face - yaw)), 0.1)    # whatever the legs do, it faces where you look

    def test_heat_shuts_it_down_and_coolant_saves_it(self):
        b = quiet("assault", right="beam", left="beam")
        u, events = b.you, []
        for _ in range(900):
            b.step(DT, fire=(True, True, False))
            events += b.pop_events()
            if u.shut:
                break
        self.assertIn("shut", [e[0] for e in events])
        self.assertTrue(u.helpless)
        self.assertFalse(b.fire(u, "right", (0, 0, 0)))
        b.step(DT, flush=True)
        for _ in range(30):
            b.step(DT)
        self.assertEqual(u.shut, 0.0)
        self.assertEqual(b.flushes, 2)
        self.assertLess(u.heat, 60)

    def test_parts_come_off_one_by_one(self):
        b = quiet()
        u = b.you
        side = math.cos(u.face)
        self.assertEqual(u.part_at(u.x, u.y + 1, u.z), "legs")
        self.assertEqual(u.part_at(u.x + 1.8 * side, u.y + 7, u.z - 1.8 * math.sin(u.face)), "left")
        self.assertEqual(u.part_at(u.x, u.y + 7, u.z), "torso")
        b.hurt(u, 999, "right")
        self.assertNotIn("right", u.guns)
        was = u.hp["torso"]
        b.hurt(u, 10, "right")                                  # nothing there: the rest takes it
        self.assertLess(u.hp["torso"], was)
        fast = u.top_speed
        b.hurt(u, 999, "legs")
        self.assertLess(u.top_speed, fast * 0.4)
        b.hurt(u, 9999, "torso")
        self.assertTrue(u.dead)
        self.assertIs(b.you, b.pilot)                           # thrown clear
        self.assertFalse(b.over)
        b.hurt(b.pilot, 9999)
        self.assertTrue(b.over)
        self.assertFalse(b.won)

    def test_a_shield_takes_what_comes_from_in_front(self):
        b = quiet("strider", left="shield")
        u = b.you
        b.step(DT, fire=(False, True, False))
        self.assertTrue(u.guarding)
        f = W.ahead(u.face)
        was = dict(u.hp)
        b.hurt(u, 40, "torso", (-f[0], 0, -f[2]))
        self.assertEqual(u.hp, was)
        b.hurt(u, 40, "torso", f)
        self.assertLess(u.hp["torso"], was["torso"] - 40)       # and more from behind

    def test_every_weapon_does_something(self):
        for slot, names in (("right", [w for w in W.WEAPONS if w not in ("none", "shield")]),
                            ("back", ["pods", "cannon"])):
            for name in names:
                with self.subTest(slot=slot, name=name):
                    b = quiet("bombard", **{"right": "none", "left": "none", "back": "none", slot: name})
                    u = b.you
                    reach = 7.5 if "reach" in W.WEAPONS.get(name, {}) else 60.0
                    f = W.ahead(u.yaw)
                    t = b.add("target", "target", u.x + f[0] * reach, u.z + f[2] * reach)
                    for _ in range(int(9 / DT)):
                        m, e = t.middle(), u.eye()
                        yaw = math.atan2(m[0] - e[0], m[2] - e[2])
                        pitch = math.atan2(m[1] - e[1], math.hypot(m[0] - e[0], m[2] - e[2]))
                        b.step(DT, look=(yaw, pitch), fire=(slot == "right", False, slot == "back"))
                        if t.dead:
                            break
                    self.assertTrue(t.dead)

    def test_a_stick_for_the_legs_and_one_for_the_body(self):
        b = quiet()
        u, yaw, at = b.mech, b.mech.yaw, (b.mech.x, b.mech.z)
        look = yaw - 0.8                                        # looking to the right
        for _ in range(60):
            b.step(DT, move=(0.0, 1.0), look=(look, 0.0), legs=0.0)
        self.assertAlmostEqual(u.yaw, yaw, 6)                   # its legs go straight on
        self.assertAlmostEqual(W._turn(u.face - look), 0.0, 1)
        went = u.x - at[0], u.z - at[1]
        self.assertGreater(went[0] * math.sin(yaw) + went[1] * math.cos(yaw), 5.0)
        for _ in range(12):
            b.step(DT, look=(look, 0.0), legs=1.0)              # all of it, to the right
            look += b.swung
        self.assertAlmostEqual(W._turn(u.yaw - yaw), -12 * DT * u.spec["turn"], 3)
        self.assertAlmostEqual(W._turn(u.look - u.yaw), -0.8, 3)
        for _ in range(40):
            b.step(DT, look=(look, 0.0), legs=0.0)
        yaw, at = u.yaw, (u.x, u.z)
        for _ in range(30):
            b.step(DT, move=(1.0, 0.0), look=(look, 0.0), legs=0.0)
        right = -math.cos(yaw) * (u.x - at[0]) + math.sin(yaw) * (u.z - at[1])
        self.assertGreater(right, 1.0)
        self.assertAlmostEqual(u.yaw, yaw, 6)
        for _ in range(30):                                     # no further round than it goes
            b.step(DT, look=(look - 9.0 * DT, 0.0), legs=0.0)
            look += b.swung - 9.0 * DT
        self.assertAlmostEqual(W._turn(u.look - u.yaw), -2.0, 2)

    def test_marking_them_one_after_another(self):
        b = quiet()
        u = b.mech
        self.assertIsNone(b.mark_next())
        some = [b.add("mech", "raptor", u.x + math.sin(u.yaw + a) * 30, u.z + math.cos(u.yaw + a) * 30, 0.0, 1)
                for a in (0.5, 0.1, -0.6)]
        seen = [q for q in some if b.field.sees(u.eye(), q.middle())]
        got = [b.mark_next() for _ in range(len(seen) + 1)]
        self.assertGreater(len(seen), 1)
        self.assertEqual({q.id for q in got}, {q.id for q in seen})
        self.assertIs(got[-1], got[0])

    def test_jets_lift_and_land_it(self):
        b = quiet()
        u, top, seen = b.you, 0.0, []
        for k in range(200):
            b.step(DT, jump=k < 60)
            top = max(top, u.up)
            seen += [e[0] for e in b.pop_events()]
        self.assertGreater(top, 6)
        self.assertEqual(u.up, 0.0)
        self.assertIn("land", seen)
        b = quiet("assault")
        for _ in range(30):
            b.step(DT, jump=True)
        self.assertEqual(b.you.up, 0.0)

    def test_out_and_in_again(self):
        b = quiet()
        while b.pilot is None:
            b.step(DT, use=True)
        self.assertIs(b.you, b.pilot)
        b.step(DT, use=True)                                    # still held: not straight back in
        self.assertIs(b.you, b.pilot)
        b.step(DT)
        self.assertEqual(b.hand()[0], "in")
        for _ in range(60):
            b.step(DT, use=b.you is b.pilot)
        self.assertIs(b.you, b.mech)
        self.assertEqual(b.units, [b.mech])

    def test_taking_one_of_theirs(self):
        b = quiet()
        while b.pilot is None:
            b.step(DT, use=True)
        b.step(DT)
        p = b.pilot
        foe = b.add("mech", "striker", p.x + 4, p.z, fit=W.new_mech("striker", "red"))
        foe.mind = None
        p.x, p.z = foe.x + foe.r + 1, foe.z
        self.assertIsNot(b.near_mech(), foe)                    # not while it's on its feet
        foe.shut = 60.0
        self.assertEqual(b.hand()[0], "take")
        for _ in range(90):
            b.step(DT, use=b.you is p)
        self.assertIs(b.you, foe)
        self.assertEqual(foe.side, 0)
        co = W.Company()
        b.finish(True, "")
        co.settle(b)
        self.assertEqual([m["chassis"] for m in co.garage], ["raptor", "striker"])

    def test_running_dry_brings_a_crate(self):
        b = quiet(right="rifle", left="none")
        g = b.you.guns["right"]
        g.ammo = 0
        for _ in range(int(5 / DT)):
            b.step(DT)
        i, = b.items
        self.assertEqual(i["kind"], "ammo")
        b.you.x, b.you.z = i["x"], i["z"]
        b.step(DT)
        self.assertGreater(g.ammo, 50)


class JobTests(unittest.TestCase):
    def test_every_kind_can_be_won(self):
        for kind in W.KINDS:
            with self.subTest(kind=kind):
                won = 0
                for seed in range(3):
                    b = W.Battle(job(kind, 1, "moor", seed), W.new_mech("strider"), level="easy")
                    seen = {e[0] for e in play(b)}
                    self.assertTrue(b.over, seed)
                    won += b.won
                    self.assertTrue({"shot", "hit", "down", "goals"} <= seen)
                self.assertGreaterEqual(won, 2)

    def test_going_in_on_foot(self):
        b = W.Battle(job("breach", 1), W.new_mech("strider"), level="easy")
        core = b.shell
        b.hurt_box(core, 9999, b.you)
        self.assertFalse(core.down)                             # the field holds
        seen = [e[0] for e in play(b)]
        self.assertGreaterEqual(seen.count("out"), 2)
        self.assertIn("open", seen)
        self.assertTrue(core.down)

    def test_the_same_twice(self):
        def run():
            b = W.Battle(job("raid", 3, "canyon", 8), W.new_mech("striker"))
            a = W.Autopilot(b)
            for _ in range(900):
                b.step(DT, **a.drive(DT))
            return [(u.name, u.x, u.z, dict(u.hp)) for u in b.units]
        self.assertEqual(run(), run())

    def test_losing(self):
        b = W.Battle(job("hold", 1))
        b.t = 1.0
        b.hurt_box(b.beacon, 9999)
        b.step(DT)
        self.assertEqual((b.over, b.won), (True, False))
        b = W.Battle(job("convoy", 1))
        for u in b.lorries:
            b.hurt(u, 9999)
        b.step(DT)
        self.assertEqual((b.over, b.won), (True, False))

    def test_a_wing_fights_for_you(self):
        co = W.Company(2)
        self.assertTrue(co.hire("Juniper Vail"))
        b = co.battle(job("raid", 1))
        self.assertEqual((b.wing.side, b.wing.title), (0, "Juniper Vail"))
        play(b)
        self.assertTrue(b.over)
        report = co.settle(b)
        self.assertGreater(report["fee"], 0)
        self.assertIsNone(co.hired)


class CompanyTests(unittest.TestCase):
    def test_offers_and_rank(self):
        co = W.Company(1)
        self.assertEqual([j["kind"] for j in co.offers()], ["shakedown"])
        self.assertEqual(co.offers(), co.offers())
        co.wins = 1
        for renown in range(0, 50, 5):
            co.renown = renown
            jobs = co.offers()
            self.assertEqual(len(jobs), 3)
            self.assertEqual(len({j["kind"] for j in jobs}), 3)
            self.assertTrue(all(j["theme"] in co.lands() for j in jobs))
        self.assertTrue(jobs[2]["final"])
        self.assertEqual(set(co.lands()), set(mechfield.THEMES))

    def test_the_bays(self):
        co = W.Company(1)
        co.money, co.renown = 60000, 40
        self.assertTrue(co.buy("bombard", "sand"))
        self.assertEqual(co.can_fit("back", "beam"), "not for sale")
        self.assertFalse(co.buy("spider"))
        money = co.money
        self.assertTrue(co.fit("right", "beam"))
        self.assertEqual(co.money, money - W.WEAPONS["beam"]["price"])
        self.assertEqual(co.store, {"arm:cannon": 1})
        money = co.money
        self.assertTrue(co.fit("right", "cannon"))              # there's one in the store
        self.assertEqual((co.money, co.store), (money, {"arm:beam": 1}))
        while co.tune("plate", 1):
            pass
        self.assertGreaterEqual(W.room(co.mech), 0)
        co.mech["wear"]["torso"] = 1.0
        self.assertFalse(co.fit_to_go())
        cost, money = co.repair_cost(), co.money
        co.mend()
        self.assertEqual(co.money, money - cost)
        self.assertTrue(co.fit_to_go())
        self.assertTrue(co.sell(0))
        self.assertFalse(co.sell(0))                            # never the last one

    def test_too_heavy(self):
        co = W.Company(1)
        co.money = 90000
        self.assertEqual(co.can_fit("back", "cannon"), "too heavy")
        self.assertFalse(co.fit("back", "cannon"))

    def test_settling_and_saving(self):
        import json
        co = W.Company(4)
        b = co.battle(co.offers()[0], "easy")
        play(b)
        self.assertTrue(b.won)
        report = co.settle(b)
        self.assertTrue(report["won"])
        self.assertIn(report["stars"], (1, 2, 3))
        self.assertEqual(co.money, 2500 + report["pay"] + report["bounty"])
        again = W.Company.from_dict(json.loads(json.dumps(co.to_dict())))
        self.assertEqual(again.to_dict(), co.to_dict())
        self.assertEqual(again.offers(), co.offers())

    def test_a_poor_company_can_still_mend(self):
        co = W.Company(1)
        co.money = 0
        co.mech["wear"] = dict(torso=1.0, right=1.0, left=1.0, legs=1.0)
        co.mend()
        self.assertTrue(co.fit_to_go())
        self.assertLess(co.money, 0)


class PoseTests(unittest.TestCase):
    def test_fitting_changes_the_model(self):
        def names(**kw):
            m = registry.build("mech/walker", "assault", 0, **kw)
            m = m.world_mesh()
            return len(m.tris), round(float(np.abs(m.bounds()).sum()), 3), \
                round(float(np.sum([t[0] for t in m.tris])), 2)
        shapes = {names(right=w) for w in mechs.ARMS}
        self.assertEqual(len(shapes), len(mechs.ARMS))
        self.assertGreater(names(back="pods")[0], names(back="none")[0])

    def test_stand(self):
        for name in W.CHASSIS:
            with self.subTest(name=name):
                m = registry.build("mech/walker", name, 0)
                tall = m.world_mesh().bounds()[1][1]
                for kw in (dict(), dict(phase=0.3, stride=1.0), dict(phase=0.3, stride=-0.6), dict(crouch=1.0),
                           dict(aim=(1, 1, 1), pitch=0.5, twist=1.0)):
                    mechframe.stand(m, **kw)
                    v = np.asarray(m.world_mesh().bounds())
                    self.assertTrue(np.isfinite(v).all())
                    self.assertGreater(v[0][1], -0.35, kw)      # feet on the ground
                    self.assertLess(v[1][1], tall * 1.45)
                mechframe.stand(m, crouch=1.0)
                if name not in ("crawler",):
                    self.assertLess(m.world_mesh().bounds()[1][1], tall)
                mechframe.stand(m, ground=lambda x, z: 0.5)
                if m.meta["rig"]["legs"]:                       # treads tilt with the whole machine instead
                    self.assertGreater(m.world_mesh().bounds()[0][1], 0.1)

    def test_icons_exist_for_the_game(self):
        for name in ("attack", "defence", "armour", "boss", "home", "gold"):
            self.assertIn(name, icons.ICONS)


if __name__ == "__main__":
    unittest.main()
