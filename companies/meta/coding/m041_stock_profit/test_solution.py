"""Tests for m041. Run with: practicebank test m041 --target solution"""

import random
import unittest

from solution import (
    best_trade_days,
    max_profit,
    max_profit_at_most_k,
    max_profit_unlimited,
)

# prices, one trade, days, unlimited, at most two trades
EXAMPLES = [
    ([9, 4, 6, 3, 8, 5], 5, (3, 4), 7, 7),
    ([2, 9, 1, 7], 7, (0, 1), 13, 13),
    ([1, 5, 2, 8, 3, 6], 7, (0, 3), 13, 10),
    ([4, 1, 1, 6, 6], 5, (1, 3), 5, 5),
    ([3, 5, 3, 5], 2, (0, 1), 4, 4),
    ([8, 6, 6, 2], 0, None, 0, 0),
    ([5], 0, None, 0, 0),
    ([], 0, None, 0, 0),
]


def brute_pairs(prices):
    """Return (profit, days) by checking every pair, with the stated tie rule."""
    best, days = 0, None
    for sell in range(len(prices)):
        for buy in range(sell):
            if prices[sell] - prices[buy] > best:
                best, days = prices[sell] - prices[buy], (buy, sell)
    return best, days


def brute_trades(prices, k, start=0, gap=0):
    """Try every set of at most k trades.

    gap=0 lets the next buy share a day with the last sell. gap=1 forbids it.
    """
    best = 0
    if k == 0:
        return 0
    for buy in range(start, len(prices)):
        for sell in range(buy + 1, len(prices)):
            rest = brute_trades(prices, k - 1, sell + gap, gap)
            best = max(best, prices[sell] - prices[buy] + rest)
    return best


class ExampleTests(unittest.TestCase):
    def test_one_trade(self):
        for prices, want, _, _, _ in EXAMPLES:
            with self.subTest(prices=prices):
                self.assertEqual(max_profit(prices), want)

    def test_days(self):
        for prices, _, want, _, _ in EXAMPLES:
            with self.subTest(prices=prices):
                self.assertEqual(best_trade_days(prices), want)

    def test_unlimited(self):
        for prices, _, _, want, _ in EXAMPLES:
            with self.subTest(prices=prices):
                self.assertEqual(max_profit_unlimited(prices), want)

    def test_two_trades(self):
        for prices, _, _, _, want in EXAMPLES:
            with self.subTest(prices=prices):
                self.assertEqual(max_profit_at_most_k(prices, 2), want)


class EdgeTests(unittest.TestCase):
    def test_two_days(self):
        self.assertEqual(max_profit([1, 2]), 1)
        self.assertEqual(max_profit([2, 1]), 0)
        self.assertEqual(best_trade_days([1, 2]), (0, 1))
        self.assertIsNone(best_trade_days([2, 1]))
        self.assertEqual(max_profit_at_most_k([1, 2], 1), 1)

    def test_equal_prices_give_no_trade(self):
        self.assertEqual(max_profit([4, 4, 4]), 0)
        self.assertIsNone(best_trade_days([4, 4, 4]))
        self.assertEqual(max_profit_unlimited([4, 4, 4]), 0)
        self.assertEqual(max_profit_at_most_k([4, 4, 4, 4], 1), 0)

    def test_lowest_price_after_highest(self):
        self.assertEqual(max_profit([5, 10, 1, 3]), 5)
        self.assertEqual(best_trade_days([5, 10, 1, 3]), (0, 1))

    def test_free_stock(self):
        self.assertEqual(max_profit([0, 3]), 3)
        self.assertEqual(max_profit([3, 0, 2]), 2)

    def test_tie_with_two_different_lows(self):
        # Pairs (0, 1) and (2, 3) both earn 4.
        self.assertEqual(best_trade_days([5, 9, 1, 5]), (0, 1))

    def test_k_limits(self):
        prices = [1, 5, 2, 8, 3, 6]
        self.assertEqual(
            [max_profit_at_most_k(prices, k) for k in (0, 1, 2, 3, 4, 10**9)],
            [0, 7, 10, 13, 13, 13],
        )

    def test_negative_k(self):
        for prices in ([], [1, 2, 3]):
            with self.assertRaises(ValueError):
                max_profit_at_most_k(prices, -1)

    def test_inputs_are_not_changed(self):
        prices = [2, 9, 1, 7, 3, 4]
        max_profit(prices)
        best_trade_days(prices)
        max_profit_unlimited(prices)
        max_profit_at_most_k(prices, 1)
        self.assertEqual(prices, [2, 9, 1, 7, 3, 4])


class AdversarialTests(unittest.TestCase):
    def test_k_just_below_and_at_half_the_days(self):
        # Three separate rises, so k = 2 must drop one and k = 3 keeps all.
        prices = [0, 1, 0, 2, 0, 3]
        self.assertEqual(
            [max_profit_at_most_k(prices, k) for k in (1, 2, 3)], [3, 5, 6])
        # An odd number of days rounds the limit down.
        self.assertEqual(
            [max_profit_at_most_k(prices + [0], k) for k in (2, 3)], [5, 6])

    def test_repeated_low_keeps_the_earliest_buy_day(self):
        self.assertEqual(best_trade_days([1, 3, 1, 4, 1, 4]), (0, 3))

    def test_all_negative_prices(self):
        prices = [-5, -2, -9, -1]
        self.assertEqual(max_profit(prices), 8)
        self.assertEqual(best_trade_days(prices), (2, 3))
        self.assertEqual(max_profit_unlimited(prices), 11)
        self.assertEqual(max_profit_at_most_k(prices, 1), 8)


class RandomTests(unittest.TestCase):
    def test_one_trade_against_all_pairs(self):
        rng = random.Random(41)
        for _ in range(3000):
            # Small values make ties common. Negatives check the assumption.
            low = rng.choice([0, 0, -5])
            prices = [rng.randint(low, 6) for _ in range(rng.randint(0, 12))]
            profit, days = brute_pairs(prices)
            self.assertEqual(max_profit(prices), profit, prices)
            self.assertEqual(best_trade_days(prices), days, prices)

    def test_many_trades_against_all_sets(self):
        rng = random.Random(410)
        for _ in range(400):
            prices = [rng.randint(-2, 9) for _ in range(rng.randint(0, 8))]
            n = len(prices)
            self.assertEqual(max_profit_unlimited(prices),
                             brute_trades(prices, n), prices)
            for k in range(5):
                want = brute_trades(prices, k)
                # A ban on same-day sell and buy does not change the answer.
                self.assertEqual(brute_trades(prices, k, gap=1), want)
                self.assertEqual(max_profit_at_most_k(prices, k), want,
                                 (prices, k))

    def test_large_inputs(self):
        n = 100_000
        rising = list(range(n))
        self.assertEqual(max_profit(rising), n - 1)
        self.assertEqual(best_trade_days(rising), (0, n - 1))
        self.assertEqual(max_profit_unlimited(rising), n - 1)
        self.assertEqual(max_profit(rising[::-1]), 0)
        zigzag = [0, 1] * 1000
        self.assertEqual(max_profit_at_most_k(zigzag, 100), 100)


if __name__ == "__main__":
    unittest.main()
