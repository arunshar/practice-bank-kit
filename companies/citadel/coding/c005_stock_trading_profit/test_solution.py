"""Tests for c005. They import only the public names of the module solution."""
import random
import unittest

from solution import (
    max_profit_any_trades,
    max_profit_at_most_k,
    max_profit_at_most_k_large,
    max_profit_one_trade,
    max_profit_with_rules,
)

EXAMPLE = [5, 3, 8, 6, 11, 4, 9]


def brute(prices, limit, fee=0, cooldown=False):
    """Try every legal list of (buy day, sell day) pairs."""
    n = len(prices)
    wait = 2 if cooldown else 0

    def best_from(first_day, left):
        best = 0
        if left == 0:
            return best
        for buy in range(first_day, n):
            for sell in range(buy + 1, n):
                gain = prices[sell] - prices[buy] - fee
                best = max(best, gain + best_from(sell + wait, left - 1))
        return best

    return best_from(0, limit)


class ExampleTests(unittest.TestCase):
    def test_level_1(self):
        self.assertEqual(max_profit_one_trade(EXAMPLE), 8)

    def test_level_2(self):
        self.assertEqual(max_profit_any_trades(EXAMPLE), 15)

    def test_level_3(self):
        for k, expected in [(0, 0), (1, 8), (2, 13), (3, 15), (4, 15), (10**12, 15)]:
            with self.subTest(k=k):
                self.assertEqual(max_profit_at_most_k(EXAMPLE, k), expected)
                self.assertEqual(max_profit_at_most_k_large(EXAMPLE, k), expected)

    def test_rules(self):
        self.assertEqual(max_profit_with_rules(EXAMPLE), 15)
        self.assertEqual(max_profit_with_rules(EXAMPLE, fee=3), 7)
        self.assertEqual(max_profit_with_rules(EXAMPLE, cooldown=True), 10)
        self.assertEqual(max_profit_with_rules(EXAMPLE, fee=3, cooldown=True), 5)
        self.assertEqual(max_profit_with_rules(EXAMPLE, max_trades=2), 13)
        self.assertEqual(max_profit_with_rules(EXAMPLE, 1, 1, True), 7)

    def test_no_rise_and_tiny_lists(self):
        for prices in ([], [6], [9, 7, 4, 2], [4, 4, 4], [5, 1]):
            with self.subTest(prices=prices):
                self.assertEqual(max_profit_one_trade(prices), 0)
                self.assertEqual(max_profit_any_trades(prices), 0)
                for k in (0, 1, 5):
                    self.assertEqual(max_profit_at_most_k(prices, k), 0)
                    self.assertEqual(max_profit_at_most_k_large(prices, k), 0)
                    self.assertEqual(max_profit_with_rules(prices, k, 1, True), 0)
                self.assertEqual(max_profit_with_rules(prices), 0)


