import random
import tracemalloc
import unittest

from solution import MultiExchangeBook

EXAMPLE = [
    ("NYSE", 10000, 200, "bid"),
    ("NYSE", 10003, 100, "ask"),
    ("NASDAQ", 10001, 300, "bid"),
    ("NASDAQ", 10004, 500, "ask"),
    ("NYSE", 9999, 700, "bid"),
]


class BruteBook:
    """Keeps every total in one dictionary and scans all of it per query."""

    def __init__(self):
        self.totals = {}

    def quantity(self, exchange, price, side):
        return self.totals.get((exchange, price, side), 0)

    def set(self, exchange, price, quantity, side):
        self.totals[(exchange, price, side)] = quantity

    def quote(self, exchange=None):
        def prices(wanted):
            return [
                price
                for (name, price, side), quantity in self.totals.items()
                if quantity > 0 and side == wanted and exchange in (None, name)
            ]

        return (max(prices("bid"), default=None), min(prices("ask"), default=None))


class ExampleTests(unittest.TestCase):
    def test_example_1_list_of_orders(self):
        book = MultiExchangeBook(EXAMPLE)
        self.assertEqual(book.get_exchange_bbo("NYSE"), (10000, 10003))
        self.assertEqual(book.get_exchange_bbo("NASDAQ"), (10001, 10004))
        self.assertEqual(book.get_nbbo(), (10001, 10003))

    def test_example_2_level_empties(self):
        book = MultiExchangeBook(EXAMPLE)
        book.add("NASDAQ", 10001, -300, "bid")
        self.assertEqual(book.get_exchange_bbo("NASDAQ"), (None, 10004))
        self.assertEqual(book.get_nbbo(), (10000, 10003))

    def test_example_3_level_shrinks(self):
        book = MultiExchangeBook()
        book.add("ARCA", 500, 40, "ask")
        book.add("ARCA", 500, 60, "ask")
        book.add("ARCA", 500, -70, "ask")
        self.assertEqual(book.get_quantity("ARCA", 500, "ask"), 30)
        self.assertEqual(book.get_exchange_bbo("ARCA"), (None, 500))

    def test_example_4_no_orders(self):
        book = MultiExchangeBook([])
        self.assertEqual(book.get_exchange_bbo("NYSE"), (None, None))
        self.assertEqual(book.get_nbbo(), (None, None))


