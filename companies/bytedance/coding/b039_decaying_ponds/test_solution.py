"""Tests for b039. The brute force below lists every catch and sorts them."""

import random
import unittest
from itertools import product

from solution import (
    fishing_plan,
    max_fish,
    max_fish_binary_search,
    max_fish_heap,
    max_fish_linear,
    max_fish_must_fish,
    max_fish_with_drops,
)

BASE_VERSIONS = (max_fish, max_fish_heap, max_fish_binary_search, max_fish_linear)
FAST_VERSIONS = (max_fish, max_fish_binary_search, max_fish_linear)


def catches(value, visits, drop=1, floor=0):
    """Simulate `visits` hours at one pond and return each catch."""
    result = []
    for _ in range(visits):
        result.append(value)
        value -= drop
        if floor is not None:
            value = max(value, floor)
    return result


def brute_top(yields, hours, drops=None, floor=0):
    """Sum the `hours` largest catches over all ponds."""
    drops = drops or [1] * len(yields)
    pool = []
    for value, drop in zip(yields, drops):
        pool.extend(catches(value, hours, drop, floor))
    return sum(sorted(pool, reverse=True)[:hours])


def brute_splits(yields, hours, floor=0):
    """Try every way to split exactly `hours` hours over the ponds."""
    return max(
        sum(sum(catches(v, h, floor=floor)) for v, h in zip(yields, split))
        for split in product(range(hours + 1), repeat=len(yields))
        if sum(split) == hours
    )


