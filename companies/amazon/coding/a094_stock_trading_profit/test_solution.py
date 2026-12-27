import random
import unittest

from solution import (
    max_profit,
    max_profit_general,
    max_profit_single,
    max_profit_unlimited,
    max_profit_with_fee,
)


def brute_force(prices, limit, fee, first_day=0):
    """Try every legal list of transactions."""
    best = 0
    if limit == 0:
        return best
    for buy in range(first_day, len(prices)):
        for sell in range(buy + 1, len(prices)):
            gain = prices[sell] - prices[buy] - fee
            best = max(best, gain + brute_force(prices, limit - 1, fee, sell))
    return best


ONE_ARGUMENT = [
    ("single", max_profit_single),
    ("unlimited", max_profit_unlimited),
    ("merged one", lambda prices: max_profit(prices, False)),
    ("merged many", lambda prices: max_profit(prices, True)),
    ("fee", lambda prices: max_profit_with_fee(prices, 0)),
    ("general", lambda prices: max_profit_general(prices, 1, 0)),
    ("general no limit", lambda prices: max_profit_general(prices, None, 0)),
]


class ExampleTests(unittest.TestCase):
    def check_both(self, prices, single, unlimited):
        self.assertEqual(max_profit_single(prices), single)
        self.assertEqual(max_profit_unlimited(prices), unlimited)
        self.assertEqual(max_profit(prices, False), single)
        self.assertEqual(max_profit(prices, True), unlimited)

    def test_example_1(self):
        self.check_both([5, 2, 6, 3, 8, 1], 6, 9)

    def test_example_2_never_rises(self):
        self.check_both([9, 7, 4, 4], 0, 0)

    def test_example_3_always_rises(self):
        self.check_both([1, 4, 6], 5, 5)

    def test_fee_examples(self):
        prices = [5, 2, 6, 3, 8, 1]
        for fee, expected in [(0, 9), (2, 5), (3, 3), (4, 2), (6, 0)]:
            with self.subTest(fee=fee):
                self.assertEqual(max_profit_with_fee(prices, fee), expected)

    def test_general_examples(self):
        prices = [1, 5, 2, 8, 3, 9]
        cases = [(1, 0, 8), (2, 0, 13), (3, 0, 16), (None, 1, 13)]
        for limit, fee, expected in cases:
            with self.subTest(limit=limit, fee=fee):
                self.assertEqual(max_profit_general(prices, limit, fee), expected)


class EdgeTests(unittest.TestCase):
    def test_fee_is_paid_once_for_a_long_rise(self):
        prices = [1, 2, 3, 4]
        self.assertEqual(max_profit_with_fee(prices, 1), 2)
        self.assertEqual(max_profit_general(prices, 1, 1), 2)
        self.assertEqual(max_profit_general(prices, None, 1), 2)

    def test_gain_equal_to_fee_adds_nothing(self):
        self.assertEqual(max_profit_with_fee([3, 7], 4), 0)
        self.assertEqual(max_profit_with_fee([3, 8], 4), 1)
        self.assertEqual(max_profit_general([3, 7, 1, 9], 1, 4), 4)

    def test_limit_with_fee(self):
        prices = [1, 5, 2, 8, 3, 9]
        self.assertEqual(max_profit_general(prices, 1, 2), 6)
        self.assertEqual(max_profit_general(prices, 2, 2), 9)
        self.assertEqual(max_profit_general(prices, 0, 0), 0)

    def test_tuple_input(self):
        for name, function in ONE_ARGUMENT:
            with self.subTest(name=name):
                self.assertEqual(function((2, 9)), 7)

    def test_no_trade_is_possible(self):
        for name, function in ONE_ARGUMENT:
            for prices in ([], [7]):
                with self.subTest(name=name, prices=prices):
                    self.assertEqual(function(prices), 0)

    def test_two_days(self):
        for name, function in ONE_ARGUMENT:
            with self.subTest(name=name):
                self.assertEqual(function([3, 10]), 7)
                self.assertEqual(function([10, 3]), 0)
                self.assertEqual(function([4, 4]), 0)

    def test_zero_price_is_valid(self):
        for name, function in ONE_ARGUMENT:
            with self.subTest(name=name):
                self.assertEqual(function([0, 5]), 5)
                self.assertEqual(function([5, 0]), 0)

    def test_highest_price_before_lowest_price(self):
        self.assertEqual(max_profit_single([10, 1, 4]), 3)

    def test_sale_and_purchase_may_share_a_day(self):
        # The gain is 1 on each of two days in a row.
        self.assertEqual(max_profit_unlimited([1, 2, 3]), 2)
        self.assertEqual(max_profit_general([1, 2, 3], 2, 0), 2)

    def test_gain_against_fee(self):
        self.assertEqual(max_profit_with_fee([1, 5], 3), 1)
        self.assertEqual(max_profit_with_fee([1, 5], 4), 0)
        self.assertEqual(max_profit_with_fee([1, 5], 5), 0)

    def test_steady_rise_pays_one_fee(self):
        self.assertEqual(max_profit_with_fee([1, 2, 3, 4, 5], 2), 2)

    def test_limits_at_the_ends(self):
        prices = [1, 5, 2, 8, 3, 9]
        self.assertEqual(max_profit_general(prices, 0, 0), 0)
        self.assertEqual(max_profit_general([], 0, 0), 0)
        self.assertEqual(max_profit_general(prices, 4, 0), 16)
        self.assertEqual(max_profit_general(prices, 10**9, 0), 16)

    def test_limit_and_fee_together(self):
        self.assertEqual(max_profit_general([1, 5, 2, 8, 3, 9], 2, 1), 11)

    def test_limit_just_below_and_at_half_the_days(self):
        # Three separate rises of 1, 2 and 3 on six days.
        prices = [0, 1, 0, 2, 0, 3]
        for limit, expected in [(1, 3), (2, 5), (3, 6), (4, 6)]:
            with self.subTest(limit=limit):
                self.assertEqual(max_profit_general(prices, limit, 0), expected)

    def test_fee_can_make_two_rises_into_one_trade(self):
        # Two trades earn 5 - 3 and 5 - 3. One long trade earns 9 - 3.
        self.assertEqual(max_profit_with_fee([1, 6, 5, 10], 3), 6)
        # The dip of 3 equals the fee, so both plans earn 9.
        self.assertEqual(max_profit_with_fee([1, 8, 5, 13], 3), 9)

    def test_plateaus_and_repeated_prices(self):
        prices = [2, 2, 5, 5, 1, 1, 4, 4]
        self.assertEqual(max_profit_single(prices), 3)
        self.assertEqual(max_profit_unlimited(prices), 6)
        self.assertEqual(max_profit(prices, False), 3)
        self.assertEqual(max_profit(prices, True), 6)
        self.assertEqual(max_profit_with_fee(prices, 3), 0)

    def test_input_is_not_changed(self):
        prices = [5, 2, 6, 3, 8, 1]
        for _, function in ONE_ARGUMENT:
            function(prices)
        self.assertEqual(prices, [5, 2, 6, 3, 8, 1])


