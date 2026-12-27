"""Tests for f037. Every brute force lives in this file."""

import itertools
import random
import unittest

from solution import (
    COIN_VALUES,
    exchange_plan,
    min_coins_exchanged,
    min_coins_exchanged_any,
    min_coins_exchanged_wallet,
)

COINS = (1, 5, 10, 50, 100, 200)


def cheapest_by_rounds(limit, coins):
    """Map each amount in 0..limit to its fewest coins, by trying every step."""
    span = limit + 3 * max(coins)
    best = {0: 0}
    frontier = [0]
    steps = 0
    while frontier:
        steps += 1
        reached = []
        for total in frontier:
            for coin in coins:
                for after in (total + coin, total - coin):
                    if -span <= after <= span and after not in best:
                        best[after] = steps
                        reached.append(after)
        frontier = reached
    return {n: best.get(n) for n in range(limit + 1)}


def fewest_exact(amount):
    """Fewest coins that total amount, with no change."""
    best = [0]
    for total in range(1, amount + 1):
        best.append(1 + min(best[total - c] for c in COINS if c <= total))
    return best


def wallet_brute(n, wallet, exact):
    """Try every subset of the wallet. exact[r] is the cost of change r."""
    values = list(wallet)
    best = None
    for counts in itertools.product(*(range(wallet[v] + 1) for v in values)):
        paid = sum(v * c for v, c in zip(values, counts))
        if paid >= n:
            cost = sum(counts) + exact[paid - n]
            if best is None or cost < best:
                best = cost
    return best


BAD_AMOUNTS = (-1, 2.0, "4", None, True, False)


class TestMinCoins(unittest.TestCase):
    def test_coin_values(self):
        self.assertEqual(COIN_VALUES, COINS)

    def test_examples(self):
        for n, want in ((4, 2), (0, 0), (3, 3), (45, 2), (15, 2), (195, 2), (388, 5)):
            with self.subTest(n=n):
                self.assertEqual(min_coins_exchanged(n), want)

    def test_single_coins(self):
        for coin in COINS:
            self.assertEqual(min_coins_exchanged(coin), 1)

    def test_every_small_amount(self):
        want = cheapest_by_rounds(1500, COINS)
        for n in range(1501):
            self.assertEqual(min_coins_exchanged(n), want[n], n)

    def test_large_amounts(self):
        self.assertEqual(min_coins_exchanged(200 * 10**18), 10**18)
        self.assertEqual(min_coins_exchanged(200 * 10**18 - 1), 10**18 + 1)
        small = cheapest_by_rounds(399, COINS)
        rng = random.Random(37)
        for _ in range(200):
            r, q = rng.randrange(200, 400), rng.randrange(10**15)
            self.assertEqual(min_coins_exchanged(200 * q + r), q + small[r])

    def test_rounding_ties_need_both_choices(self):
        # Each amount sits halfway at some coin, and the right direction differs.
        for n, want in ((5, 1), (25, 3), (45, 2), (95, 2), (145, 3), (150, 2), (195, 2)):
            with self.subTest(n=n):
                self.assertEqual(min_coins_exchanged(n), want)

    def test_invalid(self):
        for bad in BAD_AMOUNTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                min_coins_exchanged(bad)