class QuoteTests(unittest.TestCase):
    def test_constructor_accepts_any_iterable(self):
        self.assertEqual(MultiExchangeBook(iter(EXAMPLE)).get_nbbo(), (10001, 10003))

    def test_list_may_contain_reductions(self):
        book = MultiExchangeBook([("A", 10, 5, "bid"), ("A", 9, 5, "bid"), ("A", 10, -5, "bid")])
        self.assertEqual(book.get_nbbo(), (9, None))

    def test_one_sided_market(self):
        self.assertEqual(MultiExchangeBook([("A", 10, 5, "bid")]).get_nbbo(), (10, None))
        self.assertEqual(MultiExchangeBook([("A", 10, 5, "ask")]).get_nbbo(), (None, 10))

    def test_unknown_exchange_beside_known_one(self):
        book = MultiExchangeBook(EXAMPLE)
        self.assertEqual(book.get_exchange_bbo("nyse"), (None, None))
        self.assertEqual(book.get_quantity("nyse", 10000, "bid"), 0)

    def test_partial_reduction_keeps_quote_until_last_share(self):
        book = MultiExchangeBook([("A", 10, 5, "bid"), ("A", 9, 1, "bid")])
        book.add("A", 10, -4, "bid")
        self.assertEqual(book.get_nbbo(), (10, None))
        book.add("A", 10, -1, "bid")
        self.assertEqual(book.get_nbbo(), (9, None))
        self.assertEqual(book.get_quantity("A", 10, "bid"), 0)

    def test_tie_survives_until_last_exchange_leaves(self):
        book = MultiExchangeBook(
            [("A", 10, 5, "ask"), ("B", 10, 7, "ask"), ("B", 12, 1, "ask")]
        )
        book.add("A", 10, -5, "ask")
        self.assertEqual(book.get_nbbo(), (None, 10))
        self.assertEqual(book.get_exchange_bbo("A"), (None, None))
        book.add("B", 10, -7, "ask")
        self.assertEqual(book.get_nbbo(), (None, 12))

    def test_same_price_on_both_sides_is_separate(self):
        book = MultiExchangeBook([("A", 10, 5, "bid"), ("A", 10, 8, "ask")])
        self.assertEqual(book.get_nbbo(), (10, 10))
        book.add("A", 10, -5, "bid")
        self.assertEqual(book.get_nbbo(), (None, 10))
        self.assertEqual(book.get_quantity("A", 10, "ask"), 8)

    def test_crossed_market_is_reported_and_not_matched(self):
        book = MultiExchangeBook([("A", 12, 5, "bid"), ("B", 10, 5, "ask")])
        self.assertEqual(book.get_nbbo(), (12, 10))
        self.assertEqual(book.get_quantity("A", 12, "bid"), 5)

    def test_removing_inner_level_then_best(self):
        book = MultiExchangeBook([("A", p, 1, "ask") for p in (10, 11, 12, 13)])
        book.add("A", 11, -1, "ask")
        book.add("A", 12, -1, "ask")
        self.assertEqual(book.get_nbbo(), (None, 10))
        book.add("A", 10, -1, "ask")
        self.assertEqual(book.get_nbbo(), (None, 13))

    def test_level_can_return(self):
        book = MultiExchangeBook([("A", 9, 1, "bid")])
        for _ in range(3):
            book.add("A", 10, 2, "bid")
            self.assertEqual(book.get_nbbo(), (10, None))
            book.add("A", 10, -2, "bid")
            self.assertEqual(book.get_nbbo(), (9, None))

    def test_level_away_from_best_flickers(self):
        book = MultiExchangeBook([("A", 100, 1, "bid"), ("A", 40, 1, "bid")])
        for _ in range(500):
            book.add("A", 50, 1, "bid")
            book.add("A", 50, -1, "bid")
        self.assertEqual(book.get_exchange_bbo("A"), (100, None))
        book.add("A", 100, -1, "bid")
        self.assertEqual(book.get_exchange_bbo("A"), (40, None))
        self.assertEqual(book.get_nbbo(), (40, None))

    def test_zero_add_creates_no_quote(self):
        book = MultiExchangeBook([("A", 10, 0, "bid")])
        self.assertEqual(book.get_nbbo(), (None, None))
        self.assertEqual(book.get_exchange_bbo("A"), (None, None))
        book.add("A", 10, 3, "bid")
        book.add("A", 10, 0, "bid")
        self.assertEqual(book.get_quantity("A", 10, "bid"), 3)
        self.assertEqual(book.get_nbbo(), (10, None))

    def test_large_ladder_drains_in_order(self):
        count = 5000
        prices = list(range(1, count + 1))
        random.Random(3).shuffle(prices)
        book = MultiExchangeBook([("A", p, 2, "bid") for p in prices])
        for expected in range(count, 0, -1):
            self.assertEqual(book.get_nbbo(), (expected, None))
            book.add("A", expected, -2, "bid")
        self.assertEqual(book.get_nbbo(), (None, None))

    def check_memory(self, step):
        """Run step many times beside two resting levels and bound the growth."""
        book = MultiExchangeBook([("A", 100, 1, "bid"), ("A", 40, 1, "bid")])
        tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0]
            for i in range(20_000):
                step(book, i)
            grown = tracemalloc.get_traced_memory()[0] - before
        finally:
            tracemalloc.stop()
        self.assertLess(grown, 50_000)
        self.assertEqual(book.get_nbbo(), (100, None))

    def test_memory_does_not_grow_when_levels_flicker(self):
        def step(book, i):
            book.add("A", 50 + i % 7, 1, "bid")
            book.add("A", 50 + i % 7, -1, "bid")

        self.check_memory(step)

    def test_memory_does_not_grow_when_one_level_is_resized(self):
        self.check_memory(lambda book, i: book.set_level("A", 40, 1 + i % 5, "bid"))

    def test_price_that_returns_leaves_no_ghost(self):
        # Price 11 vanishes and returns below the best, then empties for good.
        book = MultiExchangeBook([("A", 12, 1, "bid"), ("B", 11, 1, "bid"), ("A", 5, 1, "bid")])
        for _ in range(3):
            book.add("B", 11, -1, "bid")
            book.add("B", 11, 1, "bid")
        book.add("A", 12, -1, "bid")
        self.assertEqual(book.get_nbbo(), (11, None))
        book.add("B", 11, -1, "bid")
        self.assertEqual(book.get_nbbo(), (5, None))
        self.assertEqual(book.get_exchange_bbo("B"), (None, None))


