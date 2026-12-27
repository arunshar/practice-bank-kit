"""Tests for a120. Run: practicebank test a120 --target solution"""

import copy
import math
import random
import unittest
from decimal import Decimal, localcontext

from solution import (
    info_nce_gradients,
    info_nce_loss,
    info_nce_with_labels,
    info_nce_with_negative_pool,
    nt_xent_loss,
    symmetric_info_nce_loss,
)

EYE = [[1, 0], [0, 1]]
SWAPPED = [[0, 1], [1, 0]]


def brute_row(query, candidates, positive, temperature, normalize):
    """Type the definition as it is written, in 80-digit decimal arithmetic."""
    with localcontext() as context:
        context.prec = 80

        def prepare(row):
            row = [Decimal(v) for v in row]
            if not normalize:
                return row
            length = sum(v * v for v in row).sqrt()
            return [v / length for v in row]

        q = prepare(query)
        exps = []
        for candidate in candidates:
            score = sum(a * b for a, b in zip(q, prepare(candidate)))
            exps.append((score / Decimal(temperature)).exp())
        return float(-(exps[positive] / sum(exps)).ln())


def brute_loss(queries, keys, labels, temperature, normalize):
    rows = [
        brute_row(q, keys, p, temperature, normalize)
        for q, p in zip(queries, labels)
    ]
    return sum(rows) / len(rows)


def random_matrix(rng, rows, width, scale=1.0):
    return [[rng.gauss(0, scale) for _ in range(width)] for _ in range(rows)]


class LossCase(unittest.TestCase):
    def close(self, actual, expected, rel=1e-9, floor=0.0):
        self.assertTrue(
            math.isclose(actual, expected, rel_tol=rel, abs_tol=floor),
            f"{actual!r} is not close to {expected!r}",
        )


class TestExamples(LossCase):
    def test_example_1_matching_pairs(self):
        self.close(info_nce_loss(EYE, EYE, 1.0), math.log(1 + math.exp(-1)))
        self.assertAlmostEqual(info_nce_loss(EYE, EYE, 1.0), 0.313262, places=6)

    def test_example_2_wrong_pairs(self):
        self.assertAlmostEqual(info_nce_loss(EYE, SWAPPED, 1.0), 1.313262, places=6)

    def test_example_3_identical_rows_give_log_n(self):
        rows = [[2, 1]] * 4
        self.assertAlmostEqual(info_nce_loss(rows, rows), 1.386294, places=6)

    def test_example_4_normalized_rows(self):
        queries, keys = [[3, 4], [1, 0]], [[4, 3], [0, 2]]
        expected = (math.log(1 + math.exp(-0.32)) + math.log(1 + math.exp(1.6))) / 2
        self.close(info_nce_loss(queries, keys, 0.5), expected)
        self.assertAlmostEqual(info_nce_loss(queries, keys, 0.5), 1.164897, places=6)

    def test_example_5_large_scores(self):
        queries, keys = [[30, 0], [0, 30]], [[0, 30], [30, 0]]
        self.close(info_nce_loss(queries, keys, 1.0, normalize=False), 900.0)

    def test_example_6_tiny_loss(self):
        self.close(info_nce_loss(EYE, EYE, 0.02), 1.9287498479639178e-22)

    def test_variant_examples(self):
        queries, keys = [[1, 0], [1, 0]], EYE
        self.assertAlmostEqual(info_nce_loss(queries, keys, 1.0), 0.813262, places=6)
        self.assertAlmostEqual(
            symmetric_info_nce_loss(queries, keys, 1.0), 0.753204, places=6
        )
        self.assertAlmostEqual(
            info_nce_with_labels(queries, keys, [0, 0], 1.0), 0.313262, places=6
        )
        self.assertAlmostEqual(
            info_nce_with_negative_pool([[1, 0]], [[1, 0]], [[0, 1], [0, 1]], 1.0),
            0.551445,
            places=6,
        )
        self.assertAlmostEqual(nt_xent_loss(EYE, EYE, 1.0), 0.551445, places=6)


