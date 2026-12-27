import random
import unittest

from solution import BUY, MAX_VALUE, SELL, MatchingEngine, match_orders, solve


def text_of(*lines):
    return "\n".join([str(len(lines)), *lines])


class SlowBook:
    """Brute force written for the tests: one list, scanned in full for every trade."""

    def __init__(self):
        self.book = []  # [order_id, side, price, quantity]
        self.last = 0

    def submit(self, side, price, quantity, rest=True):
        self.last += 1
        trades = []
        while quantity:
            found = [o for o in self.book if o[1] != side
                     and (o[2] <= price if side == "BUY" else o[2] >= price)]
            if not found:
                break
            maker = min(found, key=lambda o: (o[2] if side == "BUY" else -o[2], o[0]))
            traded = min(quantity, maker[3])
            pair = (self.last, maker[0]) if side == "BUY" else (maker[0], self.last)
            trades.append((*pair, maker[2], traded))
            quantity -= traded
            maker[3] -= traded
            if not maker[3]:
                self.book.remove(maker)
        if quantity and rest:
            self.book.append([self.last, side, price, quantity])
        return trades

    def cancel(self, order_id):
        kept = [o for o in self.book if o[0] != order_id]
        removed = len(kept) != len(self.book)
        self.book = kept
        return removed

    def open_quantity(self, order_id):
        return sum(o[3] for o in self.book if o[0] == order_id)

    def best(self, side, pick):
        return pick((o[2] for o in self.book if o[1] == side), default=None)


