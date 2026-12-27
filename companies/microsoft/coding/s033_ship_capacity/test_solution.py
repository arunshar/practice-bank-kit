import itertools
import random
import unittest

from solution import (
    MAX_ANY_ORDER_PACKAGES,
    days_needed,
    min_ship_capacity,
    min_ship_capacity_any_order,
    min_ship_capacity_with_limit,
    shipping_plan,
)

LINE = [5, 1, 4, 2, 7, 3]
BAD_NUMBERS = [0, -1, 1.5, "3", None, True]


def all_splits(weights):
    """Yield every way to cut a nonempty list into nonempty blocks."""
    n = len(weights)
    for cuts in range(n):
        for places in itertools.combinations(range(1, n), cuts):
            edges = [0, *places, n]
            yield [weights[a:b] for a, b in zip(edges, edges[1:])]


def brute_capacity(weights, days, max_packages=None):
    """Smallest maximum load over all splits, or None when no split is allowed."""
    loads = [
        max(map(sum, split))
        for split in all_splits(weights)
        if len(split) <= days
        and (max_packages is None or max(map(len, split)) <= max_packages)
    ]
    return min(loads, default=None)


def brute_days(weights, capacity):
    return min(
        len(split) for split in all_splits(weights) if max(map(sum, split)) <= capacity
    )


def brute_any_order(weights, days):
    best = sum(weights)
    for assignment in itertools.product(range(days), repeat=len(weights)):
        loads = [0] * days
        for weight, day in zip(weights, assignment):
            loads[day] += weight
        best = min(best, max(loads))
    return best