class TestProperties(LossCase):
    def test_default_temperature(self):
        self.close(info_nce_loss(EYE, EYE), math.log1p(math.exp(-1 / 0.07)))

    def test_normalize_defaults_to_true(self):
        queries, keys = [[3, 4], [1, 0]], [[4, 3], [0, 2]]
        self.assertEqual(
            info_nce_loss(queries, keys, 0.5),
            info_nce_loss(queries, keys, 0.5, normalize=True),
        )
        self.assertNotAlmostEqual(
            info_nce_loss(queries, keys, 0.5),
            info_nce_loss(queries, keys, 0.5, normalize=False),
        )

    def test_batch_of_one_is_zero(self):
        self.assertEqual(info_nce_loss([[3, 4]], [[-1, 2]]), 0.0)
        self.assertEqual(symmetric_info_nce_loss([[3, 4]], [[-1, 2]]), 0.0)
        self.assertEqual(nt_xent_loss([[3, 4]], [[-1, 2]]), 0.0)
        self.assertEqual(
            info_nce_gradients([[3, 4]], [[-1, 2]]), ([[0.0, 0.0]], [[0.0, 0.0]])
        )

    def test_row_length_does_not_matter_when_normalized(self):
        big = [[1e300, 0], [0, 1e-300]]
        self.close(info_nce_loss(big, EYE, 1.0), info_nce_loss(EYE, EYE, 1.0))
        extreme = [[1.7e308, 1.7e308], [5e-324, 0]]
        plain = [[1, 1], [1, 0]]
        # The first key is parallel to the first query, so a wrong length shows.
        keys = [[1, 1], [1, 0]]
        self.close(info_nce_loss(extreme, keys, 1.0), info_nce_loss(plain, keys, 1.0))

    def test_same_permutation_of_both_sides_keeps_the_loss(self):
        rng = random.Random(3)
        q, k = random_matrix(rng, 5, 3), random_matrix(rng, 5, 3)
        order = [3, 0, 4, 1, 2]
        self.close(
            info_nce_loss([q[i] for i in order], [k[i] for i in order]),
            info_nce_loss(q, k),
        )

    def test_symmetric_is_the_mean_of_both_directions(self):
        rng = random.Random(4)
        q, k = random_matrix(rng, 4, 3), random_matrix(rng, 4, 3)
        both = (info_nce_loss(q, k, 0.3) + info_nce_loss(k, q, 0.3)) / 2
        self.close(symmetric_info_nce_loss(q, k, 0.3), both)
        self.close(symmetric_info_nce_loss(k, q, 0.3), both)

    def test_diagonal_labels_match_the_base_problem(self):
        rng = random.Random(5)
        q, k = random_matrix(rng, 4, 3), random_matrix(rng, 4, 3)
        self.close(info_nce_with_labels(q, k, [0, 1, 2, 3], 0.2), info_nce_loss(q, k, 0.2))

    def test_positive_far_below_a_negative(self):
        loss = info_nce_loss([[1e150], [1e150]], [[-1e150], [1e150]], 1.0, False)
        self.close(loss, 1e300)

    def test_inputs_are_not_changed(self):
        q, k = [[3, 4], [1, 0]], [[4, 3], [0, 2]]
        before = copy.deepcopy((q, k))
        info_nce_loss(q, k)
        nt_xent_loss(q, k)
        info_nce_gradients(q, k)
        self.assertEqual((q, k), before)

    def test_tied_negative_still_counts(self):
        # The second key equals the positive, so the loss is log 2 at any scale.
        for temperature in (0.001, 1.0, 1000.0):
            self.close(
                info_nce_with_labels([[1, 2]], [[2, 4], [1, 2]], [1], temperature),
                math.log(2),
            )

    def test_opposite_vectors_reach_the_cosine_floor(self):
        # Every gap is -2 / temperature, the smallest gap that cosines allow.
        loss = info_nce_with_labels([[1, 0]], [[-3, 0], [5, 0], [-1, 0]], [1], 0.5)
        self.close(loss, math.log1p(2 * math.exp(-4)))