class EdgeTests(unittest.TestCase):
    def test_sale_must_follow_purchase(self):
        # The highest price comes before the lowest one.
        self.assertEqual(max_profit_one_trade([10, 1, 4]), 3)

    def test_best_day_pair_uses_an_earlier_low(self):
        # A new low after the best pair must not spoil the answer.
        self.assertEqual(max_profit_one_trade([3, 9, 1, 6]), 6)

    def test_negative_prices(self):
        prices = [-2, -5, 1, -3]
        self.assertEqual(max_profit_one_trade(prices), 6)
        self.assertEqual(max_profit_any_trades(prices), 6)
        self.assertEqual(max_profit_at_most_k(prices, 1), 6)
        self.assertEqual(max_profit_at_most_k_large(prices, 1), 6)
        # An open position at the end earns nothing.
        self.assertEqual(max_profit_any_trades([-1, -4]), 0)
        self.assertEqual(max_profit_with_rules([-1, -4], cooldown=True), 0)

    def test_limit_boundary_at_half_the_days(self):
        # Three separate rises need exactly n / 2 = 3 trades.
        prices = [1, 5, 2, 6, 3, 7]
        self.assertEqual(max_profit_at_most_k(prices, 2), 9)
        self.assertEqual(max_profit_at_most_k(prices, 3), 12)
        self.assertEqual(max_profit_at_most_k(prices, 4), 12)
        self.assertEqual(max_profit_at_most_k_large(prices, 2), 9)
        self.assertEqual(max_profit_with_rules(prices, 2), 9)
        self.assertEqual(max_profit_with_rules(prices, 3), 12)

    def test_steady_rise_needs_one_trade(self):
        self.assertEqual(max_profit_at_most_k([1, 2, 3, 4, 5, 6], 1), 5)
        self.assertEqual(max_profit_at_most_k_large([1, 2, 2, 4, 5, 6], 1), 5)

    def test_fee_tie_and_one_fee_per_trade(self):
        self.assertEqual(max_profit_with_rules([1, 4], fee=3), 0)
        self.assertEqual(max_profit_with_rules([1, 4], fee=2), 1)
        # A long rise is one trade, so it pays the fee once.
        self.assertEqual(max_profit_with_rules([1, 3, 5, 7], fee=1), 5)

    def test_cooldown_boundary(self):
        # Sell on day 1. Day 2 is blocked, and day 3 is allowed.
        self.assertEqual(max_profit_with_rules([1, 5, 1, 5], cooldown=True), 4)
        self.assertEqual(max_profit_with_rules([1, 5, 9, 1, 5], cooldown=True), 8)
        self.assertEqual(max_profit_with_rules([1, 5, 5, 1, 5], cooldown=True), 8)
        self.assertEqual(max_profit_with_rules([1, 5, 3, 1, 5], 2, 0, True), 8)

    def test_cooldown_with_a_binding_limit(self):
        prices = [1, 5, 3, 1, 5, 3, 1, 5]
        self.assertEqual(max_profit_with_rules(prices, 1, 0, True), 4)
        self.assertEqual(max_profit_with_rules(prices, 2, 0, True), 8)
        self.assertEqual(max_profit_with_rules(prices, 3, 0, True), 12)

    def test_input_is_unchanged(self):
        prices = list(EXAMPLE)
        max_profit_one_trade(prices)
        max_profit_any_trades(prices)
        max_profit_at_most_k(prices, 2)
        max_profit_at_most_k_large(prices, 2)
        max_profit_with_rules(prices, 2, 1, True)
        self.assertEqual(prices, EXAMPLE)


