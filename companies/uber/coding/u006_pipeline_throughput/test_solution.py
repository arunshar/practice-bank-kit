"""Tests for u006. Run with: practicebank test u006 --target solution"""

import heapq
import itertools
import random
import unittest

from solution import (
    max_pipeline_throughput,
    max_pipeline_throughput_with_limits,
    minimum_budget_for,
    scaling_plan,
)


def pipeline_value(throughputs, plan):
    return min(t * (1 + x) for t, x in zip(throughputs, plan))


def price(costs, plan):
    return sum(c * x for c, x in zip(costs, plan))


def brute_force(throughputs, costs, budget, limits):
    """Try every plan within the limits and the budget."""
    best = 0
    for plan in itertools.product(*(range(limit + 1) for limit in limits)):
        if price(costs, plan) <= budget:
            best = max(best, pipeline_value(throughputs, plan))
    return best


def one_step_at_a_time(throughputs, costs, budget):
    """Scale the slowest service by one step until the budget runs out."""
    heap = [(t, t, c) for t, c in zip(throughputs, costs)]
    heapq.heapify(heap)
    while heap[0][2] <= budget:
        value, start, cost = heap[0]
        budget -= cost
        heapq.heapreplace(heap, (value + start, start, cost))
    return heap[0][0]


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([4, 2, 7], [3, 1, 6], 10, 7),
            ([10], [1], 5, 60),
            ([5, 5], [4, 4], 7, 5),
            ([5, 5], [4, 4], 8, 10),
            ([3, 8], [2, 5], 0, 3),
        ]
        for throughputs, costs, budget, expected in cases:
            with self.subTest(throughputs=throughputs, budget=budget):
                self.assertEqual(
                    max_pipeline_throughput(throughputs, costs, budget), expected
                )

    def test_plan_example(self):
        self.assertEqual(scaling_plan([4, 2, 7], [3, 1, 6], 10), [1, 3, 0])

    def test_price_examples(self):
        self.assertEqual(minimum_budget_for([4, 2, 7], [3, 1, 6], 7), 6)
        self.assertEqual(minimum_budget_for([4, 2, 7], [3, 1, 6], 8), 12)

    def test_limits_example(self):
        self.assertEqual(
            max_pipeline_throughput_with_limits([4, 2, 7], [3, 1, 6], 10, [5, 1, 5]), 4
        )


class BaseTests(unittest.TestCase):
    def test_exact_budget_boundary(self):
        self.assertEqual(max_pipeline_throughput([4, 2, 7], [3, 1, 6], 12), 8)
        self.assertEqual(max_pipeline_throughput([4, 2, 7], [3, 1, 6], 11), 7)

    def test_answer_far_above_largest_start_plus_budget(self):
        self.assertEqual(max_pipeline_throughput([1000, 1000], [1, 1], 4), 3000)

    def test_all_money_on_first_bottleneck_is_not_enough(self):
        # Ten steps on the 2 would leave the pipeline at 4.
        self.assertEqual(max_pipeline_throughput([2, 4], [1, 1], 10), 16)

    def test_unaffordable_steps(self):
        self.assertEqual(max_pipeline_throughput([6, 9], [100, 100], 99), 6)

    def test_free_service_never_binds(self):
        self.assertEqual(max_pipeline_throughput([1, 5], [0, 2], 4), 15)
        self.assertEqual(scaling_plan([1, 5], [0, 2], 4), [14, 2])
        self.assertEqual(max_pipeline_throughput([1, 5], [0, 2], 0), 5)

    def test_all_free_has_no_answer(self):
        for function in (max_pipeline_throughput, scaling_plan):
            with self.assertRaises(ValueError):
                function([3, 4], [0, 0], 5)

    def test_huge_numbers(self):
        big = 10**18
        self.assertEqual(max_pipeline_throughput([big], [1], big), big * (big + 1))
        self.assertEqual(
            max_pipeline_throughput([big + 1, big + 1], [1, 1], 2), 2 * big + 2
        )

    def test_inputs_are_not_changed(self):
        throughputs, costs, limits = [4, 2, 7], [3, 1, 6], [5, 1, 5]
        max_pipeline_throughput(throughputs, costs, 10)
        scaling_plan(throughputs, costs, 10)
        minimum_budget_for(throughputs, costs, 8)
        max_pipeline_throughput_with_limits(throughputs, costs, 10, limits)
        self.assertEqual(
            (throughputs, costs, limits), ([4, 2, 7], [3, 1, 6], [5, 1, 5])
        )

    def test_large_input(self):
        rng = random.Random(6)
        n = 100_000
        throughputs = [rng.randint(1, 10**9) for _ in range(n)]
        costs = [rng.randint(1, 1000) for _ in range(n)]
        budget = 10**9
        best = max_pipeline_throughput(throughputs, costs, budget)
        self.assertLessEqual(minimum_budget_for(throughputs, costs, best), budget)
        self.assertGreater(minimum_budget_for(throughputs, costs, best + 1), budget)


