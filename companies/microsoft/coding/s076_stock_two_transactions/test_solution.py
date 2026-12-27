import random
import unittest

from solution import (
    best_two_transactions,
    max_profit_at_most,
    max_profit_one,
    max_profit_two,
    solve_text,
)


def brute_force(prices, limit, first_day=0):
    """Try every legal list of at most limit transactions."""
    best = 0
    if limit == 0:
        return best
    for buy in range(first_day, len(prices)):
        for sell in range(buy + 1, len(prices)):
            gain = prices[sell] - prices[buy]
            best = max(best, gain + brute_force(prices, limit - 1, sell))
    return best


PROFIT_FUNCTIONS = [
    ("one", max_profit_one),
    ("two", max_profit_two),
    ("at most 1", lambda prices: max_profit_at_most(prices, 1)),
    ("at most 2", lambda prices: max_profit_at_most(prices, 2)),
    ("plan", lambda prices: best_two_transactions(prices)[0]),
]


class PlanChecks(unittest.TestCase):
    def check_plan(self, prices, expected):
        profit, plan = best_two_transactions(prices)
        self.assertEqual(profit, expected)
        self.assertLessEqual(len(plan), 2)
        last_sale = -1
        total = 0
        for buy, sell in plan:
            self.assertLess(last_sale, buy)
            self.assertLess(buy, sell)
            self.assertLess(sell, len(prices))
            self.assertGreater(prices[sell], prices[buy])
            total += prices[sell] - prices[buy]
            last_sale = sell
        self.assertEqual(total, expected)


class ExampleTests(PlanChecks):
    CASES = [
        ([3, 3, 5, 0, 0, 3, 1, 4], 4, 6),  # the source example
        ([2, 9, 4, 7, 1, 6], 7, 12),
        ([1, 3, 6, 8], 7, 7),
        ([8, 5, 5, 2], 0, 0),
    ]

    def test_examples(self):
        for prices, one, two in self.CASES:
            with self.subTest(prices=prices):
                self.assertEqual(max_profit_one(prices), one)
                self.assertEqual(max_profit_two(prices), two)
                self.assertEqual(max_profit_at_most(prices, 1), one)
                self.assertEqual(max_profit_at_most(prices, 2), two)
                self.check_plan(prices, two)

    def test_text_example(self):
        self.assertEqual(solve_text("8\n3 3 5 0 0 3 1 4\n"), "6")

    def test_limit_example(self):
        prices = [2, 9, 4, 7, 1, 6]
        for limit, expected in [(0, 0), (1, 7), (2, 12), (3, 15), (50, 15)]:
            with self.subTest(limit=limit):
                self.assertEqual(max_profit_at_most(prices, limit), expected)

    def test_plan_example(self):
        self.assertEqual(
            best_two_transactions([2, 9, 4, 7, 1, 6]), (12, [(0, 1), (4, 5)])
        )


class EdgeTests(PlanChecks):
    def test_short_lists(self):
        for name, function in PROFIT_FUNCTIONS:
            with self.subTest(name=name):
                self.assertEqual(function([]), 0)
                self.assertEqual(function([7]), 0)
                self.assertEqual(function([3, 10]), 7)
                self.assertEqual(function([10, 3]), 0)
                self.assertEqual(function([4, 4]), 0)
                self.assertEqual(function([0, 5]), 5)

    def test_empty_plan(self):
        for prices in ([], [7], [4, 4, 4], [9, 5, 1]):
            with self.subTest(prices=prices):
                self.assertEqual(best_two_transactions(prices), (0, []))

    def test_highest_price_before_lowest_price(self):
        self.assertEqual(max_profit_one([10, 1, 4]), 3)
        self.assertEqual(max_profit_two([10, 1, 4]), 3)

    def test_two_largest_rises_are_not_enough(self):
        # The rises are 4, 6 and 5. Joining the first two gives 8, plus 5.
        prices = [1, 5, 3, 9, 2, 7]
        self.assertEqual(max_profit_two(prices), 13)
        self.check_plan(prices, 13)

    def test_best_single_transaction_is_split(self):
        # One transaction earns 9 over the whole range. Two of them earn 8 + 7.
        prices = [1, 9, 3, 10]
        self.assertEqual(max_profit_one(prices), 9)
        self.assertEqual(max_profit_two(prices), 15)
        self.check_plan(prices, 15)

    def test_one_long_rise_is_one_transaction(self):
        self.assertEqual(best_two_transactions([1, 2, 3, 4]), (3, [(0, 3)]))

    def test_plateaus(self):
        prices = [2, 2, 5, 5, 1, 1, 4, 4]
        self.assertEqual(max_profit_two(prices), 6)
        self.check_plan(prices, 6)

    def test_limit_around_half_the_days(self):
        prices = [0, 1, 0, 2, 0, 3]
        for limit, expected in [(1, 3), (2, 5), (3, 6), (4, 6)]:
            with self.subTest(limit=limit):
                self.assertEqual(max_profit_at_most(prices, limit), expected)

    def test_input_is_not_changed(self):
        prices = [2, 9, 4, 7, 1, 6]
        for _, function in PROFIT_FUNCTIONS:
            function(prices)
        self.assertEqual(prices, [2, 9, 4, 7, 1, 6])


