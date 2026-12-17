import json
import unittest

import numpy as np

from procibattle import platformer as P

DT = P.DT


def world(rows):
    """A small level from ascii rows (S marks the start, G the goal)."""
    ents = []
    grid = []
    for r, row in enumerate(rows):
        line = []
        for c, ch in enumerate(row):
            if ch in "SG":
                ents.append({"kind": "start" if ch == "S" else "goal", "x": c + 0.5, "y": float(r + 1)})
                ch = "."
            line.append(ch)
        grid.append(line)
    return P.Level("meadow", 0, grid, ents)


def run(lv, body, ticks, move=0, jump=False, climb=0, platforms_at=None):
    evs = []
    for k in range(ticks):
        plats = platforms_at(k * DT) if platforms_at else ()
        evs += body.step(DT, lv, move, jump, climb, plats)
    return evs


FLAT = ["." * 30] * 10 + ["#" * 30] * 3


class BodyTest(unittest.TestCase):
    def test_stands_and_runs(self):
        lv = world(FLAT)
        b = P.Body(5.5, 10.0)
        run(lv, b, 10)
        self.assertTrue(b.on_ground)
        self.assertAlmostEqual(b.y, 10.0, places=3)
        run(lv, b, 60, move=1)
        self.assertAlmostEqual(b.vx, P.PHYS["run"], places=3)
        self.assertGreater(b.x, 10)

    def test_jump_height_and_short_hop(self):
        lv = world(FLAT)
        b = P.Body(5.5, 10.0)
        run(lv, b, 2)
        top = 10.0
        ev = []
        for _ in range(90):
            ev += b.step(DT, lv, 0, True)
            top = min(top, b.y)
        self.assertIn(("jump",), ev)
        self.assertTrue(3.0 < 10.0 - top < 3.6, 10.0 - top)
        self.assertTrue(b.on_ground)
        b2 = P.Body(5.5, 10.0)
        run(lv, b2, 2)
        top2 = 10.0
        for k in range(90):
            b2.step(DT, lv, 0, k < 6)
            top2 = min(top2, b2.y)
        self.assertLess(10.0 - top2, 10.0 - top - 0.8)        # let go early: a smaller hop

    def test_walls_stop_it(self):
        lv = world(["." * 20] * 8 + ["......#............."] * 2 + ["#" * 20] * 2)
        b = P.Body(3.5, 10.0)
        run(lv, b, 120, move=1)
        self.assertLess(b.x + b.w / 2, 6.0 + 1e-3)
        self.assertEqual(b.vx, 0.0)

    def test_head_bump_opens_blocks(self):
        lv = world(["." * 12] * 6 + ["....$B......"] + ["." * 12] * 3 + ["#" * 12] * 2)
        lv.blocks[(4, 6)] = "heart"
        b = P.Body(4.5, 10.0)
        ev = run(lv, b, 40, jump=True)
        bumps = [e for e in ev if e[0] == "bump"]
        self.assertEqual(bumps[0][1:], (4, 6))
        self.assertEqual(lv.hit_block(4, 6), ("heart", (4, 6)))
        self.assertEqual(lv.tile(4, 6), "U")
        self.assertIsNone(lv.hit_block(4, 6))
        self.assertEqual(lv.hit_block(5, 6), ("break", (5, 6)))
        self.assertEqual(lv.tile(5, 6), ".")

    def test_one_way_ledge(self):
        lv = world(["." * 12] * 7 + ["...====....."] + ["." * 12] * 2 + ["#" * 12] * 2)
        b = P.Body(4.5, 10.0)
        run(lv, b, 70, jump=True)                    # up through it, and lands on it
        self.assertTrue(b.on_ground)
        self.assertAlmostEqual(b.y, 7.0, places=3)

    def test_ladder(self):
        rows = ["." * 12] * 4 + ["####H......."] + ["....H......."] * 5 + ["#" * 12] * 2
        lv = world(rows)
        b = P.Body(4.5, 10.0)
        run(lv, b, 3)
        run(lv, b, 120, climb=-1)
        self.assertFalse(b.climbing)
        self.assertTrue(b.on_ground)
        self.assertAlmostEqual(b.y, 4.0, places=2)
        run(lv, b, 120, climb=1)                      # and back down
        self.assertAlmostEqual(b.y, 10.0, places=2)

    def test_spring(self):
        lv = world(FLAT)
        lv.entities.append({"kind": "spring", "x": 8.5, "y": 10.0})
        b = P.Body(5.5, 10.0)
        top, ev = 10.0, []
        for k in range(100):
            ev += b.step(DT, lv, 1 if k < 40 else 0, False)
            top = min(top, b.y)
        self.assertTrue(any(e[0] == "spring" for e in ev))
        self.assertGreater(10.0 - top, 6.0)

    def test_ice_slides(self):
        def stop(ch):
            lv = world(["." * 60] * 10 + [ch * 60] + ["#" * 60] * 2)
            b = P.Body(5.5, 10.0)
            run(lv, b, 60, move=1)
            x = b.x
            run(lv, b, 120)
            return b.x - x
        self.assertGreater(stop("I"), stop("#") * 3)

    def test_hazards(self):
        lv = world(["." * 12] * 9 + ["......^....."] + ["#" * 12] * 2)
        b = P.Body(3.5, 10.0)
        self.assertIn(("hurt", "spikes"), run(lv, b, 60, move=1))
        lv = world(["." * 12] * 10 + ["##~~~~~~~~~~"] + ["##wwwwwwwwww"])
        b = P.Body(1.0, 10.0)
        self.assertIn(("dead", "liquid"), run(lv, b, 90, move=1))
        lv = world(["." * 12] * 10 + ["##.........."] * 2)
        b = P.Body(1.0, 10.0)
        self.assertIn(("dead", "fell"), run(lv, b, 120, move=1))

    def test_moving_platform_carries(self):
        lv = world(["." * 30] * 12)
        e = {"kind": "platform", "x": 5, "y": 8.0, "axis": "x", "a": 5.0, "b": 15.0, "w": 3, "speed": 2.0}
        lv.entities.append(e)
        b = P.Body(6.5, 8.0)
        b.on_ground = True
        run(lv, b, 120, platforms_at=lambda t: lv.platforms(t))
        self.assertTrue(b.on_ground)
        self.assertAlmostEqual(b.x, 6.5 + 2.0 * 2.0, delta=0.15)
        p = lv.platforms(2.0)[0]
        self.assertAlmostEqual(p.x, 9.0, places=3)
        self.assertAlmostEqual(lv.platforms(5.0)[0].x, 15.0, places=3)    # turns at the end


