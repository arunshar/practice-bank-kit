import random
import unittest
from itertools import combinations

from solution import items_without_skipping, max_items, max_items_any_order

# (prices, pos, amount, answer). The first two come from the source.
EXAMPLES = [
    ([3, 4, 5, 5, 7], [2, 1, 5], [10, 24, 5], [2, 5, 0]),
    ([1, 2, 2, 3, 6], [3, 2, 4], [4, 7, 10], [1, 3, 2]),
    ([5], [1, 1, 1], [0, 4, 5], [0, 0, 1]),
    ([0, 0, 2, 2], [1, 2, 4], [0, 2, 1], [2, 2, 0]),
]
ALL = (max_items, items_without_skipping, max_items_any_order)


def brute_best(prices, start, budget):
    """Try every set of stalls from the start to the end."""
    stalls = prices[start - 1:]
    return max(
        size
        for size in range(len(stalls) + 1)
        for chosen in combinations(stalls, size)
        if sum(chosen) <= budget
    )


def brute_walk(prices, start, budget):
    """Buy at every stall in turn until the money runs out."""
    bought = 0
    for price in prices[start - 1:]:
        if price > budget:
            break
        budget -= price
        bought += 1
    return bought


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        # With non-decreasing prices, all three functions agree.
        for solve in ALL:
            for prices, pos, amount, expected in EXAMPLES:
                with self.subTest(solve=solve.__name__, prices=prices):
                    self.assertEqual(solve(prices, pos, amount), expected)

    def test_unsorted_examples(self):
        self.assertEqual(items_without_skipping([6, 1, 1], [1], [3]), [0])
        self.assertEqual(max_items_any_order([6, 1, 1], [1], [3]), [2])


class EdgeTests(unittest.TestCase):
    def test_budget_equal_to_the_cost_and_one_less(self):
        for solve in ALL:
            self.assertEqual(solve([2, 3, 4], [1, 1, 1, 1], [9, 8, 5, 4]), [3, 2, 2, 1])
            self.assertEqual(solve([2, 3, 4], [3, 3], [4, 3]), [1, 0])

    def test_equal_prices(self):
        for solve in ALL:
            self.assertEqual(solve([3] * 5, [1, 2, 5], [9, 100, 3]), [3, 4, 1])

    def test_free_items(self):
        for solve in ALL:
            self.assertEqual(solve([0, 0, 0], [1, 2, 3], [0, 0, 7]), [3, 2, 1])
            # A budget that is used up still takes the free items at the start.
            self.assertEqual(solve([0, 0, 5, 5], [1, 1, 2], [5, 4, 10]), [3, 2, 3])

    def test_budget_larger_than_everything(self):
        for solve in ALL:
            self.assertEqual(solve([1, 2, 3], [1, 2, 3], [10**30] * 3), [3, 2, 1])

    def test_answers_keep_the_order_of_the_queries(self):
        for solve in ALL:
            self.assertEqual(
                solve([1, 1, 1, 1], [4, 1, 3, 1, 4], [9, 2, 9, 9, 0]), [1, 2, 2, 4, 0]
            )

    def test_no_queries(self):
        for solve in ALL:
            self.assertEqual(solve([1], [], []), [])

    def test_totals_past_32_bits(self):
        prices = [2**31 - 1] * 4
        for solve in ALL:
            self.assertEqual(solve(prices, [1, 2], [4 * (2**31 - 1), 2**32]), [4, 2])

    def test_input_is_not_changed(self):
        for solve in ALL:
            prices, pos, amount = [1, 2, 2], [1, 3], [3, 2]
            solve(prices, pos, amount)
            self.assertEqual((prices, pos, amount), ([1, 2, 2], [1, 3], [3, 2]))

    def test_start_inside_a_run_of_free_items(self):
        # Equal totals lie on both sides of the start, and only the later ones count.
        for solve in ALL:
            self.assertEqual(
                solve([0, 0, 0, 0, 1], [1, 3, 4, 5], [0, 0, 1, 0]), [4, 2, 2, 0]
            )

    def test_expensive_stalls_between_cheap_ones(self):
        prices = [9, 1, 9, 1, 9, 1, 0]
        pos, amount = [1, 3, 5, 7, 1], [3, 11, 9, 0, 0]
        self.assertEqual(max_items_any_order(prices, pos, amount), [4, 4, 2, 1, 1])
        self.assertEqual(items_without_skipping(prices, pos, amount), [0, 2, 1, 1, 0])

    def test_every_table_size(self):
        # Sizes around the powers of two exercise the ends of the block search.
        for n in range(1, 34):
            prices = list(range(n, 0, -1))
            total = n * (n + 1) // 2
            self.assertEqual(
                max_items_any_order(prices, [1, 1, n], [total, total - 1, 1]),
                [n, n - 1, 1],
            )


class InvalidInputTests(unittest.TestCase):
    def test_bad_values_raise_everywhere(self):
        cases = [
            ([], [], []),
            ([1], [1], []),
            ([1], [], [1]),
            ([1], [0], [1]),
            ([1], [-1], [1]),
            ([1], [2], [1]),
            ([1], [1], [-1]),
            ([-1], [1], [1]),
            ([1.5], [1], [1]),
            ([True], [1], [1]),
            ([1], [True], [1]),
            ([1], [1], ["1"]),
        ]
        for solve in ALL:
            for prices, pos, amount in cases:
                with self.subTest(solve=solve.__name__, case=(prices, pos, amount)):
                    with self.assertRaises(ValueError):
                        solve(prices, pos, amount)

    def test_only_the_base_problem_needs_sorted_prices(self):
        for prices in ([2, 1], [1, 2, 3, 2]):
            with self.assertRaises(ValueError):
                max_items(prices, [1], [5])
            with self.assertRaises(ValueError):
                max_items(prices, [], [])
        self.assertEqual(items_without_skipping([2, 1], [1], [5]), [2])
        self.assertEqual(max_items_any_order([2, 1], [1], [5]), [2])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(2389)
        for _ in range(600):
            n = rng.randint(1, 7)
            top = rng.choice([1, 3, 9])
            prices = [rng.randint(0, top) for _ in range(n)]
            pos = [rng.randint(1, n) for _ in range(5)]
            amount = [rng.randint(0, n * top) for _ in range(5)]
            best = [brute_best(prices, p, a) for p, a in zip(pos, amount)]
            walk = [brute_walk(prices, p, a) for p, a in zip(pos, amount)]
            with self.subTest(prices=prices, pos=pos, amount=amount):
                self.assertEqual(max_items_any_order(prices, pos, amount), best)
                self.assertEqual(items_without_skipping(prices, pos, amount), walk)
            prices.sort()
            best = [brute_best(prices, p, a) for p, a in zip(pos, amount)]
            with self.subTest(prices=prices, pos=pos, amount=amount):
                for solve in ALL:
                    self.assertEqual(solve(prices, pos, amount), best)

    def test_large_input(self):
        n = 50_000
        prices = list(range(1, n + 1))
        pos = [1 + 7 * i % n for i in range(n)]
        amount = [10**6] * n
        expected = max_items(prices, pos, amount)
        # The count m from stall p is the largest one with m*p + m(m-1)/2 <= budget.
        for p, m in zip(pos[:200], expected):
            self.assertLessEqual(m * p + m * (m - 1) // 2, 10**6)
            self.assertTrue(p + m > n or (m + 1) * p + m * (m + 1) // 2 > 10**6)
        self.assertEqual(max_items_any_order(prices, pos, amount), expected)


if __name__ == "__main__":
    unittest.main()
