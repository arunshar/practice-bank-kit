"""Tests for l007.

The exact tests list every coin sequence up to a fixed length and add the
probabilities as fractions. They accept any correct method. If a sampler is
exact, then the probability of returning v within L flips is at most the
target, and it falls short by at most the probability of still running.
"""

import itertools
import math
import random
import unittest
from collections import Counter
from fractions import Fraction

from solution import (
    get_random_01_biased,
    get_random_01_biased_few_calls,
    get_random_06_uniform,
    get_random_below,
    random_point_in_disk,
)

HALF = Fraction(1, 2)


class OutOfFlips(Exception):
    """The scripted coin has no flips left."""


def scripted(bits):
    """A coin that replays bits and then raises OutOfFlips."""
    remaining = iter(bits)

    def coin():
        for bit in remaining:
            return bit
        raise OutOfFlips

    return coin


def forbidden_coin():
    raise AssertionError("the coin must not be called here")


def seeded_coin(p, rng):
    """A coin that returns 0 with probability p, and a call counter."""
    calls = [0]

    def coin():
        calls[0] += 1
        return 0 if rng.random() < p else 1

    return coin, calls


def finished_runs(sampler, depth):
    """Count finished runs by (value, zeros used, ones used)."""
    table = Counter()
    stack = [()]
    while stack:
        prefix = stack.pop()
        try:
            value = sampler(scripted(prefix))
        except OutOfFlips:
            if len(prefix) < depth:
                stack.append(prefix + (0,))
                stack.append(prefix + (1,))
            continue
        ones = sum(prefix)
        table[value, len(prefix) - ones, ones] += 1
    return table


def distribution(table, p):
    """Exact probability of each value within the depth, for P(0) = p."""
    result = {}
    for (value, zeros, ones), count in table.items():
        share = count * p**zeros * (1 - p) ** ones
        result[value] = result.get(value, Fraction(0)) + share
    return result


def brute_force_uniform(n, coin):
    """Flip n times until exactly one flip is 1, then return its place."""
    while True:
        flips = [coin() for _ in range(n)]
        if sum(flips) == 1:
            return flips.index(1)


class ExactMixin:
    def assert_exact(self, table, p, target, max_residual=None):
        got = distribution(table, p)
        residual = 1 - sum(got.values())
        self.assertLessEqual(set(got), set(target))
        for value, wanted in target.items():
            have = got.get(value, Fraction(0))
            self.assertLessEqual(have, wanted, (value, p))
            self.assertGreaterEqual(have, wanted - residual, (value, p))
        if max_residual is not None:
            self.assertLessEqual(residual, max_residual)


