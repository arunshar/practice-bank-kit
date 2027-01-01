"""Tests for p049. Run: practicebank test p049 --target solution"""

import random
import tracemalloc
import unittest
from itertools import product

from solution import (
    ProfitTracker,
    best_trade_days,
    max_profit,
    max_profit_chunked,
    max_profit_k_trades,
    max_profit_must_trade,
    max_profit_unlimited,
)

# (prices, best profit of one trade, best days). The first two come from the source.
CASES = [
    ([10, 1, 5, 6, 7, 1], 6, (1, 4)),
    ([10, 8, 7, 5, 2], 0, None),
    ([7, 1, 5, 3, 6, 4], 5, (1, 4)),
    ([7, 6, 4, 3, 1], 0, None),
    ([3, 8, 1, 4], 5, (0, 1)),
    ([9, 2, 5], 3, (1, 2)),
    ([4, 4, 4], 0, None),
    ([5], 0, None),
    ([], 0, None),
    ([1, 2], 1, (0, 1)),
    ([2, 1], 0, None),
    ([0, 5], 5, (0, 1)),
    ([2, 1, 9], 8, (1, 2)),
]

# (prices, best total profit of many trades). The first three come from the source.
MANY_CASES = [
    ([7, 1, 5, 3, 6, 4], 7),
    ([1, 2, 3, 4, 5], 4),
    ([7, 6, 4, 3, 1], 0),
    ([3, 3, 5, 0, 0, 3], 5),
    ([5], 0),
    ([], 0),
    ([4, 4, 4], 0),
    ([1, 2], 1),
    ([2, 1], 0),
    ([0, 9, 0], 9),
    ([9, 0, 9], 9),
]

BAD_PRICES = [[-1], [3, -1, 4], [1, 2.5], [1, "2"], [True, 3], [1, None]]


def all_trades(prices):
    """List (gain, buy, sell) for every pair of days."""
    n = len(prices)
    return [(prices[s] - prices[b], b, s) for b in range(n) for s in range(b + 1, n)]


def brute_profit(prices):
    return max([0] + [gain for gain, _, _ in all_trades(prices)])


def brute_days(prices):
    best = brute_profit(prices)
    if best == 0:
        return None
    sell, buy = min((s, b) for gain, b, s in all_trades(prices) if gain == best)
    return buy, sell


def brute_unlimited(prices):
    """Try every choice of the days after which the share is held overnight.

    Several trades on one day all use one price, so only the state at the end
    of each day changes the cash.
    """
    best = 0
    for held in product((0, 1), repeat=max(0, len(prices) - 1)):
        before, after = (0,) + held, held + (0,)
        cash = sum(p * (b - a) for p, b, a in zip(prices, before, after))
        best = max(best, cash)
    return best


def brute_k(prices, k, start=0):
    """Try every set of at most k trades, where each starts after the last ends."""
    best = 0
    if k > 0:
        for b in range(start, len(prices)):
            for s in range(b + 1, len(prices)):
                rest = brute_k(prices, k - 1, s + 1)
                best = max(best, prices[s] - prices[b] + rest)
    return best


def random_lists(seed, count, max_len, top):
    rng = random.Random(seed)
    for _ in range(count):
        yield [rng.randint(0, top) for _ in range(rng.randint(0, max_len))]


class TestMaxProfit(unittest.TestCase):
    def test_cases(self):
        for prices, expected, _ in CASES:
            with self.subTest(prices=prices):
                self.assertEqual(max_profit(prices), expected)

    def test_random_against_all_pairs(self):
        for prices in random_lists(49, 1500, 12, 9):
            with self.subTest(prices=prices):
                self.assertEqual(max_profit(prices), brute_profit(prices))

    def test_input_is_unchanged(self):
        prices = [7, 1, 5, 3, 6, 4]
        max_profit(prices)
        self.assertEqual(prices, [7, 1, 5, 3, 6, 4])

    def test_large_input(self):
        falling_then_jump = list(range(100_000, 0, -1)) + [50_000]
        self.assertEqual(max_profit(falling_then_jump), 49_999)

    def test_extra_memory_does_not_grow(self):
        prices = list(range(100_000, 0, -1))
        for func in (max_profit, max_profit_must_trade, max_profit_unlimited):
            with self.subTest(func=func.__name__):
                tracemalloc.start()
                try:
                    func(prices)
                    _, peak = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                self.assertLess(peak, 10_000)  # a copy would need 800,000 bytes

    def test_huge_prices_stay_exact(self):
        self.assertEqual(max_profit([10**30, 1, 10**30 + 1, 0]), 10**30)

    def test_bad_prices(self):
        for prices in BAD_PRICES:
            for func in (
                max_profit,
                best_trade_days,
                max_profit_must_trade,
                max_profit_unlimited,
                lambda p: max_profit_chunked([p]),
                lambda p: max_profit_k_trades(p, 1),
            ):
                with self.subTest(prices=prices), self.assertRaises(ValueError):
                    func(prices)