class ValidationTests(unittest.TestCase):
    def test_bad_price(self):
        bad = ([-1], [3, -1], [3, -1, 4], [1.5, 2], ["1"], [True, 2], [None])
        for name, function in PROFIT_FUNCTIONS:
            for prices in bad:
                with self.subTest(name=name, prices=prices):
                    with self.assertRaises(ValueError):
                        function(prices)

    def test_bad_limit(self):
        for limit in (-1, 1.0, "2", True, None):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    max_profit_at_most([1, 2], limit)

    def test_bad_text(self):
        bad = [
            "", "0", "0\n", "2\n5", "2\n5 6 7", "2\n5 -6", "2\n5 x", "2\n1_0 2",
            "1\n\u0663", "1\n\u00b2", "2\n1.5 2",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)

    def test_smallest_text(self):
        self.assertEqual(solve_text("1\n5"), "0")
        self.assertEqual(solve_text("2\n0 1000000000"), "1000000000")


class RandomTests(PlanChecks):
    def test_against_brute_force(self):
        rng = random.Random(76)
        for _ in range(800):
            size = rng.randint(0, 9)
            top = rng.choice([2, 5, 20])
            prices = [rng.randint(0, top) for _ in range(size)]
            limit = rng.randint(0, 5)
            with self.subTest(prices=prices, limit=limit):
                two = brute_force(prices, 2)
                self.assertEqual(max_profit_one(prices), brute_force(prices, 1))
                self.assertEqual(max_profit_two(prices), two)
                self.check_plan(prices, two)
                self.assertEqual(
                    max_profit_at_most(prices, limit), brute_force(prices, limit)
                )


class LargeInputTests(PlanChecks):
    def test_long_zigzag(self):
        prices = [0, 10**9] * 100_000
        self.assertEqual(max_profit_one(prices), 10**9)
        self.assertEqual(max_profit_two(prices), 2 * 10**9)
        self.assertEqual(max_profit_at_most(prices, 3), 3 * 10**9)
        self.assertEqual(max_profit_at_most(prices, 10**9), 10**14)
        self.check_plan(prices, 2 * 10**9)


class AdversarialTests(unittest.TestCase):
    def test_limit_one_below_half_the_days(self):
        # Four separate rises of 1, 2, 3 and 4, with one transaction too few.
        prices = [0, 1, 0, 2, 0, 3, 0, 4]
        self.assertEqual(max_profit_at_most(prices, 3), 9)
        self.assertEqual(max_profit_at_most(prices, 4), 10)
        self.assertEqual(max_profit_at_most([], 0), 0)

    def test_new_low_after_the_first_sale(self):
        prices = [5, 9, 0, 1, 0, 8, 7]
        self.assertEqual(max_profit_two(prices), 12)
        self.assertEqual(best_two_transactions(prices)[0], 12)

    def test_last_two_days_hold_the_second_trade(self):
        prices = [4, 6, 6, 1, 9]
        self.assertEqual(best_two_transactions(prices), (10, [(0, 1), (3, 4)]))

    def test_adding_a_constant_changes_nothing(self):
        prices = [3, 3, 5, 0, 0, 3, 1, 4]
        self.assertEqual(max_profit_two([p + 10**12 for p in prices]), 6)


if __name__ == "__main__":
    unittest.main()
