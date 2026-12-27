import math
import random
import unittest
from decimal import Decimal, localcontext

import numpy as np

from solution import (
    IGNORE_INDEX,
    cross_entropy,
    cross_entropy_gradient,
    entropy,
    kl_divergence,
    mask_from_ignore_index,
    smoothed_targets,
)

LN2 = math.log(2)
LN3 = math.log(3)


def slow_position(row, target, eps, mode):
    """High-precision loss of one position, straight from the definition."""
    with localcontext() as ctx:
        ctx.prec = 340  # enough digits to resolve a loss as small as 1e-300
        exps = [Decimal(float(z)).exp() for z in row]
        total = sum(exps)
        k = len(row)
        e = Decimal(float(eps))
        loss = Decimal(0)
        for c in range(k):
            if mode == "all":
                q = e / k + (1 - e if c == target else 0)
            else:
                q = 1 - e if c == target else e / (k - 1)
            loss -= q * (exps[c] / total).ln()
        return float(loss)


class TestBase(unittest.TestCase):
    def test_examples(self):
        self.assertAlmostEqual(cross_entropy([[0, 0]], [0]), LN2, places=14)
        self.assertAlmostEqual(cross_entropy([[0, LN3]], [1]), math.log(4 / 3), places=14)
        self.assertAlmostEqual(
            cross_entropy([[0, 0], [0, LN3]], [0, 1]), (LN2 + math.log(4 / 3)) / 2, places=14)

    def test_large_logits(self):
        self.assertAlmostEqual(cross_entropy([[1000, 1000, 1000]], [2]), LN3, places=14)
        self.assertAlmostEqual(cross_entropy([[-1000, -1000, -1000]], [2]), LN3, places=14)
        self.assertEqual(cross_entropy([[1000.0, 0.0]], [1]), 1000.0)
        self.assertEqual(cross_entropy([[1000.0, 0.0]], [0]), 0.0)

    def test_tiny_loss_keeps_its_digits(self):
        got = cross_entropy([[0.0, -40.0]], [0])
        self.assertTrue(math.isclose(got, math.exp(-40), rel_tol=1e-12))

    def test_tied_maximum(self):
        self.assertAlmostEqual(
            cross_entropy([[5, 5, 5 - LN2]], [0]), math.log(2.5), places=14)

    def test_spread_beyond_float_range(self):
        self.assertEqual(cross_entropy([[1e308, -1e308]], [0]), 0.0)
        self.assertEqual(cross_entropy([[1e308, -1e308]], [1]), math.inf)

    def test_mean_is_finite_when_the_sum_overflows(self):
        logits = [[1e308, 0.0], [1e308, 0.0]]
        self.assertTrue(math.isclose(cross_entropy(logits, [1, 1]), 1e308, rel_tol=1e-12))
        self.assertEqual(cross_entropy(logits, [1, 1], reduction="sum"), math.inf)

    def test_shift_invariance(self):
        a = cross_entropy([[1.0, 2.0, 4.0]], [1], label_smoothing=0.25)
        b = cross_entropy([[513.0, 514.0, 516.0]], [1], label_smoothing=0.25)
        self.assertEqual(a, b)

    def test_shapes(self):
        logits = [[[0, 0], [0, LN3]], [[LN3, 0], [0, 0]]]
        targets = [[0, 1], [1, 0]]
        want = [[LN2, math.log(4 / 3)], [math.log(4), LN2]]
        got = cross_entropy(logits, targets, reduction="none")
        self.assertEqual(got.shape, (2, 2))
        np.testing.assert_allclose(got, want, rtol=1e-14)
        self.assertAlmostEqual(
            cross_entropy(logits, targets, reduction="sum"), sum(map(sum, want)), places=13)
        self.assertAlmostEqual(cross_entropy([0, 0], 1), LN2, places=14)

    def test_single_class_and_no_positions(self):
        self.assertEqual(cross_entropy([[7.0]], [0], label_smoothing=0.3), 0.0)
        empty = np.zeros((0, 3))
        self.assertEqual(cross_entropy(empty, []), 0.0)
        self.assertEqual(cross_entropy(empty, [], reduction="sum"), 0.0)
        self.assertEqual(cross_entropy(empty, [], reduction="none").shape, (0,))

    def test_float32_input_and_inputs_unchanged(self):
        logits = np.array([[100.0, 0.0], [0.0, 1.0]], dtype=np.float32)
        targets = np.array([0, 1], dtype=np.uint8)
        before = logits.copy(), targets.copy()
        self.assertAlmostEqual(cross_entropy(logits, targets, reduction="none")[1],
                               math.log1p(math.exp(-1)), places=14)
        cross_entropy_gradient(logits, targets, label_smoothing=0.1)
        np.testing.assert_array_equal(logits, before[0])
        np.testing.assert_array_equal(targets, before[1])