class TestRandomAgainstBruteForce(LossCase):
    def close_to_brute(self, actual, expected):
        # The brute force keeps 80 digits, so it rounds smaller losses to 0.
        self.close(actual, expected, floor=1e-70)

    def test_all_losses(self):
        rng = random.Random(120)
        for _ in range(120):
            n, m, d = rng.randint(1, 5), rng.randint(1, 6), rng.randint(1, 4)
            temperature = rng.choice([0.01, 0.07, 0.5, 1.0, 5.0])
            normalize = rng.random() < 0.5
            # Some scores are far beyond the range where e^score fits a float.
            scale = rng.choice([1.0, 1.0, 20.0])
            q = random_matrix(rng, n, d, scale)
            k = random_matrix(rng, n, d, scale)
            pool = random_matrix(rng, m, d, scale)
            diagonal = list(range(n))
            forward = brute_loss(q, k, diagonal, temperature, normalize)
            backward = brute_loss(k, q, diagonal, temperature, normalize)
            self.close_to_brute(info_nce_loss(q, k, temperature, normalize), forward)
            self.close_to_brute(
                symmetric_info_nce_loss(q, k, temperature, normalize),
                (forward + backward) / 2,
            )
            labels = [rng.randrange(m) for _ in range(n)]
            self.close_to_brute(
                info_nce_with_labels(q, pool, labels, temperature, normalize),
                brute_loss(q, pool, labels, temperature, normalize),
            )
            expected = sum(
                brute_row(q[i], [k[i]] + pool, 0, temperature, normalize)
                for i in range(n)
            ) / n
            self.close_to_brute(
                info_nce_with_negative_pool(q, k, pool, temperature, normalize),
                expected,
            )
            rows = q + k
            total = 0.0
            for i in range(2 * n):
                partner = i + n if i < n else i - n
                others = [rows[j] for j in range(2 * n) if j not in (i, partner)]
                total += brute_row(rows[i], [rows[partner]] + others, 0, temperature, True)
            self.close_to_brute(nt_xent_loss(q, k, temperature), total / (2 * n))

    def test_gradients_match_finite_differences(self):
        rng = random.Random(121)
        step = 1e-5
        for _ in range(25):
            n, d = rng.randint(1, 4), rng.randint(1, 3)
            temperature = rng.choice([0.5, 1.0, 2.0])
            sides = [random_matrix(rng, n, d), random_matrix(rng, n, d)]
            gradients = info_nce_gradients(sides[0], sides[1], temperature)
            for side in range(2):
                self.assertEqual(len(gradients[side]), n)
                for i in range(n):
                    self.assertEqual(len(gradients[side][i]), d)
                    for c in range(d):
                        values = []
                        for sign in (1, -1):
                            moved = copy.deepcopy(sides)
                            moved[side][i][c] += sign * step
                            values.append(info_nce_loss(*moved, temperature, False))
                        numeric = (values[0] - values[1]) / (2 * step)
                        self.assertAlmostEqual(gradients[side][i][c], numeric, places=6)

    def test_gradient_with_large_scores(self):
        # Each query puts all its weight on the wrong key.
        by_q, by_k = info_nce_gradients([[30, 0], [0, 30]], [[0, 30], [30, 0]], 1.0)
        self.assertEqual(by_q, [[15.0, -15.0], [-15.0, 15.0]])
        self.assertEqual(by_k, [[-15.0, 15.0], [15.0, -15.0]])


