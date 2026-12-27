import random
import unittest
from itertools import combinations

from solution import (
    best_any_mix,
    best_each_once,
    best_for_every_window,
    best_rate_type,
    best_single_type,
)


def brute_single(revenue, duration, k):
    """Simulate the runs minute by minute instead of dividing."""
    best = (-1, 0)
    for i in range(len(revenue)):
        used, total, runs = 0, 0, 0
        while used + duration[i] <= k:
            used += duration[i]
            total += revenue[i]
            runs += 1
        if runs and (best[0] == -1 or total > best[1]):
            best = (i, total)
    return best


def brute_once(revenue, duration, k):
    best = 0
    for size in range(len(revenue) + 1):
        for group in combinations(range(len(revenue)), size):
            if sum(duration[i] for i in group) <= k:
                best = max(best, sum(revenue[i] for i in group))
    return best


def brute_mix(revenue, duration, k):
    """Try every number of runs of every type."""

    def explore(i, left):
        if i == len(revenue):
            return 0
        return max(
            runs * revenue[i] + explore(i + 1, left - runs * duration[i])
            for runs in range(left // duration[i] + 1)
        )

    return explore(0, k)


def random_types(rng, max_n, max_revenue, max_duration):
    n = rng.randint(0, max_n)
    revenue = [rng.randint(0, max_revenue) for _ in range(n)]
    duration = [rng.randint(1, max_duration) for _ in range(n)]
    return revenue, duration


class SingleTypeTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(best_single_type([10, 7, 4], [6, 4, 3], 12), (1, 21))
        self.assertEqual(best_single_type([9, 10], [4, 5], 5), (1, 10))
        self.assertEqual(best_single_type([6, 3], [4, 2], 8), (0, 12))
        self.assertEqual(best_single_type([5], [10], 10), (0, 5))
        self.assertEqual(best_single_type([5], [10], 9), (-1, 0))

    def test_nothing_fits_or_nothing_given(self):
        self.assertEqual(best_single_type([], [], 5), (-1, 0))
        self.assertEqual(best_single_type([3, 4], [1, 1], 0), (-1, 0))

    def test_zero_revenue_type_that_fits_is_chosen(self):
        self.assertEqual(best_single_type([0], [1], 5), (0, 0))
        self.assertEqual(best_single_type([9, 0, 0], [6, 2, 1], 5), (1, 0))

    def test_tie_goes_to_lowest_number(self):
        self.assertEqual(best_single_type([1, 3, 6], [5, 2, 4], 8), (1, 12))

    def test_large_values_stay_exact(self):
        big = 10**18 + 1
        self.assertEqual(
            best_single_type([big, big + 1], [1, 1], 10**9),
            (1, (big + 1) * 10**9),
        )

    def test_many_types(self):
        n = 100_000
        self.assertEqual(
            best_single_type(list(range(n)), [1] * n, 10), (n - 1, (n - 1) * 10)
        )

    def test_random_against_brute_force(self):
        rng = random.Random(50)
        for _ in range(3000):
            revenue, duration = random_types(rng, 6, 8, 8)
            k = rng.randint(0, 25)
            self.assertEqual(
                best_single_type(revenue, duration, k),
                brute_single(revenue, duration, k),
                (revenue, duration, k),
            )


class RateTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(best_rate_type([10, 7, 4], [6, 4, 3]), 1)
        self.assertEqual(best_rate_type([9, 10], [4, 5]), 0)

    def test_empty_and_ties(self):
        self.assertEqual(best_rate_type([], []), -1)
        self.assertEqual(best_rate_type([1, 2, 4], [3, 4, 8]), 1)
        self.assertEqual(best_rate_type([0, 0], [2, 1]), 0)

    def test_rates_that_look_equal_as_floats(self):
        big = 10**17
        self.assertEqual(best_rate_type([big, big + 1], [big + 1, big + 2]), 1)


class EachOnceTest(unittest.TestCase):
    def check(self, revenue, duration, k, expected):
        total, chosen = best_each_once(revenue, duration, k)
        self.assertEqual(total, expected, (revenue, duration, k))
        self.assertEqual(chosen, sorted(set(chosen)))
        self.assertTrue(all(0 <= i < len(revenue) for i in chosen))
        self.assertLessEqual(sum(duration[i] for i in chosen), k)
        self.assertEqual(sum(revenue[i] for i in chosen), total)

    def test_example(self):
        self.assertEqual(best_each_once([10, 7, 4], [6, 4, 3], 11), (17, [0, 1]))

    def test_edges(self):
        self.check([], [], 5, 0)
        self.check([5], [3], 2, 0)
        self.check([5], [3], 3, 5)
        self.check([5], [3], 300, 5)
        self.check([5, 6], [3, 4], 0, 0)
        self.check([5, 5, 5], [2, 2, 2], 4, 10)

    def test_huge_window_with_small_queries(self):
        self.check([1, 2, 3], [4, 5, 6], 10**15, 6)

    def test_random_against_brute_force(self):
        rng = random.Random(51)
        for _ in range(800):
            revenue, duration = random_types(rng, 8, 12, 8)
            k = rng.randint(0, 40)
            self.check(revenue, duration, k, brute_once(revenue, duration, k))


class AnyMixTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(best_any_mix([10, 7, 4], [6, 4, 3], 11), 18)

    def test_edges(self):
        self.assertEqual(best_any_mix([], [], 9), 0)
        self.assertEqual(best_any_mix([5], [3], 0), 0)
        self.assertEqual(best_any_mix([5], [3], 2), 0)
        self.assertEqual(best_any_mix([5], [3], 3), 5)

    def test_random_against_brute_force(self):
        rng = random.Random(52)
        for _ in range(1500):
            revenue, duration = random_types(rng, 3, 9, 5)
            k = rng.randint(0, 40)
            self.assertEqual(
                best_any_mix(revenue, duration, k),
                brute_mix(revenue, duration, k),
                (revenue, duration, k),
            )

    def test_very_large_window(self):
        # 10**12 minutes: type 0 (3 per 2 minutes) fills an even window.
        self.assertEqual(best_any_mix([3, 4], [2, 3], 10**12), 3 * 10**12 // 2)
        # An odd window swaps one run of type 0 and the idle minute for type 1.
        self.assertEqual(
            best_any_mix([3, 4], [2, 3], 10**12 + 1), 3 * (10**12 - 2) // 2 + 4
        )


class EveryWindowTest(unittest.TestCase):
    def test_small_case(self):
        self.assertEqual(
            best_for_every_window([9, 10], [4, 5], 8),
            [(-1, 0)] * 4 + [(0, 9), (1, 10), (1, 10), (1, 10), (0, 18)],
        )

    def test_edges(self):
        self.assertEqual(best_for_every_window([], [], 2), [(-1, 0)] * 3)
        self.assertEqual(best_for_every_window([4], [1], 0), [(-1, 0)])
        self.assertEqual(
            best_for_every_window([0, 0], [2, 1], 2), [(-1, 0), (1, 0), (0, 0)]
        )

    def test_random_against_brute_force(self):
        rng = random.Random(53)
        for _ in range(600):
            revenue, duration = random_types(rng, 6, 6, 7)
            max_k = rng.randint(0, 25)
            self.assertEqual(
                best_for_every_window(revenue, duration, max_k),
                [brute_single(revenue, duration, t) for t in range(max_k + 1)],
                (revenue, duration, max_k),
            )


class ValidationTest(unittest.TestCase):
    def test_bad_types_are_rejected_everywhere(self):
        bad = [
            ([1, 2], [1]),
            ([-1], [1]),
            ([1], [0]),
            ([1], [-2]),
            ([1.5], [1]),
            ([1], [0.5]),
            ([True], [1]),
        ]
        for revenue, duration in bad:
            with self.subTest(revenue=revenue, duration=duration):
                with self.assertRaises(ValueError):
                    best_rate_type(revenue, duration)
                for function in (
                    best_single_type,
                    best_each_once,
                    best_any_mix,
                    best_for_every_window,
                ):
                    with self.assertRaises(ValueError):
                        function(revenue, duration, 5)

    def test_bad_window_is_rejected_everywhere(self):
        for function in (
            best_single_type,
            best_each_once,
            best_any_mix,
            best_for_every_window,
        ):
            for k in (-1, 2.5, True):
                with self.subTest(function=function.__name__, k=k):
                    with self.assertRaises(ValueError):
                        function([1], [1], k)


class AdversarialTest(unittest.TestCase):
    def test_mix_around_the_window_limit(self):
        # The reduction for large windows starts at (best-rate duration) * (longest
        # duration), so compare with a plain table on both sides of that point.
        cases = [
            ([5, 7, 9], [3, 4, 7]),
            ([10, 11], [7, 8]),
            ([0, 0], [2, 3]),
            ([13, 1], [5, 1]),
        ]
        for revenue, duration in cases:
            plain = [0]
            for t in range(1, 200):
                options = [plain[-1]]
                for earned, minutes in zip(revenue, duration):
                    if minutes <= t:
                        options.append(plain[t - minutes] + earned)
                plain.append(max(options))
            for t, expected in enumerate(plain):
                with self.subTest(revenue=revenue, duration=duration, k=t):
                    self.assertEqual(best_any_mix(revenue, duration, t), expected)

    def test_best_rate_loses_by_one_minute(self):
        self.assertEqual(best_single_type([100, 51], [50, 26], 99), (1, 153))
        self.assertEqual(best_single_type([100, 51], [50, 26], 100), (0, 200))

    def test_every_window_ties_go_to_the_lowest_number(self):
        revenue, duration = [4, 2, 2, 1], [4, 2, 2, 1]
        self.assertEqual(
            best_for_every_window(revenue, duration, 8),
            [best_single_type(revenue, duration, t) for t in range(9)],
        )
        self.assertEqual(best_for_every_window(revenue, duration, 5)[4:], [(0, 4), (3, 5)])

    def test_once_with_duplicates_zero_revenue_and_exact_fill(self):
        for revenue, duration, k, expected in [
            ([6, 5, 5], [5, 4, 4], 8, 10),
            ([6, 5, 5], [5, 4, 4], 7, 6),
            ([0, 0], [1, 1], 2, 0),
        ]:
            total, chosen = best_each_once(revenue, duration, k)
            self.assertEqual(total, expected)
            self.assertEqual(sum(revenue[i] for i in chosen), expected)
            self.assertLessEqual(sum(duration[i] for i in chosen), k)


if __name__ == "__main__":
    unittest.main()