class SetLevelTests(unittest.TestCase):
    def test_replaces_and_does_not_accumulate(self):
        book = MultiExchangeBook([("A", 10, 5, "bid")])
        book.set_level("A", 10, 3, "bid")
        self.assertEqual(book.get_quantity("A", 10, "bid"), 3)
        book.add("A", 10, -3, "bid")
        self.assertEqual(book.get_nbbo(), (None, None))

    def test_zero_removes_level(self):
        book = MultiExchangeBook(EXAMPLE)
        book.set_level("NYSE", 10003, 0, "ask")
        self.assertEqual(book.get_exchange_bbo("NYSE"), (10000, None))
        self.assertEqual(book.get_nbbo(), (10001, 10004))

    def test_zero_on_absent_level_does_nothing(self):
        book = MultiExchangeBook([("A", 10, 5, "bid")])
        book.set_level("A", 11, 0, "bid")
        book.set_level("B", 11, 0, "bid")
        self.assertEqual(book.get_nbbo(), (10, None))

    def test_creates_level(self):
        book = MultiExchangeBook()
        book.set_level("A", 10, 1, "ask")
        self.assertEqual(book.get_nbbo(), (None, 10))

    def test_other_exchange_keeps_shared_price(self):
        book = MultiExchangeBook([("A", 10, 5, "bid"), ("B", 10, 5, "bid")])
        book.set_level("A", 10, 0, "bid")
        self.assertEqual(book.get_nbbo(), (10, None))
        self.assertEqual(book.get_quantity("B", 10, "bid"), 5)


class ValidationTests(unittest.TestCase):
    def test_removing_too_much_changes_nothing(self):
        book = MultiExchangeBook([("A", 10, 5, "bid"), ("B", 10, 50, "bid")])
        with self.assertRaises(ValueError):
            book.add("A", 10, -6, "bid")
        with self.assertRaises(ValueError):
            book.add("A", 11, -1, "bid")
        with self.assertRaises(ValueError):
            book.add("NEW", 10, -1, "bid")
        self.assertEqual(book.get_quantity("A", 10, "bid"), 5)
        self.assertEqual(book.get_nbbo(), (10, None))

    def test_bad_exchange(self):
        book = MultiExchangeBook()
        for bad in ("", None, 7, ["A"]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    book.add(bad, 10, 1, "bid")
                with self.assertRaises(ValueError):
                    book.set_level(bad, 10, 1, "bid")
                with self.assertRaises(ValueError):
                    book.get_exchange_bbo(bad)
                with self.assertRaises(ValueError):
                    book.get_quantity(bad, 10, "bid")

    def test_bad_price(self):
        book = MultiExchangeBook()
        for bad in (0, -1, 10.5, 10.0, float("nan"), True, "10", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    book.add("A", bad, 1, "bid")
                with self.assertRaises(ValueError):
                    book.set_level("A", bad, 1, "bid")
                with self.assertRaises(ValueError):
                    book.get_quantity("A", bad, "bid")
        self.assertEqual(book.get_nbbo(), (None, None))

    def test_lowest_valid_price(self):
        self.assertEqual(MultiExchangeBook([("A", 1, 1, "bid")]).get_nbbo(), (1, None))

    def test_bad_side(self):
        book = MultiExchangeBook()
        for bad in ("BID", "buy", "", None, 0, ["bid"]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    book.add("A", 10, 1, bad)
                with self.assertRaises(ValueError):
                    book.set_level("A", 10, 1, bad)
                with self.assertRaises(ValueError):
                    book.get_quantity("A", 10, bad)

    def test_bad_quantity(self):
        book = MultiExchangeBook([("A", 10, 5, "bid")])
        for bad in (1.5, True, "1", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    book.add("A", 10, bad, "bid")
                with self.assertRaises(ValueError):
                    book.set_level("A", 10, bad, "bid")
        with self.assertRaises(ValueError):
            book.set_level("A", 10, -1, "bid")
        self.assertEqual(book.get_quantity("A", 10, "bid"), 5)

    def test_bad_order_in_list(self):
        for bad in (("A", 10, 1), ("A", 10, 1, "bid", 9), None, ("A", 0, 1, "bid")):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    MultiExchangeBook([("A", 10, 1, "bid"), bad])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(20260914)
        for trial in range(60):
            names = ["A", "B", "C", "D"][: rng.randint(1, 4)]
            top_price = rng.choice([3, 8, 40])
            book, brute = MultiExchangeBook(), BruteBook()
            for _ in range(200):
                name = rng.choice(names)
                price = rng.randint(1, top_price)
                side = rng.choice(["bid", "ask"])
                held = brute.quantity(name, price, side)
                roll = rng.random()
                if roll < 0.2:
                    new = rng.randint(0, 3)
                    book.set_level(name, price, new, side)
                else:
                    # Empty the level often, because that is the hard case.
                    change = -held if roll < 0.55 else rng.randint(-held, 4)
                    new = held + change
                    book.add(name, price, change, side)
                brute.set(name, price, new, side)
                self.assertEqual(book.get_quantity(name, price, side), new)
                self.assertEqual(book.get_nbbo(), brute.quote(), trial)
                for each in names:
                    self.assertEqual(book.get_exchange_bbo(each), brute.quote(each), trial)


if __name__ == "__main__":
    unittest.main()
