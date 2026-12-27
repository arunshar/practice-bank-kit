"""Tests for a052. Run with: practicebank test a052 --target solution"""

import random
import unittest
from functools import reduce
from itertools import combinations, product
from operator import and_

from solution import max_and, max_and_consecutive, max_and_plan, smallest_budget

ARR = [5, 4, 1, 7, 2]


def and_all(numbers):
    return reduce(and_, numbers)


def brute(values, k, budget, neighbors=False):
    """Try every way to spend the budget and every choice of k positions."""
    n = len(values)
    if neighbors:
        groups = [tuple(range(s, s + k)) for s in range(n - k + 1)]
    else:
        groups = list(combinations(range(n), k))
    best = 0
    for extra in product(range(budget + 1), repeat=n):
        if sum(extra) <= budget:
            raised = [v + e for v, e in zip(values, extra)]
            best = max(best, max(and_all(raised[i] for i in g) for g in groups))
    return best


def by_target(values, k, budget):
    """Try every target. Walk each value up one unit at a time."""
    best = 0
    for target in range(max(values) + budget + 1):
        costs = []
        for value in values:
            raised = value
            while raised & target != target:
                raised += 1
            costs.append(raised - value)
        if sum(sorted(costs)[:k]) <= budget:
            best = target
    return best


def random_case(rng, top, max_n, max_budget):
    values = [rng.randint(0, top) for _ in range(rng.randint(1, max_n))]
    return values, rng.randint(1, len(values)), rng.randint(0, max_budget)