class TestPlan(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(exchange_plan(4), ({5: 1}, {1: 1}))
        self.assertEqual(exchange_plan(0), ({}, {}))
        self.assertEqual(exchange_plan(45), ({50: 1}, {5: 1}))
        self.assertEqual(exchange_plan(388), ({200: 2}, {10: 1, 1: 2}))

    def test_tie_hands_over_least(self):
        self.assertEqual(exchange_plan(3), ({1: 3}, {}))
        self.assertEqual(exchange_plan(30), ({10: 3}, {}))
        self.assertEqual(exchange_plan(150), ({100: 1, 50: 1}, {}))

    def test_huge_amount(self):
        n = 200 * 10**18
        self.assertEqual(exchange_plan(n - 1), ({200: 10**18}, {1: 1}))
        self.assertEqual(exchange_plan(n + 3), ({200: 10**18, 1: 3}, {}))

    def test_order_of_keys(self):
        paid, returned = exchange_plan(388)
        self.assertEqual(list(returned), [10, 1])
        self.assertEqual(list(exchange_plan(361)[0]), sorted(exchange_plan(361)[0], reverse=True))
        self.assertEqual(list(exchange_plan(166)[0]), [100, 50, 10, 5, 1])
        self.assertEqual(list(paid), [200])

    def test_plan_is_cheapest_with_least_money(self):
        exact = fewest_exact(1500)
        for n in range(700):
            paid, returned = exchange_plan(n)
            for part in (paid, returned):
                self.assertTrue(all(c in COINS and k > 0 for c, k in part.items()))
            money = sum(c * k for c, k in paid.items())
            back = sum(c * k for c, k in returned.items())
            self.assertEqual(money - back, n)
            # Try every amount handed over; min keeps the least money on ties.
            want = min((exact[p] + exact[p - n], p) for p in range(n, n + 450))
            got = (sum(paid.values()) + sum(returned.values()), money)
            self.assertEqual(got, want, n)

    def test_invalid(self):
        for bad in BAD_AMOUNTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                exchange_plan(bad)


class TestAnyCoins(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_coins_exchanged_any(1, [3, 5]), 3)
        self.assertEqual(min_coins_exchanged_any(9, [4, 6]), None)
        self.assertEqual(min_coins_exchanged_any(6, [1, 7, 10]), 2)

    def test_edges(self):
        self.assertEqual(min_coins_exchanged_any(0, []), 0)
        self.assertIsNone(min_coins_exchanged_any(5, []))
        self.assertEqual(min_coins_exchanged_any(0, [7]), 0)
        self.assertEqual(min_coins_exchanged_any(7, [7, 7]), 1)
        self.assertEqual(min_coins_exchanged_any(1, [100, 99]), 2)
        self.assertEqual(min_coins_exchanged_any(99, iter([100, 1])), 2)

    def test_matches_base(self):
        for n in range(0, 900, 7):
            self.assertEqual(min_coins_exchanged_any(n, COINS), min_coins_exchanged(n))

    def test_random(self):
        rng = random.Random(3737)
        for _ in range(150):
            coins = [rng.randint(1, 25) for _ in range(rng.randint(1, 4))]
            want = cheapest_by_rounds(60, coins)
            for n in range(61):
                self.assertEqual(min_coins_exchanged_any(n, coins), want[n], (n, coins))

    def test_invalid(self):
        for bad in BAD_AMOUNTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                min_coins_exchanged_any(bad, [1])
        for bad in (0, -5, 1.0, "1", True):
            with self.subTest(coin=bad), self.assertRaises(ValueError):
                min_coins_exchanged_any(0, [1, bad])


class TestWallet(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_coins_exchanged_wallet(4, {1: 4}), 4)
        self.assertEqual(min_coins_exchanged_wallet(4, {200: 1}), 9)
        self.assertIsNone(min_coins_exchanged_wallet(4, {1: 3}))
        self.assertEqual(min_coins_exchanged_wallet(4, {1: 4, 5: 1}), 2)

    def test_edges(self):
        self.assertEqual(min_coins_exchanged_wallet(0, {}), 0)
        self.assertIsNone(min_coins_exchanged_wallet(1, {}))
        self.assertIsNone(min_coins_exchanged_wallet(1, {200: 0}))
        self.assertEqual(min_coins_exchanged_wallet(200, {200: 1}), 1)
        self.assertEqual(min_coins_exchanged_wallet(1, {200: 1}), 12)

    def test_random(self):
        rng = random.Random(373)
        exact = fewest_exact(1200)
        for _ in range(250):
            wallet = {c: rng.randint(0, 3) for c in COINS if rng.random() < 0.7}
            total = sum(c * k for c, k in wallet.items())
            n = rng.randint(0, total + 3)
            got = min_coins_exchanged_wallet(n, wallet)
            self.assertEqual(got, wallet_brute(n, wallet, exact), (n, wallet))
            self.assertEqual(got is None, total < n)

    def test_change_of_199_is_reachable(self):
        # The largest change that the search has to try: 199 back is 10 coins.
        self.assertEqual(min_coins_exchanged_wallet(1, {200: 5}), 12)
        self.assertEqual(min_coins_exchanged_wallet(201, {200: 5}), 13)

    def test_full_wallet_matches_base(self):
        wallet = {c: 50 for c in COINS}
        for n in range(1000):
            self.assertEqual(min_coins_exchanged_wallet(n, wallet), min_coins_exchanged(n))

    def test_invalid(self):
        for bad in BAD_AMOUNTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                min_coins_exchanged_wallet(bad, {1: 1})
        for wallet in ({2: 1}, {0: 1}, {-1: 1}, {True: 1}, {1.0: 1}, {1: -1}, {1: True}, {1: 1.5}):
            with self.subTest(wallet=wallet), self.assertRaises(ValueError):
                min_coins_exchanged_wallet(0, wallet)


if __name__ == "__main__":
    unittest.main()
