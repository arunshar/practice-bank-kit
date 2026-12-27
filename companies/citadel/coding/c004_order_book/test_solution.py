"""Tests for c004. The brute-force model below keeps one flat list and rescans it."""
import random
import time
import tracemalloc
import unittest

from solution import BUY, SELL, BoundedOrderBook, MatchingEngine, OrderBook, Trade


class FlatBook:
    """Reference model: a flat list of [side, price, quantity, id] in arrival order."""

    def __init__(self, fifo_percent=None):
        self.rows = []
        self.fifo_percent = fifo_percent  # None means that the book never matches

    def best(self, side):
        prices = [r[1] for r in self.rows if r[0] == side]
        if not prices:
            return None
        return max(prices) if side == "buy" else min(prices)

    def volume(self, side):
        best = self.best(side)
        return sum(r[2] for r in self.rows if r[0] == side and r[1] == best)

    def cancel(self, order_id):
        before = len(self.rows)
        self.rows = [r for r in self.rows if r[3] != order_id]
        return len(self.rows) < before

    def add(self, side, price, quantity, order_id):
        trades = []
        other = "sell" if side == "buy" else "buy"
        while self.fifo_percent is not None and quantity:
            best = self.best(other)
            if best is None or (side == "buy" and best > price) or (side == "sell" and best < price):
                break
            level = [r for r in self.rows if r[0] == other and r[1] == best]
            volume = sum(r[2] for r in level)
            total = min(quantity, volume)
            got = [0] * len(level)
            for _ in range(total * self.fifo_percent // 100):  # one lot at a time
                i = next(i for i, r in enumerate(level) if got[i] < r[2])
                got[i] += 1
            rest, still_open = total - sum(got), volume - sum(got)
            if rest:
                shares = [rest * (r[2] - g) // still_open for r, g in zip(level, got)]
                got = [g + s for g, s in zip(got, shares)]
                for _ in range(total - sum(got)):
                    i = next(i for i, r in enumerate(level) if got[i] < r[2])
                    got[i] += 1
            for r, g in zip(level, got):
                if g:
                    trades.append((r[3], order_id, best, g))
                    r[2] -= g
            quantity -= total
            self.rows = [r for r in self.rows if r[2]]
        if quantity:
            self.rows.append([side, price, quantity, order_id])
        return trades


def make_books():
    """The same resting-book contract holds for both classes."""
    return [OrderBook(), BoundedOrderBook(1, 200)]


class RestingBookTests(unittest.TestCase):
    def test_example_1_add_cancel_and_read(self):
        for book in make_books():
            with self.subTest(type(book).__name__):
                self.assertIsNone(book.add_order("buy", 100, 10, 1))
                book.add_order("buy", 101, 5, 2)
                book.add_order("buy", 101, 7, 3)
                book.add_order("sell", 103, 4, 4)
                book.add_order("sell", 105, 9, 5)
                self.assertEqual((book.best_bid(), book.best_ask()), (101, 103))
                self.assertEqual(book.top_of_book_volume(), (12, 4))
                self.assertIs(book.cancel_order(2), True)
                self.assertEqual(book.best_bid(), 101)
                self.assertEqual(book.top_of_book_volume(), (7, 4))
                self.assertIs(book.cancel_order(3), True)
                self.assertEqual(book.best_bid(), 100)
                self.assertEqual(book.top_of_book_volume(), (10, 4))
                self.assertIs(book.cancel_order(3), False)

    def test_constants_match_the_question(self):
        self.assertEqual((BUY, SELL), ("buy", "sell"))

    def test_empty_book(self):
        for book in make_books():
            self.assertIsNone(book.best_bid())
            self.assertIsNone(book.best_ask())
            self.assertEqual(book.top_of_book_volume(), (0, 0))
            self.assertIs(book.cancel_order(1), False)

    def test_one_side_empties_and_refills(self):
        for book in make_books():
            book.add_order("sell", 50, 3, 0)  # 0 is a legal id
            self.assertIsNone(book.best_bid())
            self.assertEqual(book.top_of_book_volume(), (0, 3))
            self.assertTrue(book.cancel_order(0))
            self.assertIsNone(book.best_ask())
            book.add_order("sell", 60, 2, 0)  # the id may return after it has left
            self.assertEqual(book.best_ask(), 60)
            self.assertEqual(book.top_of_book_volume(), (0, 2))

    def test_crossed_and_locked_orders_rest_without_matching(self):
        for book in make_books():
            book.add_order("sell", 100, 5, 1)
            book.add_order("buy", 100, 5, 2)
            book.add_order("buy", 102, 1, 3)
            self.assertEqual((book.best_bid(), book.best_ask()), (102, 100))
            self.assertEqual(book.top_of_book_volume(), (1, 5))

    def test_cancel_behind_the_best_price_then_reuse_that_price(self):
        for book in make_books():
            for order_id, price in enumerate([10, 20, 30]):
                book.add_order("buy", price, 1, order_id)
            book.cancel_order(1)           # 20 dies behind the best price
            book.add_order("buy", 20, 8, 7)  # and comes back
            book.cancel_order(2)
            self.assertEqual((book.best_bid(), book.top_of_book_volume()), (20, (8, 0)))
            book.cancel_order(7)
            self.assertEqual((book.best_bid(), book.top_of_book_volume()), (10, (1, 0)))
            book.cancel_order(0)
            self.assertIsNone(book.best_bid())

    def test_bad_fields_raise_and_change_nothing(self):
        bad = [("BUY", 5, 1, 9), ("", 5, 1, 9), (None, 5, 1, 9),
               ("buy", 0, 1, 9), ("buy", -5, 1, 9), ("buy", 5.0, 1, 9), ("buy", True, 1, 9),
               ("buy", 5, 0, 9), ("buy", 5, -1, 9), ("buy", 5, 1.5, 9), ("buy", 5, True, 9),
               ("buy", 5, 1, -1), ("buy", 5, 1, "9"), ("buy", 5, 1, False)]
        for book in make_books() + [MatchingEngine()]:
            book.add_order("buy", 3, 2, 1)
            for args in bad:
                with self.subTest(book=type(book).__name__, args=args):
                    with self.assertRaises(ValueError):
                        book.add_order(*args)
            with self.assertRaises(ValueError):
                book.add_order("sell", 90, 4, 1)  # id 1 is resting
            self.assertEqual((book.best_bid(), book.best_ask()), (3, None))
            self.assertEqual(book.top_of_book_volume(), (2, 0))
            self.assertIs(book.cancel_order(9), False)

    def test_random_against_flat_list(self):
        rng = random.Random(4)
        for trial in range(60):
            width = rng.choice([2, 6, 40, 200])
            for book in make_books():
                model, used = FlatBook(), 0
                for _ in range(120):
                    if rng.random() < 0.52 or not used:
                        side, price = rng.choice(["buy", "sell"]), rng.randint(1, width)
                        quantity = rng.randint(1, 9)
                        book.add_order(side, price, quantity, used)
                        model.add(side, price, quantity, used)
                        used += 1
                    else:
                        order_id = rng.randrange(used + 1)
                        self.assertIs(book.cancel_order(order_id), model.cancel(order_id))
                    self.assertEqual(book.best_bid(), model.best("buy"))
                    self.assertEqual(book.best_ask(), model.best("sell"))
                    self.assertEqual(book.top_of_book_volume(),
                                     (model.volume("buy"), model.volume("sell")))

    def test_cancel_ignores_values_that_are_not_ids(self):
        for book in make_books() + [MatchingEngine()]:
            book.add_order("buy", 3, 2, 1)
            for value in (True, 1.0, "1", None, [1]):
                with self.subTest(book=type(book).__name__, value=value):
                    self.assertIs(book.cancel_order(value), False)
            self.assertEqual(book.top_of_book_volume(), (2, 0))

    def test_many_dead_prices_behind_the_best_then_reuse(self):
        for side, best, others in (("buy", 200, range(100, 160)), ("sell", 1, range(100, 160))):
            for book in make_books():
                with self.subTest(book=type(book).__name__, side=side):
                    book.add_order(side, best, 1, 0)
                    for price in others:
                        book.add_order(side, price, 1, price)
                    for price in others:
                        self.assertTrue(book.cancel_order(price))
                    for price in others:  # every canceled price comes back
                        book.add_order(side, price, 2, price)
                    book.cancel_order(0)
                    for price in sorted(others, reverse=side == "buy"):
                        self.assertEqual(book.best_bid() if side == "buy" else book.best_ask(), price)
                        self.assertEqual(sum(book.top_of_book_volume()), 2)
                        book.cancel_order(price)
                    self.assertEqual((book.best_bid(), book.best_ask()), (None, None))

    def test_canceled_prices_do_not_pile_up_in_memory(self):
        book = OrderBook()
        book.add_order("buy", 10**6, 1, 0)
        tracemalloc.start()
        try:
            for price in range(1, 20_001):  # all of these rest behind the best bid
                book.add_order("buy", price, 1, price)
                book.cancel_order(price)
            kept, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(book.best_bid(), 10**6)
        self.assertLess(kept, 100_000)  # one resting order needs far less than this

    def test_large_books_stay_fast(self):
        start = time.perf_counter()
        n = 20_000
        for book in [OrderBook(), BoundedOrderBook(1, n)]:
            for i in range(n):                      # one order per price
                book.add_order("buy", i + 1, 1, i)
            for i in range(n - 1, -1, -1):          # remove the best each time
                self.assertEqual(book.best_bid(), i + 1)
                book.cancel_order(i)
            self.assertIsNone(book.best_bid())
        for book in make_books():
            for i in range(n):                      # every order at one price
                book.add_order("sell", 7, 1, i)
            for i in range(n):                      # remove the oldest each time
                self.assertEqual(book.top_of_book_volume(), (0, n - i))
                book.cancel_order(i)
        self.assertLess(time.perf_counter() - start, 5.0)


class BoundedRangeTests(unittest.TestCase):
    def test_both_ends_are_usable_and_outside_is_refused(self):
        book = BoundedOrderBook(10, 12)
        book.add_order("buy", 10, 1, 1)
        book.add_order("sell", 12, 2, 2)
        self.assertEqual((book.best_bid(), book.best_ask()), (10, 12))
        for price in (9, 13, 1):
            with self.assertRaises(ValueError):
                book.add_order("buy", price, 1, 3)
        self.assertEqual((book.best_bid(), book.best_ask()), (10, 12))
        self.assertIs(book.cancel_order(3), False)

    def test_single_price_range(self):
        book = BoundedOrderBook(5, 5)
        book.add_order("buy", 5, 3, 1)
        self.assertEqual(book.top_of_book_volume(), (3, 0))
        self.assertTrue(book.cancel_order(1))
        self.assertIsNone(book.best_bid())

    def test_bad_ranges(self):
        for low, high in [(5, 4), (0, 4), (-3, 4), (1.0, 4), (1, "4"), (True, 4)]:
            with self.assertRaises(ValueError):
                BoundedOrderBook(low, high)


class MatchingTests(unittest.TestCase):
    def test_example_2_price_then_time(self):
        book = MatchingEngine()
        self.assertEqual(book.add_order("sell", 101, 5, 1), [])
        self.assertEqual(book.add_order("sell", 100, 4, 2), [])
        self.assertEqual(book.add_order("sell", 100, 6, 3), [])
        self.assertEqual(book.add_order("buy", 100, 7, 4), [Trade(2, 4, 100, 4), Trade(3, 4, 100, 3)])
        self.assertEqual((book.best_bid(), book.best_ask()), (None, 100))
        self.assertEqual(book.top_of_book_volume(), (0, 3))
        self.assertEqual(book.add_order("buy", 102, 10, 5), [Trade(3, 5, 100, 3), Trade(1, 5, 101, 5)])
        self.assertEqual((book.best_bid(), book.best_ask()), (102, None))
        self.assertEqual(book.top_of_book_volume(), (2, 0))

    def test_example_3_three_policies(self):
        expected = {
            100: [(1, 50), (2, 10)],
            0: [(1, 32), (2, 18), (3, 10)],
            40: [(1, 38), (2, 14), (3, 8)],
        }
        for percent, fills in expected.items():
            with self.subTest(percent=percent):
                book = MatchingEngine(fifo_percent=percent)
                for order_id, quantity in [(1, 50), (2, 30), (3, 17)]:
                    book.add_order("sell", 100, quantity, order_id)
                trades = book.add_order("buy", 100, 60, 9)
                self.assertEqual(trades, [Trade(i, 9, 100, q) for i, q in fills])
                self.assertEqual(book.top_of_book_volume(), (0, 37))

    def test_equal_price_trades_and_one_tick_away_does_not(self):
        book = MatchingEngine()
        book.add_order("buy", 50, 2, 1)
        self.assertEqual(book.add_order("sell", 51, 2, 2), [])
        self.assertEqual((book.best_bid(), book.best_ask()), (50, 51))
        self.assertEqual(book.add_order("sell", 50, 2, 3), [Trade(1, 3, 50, 2)])
        self.assertEqual((book.best_bid(), book.best_ask()), (None, 51))
        self.assertIs(book.cancel_order(1), False)  # filled orders are gone
        self.assertIs(book.cancel_order(3), False)  # an order that never rested

    def test_trade_uses_the_resting_price_on_both_sides(self):
        book = MatchingEngine()
        book.add_order("buy", 50, 1, 1)
        self.assertEqual(book.add_order("sell", 40, 1, 2), [Trade(1, 2, 50, 1)])
        book.add_order("sell", 40, 1, 3)
        self.assertEqual(book.add_order("buy", 50, 1, 4), [Trade(3, 4, 40, 1)])

    def test_partial_fill_keeps_its_place(self):
        book = MatchingEngine()
        book.add_order("buy", 10, 5, 1)
        book.add_order("buy", 10, 5, 2)
        book.add_order("sell", 10, 3, 3)
        self.assertEqual(book.add_order("sell", 10, 4, 4), [Trade(1, 4, 10, 2), Trade(2, 4, 10, 2)])
        self.assertIs(book.cancel_order(2), True)
        self.assertIsNone(book.best_bid())

    def test_refused_order_does_not_trade(self):
        book = MatchingEngine()
        book.add_order("sell", 10, 5, 1)
        book.add_order("buy", 5, 5, 2)
        with self.assertRaises(ValueError):
            book.add_order("buy", 10, 3, 2)  # id 2 is resting, so nothing may trade
        self.assertEqual(book.top_of_book_volume(), (5, 5))

    def test_small_order_under_pro_rata_goes_to_the_oldest(self):
        book = MatchingEngine(0)
        for order_id in (1, 2, 3):
            book.add_order("sell", 10, 4, order_id)
        self.assertEqual(book.add_order("buy", 10, 1, 4), [Trade(1, 4, 10, 1)])

    def test_bad_policy(self):
        for percent in (-1, 101, 50.0, "40", True, None):
            with self.assertRaises(ValueError):
                MatchingEngine(percent)

    def test_random_against_flat_list(self):
        rng = random.Random(404)
        for trial in range(150):
            percent = rng.choice([100, 0, 1, 40, 50, 99])
            width = rng.choice([1, 3, 12])
            book, model, used = MatchingEngine(percent), FlatBook(percent), 0
            for _ in range(80):
                if rng.random() < 0.75 or not used:
                    order = (rng.choice(["buy", "sell"]), rng.randint(1, width), rng.randint(1, 25), used)
                    self.assertEqual(book.add_order(*order), model.add(*order))
                    used += 1
                else:
                    order_id = rng.randrange(used)
                    self.assertIs(book.cancel_order(order_id), model.cancel(order_id))
                bid, ask = book.best_bid(), book.best_ask()
                self.assertEqual((bid, ask), (model.best("buy"), model.best("sell")))
                self.assertTrue(bid is None or ask is None or bid < ask)
                self.assertEqual(book.top_of_book_volume(), (model.volume("buy"), model.volume("sell")))


if __name__ == "__main__":
    unittest.main()