class MovesTest(unittest.TestCase):
    def test_table(self):
        m = P.moves()
        names = {x["name"] for x in m}
        for n in ("jump_full", "run_full", "jump_short", "drop", "spring_on", "up_full", "hop10_full"):
            self.assertIn(n, names)
        run_full = [x for x in m if x["name"] == "run_full" and x["dir"] == 1][0]
        self.assertGreater(float(run_full["x"][-1]), 10)
        self.assertEqual(len(run_full["inputs"]), len(run_full["x"]))


class LevelTest(unittest.TestCase):
    def test_every_theme(self):
        for theme in P.THEMES:
            with self.subTest(theme=theme):
                lv = P.generate(theme, 3)
                self.assertEqual(lv.height, P.HEIGHT)
                self.assertTrue(150 <= lv.width <= 230)
                self.assertTrue(all(len(r) == lv.width for r in lv.grid))
                self.assertTrue(set("".join("".join(r) for r in lv.grid)) <= set(".#IBUX$=H^~w"))
                kinds = {e["kind"] for e in lv.entities}
                self.assertTrue({"start", "goal", "checkpoint", "coin"} <= kinds)
                self.assertEqual(len(lv.find("checkpoint")), 2)
                self.assertTrue(lv.route)
                self.assertEqual(tuple(lv.route[0][0]), P.node_at(*lv.start))
                self.assertEqual(tuple(lv.route[-1][0]), P.node_at(*lv.goal))
                self.assertGreater(len(lv.find("coin")), 10)
                for e in lv.find("enemy"):
                    self.assertIn(e["type"], P.THEMES[theme]["enemies"])
                for e in lv.find("coin"):
                    self.assertEqual(lv.tile(int(e["x"]), int(e["y"])), ".")
                if P.THEMES[theme]["roof"]:
                    self.assertTrue(any(lv.grid[0][c] == "#" for c in range(lv.width)))
                for (c, r), item in lv.blocks.items():
                    self.assertEqual(lv.tile(c, r), "$")
                    self.assertIn(item, P.BLOCK_ITEMS)

    def test_seeded_and_round_trip(self):
        a, b = P.generate("cavern", 5), P.generate("cavern", 5)
        self.assertEqual(a.to_dict(), b.to_dict())
        self.assertNotEqual(a.to_dict()["grid"], P.generate("cavern", 6).to_dict()["grid"])
        d = json.loads(json.dumps(a.to_dict()))
        c = P.Level.from_dict(d)
        self.assertEqual(c.to_dict(), a.to_dict())
        self.assertEqual(len(a.ascii().split("\n")), a.height)

    def test_options(self):
        lv = P.generate("meadow", 2, length=120, movers=False, enemies=False, coins=False)
        self.assertEqual(lv.width, 120)
        self.assertFalse(lv.find("platform") or lv.find("enemy"))
        self.assertFalse(lv.find("gem"))
        with self.assertRaises(ValueError):
            P.generate("swamp", 0)

    def test_solver_sees_walls(self):
        lv = world(["." * 30] * 4 + ["..........#" + "." * 19] * 7 + ["S.........#........G........"[:30].ljust(30, ".")]
                   + ["#" * 30] * 2)
        g, seen, route = P.solve(lv)
        self.assertIsNone(route)                     # 8 tiles of wall: too high to jump
        lv = world(["." * 30] * 9 + ["..........#" + "." * 19] * 2 + ["S.........#........G........"[:30].ljust(30, ".")]
                   + ["#" * 30] * 2)
        g, seen, route = P.solve(lv)
        self.assertIsNotNone(route)
        self.assertTrue(any(how and how[0] == "move" for _, how in route))