class TestMask(unittest.TestCase):
    def test_mean_divides_by_counted_positions(self):
        logits = [[0, 0], [0, LN3], [9, 0]]
        got = cross_entropy(logits, [0, 1, 1], mask=[1, 1, 0])
        self.assertAlmostEqual(got, (LN2 + math.log(4 / 3)) / 2, places=14)
        rows = cross_entropy(logits, [0, 1, 1], mask=[True, False, True], reduction="none")
        self.assertEqual(rows[1], 0.0)
        self.assertGreater(rows[2], 9.0)

    def test_masked_nan_and_filler_label_are_ignored(self):
        logits = [[0, 0], [math.nan, math.inf]]
        targets = np.array([0, IGNORE_INDEX])
        mask = mask_from_ignore_index(targets)
        self.assertEqual(mask.tolist(), [True, False])
        self.assertAlmostEqual(cross_entropy(logits, targets, mask), LN2, places=14)
        grad = cross_entropy_gradient(logits, targets, mask)
        np.testing.assert_allclose(grad, [[-0.5, 0.5], [0, 0]], atol=1e-15)

    def test_label_minus_one_is_legal_only_when_masked(self):
        logits = [[0, 0], [0, 50]]
        self.assertAlmostEqual(cross_entropy(logits, [0, -1], [1, 0]), LN2, places=14)
        with self.assertRaises(ValueError):
            cross_entropy(logits, [0, -1], [0, 1])

    def test_custom_ignore_index(self):
        self.assertEqual(mask_from_ignore_index([[0, 3], [3, 1]], 3).tolist(),
                         [[True, False], [False, True]])
        self.assertEqual(IGNORE_INDEX, -100)

    def test_everything_masked(self):
        logits, targets, mask = [[1, 2], [3, 4]], [0, 1], [0, 0]
        self.assertEqual(cross_entropy(logits, targets, mask), 0.0)
        self.assertEqual(cross_entropy(logits, targets, mask, reduction="sum"), 0.0)
        self.assertEqual(
            cross_entropy(logits, targets, mask, reduction="none").tolist(), [0, 0])
        self.assertEqual(
            cross_entropy_gradient(logits, targets, mask).tolist(), [[0, 0], [0, 0]])


class TestSmoothing(unittest.TestCase):
    def test_target_distributions(self):
        np.testing.assert_allclose(
            smoothed_targets([1], 4, 0.2), [[0.05, 0.85, 0.05, 0.05]], rtol=1e-14)
        np.testing.assert_allclose(
            smoothed_targets([1], 5, 0.2, "others"), [[0.05, 0.8, 0.05, 0.05, 0.05]],
            rtol=1e-14)
        self.assertEqual(smoothed_targets([2, 0], 3).tolist(), [[0, 0, 1], [1, 0, 0]])
        self.assertEqual(smoothed_targets([[0], [1]], 2).shape, (2, 1, 2))

    def test_example_values(self):
        # Row [0, ln 3] has probabilities 1/4 and 3/4.
        low, high = math.log(4), math.log(4 / 3)
        self.assertAlmostEqual(
            cross_entropy([[0, LN3]], [1], label_smoothing=0.2), 0.9 * high + 0.1 * low, places=14)
        self.assertAlmostEqual(
            cross_entropy([[0, LN3]], [1], label_smoothing=0.2, smoothing_mode="others"),
            0.8 * high + 0.2 * low, places=14)

    def test_modes_match_after_rescaling(self):
        logits, k, eps = [[0.3, -2.0, 1.5, 0.9]], 4, 0.2
        a = cross_entropy(logits, [2], label_smoothing=eps)
        b = cross_entropy(logits, [2], label_smoothing=eps * (k - 1) / k, smoothing_mode="others")
        self.assertAlmostEqual(a, b, places=14)

    def test_full_smoothing_edges(self):
        same = [cross_entropy([[0, 1, 3]], [t], label_smoothing=1.0) for t in range(3)]
        self.assertAlmostEqual(same[0], same[1], places=14)
        self.assertAlmostEqual(same[0], same[2], places=14)
        # The target has weight 0 here, and its infinite log-probability must not give nan.
        got = cross_entropy([[-1e308, 1e308]], [0], label_smoothing=1.0, smoothing_mode="others")
        self.assertEqual(got, 0.0)

    def test_smoothing_applies_only_to_counted_positions(self):
        logits = [[0, 1, 2], [5, 0, 0]]
        self.assertEqual(
            cross_entropy(logits, [0, 0], [1, 0], label_smoothing=0.1),
            cross_entropy(logits[:1], [0], label_smoothing=0.1))