class TestBestTradeDays(unittest.TestCase):
    def test_cases(self):
        for prices, _, days in CASES:
            with self.subTest(prices=prices):
                self.assertEqual(best_trade_days(prices), days)

    def test_ties(self):
        self.assertEqual(best_trade_days([1, 3, 0, 2]), (0, 1))
        self.assertEqual(best_trade_days([1, 1, 4, 4]), (0, 2))

    def test_random_against_all_pairs(self):
        for prices in random_lists(50, 1500, 12, 5):
            with self.subTest(prices=prices):
                self.assertEqual(best_trade_days(prices), brute_days(prices))


class TestMustTrade(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_profit_must_trade([7, 6, 4, 3, 1]), -1)
        self.assertEqual(max_profit_must_trade([7, 1, 5, 3, 6, 4]), 5)
        self.assertEqual(max_profit_must_trade([9, 2]), -7)
        self.assertEqual(max_profit_must_trade([4, 4]), 0)

    def test_too_short(self):
        for prices in ([], [5]):
            with self.subTest(prices=prices), self.assertRaises(ValueError):
                max_profit_must_trade(prices)

    def test_random_against_all_pairs(self):
        for prices in random_lists(51, 1500, 8, 30):
            if len(prices) >= 2:
                with self.subTest(prices=prices):
                    expected = max(gain for gain, _, _ in all_trades(prices))
                    self.assertEqual(max_profit_must_trade(prices), expected)