class TestMaxAnd(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(max_and(ARR, 3, 3), 6)

    def test_own_examples(self):
        self.assertEqual(max_and(ARR, 3, 2), 5)
        self.assertEqual(max_and(ARR, 3, 0), 4)
        self.assertEqual(max_and(ARR, 1, 3), 10)
        self.assertEqual(max_and([3, 3], 2, 2), 4)
        self.assertEqual(max_and([1, 2], 2, 0), 0)
        self.assertEqual(max_and([4, 5], 1, 0), 5)

    def test_budget_boundary(self):
        self.assertEqual(max_and([3, 3], 2, 1), 3)
        self.assertEqual(max_and([7, 7, 7], 3, 2), 7)
        self.assertEqual(max_and([7, 7, 7], 3, 3), 8)

    def test_single_element_takes_whole_budget(self):
        self.assertEqual(max_and([9], 1, 0), 9)
        self.assertEqual(max_and([0], 1, 13), 13)
        self.assertEqual(max_and([10**9, 3], 1, 10**14), 10**9 + 10**14)

    def test_zeros_and_equal_values(self):
        self.assertEqual(max_and([0, 0, 0], 2, 0), 0)
        self.assertEqual(max_and([0, 0, 0], 2, 5), 2)
        self.assertEqual(max_and([6, 6, 6], 3, 0), 6)

    def test_choice_is_not_fixed_by_the_high_bits(self):
        # 8 and 9 tie on the top bit, but only 9 and 13 give the low bit.
        self.assertEqual(max_and([8, 9, 13], 2, 0), 9)

    def test_large_values(self):
        self.assertEqual(max_and([10**9] * 4, 4, 0), 10**9)
        self.assertEqual(max_and([2**40 - 1] * 2, 2, 2), 2**40)

    def test_invalid_input(self):
        for function in (max_and, max_and_plan, max_and_consecutive, smallest_budget):
            for values, k, amount in (
                ([], 0, 1),
                ([], 1, 1),
                ([1, 2], 0, 1),
                ([1, 2], -1, 1),
                ([1, 2], 3, 1),
                ([1, 2], 1, -1),
                ([1, -2], 1, 1),
            ):
                with self.subTest(function=function.__name__, values=values, k=k):
                    with self.assertRaises(ValueError):
                        function(values, k, amount)

    def test_input_is_not_modified(self):
        values = list(ARR)
        max_and(values, 3, 3)
        max_and_plan(values, 3, 3)
        max_and_consecutive(values, 3, 3)
        smallest_budget(values, 3, 6)
        self.assertEqual(values, ARR)

    def test_random_against_every_allocation(self):
        rng = random.Random(52)
        for _ in range(400):
            values, k, budget = random_case(rng, 9, 4, 6)
            with self.subTest(values=values, k=k, budget=budget):
                self.assertEqual(max_and(values, k, budget), brute(values, k, budget))

    def test_random_against_every_target(self):
        rng = random.Random(1052)
        for _ in range(300):
            values, k, budget = random_case(rng, 40, 8, 40)
            with self.subTest(values=values, k=k, budget=budget):
                self.assertEqual(max_and(values, k, budget), by_target(values, k, budget))

    def test_every_small_array(self):
        for n in (1, 2, 3):
            for values in product(range(5), repeat=n):
                for k in range(1, n + 1):
                    for budget in range(4):
                        with self.subTest(values=values, k=k, budget=budget):
                            self.assertEqual(
                                max_and(values, k, budget), brute(values, k, budget)
                            )

    def test_one_huge_value_does_not_help_a_group(self):
        # The huge value raises the starting bit, but k = 2 needs a partner.
        self.assertEqual(max_and([2**60, 0], 2, 1), 0)
        self.assertEqual(max_and([2**60, 0], 2, 5), 2)  # raise both by 2
        self.assertEqual(max_and([2**60 + 5, 0], 2, 5), 5)
        self.assertEqual(max_and([2**60, 3, 3], 2, 1), 3)

    def test_larger_input(self):
        rng = random.Random(7)
        values = [rng.randint(0, 10**9) for _ in range(20000)]
        best, chosen, additions = max_and_plan(values, 10000, 10**12)
        self.assertEqual(max_and(values, 10000, 10**12), best)
        self.assertLessEqual(sum(additions), 10**12)
        self.assertEqual(and_all(values[i] + additions[i] for i in chosen), best)
        self.assertGreater(smallest_budget(values, 10000, best + 1), 10**12)


class TestPlan(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(max_and_plan(ARR, 3, 3), (6, [0, 1, 3], [1, 2, 0, 0, 0]))

    def test_ties_take_the_smaller_position(self):
        self.assertEqual(max_and_plan([3, 3, 3], 2, 2), (4, [0, 1], [1, 1, 0]))
        self.assertEqual(max_and_plan([0, 7, 7, 7], 2, 0), (7, [1, 2], [0, 0, 0, 0]))

    def test_best_of_zero_spends_nothing(self):
        self.assertEqual(max_and_plan([1, 2, 4], 2, 0), (0, [0, 1], [0, 0, 0]))

    def test_unspent_budget(self):
        self.assertEqual(max_and_plan([7, 7], 2, 1), (7, [0, 1], [0, 0]))

    def test_random_plans(self):
        rng = random.Random(2052)
        for _ in range(300):
            values, k, budget = random_case(rng, 40, 8, 40)
            with self.subTest(values=values, k=k, budget=budget):
                best, chosen, additions = max_and_plan(values, k, budget)
                self.assertEqual(best, by_target(values, k, budget))
                self.assertEqual(chosen, sorted(set(chosen)))
                self.assertEqual(len(chosen), k)
                self.assertEqual(len(additions), len(values))
                self.assertGreaterEqual(min(additions), 0)
                self.assertTrue(
                    all(a == 0 for i, a in enumerate(additions) if i not in chosen)
                )
                self.assertEqual(and_all(values[i] + additions[i] for i in chosen), best)
                total = sum(additions)
                self.assertLessEqual(total, budget)
                if total:
                    self.assertLess(by_target(values, k, total - 1), best)


class TestConsecutive(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_and_consecutive(ARR, 3, 3), 4)
        self.assertEqual(max_and_consecutive([1, 7, 7], 2, 0), 7)
        self.assertEqual(max_and_consecutive([7, 7, 1], 2, 0), 7)
        self.assertEqual(max_and_consecutive([7, 1, 7], 2, 0), 1)
        self.assertEqual(max_and_consecutive([7, 1, 9], 1, 1), 10)

    def test_random(self):
        rng = random.Random(3052)
        for _ in range(400):
            values, k, budget = random_case(rng, 9, 4, 6)
            with self.subTest(values=values, k=k, budget=budget):
                self.assertEqual(
                    max_and_consecutive(values, k, budget),
                    brute(values, k, budget, neighbors=True),
                )


class TestSmallestBudget(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(smallest_budget(ARR, 3, 6), 3)
        self.assertEqual(smallest_budget(ARR, 3, 5), 1)
        self.assertEqual(smallest_budget([6, 6], 2, 5), 0)
        self.assertEqual(smallest_budget(ARR, 3, 0), 0)

    def test_value_far_above_target(self):
        self.assertEqual(smallest_budget([8], 1, 3), 0)
        self.assertEqual(smallest_budget([64, 64], 2, 3), 0)

    def test_carry_past_the_top_bit(self):
        # Two 7s reach 8 for 2 units.
        self.assertEqual(smallest_budget([7, 7], 2, 8), 2)
        # Raising the 7 to 8 gives an AND of 8, which passes the target of 7.
        self.assertEqual(smallest_budget([8, 7], 2, 7), 1)

    def test_random(self):
        rng = random.Random(4052)
        for _ in range(150):
            values, k, target = random_case(rng, 20, 5, 20)
            with self.subTest(values=values, k=k, target=target):
                budget = 0
                while by_target(values, k, budget) < target:
                    budget += 1
                self.assertEqual(smallest_budget(values, k, target), budget)


if __name__ == "__main__":
    unittest.main()