class TestText(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve("3\nSELL 10 5\nBUY 10 3\nBUY 11 5\n"), "2 1 10 3\n3 1 10 2")

    def test_sell_sweeps_three_buys(self):
        text = text_of("BUY 9 4", "BUY 10 2", "BUY 10 5", "SELL 9 8")
        self.assertEqual(solve(text), "2 4 10 2\n3 4 10 5\n1 4 9 1")

    def test_no_cross(self):
        self.assertEqual(solve(text_of("SELL 12 1", "BUY 11 1")), "NO TRADES")

    def test_zero_orders_and_spacing(self):
        self.assertEqual(solve("0"), "NO TRADES")
        self.assertEqual(solve("\n 2 \r\nSELL  5 1\r\n\nBUY 5 1\n\n"), "2 1 5 1")

    def test_bad_text(self):
        bad = ["", "  \n", "x", "1 1\nBUY 1 1", "2\nBUY 1 1", "0\nBUY 1 1", "-1",
               "1\nBUY 1", "1\nBUY 1 1 1", "1\nbuy 1 1", "1\nBUY -1 1", "1\nBUY 1.5 1",
               "1\nBUY 0 1", "1\nBUY 1 0", "1\nBUY 1000000001 1", "1\nBUY \u0661 1",
               "1\nBUY 1 \u00b2", "1\nBUY 1_0 1"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class TestMatching(unittest.TestCase):
    def test_price_beats_time_and_trade_uses_resting_price(self):
        orders = [(SELL, 12, 1), (SELL, 11, 1), (BUY, 15, 2)]
        self.assertEqual(match_orders(orders), [(3, 2, 11, 1), (3, 1, 12, 1)])
        orders = [(BUY, 8, 1), (BUY, 9, 1), (SELL, 2, 2)]
        self.assertEqual(match_orders(orders), [(2, 3, 9, 1), (1, 3, 8, 1)])

    def test_time_priority_survives_partial_fill(self):
        orders = [(SELL, 5, 4), (SELL, 5, 4), (BUY, 5, 1), (BUY, 5, 4)]
        self.assertEqual(match_orders(orders), [(3, 1, 5, 1), (4, 1, 5, 3), (4, 2, 5, 1)])

    def test_equal_prices_trade_and_one_tick_apart_does_not(self):
        self.assertEqual(match_orders([(BUY, 7, 1), (SELL, 7, 1)]), [(1, 2, 7, 1)])
        self.assertEqual(match_orders([(BUY, 7, 1), (SELL, 8, 1)]), [])
        self.assertEqual(match_orders([(SELL, 7, 1), (BUY, 6, 1)]), [])
        self.assertEqual(match_orders([]), [])

    def test_limits(self):
        top = MAX_VALUE
        self.assertEqual(top, 10**9)
        self.assertEqual(match_orders([(SELL, top, top), (BUY, top, top)]), [(2, 1, top, top)])

    def test_refused_order_changes_nothing(self):
        engine = MatchingEngine()
        engine.submit(SELL, 5, 2)
        for side, price, quantity in [("HOLD", 5, 1), (BUY, 0, 1), (BUY, 5, 0), (BUY, -5, 1),
                                      (BUY, True, 1), (BUY, 5.0, 1), (BUY, 5, MAX_VALUE + 1)]:
            for method in (engine.submit, engine.submit_immediate):
                with self.assertRaises(ValueError):
                    method(side, price, quantity)
        for side, quantity in [("HOLD", 1), (BUY, 0), (SELL, -1)]:
            with self.assertRaises(ValueError):
                engine.submit_market(side, quantity)
        self.assertEqual((engine.last_order_id, engine.open_quantity(1)), (1, 2))


class TestEngine(unittest.TestCase):
    def test_variant_example(self):
        engine = MatchingEngine()
        self.assertEqual(engine.last_order_id, 0)
        self.assertEqual(engine.submit(SELL, 101, 5), [])
        self.assertEqual(engine.submit(SELL, 100, 4), [])
        self.assertEqual(engine.submit_immediate(BUY, 100, 6), [(3, 2, 100, 4)])
        self.assertEqual((engine.best_bid(), engine.best_ask()), (None, 101))
        self.assertTrue(engine.cancel(1))
        self.assertEqual(engine.submit_market(BUY, 1), [])
        self.assertEqual(engine.last_order_id, 4)

    def test_market_orders_reach_the_extreme_prices(self):
        engine = MatchingEngine()
        engine.submit(SELL, MAX_VALUE, 1)
        self.assertEqual(engine.submit_market(BUY, 3), [(2, 1, MAX_VALUE, 1)])
        engine.submit(BUY, 1, 1)
        self.assertEqual(engine.submit_market(SELL, 3), [(3, 4, 1, 1)])
        self.assertEqual((engine.best_bid(), engine.best_ask()), (None, None))

    def test_cancel(self):
        engine = MatchingEngine()
        engine.submit(BUY, 5, 3)
        engine.submit(BUY, 5, 3)
        for bad in (True, 1.0, 0, -1, 9, "1"):
            self.assertFalse(engine.cancel(bad))
            self.assertEqual(engine.open_quantity(bad), 0)
        self.assertTrue(engine.cancel(1))
        self.assertFalse(engine.cancel(1))
        self.assertEqual(engine.submit(SELL, 5, 4), [(2, 3, 5, 3)])
        self.assertFalse(engine.cancel(2))  # already filled
        self.assertEqual((engine.open_quantity(3), engine.best_ask()), (1, 5))

    def test_many_cancels_keep_the_right_best(self):
        engine = MatchingEngine()
        for price in range(1, 201):
            engine.submit(BUY, price, 1)
        for order_id in range(1, 201):
            if order_id % 50:
                self.assertTrue(engine.cancel(order_id))
        self.assertEqual(engine.submit_market(SELL, 10),
                         [(200, 201, 200, 1), (150, 201, 150, 1),
                          (100, 201, 100, 1), (50, 201, 50, 1)])

    def test_large_input(self):
        n = 100_000
        orders = [(SELL, n - i, 1) for i in range(n - 1)] + [(BUY, n, MAX_VALUE)]
        trades = match_orders(orders)
        self.assertEqual(len(trades), n - 1)
        self.assertEqual(trades[0], (n, n - 1, 2, 1))
        self.assertEqual(trades[-1], (n, 1, n, 1))

    def test_random_against_brute_force(self):
        rng = random.Random(199)
        for _ in range(600):
            engine, slow = MatchingEngine(), SlowBook()
            for _ in range(rng.randint(1, 80)):
                roll = rng.random()
                side = rng.choice((BUY, SELL))
                price, quantity = rng.randint(1, 6), rng.randint(1, 8)
                if roll < 0.55:
                    self.assertEqual(engine.submit(side, price, quantity),
                                     slow.submit(side, price, quantity))
                elif roll < 0.62:
                    self.assertEqual(engine.submit_immediate(side, price, quantity),
                                     slow.submit(side, price, quantity, rest=False))
                elif roll < 0.68:
                    limit = MAX_VALUE if side == BUY else 1
                    self.assertEqual(engine.submit_market(side, quantity),
                                     slow.submit(side, limit, quantity, rest=False))
                else:
                    order_id = rng.randint(1, slow.last + 1)
                    self.assertEqual(engine.cancel(order_id), slow.cancel(order_id))
                probe = rng.randint(1, slow.last + 1)
                self.assertEqual(engine.open_quantity(probe), slow.open_quantity(probe))
                if rng.random() < 0.5:  # sometimes leave dead entries in place
                    self.assertEqual(engine.best_bid(), slow.best(BUY, max))
                    self.assertEqual(engine.best_ask(), slow.best(SELL, min))


class TestAdversarial(unittest.TestCase):
    def test_fills_do_not_leave_a_heap_of_canceled_orders(self):
        # Cancels stay just under the rebuild point, then fills remove every live order.
        engine = MatchingEngine()
        for price in range(1, 1001):
            engine.submit(SELL, price, 1)
        for order_id in range(1000, 501, -1):
            self.assertTrue(engine.cancel(order_id))
        self.assertEqual(len(engine.submit(BUY, MAX_VALUE, 501)), 501)
        self.assertIsNone(engine.best_ask())
        self.assertLessEqual(len(engine._heaps[SELL]), 8)  # white box: memory bound

    def test_partly_filled_order_keeps_its_place_through_a_rebuild(self):
        engine = MatchingEngine()
        for _ in range(40):
            engine.submit(SELL, 5, 2)
        engine.submit(BUY, 5, 1)
        for order_id in range(3, 41):
            self.assertTrue(engine.cancel(order_id))
            live = 42 - order_id  # sell orders that still rest
            self.assertLessEqual(len(engine._heaps[SELL]), 2 * live + 8)  # white box
        self.assertEqual(engine.submit(BUY, 5, 9), [(42, 1, 5, 1), (42, 2, 5, 2)])
        self.assertEqual(engine.open_quantity(42), 6)


if __name__ == "__main__":
    unittest.main()
