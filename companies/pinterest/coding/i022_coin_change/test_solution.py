import random
import unittest

from solution import (
    coin_change,
    coin_change_huge,
    coin_change_limited,
    coins_used,
    count_ways,
)

BAD_INPUTS = [
    ([1], -1), ([1], 1.0), ([1], True), ([1], "1"), ([1], None),
    ([0], 5), ([1, -5], 5), ([1.0], 5), ([True], 5), ([1, True], 5),
    (["1"], 5), ([0], 0), ([-1], 0),
]


def brute_fewest(coins, limit):
    """Fewest coins for every reachable total up to limit, one coin per wave."""
    fewest = {0: 0}
    wave = {0}
    count = 0
    while wave:
        count += 1
        wave = {t + c for t in wave for c in coins if t + c <= limit}
        wave -= fewest.keys()
        for total in wave:
            fewest[total] = count
    return fewest


def brute_sets(items, amount):
    """Every set that totals amount, as a list from large to small.

    items is a list of (value, available) pairs with different values, from
    the largest value to the smallest.
    """
    if not items:
        return [[]] if amount == 0 else []
    (value, available), rest = items[0], items[1:]
    found = []
    for count in range(min(available, amount // value) + 1):
        for tail in brute_sets(rest, amount - count * value):
            found.append([value] * count + tail)
    return found


def all_sets(coins, amount):
    return brute_sets([(v, amount) for v in sorted(set(coins), reverse=True)], amount)


class BaseTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(coin_change([1, 2, 5], 11), 3)
        self.assertEqual(coin_change([2], 3), -1)
        self.assertEqual(coin_change([1], 0), 0)
        self.assertEqual(coin_change([7], 28), 4)
        self.assertEqual(coin_change([1, 3, 4], 6), 2)

    def test_edges(self):
        self.assertEqual(coin_change([], 0), 0)
        self.assertEqual(coin_change([], 1), -1)
        self.assertEqual(coin_change([5], 4), -1)
        self.assertEqual(coin_change([5], 5), 1)
        self.assertEqual(coin_change([5], 6), -1)
        self.assertEqual(coin_change([1], 1), 1)
        # The answer equals the amount, which is the largest possible count.
        self.assertEqual(coin_change([1], 300), 300)

    def test_largest_first_gets_stuck(self):
        self.assertEqual(coin_change([3, 4], 6), 2)
        self.assertEqual(coin_change([10, 25], 30), 3)

    def test_coins_above_the_target_are_ignored(self):
        # A missing bound check would read the table from its end.
        self.assertEqual(coin_change([4, 5, 10**18], 3), -1)
        self.assertEqual(coin_change([2, 7, 8], 6), 3)
        self.assertEqual(coins_used([2, 7, 8], 6), [2, 2, 2])
        self.assertEqual(count_ways([2, 7, 8], 6), 1)
        self.assertEqual(coin_change_limited({7: 3, 2: 3}, 6), 3)

    def test_order_repeats_and_iterators(self):
        self.assertEqual(coin_change([4, 1, 3, 4, 1], 6), 2)
        self.assertEqual(coin_change(iter([5, 2, 1]), 11), 3)

    def test_input_is_not_changed(self):
        coins = [5, 1, 2, 5]
        coin_change(coins, 11)
        coins_used(coins, 11)
        count_ways(coins, 11)
        coin_change_huge(coins, 11)
        self.assertEqual(coins, [5, 1, 2, 5])

    def test_largest_allowed_target(self):
        self.assertEqual(coin_change([1, 2, 5], 10_000), 2000)
        self.assertEqual(coin_change([1], 10_000), 10_000)
        self.assertEqual(coin_change([2, 4, 6], 9_999), -1)

    def test_random(self):
        rng = random.Random(322)
        for _ in range(150):
            coins = [rng.randint(1, 25) for _ in range(rng.randint(1, 4))]
            fewest = brute_fewest(coins, 60)
            for amount in range(61):
                self.assertEqual(
                    coin_change(coins, amount), fewest.get(amount, -1), (coins, amount)
                )


class InvalidInputTests(unittest.TestCase):
    def test_coin_lists(self):
        for function in (coin_change, coins_used, count_ways, coin_change_huge):
            for coins, amount in BAD_INPUTS:
                with self.subTest(function=function.__name__, coins=coins, amount=amount):
                    with self.assertRaises(ValueError):
                        function(coins, amount)

    def test_stock(self):
        for stock, amount in [({1: 1}, -1), ({1: 1}, 1.5), ({1: 1}, True),
                              ({0: 1}, 5), ({-5: 1}, 5), ({5: -1}, 5),
                              ({5: 1.0}, 5), ({5: True}, 5), ({5: -1}, 0)]:
            with self.subTest(stock=stock, amount=amount):
                with self.assertRaises(ValueError):
                    coin_change_limited(stock, amount)


class CoinsUsedTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(coins_used([1, 2, 5], 11), [5, 5, 1])
        self.assertEqual(coins_used([1, 3, 4, 5], 8), [5, 3])
        self.assertIsNone(coins_used([2], 3))
        self.assertEqual(coins_used([2], 0), [])

    def test_edges(self):
        self.assertEqual(coins_used([], 0), [])
        self.assertIsNone(coins_used([], 1))
        self.assertEqual(coins_used([5], 5), [5])
        self.assertEqual(coins_used([1, 3, 4], 6), [3, 3])

    def test_random(self):
        rng = random.Random(1322)
        for _ in range(400):
            coins = [rng.randint(1, 12) for _ in range(rng.randint(1, 4))]
            amount = rng.randint(0, 30)
            sets = all_sets(coins, amount)
            expected = min(sets, key=lambda s: (len(s), [-c for c in s]), default=None)
            self.assertEqual(coins_used(coins, amount), expected, (coins, amount))


class LimitedTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(coin_change_limited({25: 1, 10: 3}, 30), 3)
        self.assertEqual(coin_change_limited({25: 1, 10: 2}, 30), -1)
        self.assertEqual(coin_change_limited({25: 1, 10: 2, 1: 5}, 30), 6)

    def test_edges(self):
        self.assertEqual(coin_change_limited({}, 0), 0)
        self.assertEqual(coin_change_limited({5: 2}, 0), 0)
        self.assertEqual(coin_change_limited({}, 5), -1)
        self.assertEqual(coin_change_limited({5: 0}, 5), -1)
        self.assertEqual(coin_change_limited({5: 1}, 5), 1)
        self.assertEqual(coin_change_limited({5: 1}, 10), -1)

    def test_every_count_of_one_value(self):
        for available in range(20):
            for wanted in range(22):
                expected = wanted if wanted <= available else -1
                self.assertEqual(coin_change_limited({3: available}, 3 * wanted), expected)

    def test_input_is_not_changed(self):
        stock = {25: 1, 10: 3}
        coin_change_limited(stock, 30)
        self.assertEqual(stock, {25: 1, 10: 3})

    def test_random(self):
        rng = random.Random(2322)
        for _ in range(500):
            values = rng.sample(range(1, 16), rng.randint(1, 4))
            stock = {value: rng.randint(0, 5) for value in values}
            amount = rng.randint(0, 60)
            sets = brute_sets(sorted(stock.items(), reverse=True), amount)
            expected = min(map(len, sets), default=-1)
            self.assertEqual(coin_change_limited(stock, amount), expected, (stock, amount))

    def test_large_stock_agrees_with_base_problem(self):
        for amount in range(80):
            self.assertEqual(
                coin_change_limited({4: 10**9, 7: 10**9, 9: 10**9}, amount),
                coin_change([4, 7, 9], amount),
            )


class CountWaysTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_ways([1, 2, 5], 5), 4)
        self.assertEqual(count_ways([2], 3), 0)
        self.assertEqual(count_ways([2], 0), 1)

    def test_edges(self):
        self.assertEqual(count_ways([], 0), 1)
        self.assertEqual(count_ways([], 3), 0)
        self.assertEqual(count_ways([3], 3), 1)
        # 1 + 2 and 2 + 1 are one way, and a repeated value changes nothing.
        self.assertEqual(count_ways([1, 2], 3), 2)
        self.assertEqual(count_ways([2, 1, 2], 3), 2)

    def test_random(self):
        rng = random.Random(518)
        for _ in range(300):
            coins = [rng.randint(1, 12) for _ in range(rng.randint(1, 4))]
            amount = rng.randint(0, 30)
            self.assertEqual(
                count_ways(coins, amount), len(all_sets(coins, amount)), (coins, amount)
            )


class HugeTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(coin_change_huge([1, 3, 4], 10**18 + 2), 250000000000000001)
        self.assertEqual(coin_change_huge([6, 10], 10**18 + 1), -1)

    def test_edges(self):
        self.assertEqual(coin_change_huge([], 0), 0)
        self.assertEqual(coin_change_huge([], 10**18), -1)
        self.assertEqual(coin_change_huge([1], 10**18), 10**18)
        self.assertEqual(coin_change_huge([100], 10**18), 10**16)
        self.assertEqual(coin_change_huge([100], 10**18 + 1), -1)

    def test_many_smaller_coins_are_needed(self):
        # A remainder of 1 needs ninety-nine 99s, because 99 * 99 = 9801.
        self.assertEqual(coin_change_huge([99, 100], 9801), 99)
        self.assertEqual(coin_change_huge([99, 100], 9801 + 100 * 10**9), 99 + 10**9)

    def test_targets_around_the_most_that_smaller_coins_make(self):
        for coins in ([29, 30], [7, 29, 30], [6, 10, 15], [30, 28]):
            top = max(coins)
            edge = (top - 1) ** 2
            fewest = brute_fewest(coins, edge + 2 * top)
            for amount in range(edge - top, edge + 2 * top + 1):
                self.assertEqual(
                    coin_change_huge(coins, amount), fewest.get(amount, -1), (coins, amount)
                )

    def test_every_small_case_agrees_with_brute_force(self):
        for largest in range(1, 9):
            for mask in range(2 ** (largest - 1)):
                coins = [v for v in range(1, largest) if mask >> (v - 1) & 1] + [largest]
                fewest = brute_fewest(coins, 100)
                for amount in range(101):
                    self.assertEqual(
                        coin_change_huge(coins, amount), fewest.get(amount, -1),
                        (coins, amount),
                    )

    def test_random_larger_coins(self):
        rng = random.Random(3322)
        for _ in range(25):
            coins = rng.sample(range(2, 31), rng.randint(2, 4))
            fewest = brute_fewest(coins, 1500)
            for amount in range(700, 1501, 7):
                self.assertEqual(
                    coin_change_huge(coins, amount), fewest.get(amount, -1), (coins, amount)
                )


if __name__ == "__main__":
    unittest.main()