class TestBadInput(unittest.TestCase):
    def test_bad_temperature(self):
        for temperature in (0, 0.0, -1, 10**400, -(10**400), math.nan, math.inf, "1", None, True):
            with self.subTest(temperature=temperature):
                with self.assertRaises(ValueError):
                    info_nce_loss(EYE, EYE, temperature)

    def test_bad_matrices(self):
        bad = [
            [],
            [[], []],
            [[1, 0], [1]],
            [[1, 0], [math.nan, 1]],
            [[1, 0], [math.inf, 1]],
            [[1, 0], ["1", 1]],
            [[1, 0], [True, 1]],
            [[1, 0], [10**400, 1]],
        ]
        for matrix in bad:
            with self.subTest(matrix=str(matrix)[:40]):
                for function in (
                    info_nce_loss,
                    symmetric_info_nce_loss,
                    nt_xent_loss,
                    info_nce_gradients,
                ):
                    with self.assertRaises(ValueError):
                        function(matrix, EYE)
                    with self.assertRaises(ValueError):
                        function(EYE, matrix)
                with self.assertRaises(ValueError):
                    info_nce_with_negative_pool(matrix, EYE, EYE)
                with self.assertRaises(ValueError):
                    info_nce_with_negative_pool(EYE, matrix, EYE)
                with self.assertRaises(ValueError):
                    info_nce_with_negative_pool(EYE, EYE, matrix)

    def test_both_sides_empty(self):
        for function in (
            info_nce_loss,
            symmetric_info_nce_loss,
            nt_xent_loss,
            info_nce_gradients,
        ):
            with self.assertRaises(ValueError):
                function([], [])
        with self.assertRaises(ValueError):
            info_nce_with_labels([], [], [])
        with self.assertRaises(ValueError):
            info_nce_with_negative_pool([], [], EYE)

    def test_shape_mismatch(self):
        three_rows = [[1, 0], [0, 1], [1, 1]]
        three_columns = [[1, 0, 0], [0, 1, 0]]
        for other in (three_rows, three_columns):
            for function in (
                info_nce_loss,
                symmetric_info_nce_loss,
                nt_xent_loss,
                info_nce_gradients,
            ):
                with self.assertRaises(ValueError):
                    function(EYE, other)
                with self.assertRaises(ValueError):
                    function(other, EYE)
            with self.assertRaises(ValueError):
                info_nce_with_negative_pool(EYE, other, EYE)
        with self.assertRaises(ValueError):
            info_nce_with_negative_pool(EYE, EYE, three_columns)

    def test_zero_row(self):
        zero = [[0, 0], [0, 1]]
        with self.assertRaises(ValueError):
            info_nce_loss(zero, EYE)
        with self.assertRaises(ValueError):
            info_nce_loss(EYE, zero)
        with self.assertRaises(ValueError):
            nt_xent_loss(EYE, zero)
        # Without normalization a row of zeros is a legal embedding.
        self.assertAlmostEqual(
            info_nce_loss([[0, 0], [0, 0]], EYE, 1.0, normalize=False), math.log(2)
        )

    def test_bad_labels(self):
        for labels in ([0, -1], [0, 2], [0], [0, 1, 1], [0, 1.0], [0, True], [0, "1"]):
            with self.subTest(labels=labels):
                with self.assertRaises(ValueError):
                    info_nce_with_labels(EYE, EYE, labels)

    def test_results_that_do_not_fit_in_a_float(self):
        with self.assertRaises(ValueError):
            info_nce_loss([[1e200]], [[1e200]], 1.0, normalize=False)
        with self.assertRaises(ValueError):
            info_nce_loss([[1e200, 1e200]], [[1e200, -1e200]], 1.0, normalize=False)
        with self.assertRaises(ValueError):
            info_nce_loss(EYE, EYE, 1e-320)
        # Both scores fit, but the distance between them does not.
        with self.assertRaises(ValueError):
            info_nce_loss([[1e154], [1e154]], [[-1.5e154], [1.5e154]], 1.0, False)


if __name__ == "__main__":
    unittest.main()