class BotTest(unittest.TestCase):
    def play(self, lv, limit=60 * 200):
        b = P.Body(*lv.start)
        bot = P.Bot(lv, b)
        for k in range(limit):
            m, j, c = bot.controls()
            ev = b.step(DT, lv, m, j, c)
            for e in ev:
                self.assertNotIn(e[0], ("dead", "hurt"), f"{lv.theme} {lv.seed}: {e} at {b.x:.1f},{b.y:.1f}")
                if e[0] == "bump":
                    lv.hit_block(e[1], e[2])
            if abs(b.x - lv.goal[0]) < 1 and abs(b.y - lv.goal[1]) < 0.1:
                return k
        self.fail(f"{lv.theme} {lv.seed}: the bot didn't reach the goal (at {b.x:.1f},{b.y:.1f})")

    def test_bot_finishes_levels(self):
        for theme in P.THEMES:
            for seed in (0, 1):
                with self.subTest(theme=theme, seed=seed):
                    self.play(P.generate(theme, seed, movers=False))


class FoeTest(unittest.TestCase):
    def test_walker_turns_at_edges(self):
        lv = world(["." * 20] * 10 + ["....######.........."] + ["." * 20])
        e = {"kind": "enemy", "type": "walker", "x": 6.5, "y": 10.0, "range": [0, 20]}
        f = P.Foe(e)
        xs = []
        for _ in range(600):
            f.step(DT, lv)
            xs.append(f.x)
        self.assertTrue(f.alive)
        self.assertGreater(min(xs), 4.0)
        self.assertLess(max(xs), 10.0)
        self.assertGreater(max(xs) - min(xs), 3.0)

    def test_stomp_and_hurt(self):
        f = P.Foe({"kind": "enemy", "type": "walker", "x": 5.5, "y": 10.0, "range": [5, 6]})
        p = P.Body(5.5, 9.2)
        p.vy = 5.0
        self.assertEqual(f.touch(p), "stomp")
        p = P.Body(5.9, 10.0)
        self.assertEqual(f.touch(p), "hurt")
        p = P.Body(9.0, 10.0)
        self.assertIsNone(f.touch(p))
        s = P.Foe({"kind": "enemy", "type": "spiker", "x": 5.5, "y": 10.0, "range": [5, 6]})
        p = P.Body(5.5, 9.1)
        p.vy = 5.0
        self.assertEqual(s.touch(p), "hurt")

    def test_shooter_shoots(self):
        lv = world(FLAT)
        f = P.Foe({"kind": "enemy", "type": "shooter", "x": 5.5, "y": 10.0, "range": [5, 6]})
        p = P.Body(12.5, 10.0)
        for _ in range(120):
            f.step(DT, lv, p)
        self.assertTrue(f.shots)
        self.assertGreater(f.shots[0]["vx"], 0)