class TestUniform06(ExactMixin, unittest.TestCase):
    def test_exact_for_many_p(self):
        table = finished_runs(get_random_06_uniform, 16)
        target = {value: Fraction(1, 7) for value in range(7)}
        # 3/10 is the source example. The others are mine.
        for p in (Fraction(3, 10), HALF, Fraction(9, 10), Fraction(1, 10)):
            with self.subTest(p=p):
                self.assert_exact(table, p, target)

    def test_exact_test_has_power(self):
        table = finished_runs(get_random_06_uniform, 16)
        self.assertGreater(sum(distribution(table, HALF).values()), HALF)

    def test_source_worked_table(self):
        # This checks the labels in the source table, which are a free choice.
        # It applies to the reference only, so another correct method passes.
        if not get_random_06_uniform.__code__.co_filename.endswith("solution.py"):
            self.skipTest("the source labels are one valid choice of several")
        pair_for = {0: (0, 1), 1: (1, 0)}
        for bits in itertools.product((0, 1), repeat=3):
            flips = sum((pair_for[bit] for bit in bits), ())
            value = bits[0] * 4 + bits[1] * 2 + bits[2]
            if value == 7:
                with self.assertRaises(OutOfFlips):
                    get_random_06_uniform(scripted(flips))
                flips += (0, 1, 1, 0, 0, 1)  # a new batch that spells 2
                value = 2
            self.assertEqual(get_random_06_uniform(scripted(flips)), value)
            # Equal pairs are thrown away wherever they appear.
            padded = (0, 0, 1, 1) + flips[:2] + (1, 1) + flips[2:]
            self.assertEqual(get_random_06_uniform(scripted(padded)), value)

    def test_frequencies_against_brute_force(self):
        rng = random.Random(7)
        trials = 14000
        for p in (0.3, 0.75):
            coin, _ = seeded_coin(p, rng)
            got = Counter(get_random_06_uniform(coin) for _ in range(trials))
            brute_coin, _ = seeded_coin(0.8, rng)
            brute = Counter(
                brute_force_uniform(7, brute_coin) for _ in range(trials)
            )
            self.assertLessEqual(set(got), set(range(7)))
            for value in range(7):
                # The difference has a standard deviation near 0.0042.
                gap = abs(got[value] - brute[value]) / trials
                self.assertLess(gap, 0.02)

    def test_mean_calls_at_one_half(self):
        coin, calls = seeded_coin(0.5, random.Random(11))
        trials = 5000
        for _ in range(trials):
            get_random_06_uniform(coin)
        self.assertLess(calls[0] / trials, 20)

    def test_very_unfair_coin_finishes(self):
        coin, _ = seeded_coin(0.99, random.Random(3))
        self.assertIn(get_random_06_uniform(coin), range(7))

    def test_bad_coin_value(self):
        for bad in (2, -1, None, "0", 0.5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                get_random_06_uniform(lambda bad=bad: bad)


class TestBelow(ExactMixin, unittest.TestCase):
    def test_exact_for_small_n(self):
        for n in range(1, 10):
            table = finished_runs(lambda coin, n=n: get_random_below(n, coin), 12)
            target = {value: Fraction(1, n) for value in range(n)}
            for p in (Fraction(3, 10), HALF, Fraction(4, 5)):
                with self.subTest(n=n, p=p):
                    self.assert_exact(table, p, target)

    def test_random_n_and_p(self):
        rng = random.Random(2026)
        for _ in range(12):
            n = rng.randint(2, 6)
            p = Fraction(rng.randint(1, 19), 20)
            table = finished_runs(lambda coin, n=n: get_random_below(n, coin), 12)
            target = {value: Fraction(1, n) for value in range(n)}
            with self.subTest(n=n, p=p):
                self.assert_exact(table, p, target)

    def test_one_needs_no_flips(self):
        self.assertEqual(get_random_below(1, forbidden_coin), 0)

    def test_mean_calls(self):
        rng = random.Random(5)
        trials = 4000
        for n, k in ((2, 1), (4, 2), (5, 3), (8, 3), (9, 4)):
            coin, calls = seeded_coin(0.5, rng)
            for _ in range(trials):
                get_random_below(n, coin)
            with self.subTest(n=n):
                self.assertLess(calls[0] / trials, 2 * k / 0.25)

    def test_large_n_stays_in_range(self):
        coin, _ = seeded_coin(0.4, random.Random(8))
        n = 10**30 + 1
        values = [get_random_below(n, coin) for _ in range(50)]
        self.assertTrue(all(0 <= value < n for value in values))
        self.assertGreater(max(values), n // 2)
        self.assertLess(min(values), n // 2)

    def test_bad_n(self):
        for bad in (0, -1, -7, True, 7.0, "7", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                get_random_below(bad, forbidden_coin)

    def test_bad_coin_value(self):
        with self.assertRaises(ValueError):
            get_random_below(5, lambda: 3)


class TestReverse(ExactMixin, unittest.TestCase):
    SAMPLERS = (get_random_01_biased, get_random_01_biased_few_calls)

    def test_exact_for_every_small_fraction(self):
        for sampler in self.SAMPLERS:
            for b in range(2, 10):
                for a in range(1, b):
                    p = Fraction(a, b)
                    table = finished_runs(lambda coin: sampler(p, coin), 12)
                    with self.subTest(sampler=sampler.__name__, p=p):
                        self.assert_exact(
                            table, HALF, {0: p, 1: 1 - p}, Fraction(1, 10)
                        )

    def test_end_points_need_no_flips(self):
        for sampler in self.SAMPLERS:
            for zero in (0, 0.0, Fraction(0)):
                self.assertEqual(sampler(zero, forbidden_coin), 1)
            for one in (1, 1.0, Fraction(1)):
                self.assertEqual(sampler(one, forbidden_coin), 0)

    def test_float_is_taken_exactly(self):
        for sampler in self.SAMPLERS:
            table = finished_runs(lambda coin: sampler(0.375, coin), 6)
            target = {0: Fraction(3, 8), 1: Fraction(5, 8)}
            self.assert_exact(table, HALF, target, 0)

    def test_tiny_float_is_not_rounded_to_zero(self):
        # With p = 2**-60, sixty 0 flips in a row are the only way to get 0.
        tiny = 2.0**-60
        for sampler in self.SAMPLERS:
            results = {
                sampler(tiny, scripted([side] * 60)) for side in (0, 1)
            }
            self.assertEqual(results, {0, 1})

    def test_mean_calls(self):
        trials = 6000
        for p, k in ((HALF, 1), (Fraction(1, 4), 2), (Fraction(3, 5), 3)):
            coin, calls = seeded_coin(0.5, random.Random(13))
            for _ in range(trials):
                get_random_01_biased(p, coin)
            with self.subTest(p=p):
                self.assertLess(calls[0] / trials, 2 * k)

    def test_few_calls_mean(self):
        trials = 6000
        for p in (HALF, Fraction(1, 3), 0.1, Fraction(1, 10**20)):
            coin, calls = seeded_coin(0.5, random.Random(17))
            for _ in range(trials):
                get_random_01_biased_few_calls(p, coin)
            with self.subTest(p=p):
                self.assertLess(calls[0] / trials, 2.15)

    def test_bad_p(self):
        bad_values = (
            -0.1, 1.5, -1, 2, Fraction(-1, 9), Fraction(10, 9),
            math.nan, math.inf, -math.inf, True, False, "0.5", None,
        )
        for sampler in self.SAMPLERS:
            for bad in bad_values:
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    sampler(bad, forbidden_coin)

    def test_bad_coin_value(self):
        for sampler in self.SAMPLERS:
            for bad in (2, -1, None):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    sampler(Fraction(1, 3), lambda bad=bad: bad)


class TestDisk(unittest.TestCase):
    def test_area_shares(self):
        rng = random.Random(23)
        radius, trials = 2.5, 20000
        inside = Counter()
        quadrants = Counter()
        for _ in range(trials):
            x, y = random_point_in_disk(radius, rng.random)
            distance = math.hypot(x, y)
            self.assertLessEqual(distance, radius * (1 + 1e-12))
            for share in (0.25, 0.5, 0.75):
                inside[share] += distance <= radius * share
            quadrants[x >= 0, y >= 0] += 1
        for share in (0.25, 0.5, 0.75):
            self.assertAlmostEqual(inside[share] / trials, share**2, delta=0.02)
        self.assertEqual(len(quadrants), 4)
        for count in quadrants.values():
            self.assertAlmostEqual(count / trials, 0.25, delta=0.02)

    def test_zero_radius(self):
        rng = random.Random(1)
        self.assertEqual(random_point_in_disk(0, rng.random), (0.0, 0.0))

    def test_bad_radius(self):
        for bad in (-1, -0.001, math.nan, math.inf):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                random_point_in_disk(bad)


class TestAdversarial(ExactMixin, unittest.TestCase):
    def test_exact_for_a_very_unfair_coin(self):
        table = finished_runs(get_random_06_uniform, 16)
        target = {value: Fraction(1, 7) for value in range(7)}
        for p in (Fraction(1, 100), Fraction(99, 100)):
            with self.subTest(p=p):
                self.assert_exact(table, p, target)

    def test_coin_that_breaks_later(self):
        for flips in ((0, 2), (0, 1, 1, 1, None), (0, 1, 0, 1, 1, -1)):
            with self.subTest(flips=flips), self.assertRaises(ValueError):
                get_random_06_uniform(scripted(flips))

    def test_power_of_two_denominator_always_finishes(self):
        # A denominator of 2**5 needs at most five fair flips.
        for sampler in (get_random_01_biased, get_random_01_biased_few_calls):
            for a in range(1, 32, 2):
                p = Fraction(a, 32)
                table = finished_runs(lambda coin: sampler(p, coin), 5)
                with self.subTest(sampler=sampler.__name__, p=p):
                    self.assert_exact(table, HALF, {0: p, 1: 1 - p}, 0)

    def test_probability_next_to_one(self):
        # Only sixty 1 flips in a row may return 1 when p = 1 - 2**-60.
        p = 1 - Fraction(1, 2**60)
        for sampler in (get_random_01_biased, get_random_01_biased_few_calls):
            self.assertEqual(sampler(p, scripted([1] * 60)), 1)
            self.assertEqual(sampler(p, scripted([1] * 59 + [0])), 0)


if __name__ == "__main__":
    unittest.main()
