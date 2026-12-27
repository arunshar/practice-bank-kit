"""Tests for u097. The brute force below follows the statement literally."""

import random
import unittest

from solution import (
    best_split,
    min_time_gap,
    min_time_gap_large,
    min_time_gap_round_down,
    stair_time,
)


def brute_stairs(n, m, e1, e2, c, up=True):
    energy = m * e1
    if energy < (n - m) * e2:
        return None
    total = 0
    for _ in range(n - m):
        if energy <= 0:
            return None
        total += -(-c // energy) if up else c // energy
        energy -= e2
    return total


def brute_best(n, e1, t1, e2, c, up=True):
    options = []
    for m in range(n + 1):
        stairs = brute_stairs(n, m, e1, e2, c, up)
        if stairs is not None:
            options.append((abs(m * t1 - stairs), m))
    gap, m = min(options)
    return m, gap


def random_case(rng):
    return (
        rng.randint(0, 25),
        rng.choice([0, 1, 2, 3, 5, 9, 40]),
        rng.choice([0, 1, 2, 5, 30]),
        rng.choice([0, 1, 2, 3, 7, 40]),
        rng.choice([0, 1, 2, 12, 60, 500, 10000]),
    )


EXAMPLES = [
    ((6, 4, 2, 2, 40), 2),
    ((4, 10, 3, 5, 20), 3),
    ((3, 0, 5, 1, 10), 15),
    ((3, 2, 1, 0, 12), 1),
    ((0, 7, 7, 7, 7), 0),
]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for args, expected in EXAMPLES:
            self.assertEqual(min_time_gap(*args), expected, args)
            self.assertEqual(min_time_gap_large(*args), expected, args)

    def test_stair_time_values(self):
        self.assertEqual(stair_time(6, 4, 4, 2, 40), 6)
        self.assertEqual(stair_time(6, 2, 4, 2, 40), 42)
        self.assertIsNone(stair_time(6, 1, 4, 2, 40))

    def test_exactly_enough_energy_is_valid(self):
        # m = 1 gives 4 energy for two floors that use 2 each.
        self.assertEqual(stair_time(3, 1, 4, 2, 8), 2 + 4)
        self.assertEqual(min_time_gap(3, 4, 6, 2, 8), 0)

    def test_zero_energy_rules(self):
        self.assertIsNone(stair_time(3, 0, 2, 0, 12))
        self.assertIsNone(stair_time(3, 0, 2, 0, 0))
        self.assertIsNone(stair_time(3, 2, 0, 0, 0))
        self.assertEqual(stair_time(3, 3, 0, 5, 9), 0)
        self.assertEqual(stair_time(0, 0, 0, 0, 9), 0)
        self.assertEqual(min_time_gap(3, 0, 4, 0, 9), 12)

    def test_zero_constants(self):
        self.assertEqual(min_time_gap(5, 3, 0, 1, 0), 0)
        self.assertEqual(min_time_gap(5, 3, 4, 1, 0), 8)

    def test_bad_input(self):
        for args in [(-1, 1, 1, 1, 1), (1, -1, 1, 1, 1), (1, 1, -1, 1, 1),
                     (1, 1, 1, -1, 1), (1, 1, 1, 1, -1), (1.5, 1, 1, 1, 1),
                     (True, 1, 1, 1, 1)]:
            for function in (min_time_gap, min_time_gap_round_down,
                             best_split, min_time_gap_large):
                with self.assertRaises(ValueError):
                    function(*args)
        for args in [(3, -1, 1, 1, 1), (3, 4, 1, 1, 1), (-3, 0, 1, 1, 1)]:
            with self.assertRaises(ValueError):
                stair_time(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(97)
        for _ in range(3000):
            args = random_case(rng)
            self.assertEqual(min_time_gap(*args), brute_best(*args)[1], args)

    def test_random_stair_time(self):
        rng = random.Random(98)
        for _ in range(3000):
            n, e1, _t1, e2, c = random_case(rng)
            m = rng.randint(0, n)
            self.assertEqual(stair_time(n, m, e1, e2, c),
                             brute_stairs(n, m, e1, e2, c), (n, m, e1, e2, c))


class VariantTests(unittest.TestCase):
    def test_round_down_example(self):
        self.assertEqual(min_time_gap_round_down(6, 4, 2, 2, 40), 4)

    def test_round_down_random(self):
        rng = random.Random(99)
        for _ in range(3000):
            args = random_case(rng)
            self.assertEqual(min_time_gap_round_down(*args),
                             brute_best(*args, up=False)[1], args)


class FollowUpTests(unittest.TestCase):
    def test_split_tie_takes_smallest_m(self):
        # With no times at all, every valid split ties at gap 0.
        self.assertEqual(best_split(6, 4, 0, 2, 0), (2, 0))
        # m = 0 is not valid here because it has zero energy.
        self.assertEqual(best_split(6, 4, 0, 0, 0), (1, 0))

    def test_split_tie_across_the_two_sides(self):
        # m = 1 gives 1 - 3 = -2 and m = 2 gives 2 - 0 = 2.
        self.assertEqual(brute_best(2, 4, 1, 4, 12), (1, 2))
        self.assertEqual(best_split(2, 4, 1, 4, 12), (1, 2))

    def test_split_random(self):
        rng = random.Random(100)
        for _ in range(3000):
            args = random_case(rng)
            self.assertEqual(best_split(*args), brute_best(*args), args)

    def test_medium_values_against_brute_force(self):
        rng = random.Random(101)
        for _ in range(60):
            args = (rng.randint(100, 300), rng.randint(1, 50),
                    rng.randint(0, 50), rng.randint(0, 20),
                    rng.randint(1, 10 ** 6))
            self.assertEqual(best_split(*args), brute_best(*args), args)

    def test_very_tall_building(self):
        n = 10 ** 12
        # c = 1 makes every stair floor cost 1, so stairs take n - m.
        # Validity needs m >= n / 2, and the two times meet exactly there.
        self.assertEqual(best_split(n, 1, 1, 1, 1), (n // 2, 0))
        m, gap = best_split(n, 3, 5, 2, 10 ** 8)
        stairs = stair_time(n, m, 3, 2, 10 ** 8)
        self.assertEqual(gap, abs(5 * m - stairs))
        for other in (m - 1, m + 1):
            value = stair_time(n, other, 3, 2, 10 ** 8)
            if value is not None:
                self.assertGreaterEqual(abs(5 * other - value), gap)


class AdversarialTests(unittest.TestCase):
    def test_first_valid_split_rounds_up(self):
        # n * e2 is not a multiple of e1 + e2, so rounding down would allow m - 1.
        self.assertIsNone(stair_time(6, 2, 3, 2, 10))
        self.assertIsNotNone(stair_time(6, 3, 3, 2, 10))
        self.assertIsNone(stair_time(8, 4, 3, 4, 10))
        self.assertIsNotNone(stair_time(8, 5, 3, 4, 10))

    def test_huge_constant_stays_exact(self):
        # A float division would lose the low digits of c.
        c = 10 ** 30 + 1
        self.assertEqual(stair_time(2, 1, 3, 1, c), (c + 2) // 3)
        self.assertEqual(min_time_gap(1, 3, 0, 1, c), 0)
        self.assertEqual(min_time_gap(2, 3, c, 1, c), c - (c + 2) // 3)

    def test_grouped_sum_matches_on_long_runs(self):
        rng = random.Random(102)
        for _ in range(200):
            n, e1, e2 = rng.randint(1, 400), rng.randint(1, 60), rng.randint(1, 60)
            c = rng.randint(0, 20000)
            m = rng.randint(0, n)
            self.assertEqual(stair_time(n, m, e1, e2, c),
                             brute_stairs(n, m, e1, e2, c), (n, m, e1, e2, c))


if __name__ == "__main__":
    unittest.main()
