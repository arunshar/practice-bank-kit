"""Tests for s079. The brute force below checks every subset."""

import random
import unittest
from fractions import Fraction
from itertools import permutations, product

from solution import (
    MAX_WIDE_ENDPOINTS,
    choose_endpoints,
    get_max_requests,
    get_max_requests_wide,
    max_requests_partial,
    max_requests_with_copies,
    max_total_value,
    solve_text,
)

SOURCE_1 = ([200, 100, 350, 50, 100], [270, 142, 450, 124, 189], 500)
SOURCE_2 = ([100, 500, 80, 25, 400], [100, 1000, 120, 110, 100], 200)
SINGLE_USE = (get_max_requests, max_total_value, get_max_requests_wide)
ALL_NUMERIC = SINGLE_USE + (
    choose_endpoints,
    max_requests_partial,
    max_requests_with_copies,
)


def brute_force(costs, gains, limit):
    best = 0
    for mask in range(1 << len(costs)):
        picked = [i for i in range(len(costs)) if mask >> i & 1]
        if sum(costs[i] for i in picked) <= limit:
            best = max(best, sum(gains[i] for i in picked))
    return best


def brute_force_copies(costs, gains, limit):
    options = [
        gain + brute_force_copies(costs, gains, limit - cost)
        for cost, gain in zip(costs, gains)
        if cost <= limit
    ]
    return max(options, default=0)


def brute_force_partial(costs, gains, limit):
    """Some best answer has at most one partly filled endpoint."""
    best = Fraction(0)
    n = len(costs)
    for mask in range(1 << n):
        left = limit - sum(costs[i] for i in range(n) if mask >> i & 1)
        if left < 0:
            continue
        full = sum(gains[i] for i in range(n) if mask >> i & 1)
        best = max(best, Fraction(full))
        for i in range(n):
            if not mask >> i & 1:
                used = min(left, costs[i])
                best = max(best, full + Fraction(gains[i] * used, costs[i]))
    return best


def random_case(rng, max_n=8, max_cost=12, max_limit=35):
    n = rng.randint(0, max_n)
    costs = [rng.randint(1, max_cost) for _ in range(n)]
    gains = [rng.randint(0, 15) for _ in range(n)]
    return costs, gains, rng.randint(0, max_limit)


class SingleUseTest(unittest.TestCase):
    def check(self, costs, gains, limit, expected):
        for function in SINGLE_USE:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(costs, gains, limit), expected)

    def test_source_example_1(self):
        self.check(*SOURCE_1, 763)

    def test_source_example_2(self):
        self.check(*SOURCE_2, 230)

    def test_source_generic_examples(self):
        self.check([2, 1, 3], [3, 2, 4], 4, 6)
        self.check([1, 3, 4, 5], [1, 4, 5, 7], 7, 9)

    def test_too_large_endpoint_is_skipped(self):
        self.check([5], [9], 4, 0)

    def test_exact_fit_counts(self):
        self.check([5], [9], 5, 9)

    def test_endpoint_is_used_once(self):
        self.check([2], [7], 4, 7)

    def test_equal_endpoints_are_separate(self):
        self.check([2, 2, 2], [7, 7, 7], 4, 14)

    def test_empty_and_zero(self):
        self.check([], [], 10, 0)
        self.check([1, 2], [5, 6], 0, 0)
        self.check([1, 2], [0, 0], 3, 0)

    def test_everything_fits(self):
        self.check([1, 2, 3], [4, 5, 6], 6, 15)
        self.check([1, 2, 3], [4, 5, 6], 5, 11)

    def test_total_above_32_bits(self):
        self.check([1] * 30, [10**9] * 30, 100, 30 * 10**9)

    def test_input_is_not_changed(self):
        costs, gains = [3, 1, 2], [4, 5, 6]
        for function in ALL_NUMERIC:
            function(costs, gains, 4)
            self.assertEqual((costs, gains), ([3, 1, 2], [4, 5, 6]))

    def test_random_against_brute_force(self):
        rng = random.Random(79)
        for _ in range(400):
            case = random_case(rng)
            self.check(*case, brute_force(*case))

    def test_largest_stated_size(self):
        # Even needs and an odd limit leave one unit unused.
        limit = 10**5 - 1
        costs = [2000] * 100
        gains = list(range(1, 101))
        self.assertEqual(
            get_max_requests(costs, gains, limit), sum(range(52, 101))
        )


class ValidationTest(unittest.TestCase):
    def test_bad_input_raises(self):
        bad = [
            ([1, 2], [1], 5),
            ([1], [1, 2], 5),
            ([0], [1], 5),
            ([-1], [1], 5),
            ([1], [-1], 5),
            ([1], [1], -1),
            ([1.0], [1], 5),
            ([1], [1.5], 5),
            ([True], [1], 5),
            ([1], [1], True),
            ([1], [1], "5"),
        ]
        for function in ALL_NUMERIC:
            for case in bad:
                with self.subTest(function=function.__name__, case=case):
                    with self.assertRaises(ValueError):
                        function(*case)