class TestProfitTracker(unittest.TestCase):
    def test_example(self):
        tracker = ProfitTracker()
        self.assertEqual([tracker.add(p) for p in [7, 1, 5, 3, 6, 4]], [0, 0, 4, 4, 5, 5])

    def test_bad_price_keeps_state(self):
        tracker = ProfitTracker()
        tracker.add(5)
        for bad in (-1, 1.5, "3", True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tracker.add(bad)
        self.assertEqual(tracker.add(8), 3)

    def test_bad_first_price_does_not_start_the_history(self):
        tracker = ProfitTracker()
        with self.assertRaises(ValueError):
            tracker.add(-1)
        self.assertEqual([tracker.add(p) for p in (5, 8)], [0, 3])

    def test_trackers_are_independent(self):
        first, second = ProfitTracker(), ProfitTracker()
        first.add(1)
        second.add(10)
        self.assertEqual(second.add(12), 2)
        self.assertEqual(first.add(9), 8)

    def test_random_prefixes(self):
        for prices in random_lists(52, 300, 12, 9):
            tracker = ProfitTracker()
            for i, price in enumerate(prices):
                self.assertEqual(tracker.add(price), brute_profit(prices[: i + 1]))


class TestChunked(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_profit_chunked([[7, 1, 5], [3, 6, 4]]), 5)
        self.assertEqual(max_profit_chunked([[9, 2], [5]]), 3)
        # The highest price is in an earlier piece than the lowest one.
        self.assertEqual(max_profit_chunked([[8, 9], [1, 3]]), 2)
        # The buy day and the sell day are two pieces apart.
        self.assertEqual(max_profit_chunked([[1], [5, 4], [9]]), 8)

    def test_empty_pieces(self):
        self.assertEqual(max_profit_chunked([]), 0)
        self.assertEqual(max_profit_chunked([[], []]), 0)
        self.assertEqual(max_profit_chunked([[], [1], [], [4], []]), 3)

    def test_random_splits(self):
        rng = random.Random(53)
        for prices in random_lists(54, 1000, 12, 9):
            cuts = sorted(rng.randint(0, len(prices)) for _ in range(3))
            bounds = [0] + cuts + [len(prices)]
            chunks = [prices[a:b] for a, b in zip(bounds, bounds[1:])]
            with self.subTest(chunks=chunks):
                self.assertEqual(max_profit_chunked(chunks), brute_profit(prices))


class TestEveryShortList(unittest.TestCase):
    """Random lists can miss a rare order, so these tests leave none out."""

    def test_all_lists_of_up_to_five_days_and_four_prices(self):
        for size in range(6):
            for prices in product(range(4), repeat=size):
                one, days = brute_profit(prices), brute_days(prices)
                cut = size // 2
                with self.subTest(prices=prices):
                    self.assertEqual(max_profit(prices), one)
                    self.assertEqual(best_trade_days(prices), days)
                    self.assertEqual(max_profit_chunked([prices[:cut], prices[cut:]]), one)
                    self.assertEqual(max_profit_unlimited(prices), brute_unlimited(prices))
                    self.assertEqual(max_profit_k_trades(prices, 1), one)

    def test_pieces_from_a_generator_with_a_late_bad_price(self):
        good = [[4], [], [1, 3], [9]]
        self.assertEqual(max_profit_chunked(iter(good)), 8)
        with self.assertRaises(ValueError):
            max_profit_chunked(iter(good + [[2, -1]]))

    def test_limit_one_below_the_number_of_useful_trades(self):
        prices = [0, 1] * 200  # 200 useful trades, each with a gain of 1
        for k, expected in ((1, 1), (199, 199), (200, 200), (201, 200)):
            with self.subTest(k=k):
                self.assertEqual(max_profit_k_trades(prices, k), expected)


class TestUnlimited(unittest.TestCase):
    def test_cases(self):
        for prices, expected in MANY_CASES:
            with self.subTest(prices=prices):
                self.assertEqual(max_profit_unlimited(prices), expected)

    def test_random_against_every_holding_plan(self):
        for prices in random_lists(57, 400, 9, 9):
            with self.subTest(prices=prices):
                self.assertEqual(max_profit_unlimited(prices), brute_unlimited(prices))

    def test_source_size_limit(self):
        # 30,000 days that jump between the two price limits give 15,000 gains.
        self.assertEqual(max_profit_unlimited([0, 10_000] * 15_000), 150_000_000)
        self.assertEqual(max_profit_unlimited(list(range(30_000))), 29_999)
        self.assertEqual(max_profit_unlimited(list(range(30_000, 0, -1))), 0)

    def test_input_is_unchanged(self):
        prices = [7, 1, 5, 3, 6, 4]
        max_profit_unlimited(prices)
        self.assertEqual(prices, [7, 1, 5, 3, 6, 4])


class TestKTrades(unittest.TestCase):
    def test_k_examples(self):
        self.assertEqual(max_profit_k_trades([3, 2, 6, 5, 0, 3], 2), 7)
        self.assertEqual(max_profit_k_trades([2, 4, 1], 2), 2)
        self.assertEqual(max_profit_k_trades([1, 5, 1, 5], 0), 0)
        self.assertEqual(max_profit_k_trades([1, 5, 1, 5], 1), 4)
        self.assertEqual(max_profit_k_trades([1, 5, 1, 5], 2), 8)
        self.assertEqual(max_profit_k_trades([], 3), 0)
        self.assertEqual(max_profit_k_trades([5], 3), 0)
        # A huge limit must not allocate a huge table.
        self.assertEqual(max_profit_k_trades([1, 5, 1, 5], 10**12), 8)

    def test_limit_just_below_and_at_half_of_the_days(self):
        prices = [1, 5, 1, 6, 1, 7, 1]  # 7 days and three useful trades
        results = [max_profit_k_trades(prices, k) for k in range(5)]
        self.assertEqual(results, [0, 6, 11, 15, 15])

    def test_bad_k(self):
        for k in (-1, 1.0, "2", True, None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                max_profit_k_trades([1, 2], k)

    def test_random_against_brute_force(self):
        for prices in random_lists(55, 250, 8, 9):
            for k in range(5):
                with self.subTest(prices=prices, k=k):
                    self.assertEqual(max_profit_k_trades(prices, k), brute_k(prices, k))
            with self.subTest(prices=prices):
                self.assertEqual(max_profit_unlimited(prices), brute_k(prices, len(prices)))

    def test_large_k_matches_unlimited(self):
        for prices in random_lists(58, 300, 12, 9):
            with self.subTest(prices=prices):
                self.assertEqual(max_profit_k_trades(prices, 50), max_profit_unlimited(prices))

    def test_one_trade_matches_base(self):
        for prices in random_lists(56, 500, 12, 9):
            self.assertEqual(max_profit_k_trades(prices, 1), max_profit(prices))


if __name__ == "__main__":
    unittest.main()