class ValidationTests(unittest.TestCase):
    def test_bad_limit(self):
        for bad in (-1, 1.5, "2", True):
            for prices in (EXAMPLE, []):
                with self.subTest(bad=bad, prices=prices):
                    with self.assertRaises(ValueError):
                        max_profit_at_most_k(prices, bad)
                    with self.assertRaises(ValueError):
                        max_profit_at_most_k_large(prices, bad)
                    with self.assertRaises(ValueError):
                        max_profit_with_rules(prices, max_trades=bad)

    def test_bad_fee(self):
        for bad in (-1, 0.5, None, False):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                max_profit_with_rules(EXAMPLE, fee=bad)

    def test_bad_price(self):
        for prices in ([1, 2.5], [1, float("nan"), 3], ["1"], [True, 4], [None]):
            for call in (
                lambda p: max_profit_one_trade(p),
                lambda p: max_profit_any_trades(p),
                lambda p: max_profit_at_most_k(p, 1),
                lambda p: max_profit_at_most_k_large(p, 1),
                lambda p: max_profit_with_rules(p),
            ):
                with self.subTest(prices=prices), self.assertRaises(ValueError):
                    call(prices)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(5005)
        for _ in range(500):
            n = rng.randint(0, 8)
            top = rng.choice([2, 5, 20])
            prices = [rng.randint(-1, top) for _ in range(n)]
            k = rng.randint(0, 5)
            fee = rng.randint(0, 4)
            with self.subTest(prices=prices, k=k, fee=fee):
                self.assertEqual(max_profit_one_trade(prices), brute(prices, 1))
                self.assertEqual(max_profit_any_trades(prices), brute(prices, n))
                expected = brute(prices, k)
                self.assertEqual(max_profit_at_most_k(prices, k), expected)
                self.assertEqual(max_profit_at_most_k_large(prices, k), expected)
                for cooldown in (False, True):
                    self.assertEqual(
                        max_profit_with_rules(prices, None, fee, cooldown),
                        brute(prices, n, fee, cooldown),
                    )
                    self.assertEqual(
                        max_profit_with_rules(prices, k, fee, cooldown),
                        brute(prices, k, fee, cooldown),
                    )

    def test_two_level_3_versions_agree_on_longer_lists(self):
        rng = random.Random(77)
        for _ in range(60):
            n = rng.randint(20, 90)
            prices = [rng.randint(0, 30) for _ in range(n)]
            k = rng.randint(1, n // 2)
            with self.subTest(prices=prices, k=k):
                expected = max_profit_at_most_k(prices, k)
                self.assertEqual(max_profit_at_most_k_large(prices, k), expected)
                self.assertEqual(max_profit_with_rules(prices, k), expected)


class AdversarialTests(unittest.TestCase):
    def test_trade_limit_equals_a_cheapest_fee_per_trade(self):
        # A fee c per trade, refunded k times, bounds the limited profit from above.
        # The best c reaches it. No table over the trade count is involved.
        rng = random.Random(31)
        for _ in range(60):
            n = rng.randint(2, 60)
            prices = [rng.randint(-15, 15) for _ in range(n)]
            by_fee = [max_profit_with_rules(prices, fee=c) for c in range(31)]
            for k in range(n // 2 + 2):
                expected = min(value + c * k for c, value in enumerate(by_fee))
                with self.subTest(prices=prices, k=k):
                    self.assertEqual(max_profit_at_most_k(prices, k), expected)
                    self.assertEqual(max_profit_at_most_k_large(prices, k), expected)

    def test_equal_lows_and_equal_highs(self):
        self.assertEqual(max_profit_at_most_k_large([1, 5, 1, 5, 1, 5], 2), 8)
        self.assertEqual(max_profit_at_most_k_large([1, 5, 2, 5, 3, 5], 1), 4)
        self.assertEqual(max_profit_at_most_k_large([1, 5, 2, 5, 3, 5], 2), 7)

    def test_nested_pairs_in_a_long_list(self):
        # Every rise sits inside the one before it: low climbs and high falls.
        prices = []
        for step in range(50_000):
            prices += [step, 200_000 - step]
        self.assertEqual(max_profit_at_most_k_large(prices, 1), 200_000)
        self.assertEqual(max_profit_at_most_k_large(prices, 3), 200_000 + 199_998 + 199_996)

    def test_huge_prices_stay_exact(self):
        big = 10**30
        self.assertEqual(max_profit_at_most_k([0, big, 1, big + 1, 0, 1], 2), 2 * big)
        self.assertEqual(max_profit_with_rules([0, big], fee=big - 1), 1)

    def test_fee_larger_than_every_gain(self):
        for cooldown in (False, True):
            self.assertEqual(max_profit_with_rules(EXAMPLE, 2, 100, cooldown), 0)
            self.assertEqual(max_profit_with_rules(EXAMPLE, None, 100, cooldown), 0)


class SizeTests(unittest.TestCase):
    def test_long_list(self):
        prices = [day % 2 for day in range(200_000)]
        self.assertEqual(max_profit_one_trade(prices), 1)
        self.assertEqual(max_profit_any_trades(prices), 100_000)
        self.assertEqual(max_profit_at_most_k(prices, 10**15), 100_000)
        self.assertEqual(max_profit_with_rules(prices, 10**15), 100_000)

    def test_large_list_and_large_limit(self):
        # Each peak is below every earlier low, so no trade can span two rises,
        # and the answer is the sum of the k largest rises.
        rng = random.Random(9)
        rises = [rng.randint(1, 1000) for _ in range(50_000)]
        prices = []
        base = 2_000 * len(rises)
        for rise in rises:
            prices += [base, base + rise]
            base -= 2_000
        k = 20_000
        expected = sum(sorted(rises, reverse=True)[:k])
        self.assertEqual(max_profit_at_most_k_large(prices, k), expected)


if __name__ == "__main__":
    unittest.main()
