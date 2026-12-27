import math
import random
import unittest
from fractions import Fraction

from solution import conformal_rank, split_conformal

CAL = ([10, 12, 9, 15], [11, 12, 12, 10], [1, 2, 1, 2])


def rank_oracle(n, alpha):
    """Find the smallest k with k / (n + 1) >= 1 - alpha by counting up."""
    k = 0
    while k * alpha.denominator < (n + 1) * (alpha.denominator - alpha.numerator):
        k += 1
    return k


def p_value(scores, new_score):
    """Return the conformal p-value of a new score."""
    at_least = sum(1 for s in scores if s >= new_score)
    return Fraction(at_least + 1, len(scores) + 1)


class ConformalRankTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(conformal_rank(4, Fraction(2, 5)), 3)
        self.assertEqual(conformal_rank(4, Fraction(1, 10)), 5)
        self.assertEqual(conformal_rank(9, Fraction(1, 10)), 9)
        self.assertEqual(conformal_rank(8, Fraction(1, 10)), 9)

    def test_empty_calibration_set(self):
        self.assertEqual(conformal_rank(0, Fraction(1, 2)), 1)

    def test_value_where_floats_round_up(self):
        self.assertEqual(conformal_rank(149, Fraction(18, 100)), 123)
        self.assertEqual(math.ceil(150 * (1 - 0.18)), 124)

    def test_against_counting(self):
        for n in range(0, 60):
            for percent in range(1, 100):
                alpha = Fraction(percent, 100)
                self.assertEqual(conformal_rank(n, alpha), rank_oracle(n, alpha))

    def test_bad_alpha(self):
        for alpha in (Fraction(0), Fraction(1), Fraction(-1, 2), Fraction(3, 2)):
            with self.assertRaises(ValueError):
                conformal_rank(5, alpha)


class SplitConformalTest(unittest.TestCase):
    def test_example_one(self):
        result = split_conformal(*CAL, [20, 7], [2, 1], Fraction(2, 5))
        self.assertEqual(result, [(15, 25), (4.5, 9.5)])

    def test_too_few_scores_give_infinite_intervals(self):
        result = split_conformal(*CAL, [20, 7], [2, 1], Fraction(1, 10))
        self.assertEqual(result, [(-math.inf, math.inf)] * 2)
        result = split_conformal([], [], [], [3], [1], Fraction(1, 2))
        self.assertEqual(result, [(-math.inf, math.inf)])

    def test_no_new_trams(self):
        self.assertEqual(split_conformal(*CAL, [], [], Fraction(2, 5)), [])

    def test_repeated_scores_count_separately(self):
        true, pred = [1, 1, 1, 9], [0, 0, 0, 0]
        result = split_conformal(true, pred, [1] * 4, [0], [1], Fraction(2, 5))
        self.assertEqual(result, [(-1, 1)])
        result = split_conformal(true, pred, [1] * 4, [0], [1], Fraction(1, 5))
        self.assertEqual(result, [(-9, 9)])

    def test_bad_input(self):
        half = Fraction(1, 2)
        with self.assertRaises(ValueError):
            split_conformal([1], [1, 2], [1], [0], [1], half)
        with self.assertRaises(ValueError):
            split_conformal([1], [1], [1], [0], [1, 2], half)
        with self.assertRaises(ValueError):
            split_conformal([1], [1], [0], [0], [1], half)
        with self.assertRaises(ValueError):
            split_conformal([1], [1], [1], [0], [-1], half)
        with self.assertRaises(ValueError):
            split_conformal([1], [1], [1], [0], [0], half)

    def test_interval_matches_p_value_definition(self):
        """An outcome is inside exactly when its p-value is above alpha."""
        rng = random.Random(8008)
        for _ in range(300):
            n = rng.randint(0, 12)
            true = [Fraction(rng.randint(0, 9)) for _ in range(n)]
            pred = [Fraction(rng.randint(0, 9)) for _ in range(n)]
            scale = [Fraction(rng.randint(1, 3)) for _ in range(n)]
            alpha = Fraction(rng.randint(1, 19), 20)
            center = Fraction(rng.randint(0, 9))
            width = Fraction(rng.randint(1, 3))
            [(low, high)] = split_conformal(
                true, pred, scale, [center], [width], alpha
            )
            scores = [abs(t - p) / s for t, p, s in zip(true, pred, scale)]
            for step in range(-60, 61):
                outcome = center + Fraction(step, 2)
                p = p_value(scores, abs(outcome - center) / width)
                self.assertEqual(low <= outcome <= high, p > alpha)

    def test_exact_coverage_when_each_tram_takes_a_turn(self):
        """Hold out each of n + 1 distinct errors once and count the hits."""
        rng = random.Random(8009)
        for total in range(2, 25):
            errors = [Fraction(e) for e in rng.sample(range(1, 1000), total)]
            for alpha in (Fraction(1, 10), Fraction(1, 5), Fraction(1, 2)):
                hits = 0
                for i, held_out in enumerate(errors):
                    rest = errors[:i] + errors[i + 1 :]
                    ones = [1] * len(rest)
                    zeros = [0] * len(rest)
                    [(low, high)] = split_conformal(
                        rest, zeros, ones, [0], [1], alpha
                    )
                    hits += low <= held_out <= high
                self.assertEqual(hits, rank_oracle(total - 1, alpha))
                self.assertGreaterEqual(Fraction(hits, total), 1 - alpha)
                self.assertLess(Fraction(hits, total), 1 - alpha + Fraction(1, total))


if __name__ == "__main__":
    unittest.main()
