"""Tests for u104. Run: practicebank test u104 --target solution"""

import random
import tracemalloc
import unittest

from solution import (
    ProfitTracker,
    best_trade_days,
    max_profit,
    max_profit_chunked,
    max_profit_from_changes,
    max_profit_k_trades,
    max_profit_must_trade,
    max_profit_unlimited,
)

# (prices, best profit, best days)
CASES = [
    # From the source.
    ([10, 1, 5, 6, 7, 1], 6, (1, 4)),
    ([10, 8, 7, 5, 2], 0, None),
    # Written for this bank.
    ([7, 1, 5, 3, 6, 4], 5, (1, 4)),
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
        for func in (max_profit, max_profit_must_trade):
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


class TestFromChanges(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_profit_from_changes([-9, 4, 1, 1, -6]), 6)
        self.assertEqual(max_profit_from_changes([-2, -1, -2, -3]), 0)
        self.assertEqual(max_profit_from_changes([]), 0)
        self.assertEqual(max_profit_from_changes([3]), 3)
        # A dip that is smaller than the gain before it does not end the trade.
        self.assertEqual(max_profit_from_changes([5, -4, 5]), 6)
        # A dip of the same size makes no difference, and a larger one restarts.
        self.assertEqual(max_profit_from_changes([5, -5, 5]), 5)
        self.assertEqual(max_profit_from_changes([5, -6, 7]), 7)

    def test_bad_changes(self):
        for bad in ([1.5], [1, "2"], [True], [None]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                max_profit_from_changes(bad)

    def test_random_against_all_pairs(self):
        for prices in random_lists(57, 1500, 12, 9):
            changes = [b - a for a, b in zip(prices, prices[1:])]
            with self.subTest(prices=prices):
                self.assertEqual(max_profit_from_changes(changes), brute_profit(prices))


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
        self.assertEqual(max_profit_must_trade([10, 8, 7, 5, 2]), -1)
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


class TestManyTrades(unittest.TestCase):
    def test_unlimited_examples(self):
        self.assertEqual(max_profit_unlimited([7, 1, 5, 3, 6, 4]), 7)
        self.assertEqual(max_profit_unlimited([1, 2, 3, 4, 5]), 4)
        for prices in ([7, 6, 4, 3, 1], [5], []):
            self.assertEqual(max_profit_unlimited(prices), 0)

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

    def test_one_trade_matches_base(self):
        for prices in random_lists(56, 500, 12, 9):
            self.assertEqual(max_profit_k_trades(prices, 1), max_profit(prices))


class AdversarialTests(unittest.TestCase):
    def test_best_trade_comes_before_every_later_low(self):
        # Two lower prices appear after the best trade, and neither one beats it.
        prices = [2, 9, 1, 7, 0, 6]
        self.assertEqual(max_profit(prices), 7)
        self.assertEqual(best_trade_days(prices), (0, 1))
        self.assertEqual([max_profit_k_trades(prices, k) for k in range(5)], [0, 7, 13, 19, 19])
        for a in range(len(prices) + 1):
            for b in range(a, len(prices) + 1):
                self.assertEqual(max_profit_chunked([prices[:a], prices[a:b], prices[b:]]), 7)

    def test_price_zero_and_repeated_extremes(self):
        prices = [5, 0, 0, 5, 5, 0, 5]
        changes = [b - a for a, b in zip(prices, prices[1:])]
        self.assertEqual(max_profit(prices), 5)
        self.assertEqual(max_profit_from_changes(changes), 5)
        self.assertEqual(best_trade_days(prices), (1, 3))
        self.assertEqual(max_profit_must_trade([0, 0]), 0)
        self.assertEqual(max_profit_k_trades(prices, 2), 10)


if __name__ == "__main__":
    unittest.main()