class TestKL(unittest.TestCase):
    def test_entropy(self):
        np.testing.assert_allclose(entropy([[1, 0], [0.5, 0.5]]), [0, LN2], atol=1e-15)

    def test_entropy_has_no_negative_zero(self):
        self.assertEqual(math.copysign(1, float(entropy([1.0, 0.0]))), 1)

    def test_known_value(self):
        got = kl_divergence([[0.5, 0.5]], [[0, LN3]])
        self.assertAlmostEqual(float(got[0]), 0.5 * math.log(4 / 3), places=14)

    def test_loss_is_entropy_plus_kl(self):
        rng = np.random.default_rng(7)
        logits = rng.normal(size=(20, 6)) * 5
        targets = rng.integers(0, 6, size=20)
        for mode in ("all", "others"):
            for eps in (0.0, 0.1, 0.7):
                q = smoothed_targets(targets, 6, eps, mode)
                loss = cross_entropy(logits, targets, None, eps, mode, "none")
                np.testing.assert_allclose(
                    loss, entropy(q) + kl_divergence(q, logits), rtol=1e-11, atol=1e-13)

    def test_smoothed_minimum_is_entropy(self):
        q = smoothed_targets([1], 3, 0.3)
        best = np.log(q)
        self.assertAlmostEqual(float(kl_divergence(q, best)[0]), 0.0, places=14)
        floor = cross_entropy(best, [1], label_smoothing=0.3)
        self.assertAlmostEqual(floor, float(entropy(q)[0]), places=14)
        self.assertGreater(cross_entropy(best * 3, [1], label_smoothing=0.3), floor)

    def test_one_dimensional_shape(self):
        self.assertEqual(kl_divergence([1.0, 0.0], [0.0, 0.0]).shape, ())

    def test_invalid(self):
        for probs in ([[0.5, 0.6]], [[1.5, -0.5]], [[math.nan, 1]], [[]]):
            with self.subTest(probs=probs), self.assertRaises(ValueError):
                entropy(probs)
        with self.assertRaises(ValueError):
            kl_divergence([[0.5, 0.5]], [[0, 0, 0]])
        with self.assertRaises(ValueError):
            kl_divergence([[0.5, 0.5]], [[0, math.nan]])


class TestGradient(unittest.TestCase):
    def test_matches_finite_differences(self):
        rng = np.random.default_rng(3)
        logits = rng.normal(size=(2, 3, 4))
        targets = rng.integers(0, 4, size=(2, 3))
        mask = np.array([[1, 0, 1], [1, 1, 0]])
        for mode in ("all", "others"):
            grad = cross_entropy_gradient(logits, targets, mask, 0.15, mode)
            step = 1e-6
            for index in np.ndindex(logits.shape):
                up, down = logits.copy(), logits.copy()
                up[index] += step
                down[index] -= step
                slope = (cross_entropy(up, targets, mask, 0.15, mode)
                         - cross_entropy(down, targets, mask, 0.15, mode)) / (2 * step)
                self.assertAlmostEqual(grad[index], slope, places=7)
            np.testing.assert_allclose(grad.sum(axis=-1), 0, atol=1e-15)


class TestValidation(unittest.TestCase):
    def test_bad_arguments(self):
        good = [[0.0, 1.0], [2.0, 3.0]]
        cases = [
            (good, [0, -1], {}),
            (good, [0, 2], {}),
            (good, [0.0, 1.0], {}),
            (good, [True, False], {}),
            (good, [0], {}),
            (good, [[0, 1]], {}),
            (3.0, 0, {}),
            (np.zeros((2, 0)), [0, 0], {}),
            ([[0, math.nan], [0, 0]], [0, 1], {}),
            ([[0, -math.inf], [0, 0]], [0, 1], {}),
            (good, [0, 1], {"mask": [1]}),
            (good, [0, 1], {"mask": [1, 0.5]}),
            (good, [0, 1], {"label_smoothing": -0.01}),
            (good, [0, 1], {"label_smoothing": 1.01}),
            (good, [0, 1], {"label_smoothing": math.nan}),
            (good, [0, 1], {"smoothing_mode": "some"}),
            (good, [0, 1], {"reduction": "median"}),
            ([[1.0]], [0], {"label_smoothing": 0.1, "smoothing_mode": "others"}),
        ]
        for logits, targets, extra in cases:
            with self.subTest(targets=targets, extra=extra), self.assertRaises(ValueError):
                cross_entropy(logits, targets, **extra)
        with self.assertRaises(ValueError):
            smoothed_targets([], 0)
        with self.assertRaises(ValueError):
            smoothed_targets([-1], 3)


class TestRandomized(unittest.TestCase):
    def test_against_high_precision_brute_force(self):
        rng = random.Random(37)
        for _ in range(250):
            n, k = rng.randint(1, 5), rng.randint(2, 6)
            scale = rng.choice([1, 20, 600])
            logits = [[rng.uniform(-scale, scale) for _ in range(k)] for _ in range(n)]
            targets = [rng.randrange(k) for _ in range(n)]
            mask = [rng.randint(0, 1) for _ in range(n)]
            eps = rng.choice([0.0, 0.1, rng.random(), 1.0])
            mode = rng.choice(["all", "others"])
            want = [slow_position(logits[i], targets[i], eps, mode) if mask[i] else 0.0
                    for i in range(n)]
            rows = cross_entropy(logits, targets, mask, eps, mode, "none")
            np.testing.assert_allclose(rows, want, rtol=1e-11, atol=1e-300)
            mean = math.fsum(want) / sum(mask) if any(mask) else 0.0
            got = cross_entropy(logits, targets, mask, eps, mode)
            self.assertTrue(math.isclose(got, mean, rel_tol=1e-11, abs_tol=1e-300), (got, mean))


if __name__ == "__main__":
    unittest.main()