class VariantTests(unittest.TestCase):
    def test_price_at_and_around_multiples(self):
        prices = [minimum_budget_for([5], [3], target) for target in (1, 4, 5, 6, 10, 11)]
        self.assertEqual(prices, [0, 0, 0, 3, 3, 6])

    def test_zero_limits(self):
        self.assertEqual(
            max_pipeline_throughput_with_limits([4, 9], [1, 1], 50, [0, 0]), 4
        )

    def test_limits_with_all_free_steps(self):
        self.assertEqual(
            max_pipeline_throughput_with_limits([4, 9], [0, 0], 0, [3, 1]), 16
        )


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(20260604)
        for _ in range(600):
            n = rng.randint(1, 3)
            throughputs = [rng.randint(1, 9) for _ in range(n)]
            costs = [rng.randint(1, 5) for _ in range(n)]
            budget = rng.randint(0, 12)
            reach = [budget // c for c in costs]
            best = max_pipeline_throughput(throughputs, costs, budget)
            with self.subTest(t=throughputs, c=costs, b=budget):
                self.assertEqual(best, brute_force(throughputs, costs, budget, reach))
                self.assertEqual(best, one_step_at_a_time(throughputs, costs, budget))
                plan = scaling_plan(throughputs, costs, budget)
                self.assertEqual(pipeline_value(throughputs, plan), best)
                self.assertEqual(
                    price(costs, plan), minimum_budget_for(throughputs, costs, best)
                )
                self.assertLessEqual(price(costs, plan), budget)
                for i, steps in enumerate(plan):
                    if steps:
                        self.assertLess(throughputs[i] * steps, best)

    def test_limits_against_brute_force(self):
        rng = random.Random(17)
        for _ in range(600):
            n = rng.randint(1, 3)
            throughputs = [rng.randint(1, 9) for _ in range(n)]
            costs = [rng.randint(0, 5) for _ in range(n)]
            limits = [rng.randint(0, 5) for _ in range(n)]
            budget = rng.randint(0, 25)
            with self.subTest(t=throughputs, c=costs, b=budget, limits=limits):
                self.assertEqual(
                    max_pipeline_throughput_with_limits(
                        throughputs, costs, budget, limits
                    ),
                    brute_force(throughputs, costs, budget, limits),
                )


class ValidationTests(unittest.TestCase):
    def test_bad_services(self):
        bad = [([], []), ([1, 2], [1]), ([0, 2], [1, 1]), ([-3], [1]), ([2, 2], [1, -1])]
        for throughputs, costs in bad:
            limits = [1] * len(throughputs)
            with self.subTest(throughputs=throughputs, costs=costs):
                with self.assertRaises(ValueError):
                    max_pipeline_throughput(throughputs, costs, 5)
                with self.assertRaises(ValueError):
                    scaling_plan(throughputs, costs, 5)
                with self.assertRaises(ValueError):
                    minimum_budget_for(throughputs, costs, 5)
                with self.assertRaises(ValueError):
                    max_pipeline_throughput_with_limits(throughputs, costs, 5, limits)

    def test_bad_budget_target_and_limits(self):
        with self.assertRaises(ValueError):
            max_pipeline_throughput([2], [1], -1)
        with self.assertRaises(ValueError):
            scaling_plan([2], [1], -1)
        with self.assertRaises(ValueError):
            max_pipeline_throughput_with_limits([2], [1], -1, [1])
        with self.assertRaises(ValueError):
            minimum_budget_for([2], [1], 0)
        with self.assertRaises(ValueError):
            max_pipeline_throughput_with_limits([2, 2], [1, 1], 5, [1])
        with self.assertRaises(ValueError):
            max_pipeline_throughput_with_limits([2, 2], [1, 1], 5, [1, -1])


class AdversarialTests(unittest.TestCase):
    def test_exact_multiple_beyond_float_precision(self):
        # A float ceil(target / start) is off by one step at these sizes.
        start = 3
        steps = 2**53 + 1
        self.assertEqual(max_pipeline_throughput([start], [1], steps), start * (steps + 1))
        self.assertEqual(minimum_budget_for([start], [1], start * steps), steps - 1)
        self.assertEqual(minimum_budget_for([start], [1], start * steps + 1), steps)

    def test_smallest_cap_is_not_at_the_slowest_service(self):
        # The fast service costs more than the budget, so it fixes the answer at 9.
        self.assertEqual(max_pipeline_throughput([1, 9], [1, 1000], 999), 9)
        self.assertEqual(scaling_plan([1, 9], [1, 1000], 999), [8, 0])

    def test_equal_services_need_one_step_each(self):
        n = 50
        self.assertEqual(max_pipeline_throughput([7] * n, [2] * n, 2 * n - 1), 7)
        self.assertEqual(max_pipeline_throughput([7] * n, [2] * n, 2 * n), 14)

    def test_free_service_with_a_limit_still_binds(self):
        self.assertEqual(
            max_pipeline_throughput_with_limits([1, 5], [0, 2], 100, [3, 100]), 4
        )


if __name__ == "__main__":
    unittest.main()