class ValidationTests(unittest.TestCase):
    def test_bad_price(self):
        for name, function in ONE_ARGUMENT:
            for prices in ([-1], [3, -1], [3, -1, 4], [1.5, 2], ["1"], [True, 2], [None]):
                with self.subTest(name=name, prices=prices):
                    with self.assertRaises(ValueError):
                        function(prices)

    def test_bad_fee(self):
        for fee in (-1, 0.5, None, True):
            with self.subTest(fee=fee):
                with self.assertRaises(ValueError):
                    max_profit_with_fee([1, 2], fee)
                with self.assertRaises(ValueError):
                    max_profit_with_fee([], fee)
                with self.assertRaises(ValueError):
                    max_profit_general([1, 2], 1, fee)

    def test_bad_limit(self):
        for limit in (-1, 1.0, "2", True):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    max_profit_general([1, 2], limit, 0)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(94)
        for _ in range(600):
            size = rng.randint(0, 8)
            prices = [rng.randint(0, 12) for _ in range(size)]
            fee = rng.randint(0, 5)
            limit = rng.randint(0, 5)
            with self.subTest(prices=prices, fee=fee, limit=limit):
                single = brute_force(prices, 1, 0)
                unlimited = brute_force(prices, size, 0)
                self.assertEqual(max_profit_single(prices), single)
                self.assertEqual(max_profit(prices, False), single)
                self.assertEqual(max_profit_unlimited(prices), unlimited)
                self.assertEqual(max_profit(prices, True), unlimited)
                with_fee = brute_force(prices, size, fee)
                self.assertEqual(max_profit_with_fee(prices, fee), with_fee)
                self.assertEqual(max_profit_general(prices, None, fee), with_fee)
                self.assertEqual(
                    max_profit_general(prices, limit, fee),
                    brute_force(prices, limit, fee),
                )


class LargeInputTests(unittest.TestCase):
    def test_long_zigzag(self):
        prices = [0, 10**9] * 100_000
        self.assertEqual(max_profit_single(prices), 10**9)
        self.assertEqual(max_profit_unlimited(prices), 10**14)
        self.assertEqual(max_profit(prices, False), 10**9)
        self.assertEqual(max_profit(prices, True), 10**14)
        self.assertEqual(max_profit_with_fee(prices, 1), 100_000 * (10**9 - 1))
        self.assertEqual(max_profit_general(prices, 3, 0), 3 * 10**9)
        self.assertEqual(max_profit_general(prices, 10**9, 0), 10**14)

class AdversarialTests(unittest.TestCase):
    def test_prices_beyond_machine_integers(self):
        big = 10**30
        for name, function in ONE_ARGUMENT:
            with self.subTest(name=name):
                self.assertEqual(function([big, big + 1]), 1)

    def test_non_ascii_digits_are_not_prices(self):
        for name, function in ONE_ARGUMENT:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    function([1, "\u0663"])

    def test_odd_length_at_the_limit_boundary(self):
        # Seven days hold at most three separate trades.
        prices = [0, 5, 0, 4, 0, 3, 9]
        for limit, expected in [(1, 9), (2, 14), (3, 18), (4, 18)]:
            with self.subTest(limit=limit):
                self.assertEqual(max_profit_general(prices, limit, 0), expected)


if __name__ == "__main__":
    unittest.main()