class BaseProblem(unittest.TestCase):
    def check(self, yields, hours, expected):
        for version in BASE_VERSIONS:
            with self.subTest(version=version.__name__, yields=yields, hours=hours):
                self.assertEqual(version(yields, hours), expected)

    def test_example_1_from_the_source(self):
        self.check([90, 100], 100, 7075)

    def test_example_2(self):
        self.check([3, 1, 2], 4, 8)

    def test_example_3_more_hours_than_fish(self):
        self.check([4, 1], 10, 11)

    def test_no_ponds_or_no_hours(self):
        self.check([], 0, 0)
        self.check([], 5, 0)
        self.check([7, 8], 0, 0)

    def test_zero_yields(self):
        self.check([0], 3, 0)
        self.check([0, 0, 2], 5, 3)

    def test_single_pond(self):
        self.check([5], 1, 5)
        self.check([5], 3, 12)
        self.check([5], 5, 15)
        self.check([5], 6, 15)

    def test_equal_ponds(self):
        self.check([4, 4, 4], 3, 12)
        self.check([4, 4, 4], 4, 15)
        self.check([4, 4, 4], 12, 30)

    def test_hours_around_a_block_boundary(self):
        # Two hours bring 5 down to 3, and the next hours are shared.
        self.check([5, 3], 1, 5)
        self.check([5, 3], 2, 9)
        self.check([5, 3], 3, 12)
        self.check([5, 3], 4, 15)
        self.check([5, 3], 5, 17)

    def test_hours_around_the_number_of_useful_hours(self):
        self.check([3, 2], 4, 8)
        self.check([3, 2], 5, 9)
        self.check([3, 2], 6, 9)

    def test_input_is_not_changed(self):
        yields = [2, 9, 4]
        for version in BASE_VERSIONS:
            version(yields, 6)
            self.assertEqual(yields, [2, 9, 4])

    def test_tuple_input(self):
        self.check((90, 100), 100, 7075)

    def test_huge_values_have_exact_answers(self):
        top = 10**9
        for version in FAST_VERSIONS:
            with self.subTest(version=version.__name__):
                everything = 2 * (top * (top + 1) // 2)
                self.assertEqual(version([top, top], 10**14), everything)
                self.assertEqual(version([top, top], 2 * top - 1), everything - 1)
                self.assertEqual(version([top, 1], 3), 3 * top - 3)

    def test_many_ponds(self):
        size = 50_000
        # One hour at each pond, then one more hour at 10 of them.
        for version in FAST_VERSIONS:
            with self.subTest(version=version.__name__):
                self.assertEqual(
                    version([1000] * size, size + 10), 1000 * size + 999 * 10
                )

    def test_every_small_input_against_all_splits(self):
        for size in (1, 2, 3):
            for yields in product(range(4), repeat=size):
                for hours in range(6):
                    self.check(list(yields), hours, brute_splits(yields, hours))

    def test_random_against_brute_force(self):
        rng = random.Random(2039)
        for _ in range(1500):
            limit = rng.choice([2, 6, 25])
            yields = [rng.randint(0, limit) for _ in range(rng.randint(0, 7))]
            hours = rng.randint(0, sum(yields) + 3)
            expected = brute_top(yields, hours)
            for version in BASE_VERSIONS:
                self.assertEqual(version(yields, hours), expected, (yields, hours))

    def test_fast_versions_agree_on_large_random_inputs(self):
        rng = random.Random(77)
        for _ in range(200):
            yields = [rng.randint(0, 10**9) for _ in range(rng.randint(1, 40))]
            hours = rng.randint(0, sum(yields) + 5)
            answers = {version(yields, hours) for version in FAST_VERSIONS}
            self.assertEqual(len(answers), 1, (yields, hours))


class Adversarial(unittest.TestCase):
    def test_ties_and_zeros_at_every_hour(self):
        # Every hour count is tried, so each block and each partial round is hit exactly.
        for yields in ([0, 5, 5, 0, 2, 2, 2], [1, 1, 1, 1], [6, 0, 6, 1], [3, 3, 9]):
            for hours in range(sum(yields) + 3):
                expected = brute_top(yields, hours)
                for version in BASE_VERSIONS:
                    with self.subTest(version=version.__name__, yields=yields, hours=hours):
                        self.assertEqual(version(yields, hours), expected)
                plan = fishing_plan(yields, hours)
                caught = sum(sum(catches(v, h)) for v, h in zip(yields, plan))
                self.assertEqual(caught, expected, (yields, hours))
                self.assertEqual(sum(plan), min(hours, sum(yields)))
                self.assertTrue(all(h <= v for v, h in zip(yields, plan)))

    def test_hours_far_beyond_the_fish(self):
        for version in FAST_VERSIONS + (max_fish_heap,):
            with self.subTest(version=version.__name__):
                self.assertEqual(version([4, 0, 1], 10**30), 11)
        self.assertEqual(fishing_plan([4, 0, 1], 10**30), [4, 0, 1])
        self.assertEqual(max_fish_with_drops([10, 0], [4, 1], 10**30), 18)

    def test_every_small_input_with_drops(self):
        for yields in product(range(5), repeat=2):
            for drops in product(range(1, 4), repeat=2):
                for hours in range(9):
                    self.assertEqual(
                        max_fish_with_drops(yields, drops, hours),
                        brute_top(yields, hours, drops),
                        (yields, drops, hours),
                    )


class Validation(unittest.TestCase):
    def test_bad_yields_and_hours(self):
        bad_calls = (
            ([1, -1], 2),
            ([1, 2], -1),
            ([1.5], 1),
            ([True], 1),
            (["3"], 1),
            ([3], 1.0),
            ([3], True),
            ([3], None),
            ([-1], 0),
        )
        for function in BASE_VERSIONS + (fishing_plan, max_fish_must_fish):
            for yields, hours in bad_calls:
                with self.subTest(function=function.__name__, call=(yields, hours)):
                    with self.assertRaises(ValueError):
                        function(yields, hours)

    def test_bad_input_with_drops(self):
        bad_calls = (
            ([5, 5], [1], 2),
            ([5], [1, 1], 2),
            ([5], [0], 2),
            ([5], [-1], 2),
            ([5], [1.0], 2),
            ([5], [True], 2),
            ([-5], [1], 2),
            ([5], [1], -2),
        )
        for call in bad_calls:
            with self.subTest(call=call), self.assertRaises(ValueError):
                max_fish_with_drops(*call)


class Plan(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(fishing_plan([90, 100], 100), [45, 55])

    def test_ties_go_to_lower_indices(self):
        self.assertEqual(fishing_plan([5, 5, 3], 3), [2, 1, 0])
        self.assertEqual(fishing_plan([3, 5, 5], 3), [0, 2, 1])
        # After one hour at the 4, both ponds stand at 3.
        self.assertEqual(fishing_plan([3, 4], 2), [1, 1])
        self.assertEqual(fishing_plan([4, 3], 2), [2, 0])

    def test_useless_hours_are_left_out(self):
        self.assertEqual(fishing_plan([4, 1, 0], 10), [4, 1, 0])
        self.assertEqual(fishing_plan([], 4), [])
        self.assertEqual(fishing_plan([6, 6], 0), [0, 0])

    def test_random_plans(self):
        rng = random.Random(11)
        for _ in range(1500):
            yields = [rng.randint(0, 9) for _ in range(rng.randint(0, 6))]
            hours = rng.randint(0, sum(yields) + 3)
            # Simulate the hours; max() picks the lowest index among ties.
            left, expected = list(yields), [0] * len(yields)
            for _ in range(min(hours, sum(yields))):
                best = max(range(len(left)), key=lambda i: left[i])
                left[best] -= 1
                expected[best] += 1
            self.assertEqual(fishing_plan(yields, hours), expected, (yields, hours))


class MustFish(unittest.TestCase):
    def test_below_zero(self):
        self.assertEqual(max_fish_must_fish([2, 1], 3), 4)
        self.assertEqual(max_fish_must_fish([2, 1], 5), 4)
        self.assertEqual(max_fish_must_fish([2, 1], 6), 3)
        self.assertEqual(max_fish_must_fish([2, 1], 7), 2)
        self.assertEqual(max_fish_must_fish([0], 3), -3)

    def test_source_example_never_reaches_zero(self):
        self.assertEqual(max_fish_must_fish([90, 100], 100), 7075)

    def test_no_ponds(self):
        self.assertEqual(max_fish_must_fish([], 0), 0)
        with self.assertRaises(ValueError):
            max_fish_must_fish([], 1)

    def test_every_small_input_against_all_splits(self):
        for size in (1, 2, 3):
            for yields in product(range(3), repeat=size):
                for hours in range(7):
                    self.assertEqual(
                        max_fish_must_fish(list(yields), hours),
                        brute_splits(yields, hours, floor=None),
                        (yields, hours),
                    )

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(800):
            yields = [rng.randint(0, 8) for _ in range(rng.randint(1, 5))]
            hours = rng.randint(0, 45)
            self.assertEqual(
                max_fish_must_fish(yields, hours),
                brute_top(yields, hours, floor=None),
                (yields, hours),
            )


class Drops(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(max_fish_with_drops([10, 9], [4, 1], 4), 34)
        self.assertEqual(max_fish_with_drops([10, 9], [4, 1], 6), 46)
        self.assertEqual(max_fish_with_drops([10], [4], 9), 18)
        self.assertEqual(max_fish_with_drops([10], [5], 9), 15)
        self.assertEqual(max_fish_with_drops([3], [100], 2), 3)
        self.assertEqual(max_fish_with_drops([], [], 2), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(8)
        for _ in range(1500):
            size = rng.randint(0, 6)
            yields = [rng.randint(0, 20) for _ in range(size)]
            drops = [rng.randint(1, 6) for _ in range(size)]
            hours = rng.randint(0, 40)
            self.assertEqual(
                max_fish_with_drops(yields, drops, hours),
                brute_top(yields, hours, drops),
                (yields, drops, hours),
            )

    def test_drop_of_one_is_the_base_problem(self):
        self.assertEqual(max_fish_with_drops([90, 100], [1, 1], 100), 7075)


if __name__ == "__main__":
    unittest.main()