class BaseTask(unittest.TestCase):
    def test_source_check_one_day_gives_total(self):
        self.assertEqual(min_ship_capacity(LINE, 1), 22)

    def test_source_check_n_days_gives_heaviest(self):
        self.assertEqual(min_ship_capacity(LINE, 6), 7)

    def test_own_examples(self):
        self.assertEqual(min_ship_capacity(LINE, 3), 10)
        self.assertEqual(min_ship_capacity([1, 1, 10], 3), 10)
        self.assertEqual(min_ship_capacity([4, 4, 4, 4], 2), 8)
        self.assertEqual(min_ship_capacity([6], 5), 6)

    def test_heaviest_package_in_each_position(self):
        for weights in ([10, 1, 1], [1, 10, 1], [1, 1, 10]):
            self.assertEqual(min_ship_capacity(weights, 3), 10)

    def test_order_is_kept(self):
        # Loads of 5 and 5 would need the first and last packages together.
        self.assertEqual(min_ship_capacity([1, 3, 2, 4], 2), 6)
        self.assertEqual(min_ship_capacity([4, 3, 2, 1], 2), 6)

    def test_empty(self):
        self.assertEqual(min_ship_capacity([], 1), 0)

    def test_more_days_than_packages(self):
        self.assertEqual(min_ship_capacity([3, 8, 2], 10**9), 8)

    def test_tuple_input_and_no_mutation(self):
        self.assertEqual(min_ship_capacity(tuple(LINE), 3), 10)
        weights = list(LINE)
        min_ship_capacity(weights, 3)
        shipping_plan(weights, 3)
        min_ship_capacity_with_limit(weights, 3, 2)
        min_ship_capacity_any_order(weights, 3)
        self.assertEqual(weights, LINE)

    def test_huge_weights(self):
        big = 10**18
        self.assertEqual(min_ship_capacity([big, big, big + 1], 2), 2 * big)

    def test_large_input(self):
        self.assertEqual(min_ship_capacity([1] * 100_000, 7), 14286)

    def test_invalid(self):
        for bad in BAD_NUMBERS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_ship_capacity([1, bad], 2)
                with self.assertRaises(ValueError):
                    min_ship_capacity([1, 2], bad)
                with self.assertRaises(ValueError):
                    min_ship_capacity([], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(1500):
            weights = [rng.randint(1, 12) for _ in range(rng.randint(1, 8))]
            days = rng.randint(1, 9)
            with self.subTest(weights=weights, days=days):
                self.assertEqual(
                    min_ship_capacity(weights, days), brute_capacity(weights, days)
                )

    def test_bounds_from_the_write_up(self):
        rng = random.Random(34)
        for _ in range(500):
            weights = [rng.randint(1, 50) for _ in range(rng.randint(1, 30))]
            days = rng.randint(1, 30)
            answer = min_ship_capacity(weights, days)
            average = -(-sum(weights) // days)
            self.assertGreaterEqual(answer, max(max(weights), average))
            upper = min(sum(weights), max(weights) + average - 1)
            self.assertLessEqual(answer, upper)


class DaysNeeded(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(days_needed(LINE, 9), 4)
        self.assertEqual(days_needed(LINE, 10), 3)

    def test_exact_fit(self):
        self.assertEqual(days_needed([4, 4, 4, 4], 8), 2)
        self.assertEqual(days_needed([4, 4, 4, 4], 7), 4)

    def test_empty(self):
        self.assertEqual(days_needed([], 0), 0)
        self.assertEqual(days_needed([], 5), 0)

    def test_invalid(self):
        for weights, capacity in (
            ([5], 4), ([1, 1, 10], 4), ([], -1), ([1], 2.0), ([1], True), ([1], "2"),
            ([0], 5), ([-2], 5),
        ):
            with self.subTest(weights=weights, capacity=capacity):
                with self.assertRaises(ValueError):
                    days_needed(weights, capacity)

    def test_random_against_brute_force(self):
        rng = random.Random(35)
        for _ in range(600):
            weights = [rng.randint(1, 9) for _ in range(rng.randint(1, 8))]
            capacity = rng.randint(max(weights), sum(weights) + 2)
            self.assertEqual(
                days_needed(weights, capacity), brute_days(weights, capacity)
            )


class Plan(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(shipping_plan(LINE, 3), [[5, 1, 4], [2, 7], [3]])
        self.assertEqual(shipping_plan([4, 4, 4, 4], 2), [[4, 4], [4, 4]])
        self.assertEqual(shipping_plan([], 3), [])

    def test_may_finish_early(self):
        self.assertEqual(shipping_plan([1, 1, 10], 3), [[1, 1], [10]])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            shipping_plan([1], 0)
        with self.assertRaises(ValueError):
            shipping_plan([0], 1)

    def test_random_plans(self):
        rng = random.Random(36)
        for _ in range(500):
            weights = [rng.randint(1, 12) for _ in range(rng.randint(1, 8))]
            days = rng.randint(1, 9)
            plan = shipping_plan(weights, days)
            capacity = brute_capacity(weights, days)
            self.assertEqual([w for trip in plan for w in trip], weights)
            self.assertLessEqual(len(plan), days)
            self.assertTrue(all(plan))
            self.assertEqual(max(map(sum, plan)), capacity)
            # Earliest day: the next package never fits on the trip before it.
            for trip, following in zip(plan, plan[1:]):
                self.assertGreater(sum(trip) + following[0], capacity)


class PackageLimit(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_ship_capacity_with_limit([1, 1, 1, 9], 2, 2), 10)
        self.assertIsNone(min_ship_capacity_with_limit([1, 1, 1, 9], 2, 1))

    def test_edges(self):
        self.assertEqual(min_ship_capacity_with_limit([], 1, 1), 0)
        self.assertEqual(min_ship_capacity_with_limit([2, 9, 4], 3, 1), 9)
        self.assertEqual(min_ship_capacity_with_limit(LINE, 3, 100), 10)

    def test_invalid(self):
        for bad in BAD_NUMBERS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_ship_capacity_with_limit([bad], 1, 1)
                with self.assertRaises(ValueError):
                    min_ship_capacity_with_limit([1], bad, 1)
                with self.assertRaises(ValueError):
                    min_ship_capacity_with_limit([1], 1, bad)

    def test_random_against_brute_force(self):
        rng = random.Random(37)
        for _ in range(1000):
            weights = [rng.randint(1, 12) for _ in range(rng.randint(1, 8))]
            days, limit = rng.randint(1, 6), rng.randint(1, 5)
            with self.subTest(weights=weights, days=days, limit=limit):
                self.assertEqual(
                    min_ship_capacity_with_limit(weights, days, limit),
                    brute_capacity(weights, days, limit),
                )


class AnyOrder(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_ship_capacity_any_order(LINE, 3), 8)
        self.assertEqual(min_ship_capacity_any_order([1, 3, 2, 4], 2), 5)

    def test_edges(self):
        self.assertEqual(min_ship_capacity_any_order([], 2), 0)
        self.assertEqual(min_ship_capacity_any_order([6], 5), 6)
        self.assertEqual(min_ship_capacity_any_order(LINE, 1), 22)

    def test_size_limit(self):
        self.assertEqual(MAX_ANY_ORDER_PACKAGES, 12)
        self.assertEqual(min_ship_capacity_any_order([1] * 12, 5), 3)
        with self.assertRaises(ValueError):
            min_ship_capacity_any_order([1] * 13, 5)

    def test_invalid(self):
        for bad in BAD_NUMBERS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_ship_capacity_any_order([bad], 1)
                with self.assertRaises(ValueError):
                    min_ship_capacity_any_order([1], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(38)
        for _ in range(250):
            weights = [rng.randint(1, 15) for _ in range(rng.randint(1, 6))]
            days = rng.randint(1, 4)
            with self.subTest(weights=weights, days=days):
                self.assertEqual(
                    min_ship_capacity_any_order(weights, days),
                    brute_any_order(weights, days),
                )


class Adversarial(unittest.TestCase):
    def test_one_day_short_of_one_package_per_day(self):
        # Exactly one neighboring pair must share a trip, so take the lightest.
        rng = random.Random(39)
        for _ in range(200):
            weights = [rng.randint(1, 10**6) for _ in range(rng.randint(2, 40))]
            pair = min(a + b for a, b in zip(weights, weights[1:]))
            self.assertEqual(
                min_ship_capacity(weights, len(weights) - 1), max(max(weights), pair)
            )

    def test_answer_is_the_border(self):
        rng = random.Random(40)
        for _ in range(100):
            weights = [rng.randint(1, 10**9) for _ in range(rng.randint(1, 200))]
            days = rng.randint(1, 60)
            answer = min_ship_capacity(weights, days)
            self.assertLessEqual(days_needed(weights, answer), days)
            if answer > max(weights):
                self.assertGreater(days_needed(weights, answer - 1), days)

    def test_limit_forces_the_total(self):
        # Both places on the only trip are used, so the answer is the top end.
        self.assertEqual(min_ship_capacity_with_limit([7, 8], 1, 2), 15)
        self.assertIsNone(min_ship_capacity_with_limit([7, 8, 1], 1, 2))


if __name__ == "__main__":
    unittest.main()