class TextTest(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(solve_text("3 4\n2 3\n1 2\n3 4\n"), "6")
        self.assertEqual(solve_text("4 7\n1 1\n3 4\n4 5\n5 7"), "9")

    def test_no_items(self):
        self.assertEqual(solve_text("0 5"), "0")

    def test_bad_text_raises(self):
        for text in (
            "",
            "3",
            "1 5",
            "1 5\n2",
            "1 5\n2 3 4",
            "1 5\n2 3\n4 5",
            "1 5\n-2 3",
            "1 5\n+2 3",
            "1 1_0\n2 3",
            "1 5\n2 x",
            "1 5\n\u0662 3",
            "1 5\n0 3",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


class ChooseTest(unittest.TestCase):
    def check(self, costs, gains, limit):
        chosen = choose_endpoints(costs, gains, limit)
        self.assertEqual(chosen, sorted(set(chosen)))
        self.assertTrue(all(0 <= i < len(costs) for i in chosen))
        self.assertLessEqual(sum(costs[i] for i in chosen), limit)
        self.assertEqual(
            sum(gains[i] for i in chosen), brute_force(costs, gains, limit)
        )

    def test_source_examples(self):
        # Each source example has one best choice.
        self.assertEqual(choose_endpoints(*SOURCE_1), [2, 3, 4])
        self.assertEqual(choose_endpoints(*SOURCE_2), [2, 3])

    def test_nothing_fits(self):
        self.assertEqual(choose_endpoints([5], [9], 4), [])
        self.assertEqual(choose_endpoints([], [], 4), [])

    def test_random(self):
        rng = random.Random(791)
        for _ in range(300):
            self.check(*random_case(rng))


class PartialTest(unittest.TestCase):
    def test_source_example_with_parts(self):
        # Four endpoints use 450 units, and 50 of 350 units serve 450 / 7.
        self.assertEqual(
            max_requests_partial(*SOURCE_1), 725 + Fraction(450, 7)
        )

    def test_small_cases(self):
        self.assertEqual(max_requests_partial([5], [9], 4), Fraction(36, 5))
        self.assertEqual(max_requests_partial([5], [9], 6), 9)
        self.assertEqual(max_requests_partial([], [], 6), 0)
        self.assertEqual(max_requests_partial([5], [9], 0), 0)

    def test_random(self):
        rng = random.Random(792)
        for _ in range(200):
            case = random_case(rng, max_n=6)
            self.assertEqual(
                max_requests_partial(*case), brute_force_partial(*case)
            )


class CopiesTest(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(max_requests_with_copies([2], [7], 4), 14)
        self.assertEqual(max_requests_with_copies([2], [7], 5), 14)
        self.assertEqual(max_requests_with_copies([5], [9], 4), 0)
        self.assertEqual(max_requests_with_copies([], [], 4), 0)

    def test_random(self):
        rng = random.Random(793)
        for _ in range(200):
            case = random_case(rng, max_n=4, max_cost=8, max_limit=12)
            self.assertEqual(
                max_requests_with_copies(*case), brute_force_copies(*case)
            )


class WideTest(unittest.TestCase):
    def test_random_huge_bandwidth(self):
        rng = random.Random(794)
        for _ in range(60):
            n = rng.randint(1, 10)
            costs = [rng.randint(1, 10**15) for _ in range(n)]
            gains = [rng.randint(1, 10**9) for _ in range(n)]
            limit = rng.randint(0, sum(costs))
            self.assertEqual(
                get_max_requests_wide(costs, gains, limit),
                brute_force(costs, gains, limit),
            )

    def test_forty_endpoints(self):
        # Powers of two with gain equal to cost: every limit is reachable.
        costs = [2**i for i in range(MAX_WIDE_ENDPOINTS)]
        limit = 0b1011001110001111000011111000001111110101
        self.assertEqual(get_max_requests_wide(costs, costs, limit), limit)

    def test_too_many_endpoints_raise(self):
        ones = [1] * (MAX_WIDE_ENDPOINTS + 1)
        with self.assertRaises(ValueError):
            get_max_requests_wide(ones, ones, 5)


class AdversarialTests(unittest.TestCase):
    def test_every_small_instance_with_two_endpoints(self):
        for costs in product(range(1, 5), repeat=2):
            for gains in product(range(3), repeat=2):
                for limit in range(9):
                    case = (list(costs), list(gains), limit)
                    expected = brute_force(*case)
                    for function in SINGLE_USE:
                        self.assertEqual(function(*case), expected, case)

    def test_order_of_endpoints_does_not_matter(self):
        pairs = list(zip(*SOURCE_1[:2]))
        for order in permutations(pairs):
            costs, gains = zip(*order)
            self.assertEqual(get_max_requests(costs, gains, SOURCE_1[2]), 763)

    def test_most_requests_per_unit_first_is_wrong(self):
        for function in SINGLE_USE:
            self.assertEqual(function([1, 10], [2, 10], 10), 10)

    def test_equal_costs_keep_the_larger_gain(self):
        for gains in ([3, 9, 5], [9, 5, 3], [5, 3, 9]):
            for function in SINGLE_USE:
                self.assertEqual(function([4, 4, 4], gains, 7), 9)

    def test_unused_bandwidth_needs_no_table(self):
        self.assertEqual(get_max_requests([3, 4], [5, 6], 10**15), 11)
        self.assertEqual(choose_endpoints([3, 4], [5, 6], 10**15), [0, 1])


if __name__ == "__main__":
    unittest.main()