class ArtTest(unittest.TestCase):
    def test_tileset(self):
        for theme in P.THEMES:
            img, info = P.tileset(theme, 16)
            self.assertEqual(img.shape[1], info["columns"] * 16)
            for n in ("ground_0", "ground_15", "brick", "bonus_0", "ladder", "spikes", "liquid_top_3", "coin_0",
                      "goal_1", "spring_0", "platform_m"):
                self.assertIn(n, info["index"])
            for d in P.THEMES[theme]["decor"]:
                self.assertIn(f"decor_{d}", info["index"])
            self.assertEqual(len(info["animations"]["coin"]["frames"]), 4)
            r, c = divmod(info["index"]["coin_0"], info["columns"])
            self.assertGreater(img[r * 16:(r + 1) * 16, c * 16:(c + 1) * 16, 3].sum(), 0)

    def test_tile_names(self):
        lv = world(["." * 6] * 3 + ["..##.."] + ["..##.."] + ["######"])
        self.assertEqual(P.tile_name(lv, 2, 3), "ground_9")     # open north and west
        self.assertEqual(P.tile_name(lv, 3, 4), "ground_2")
        self.assertEqual(P.tile_name(lv, 0, 5), "ground_1")     # the side of the level counts as solid
        self.assertIsNone(P.tile_name(lv, 0, 0))

    def test_backdrop_preview_tiled(self):
        lv = P.generate("castle", 1, length=150)
        layers = P.backdrop("castle", 320, 180)
        self.assertEqual(len(layers), 3)
        self.assertEqual(layers[0]["image"].shape, (180, 320, 4))
        self.assertEqual([x["speed"] for x in layers], sorted(x["speed"] for x in layers))
        img = P.preview(lv, 8)
        self.assertEqual(img.shape, (lv.height * 8, lv.width * 8, 4))
        t = P.to_tiled(lv, 16)
        json.dumps(t)
        data = t["layers"][0]["data"]
        self.assertEqual(len(data), lv.width * lv.height)
        self.assertEqual(sum(1 for v in data if v), sum(1 for r in lv.grid for ch in r if ch != "."))
        self.assertEqual(len(t["layers"][1]["objects"]), len(lv.entities))

    def test_sprites(self):
        img, info = P.player_sheet("knight", 24)
        for clip in P.PLAYER_CLIPS:
            self.assertIn(clip, info["animations"])
        self.assertEqual([c["direction"] for c in info["columns"]], ["e", "w"])
        self.assertEqual(img.shape[0], info["cell"][1] * sum(a["frames"] for a in info["animations"].values()))
        img, info = P.enemy_sheet("creatures/slime", "slime", 24)
        self.assertIn("walk", info["animations"])
        self.assertTrue(np.any(img[..., 3]))


if __name__ == "__main__":
    unittest.main()
