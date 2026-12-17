"""procibattle.trade: markets, prices that follow the stock, contraband, missions and NPC cargo."""
import json
import unittest

from procibattle import fleet, shipyard, trade


def places():
    out = []
    worlds = [("Meadowreach", "agricultural", False), ("Ironhollow", "industrial", False),
              ("Lumen Spire", "hightech", False), ("Black Lantern", "haven", True)]
    for k, (name, econ, haven) in enumerate(worlds):
        out.append({"key": f"{k // 2}:{name}", "name": name, "system": k // 2, "system_name": f"Sys{k // 2}",
                    "economy": econ, "haven": haven, "jumps": k // 2})
    return out


class TestTrade(unittest.TestCase):
    def test_economies(self):
        for econ, (makes, needs, name) in trade.ECONOMIES.items():
            m = trade.Market(econ, seed=1)
            self.assertTrue(name)
            for g in makes:
                for h in needs:
                    self.assertLess(m.price(g, "buy") / trade.GOODS[g][1], m.price(h, "buy") / trade.GOODS[h][1])
            self.assertEqual(m.trades("weapons"), econ == "haven")
        with self.assertRaises(ValueError):
            trade.Market("nowhere")

    def test_prices_follow_stock(self):
        m = trade.Market("agricultural", seed=3)
        self.assertGreater(m.price("food", "buy"), m.price("food", "sell"))
        p0 = m.price("food", "buy")
        q = m.quote("food", 60)
        self.assertEqual(m.price("food", "buy"), p0)            # a quote trades nothing
        self.assertEqual(m.buy("food", 60), q)
        self.assertGreater(m.price("food", "buy"), p0)
        for _ in range(60):
            m.tick(60.0)
        self.assertLessEqual(abs(m.price("food", "buy") - p0), 1)
        self.assertIsNone(m.buy("food", 10 ** 6))               # more than the stock
        self.assertIsNone(m.sell("relics", 1))                  # contraband at a lawful market
        m2 = trade.Market.load(json.loads(json.dumps(m.state())))
        self.assertEqual(m2.price("water", "sell"), m.price("water", "sell"))

    def test_best_trades(self):
        ms = {"a": trade.Market("agricultural", 1), "b": trade.Market("industrial", 1)}
        best = trade.best_trades(ms, "a")
        self.assertTrue(best)
        gain, good, to = best[0]
        self.assertGreater(gain, 0)
        self.assertEqual(to, "b")
        self.assertIn(good, trade.ECONOMIES["agricultural"][0])

    def test_missions(self):
        ps = places()
        board = trade.missions(ps[0], ps, seed=2, count=4)
        self.assertEqual(board, trade.missions(ps[0], ps, seed=2, count=4))    # the same board for a seed
        self.assertEqual(len(board), 4)
        for m in board:
            self.assertIn(m["kind"], trade.MISSION_KINDS)
            self.assertGreater(m["reward"], 0)
            self.assertTrue(m["text"])
            if m["kind"] in ("delivery", "courier", "supply"):
                self.assertNotEqual(m["to"], ps[0]["key"])
                self.assertNotEqual(m["to"], ps[3]["key"])      # not to the haven
            if m["kind"] == "supply":
                self.assertIn(m["good"], trade.ECONOMIES[next(p for p in ps if p["key"] == m["to"])["economy"]][1])
        kinds = {m["kind"] for s in range(12) for m in trade.missions(ps[3], ps, seed=s)}
        self.assertIn("raid", kinds)
        self.assertNotIn("supply", kinds)

    def test_cargo_and_classes(self):
        for cls in ("courier", "freighter", "battleboat"):
            c = trade.cargo_of(cls, trade.rng_for(cls))
            self.assertTrue(all(trade.legal(g) and n > 0 for g, n in c.items()))
        cour, boat = shipyard.stats(shipyard.stock("courier")), shipyard.stats(shipyard.stock("battleboat"))
        self.assertEqual(cour["cargo"], boat["cargo"])
        self.assertGreater(boat["shield"], cour["shield"] * 5)
        kinds = lambda s: [w.get("kind") for w in s["weapons"]]   # noqa: E731
        self.assertEqual(kinds(boat).count("turret"), 2)
        self.assertEqual(len(kinds(boat)) - 2, 4)
        self.assertEqual(len(kinds(cour)), 2)
        self.assertIn("courier", fleet.SHIP_ERAS["scifi"])


if __name__ == "__main__":
    unittest.main()
