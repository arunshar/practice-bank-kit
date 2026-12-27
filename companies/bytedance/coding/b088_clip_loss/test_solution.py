"""Tests for b088, CLIP contrastive loss."""

import math
import random
import unittest
from decimal import Decimal, localcontext

from solution import (
    clip_logits,
    clip_loss,
    clip_loss_and_gradients,
    clip_loss_low_memory,
    clip_loss_with_groups,
    cross_entropy,
    l2_normalize,
    local_clip_loss,
    scale_from_log,
    scale_from_temperature,
    sigmoid_pair_loss,
)

EYE2 = [[1.0, 0.0], [0.0, 1.0]]
IMAGES = [[2.0, 0.0], [0.0, 3.0]]
TEXTS = [[5.0, 0.0], [3.0, 4.0]]
BAD_SCALES = (0.0, -1.0, math.inf, math.nan)


def random_batch(rng, size, width):
    return [[rng.uniform(-3, 3) for _ in range(width)] for _ in range(size)]


def brute_logits(images, texts, scale):
    """Cosines with 50 digits, taken from the definition."""
    def unit(row):
        row = [Decimal(value) for value in row]
        norm = sum(value * value for value in row).sqrt()
        return [value / norm for value in row]
    left, right = [unit(r) for r in images], [unit(r) for r in texts]
    return [[Decimal(scale) * sum(a * b for a, b in zip(u, v)) for v in right]
            for u in left]


def brute_grouped(images, texts, scale, groups):
    """Average of -log(probability) over rows, columns and matches."""
    with localcontext() as context:
        context.prec = 50
        logits = brute_logits(images, texts, scale)
        size = len(logits)
        total = Decimal(0)
        for i in range(size):
            matches = [j for j in range(size) if groups[j] == groups[i]]
            row = [logits[i][j].exp() for j in range(size)]
            column = [logits[j][i].exp() for j in range(size)]
            for line in (row, column):
                for j in matches:
                    total -= (line[j] / sum(line)).ln() / len(matches)
        return float(total / (2 * size))


def brute_loss(images, texts, scale):
    return brute_grouped(images, texts, scale, list(range(len(images))))


def brute_sigmoid(images, texts, scale, bias):
    with localcontext() as context:
        context.prec = 50
        logits = brute_logits(images, texts, scale)
        total = Decimal(0)
        for i, row in enumerate(logits):
            for j, score in enumerate(row):
                yes = 1 / (1 + (-(score + Decimal(bias))).exp())
                total -= (yes if i == j else 1 - yes).ln()
        return float(total / len(logits))


class ClipTestCase(unittest.TestCase):
    def assert_close(self, got, want, rel=1e-9, absolute=1e-13):
        self.assertTrue(math.isclose(got, want, rel_tol=rel, abs_tol=absolute),
                        f"{got!r} is not close to {want!r}")


class ExampleTests(ClipTestCase):
    def test_example_1_matched_pairs(self):
        self.assert_close(clip_loss(EYE2, EYE2, 1.0), math.log(1 + math.exp(-1)))
        self.assertAlmostEqual(clip_loss(EYE2, EYE2, 1.0), 0.313262, places=6)

    def test_example_2_rows_and_columns_differ(self):
        logits = clip_logits(IMAGES, TEXTS, 2.0)
        for row, want in zip(logits, [[2.0, 1.2], [0.0, 1.6]]):
            for got, value in zip(row, want):
                self.assert_close(got, value)
        rows = [cross_entropy(logits[i], i) for i in range(2)]
        columns = [cross_entropy([logits[0][j], logits[1][j]], j)
                   for j in range(2)]
        for got, want in zip(rows + columns,
                             [0.371101, 0.183901, 0.126928, 0.513015]):
            self.assertAlmostEqual(got, want, places=6)
        self.assertAlmostEqual(clip_loss(IMAGES, TEXTS, 2.0), 0.298736, places=6)

    def test_example_3_all_vectors_point_the_same_way(self):
        # Every score ties, so each cross-entropy is log N at any scale.
        for size in (2, 3, 7):
            for scale in (0.5, 100.0):
                got = clip_loss([[1.0, 1.0]] * size, [[2.0, 2.0]] * size, scale)
                self.assert_close(got, math.log(size))

    def test_example_4_swapped_pairs(self):
        self.assert_close(clip_loss(EYE2, EYE2[::-1], 100.0), 100.0)

    def test_example_5_one_pair(self):
        self.assertEqual(clip_loss([[1.0, 2.0]], [[-3.0, 1.0]]), 0.0)

    def test_example_6_groups(self):
        images = [[1.0, 0.0], [3.0, 4.0], [0.0, 1.0]]
        texts = [[1.0, 0.0], [4.0, 3.0], [0.0, 1.0]]
        self.assertAlmostEqual(clip_loss(images, texts, 2.0), 0.615200, places=6)
        self.assertAlmostEqual(
            clip_loss_with_groups(images, texts, ["cat", "cat", "dog"], 2.0),
            0.801867, places=6)

    def test_example_7_sigmoid(self):
        self.assert_close(sigmoid_pair_loss(EYE2, EYE2, 1.0, 0.0),
                          math.log(1 + math.exp(-1)) + math.log(2))


class BaseTests(ClipTestCase):
    def test_default_scale_is_one_over_007(self):
        self.assert_close(clip_loss(IMAGES, TEXTS),
                          clip_loss(IMAGES, TEXTS, 1 / 0.07))

    def test_against_brute_force(self):
        rng = random.Random(88)
        for _ in range(150):
            size, width = rng.randint(1, 6), rng.randint(1, 5)
            images = random_batch(rng, size, width)
            texts = random_batch(rng, size, width)
            scale = rng.choice([0.1, 1.0, 1 / 0.07, 100.0])
            want = brute_loss(images, texts, scale)
            self.assert_close(clip_loss(images, texts, scale), want)
            self.assert_close(clip_loss_low_memory(images, texts, scale), want)

    def test_tiny_loss_keeps_its_digits(self):
        want = math.exp(-100)
        for function in (clip_loss, clip_loss_low_memory):
            self.assert_close(function(EYE2, EYE2, 100.0), want, 1e-9, 0.0)

    def test_large_scale_does_not_overflow(self):
        for function in (clip_loss, clip_loss_low_memory):
            self.assert_close(function(EYE2, EYE2[::-1], 1e300), 1e300)
            self.assertEqual(function(EYE2, EYE2, 1e300), 0.0)

    def test_width_one_and_opposite_vectors(self):
        # The cosines are 1 and -1. Each row and each column has the scores 3 and -3.
        want = math.log(1 + math.exp(-6))
        for function in (clip_loss, clip_loss_low_memory):
            self.assert_close(function([[2.0], [-0.5]], [[1.0], [-9.0]], 3.0), want)
            self.assert_close(function([[2.0], [-0.5]], [[-1.0], [9.0]], 3.0), want + 6)

    def test_vector_length_does_not_matter(self):
        want = clip_loss(IMAGES, TEXTS, 2.0)
        for factor in (1e-300, 1e-200, 7.0, 1e200, 1e300):
            longer = [[factor * value for value in row] for row in IMAGES]
            self.assert_close(clip_loss(longer, TEXTS, 2.0), want)

    def test_swapping_the_modalities_or_reordering_pairs(self):
        rng = random.Random(5)
        images, texts = random_batch(rng, 5, 3), random_batch(rng, 5, 3)
        want = clip_loss(images, texts, 4.0)
        self.assert_close(clip_loss(texts, images, 4.0), want)
        order = [3, 0, 4, 1, 2]
        self.assert_close(clip_loss([images[k] for k in order],
                                    [texts[k] for k in order], 4.0), want)

    def test_inputs_are_not_changed(self):
        images, texts = [[3.0, 4.0], [1.0, 2.0]], [[1.0, 0.0], [5.0, 5.0]]
        clip_loss(images, texts)
        clip_loss_and_gradients(images, texts)
        self.assertEqual(images, [[3.0, 4.0], [1.0, 2.0]])
        self.assertEqual(texts, [[1.0, 0.0], [5.0, 5.0]])

    def test_normalize(self):
        self.assert_close(l2_normalize([3.0, 4.0])[0], 0.6)
        self.assert_close(l2_normalize([3.0, 4.0])[1], 0.8)
        for bad in ([], [0.0, 0.0], [math.nan, 1.0], [math.inf, 1.0]):
            with self.assertRaises(ValueError):
                l2_normalize(bad)


class CrossEntropyTests(ClipTestCase):
    def test_values(self):
        self.assert_close(cross_entropy([1.0, 2.0, 3.0], 2), 0.4076059644443804)
        self.assert_close(cross_entropy([1.0, 2.0, 3.0], 0), 2.4076059644443804)
        self.assert_close(cross_entropy([5.0, 5.0], 1), math.log(2))
        self.assertEqual(cross_entropy([1000.0, 0.0], 0), 0.0)
        self.assertEqual(cross_entropy([1000.0, 0.0], 1), 1000.0)

    def test_target_ties_for_the_top(self):
        self.assert_close(cross_entropy([0.0, 0.0, -1000.0], 1), math.log(2))
        self.assert_close(cross_entropy([-5.0, -5.0, -5.0, -5.0], 3), math.log(4))

    def test_target_just_below_the_top(self):
        # Both sides of the switch between the two formulas must agree.
        for gap in (-1e-9, 0.0, 1e-9):
            self.assert_close(cross_entropy([gap, 0.0], 1), math.log(1 + math.exp(gap)))

    def test_bad_target(self):
        for target in (-1, -3, 3, 1.0, True, None):
            with self.assertRaises(ValueError):
                cross_entropy([1.0, 2.0, 3.0], target)
        with self.assertRaises(ValueError):
            cross_entropy([], 0)


class ValidationTests(ClipTestCase):
    def callers(self):
        return (
            clip_logits, clip_loss, clip_loss_low_memory, clip_loss_and_gradients,
            sigmoid_pair_loss,
            lambda i, t, *s: local_clip_loss(i, t, 0, 1, *s),
            lambda i, t, *s: clip_loss_with_groups(i, t, list(range(len(i))), *s),
        )

    def test_bad_batches(self):
        cases = [
            ([], []), ([], [[1.0]]), ([[1.0]], []),
            ([[1.0], [2.0]], [[1.0]]), ([[1.0]], [[1.0], [2.0]]),
            ([[]], [[]]), ([[1.0, 2.0]], [[1.0]]),
            ([[1.0, 2.0], [1.0]], [[1.0, 2.0], [1.0, 2.0]]),
            ([[1.0, 2.0], [1.0, 1.0]], [[1.0, 2.0], [1.0, 2.0, 3.0]]),
            ([[0.0, 0.0]], [[1.0, 0.0]]), ([[1.0, 0.0]], [[0.0, 0.0]]),
            ([[math.nan]], [[1.0]]), ([[1.0]], [[math.inf]]),
        ]
        for function in self.callers():
            for images, texts in cases:
                with self.subTest(images=images, texts=texts):
                    with self.assertRaises(ValueError):
                        function(images, texts)

    def test_bad_scales(self):
        for function in self.callers():
            for scale in BAD_SCALES:
                with self.assertRaises(ValueError):
                    function(EYE2, EYE2, scale)


class TemperatureTests(ClipTestCase):
    def test_divisor(self):
        self.assert_close(scale_from_temperature(0.07), 1 / 0.07)
        for bad in BAD_SCALES + (5e-324,):
            with self.assertRaises(ValueError):
                scale_from_temperature(bad)

    def test_log_scale(self):
        self.assertEqual(scale_from_log(0.0), 1.0)
        self.assert_close(scale_from_log(math.log(1 / 0.07)), 1 / 0.07)
        self.assert_close(scale_from_log(math.log(99.0)), 99.0)
        self.assertEqual(scale_from_log(math.log(100.0)), 100.0)
        self.assertEqual(scale_from_log(math.log(101.0)), 100.0)
        self.assertEqual(scale_from_log(1e6), 100.0)
        self.assertEqual(scale_from_log(5.0, max_scale=10.0), 10.0)

    def test_bad_log_scale(self):
        for bad in (math.nan, math.inf, -math.inf, -1e6):
            with self.assertRaises(ValueError):
                scale_from_log(bad)
        for bad in BAD_SCALES:
            with self.assertRaises(ValueError):
                scale_from_log(0.0, max_scale=bad)


class GradientTests(ClipTestCase):
    def test_against_finite_differences(self):
        rng = random.Random(3)
        step = 1e-5
        for _ in range(12):
            size, width = rng.randint(1, 4), rng.randint(2, 4)
            batch = [random_batch(rng, size, width) for _ in range(2)]
            scale = rng.choice([0.5, 2.0, 8.0])
            loss, image_grad, text_grad, log_grad = clip_loss_and_gradients(
                batch[0], batch[1], scale)
            self.assert_close(loss, brute_loss(batch[0], batch[1], scale))
            for side, grad in enumerate((image_grad, text_grad)):
                for i in range(size):
                    for k in range(width):
                        old = batch[side][i][k]
                        batch[side][i][k] = old + step
                        high = clip_loss(batch[0], batch[1], scale)
                        batch[side][i][k] = old - step
                        low = clip_loss(batch[0], batch[1], scale)
                        batch[side][i][k] = old
                        self.assertAlmostEqual(
                            grad[i][k], (high - low) / (2 * step), delta=2e-6)
            high = clip_loss(batch[0], batch[1], scale * math.exp(step))
            low = clip_loss(batch[0], batch[1], scale * math.exp(-step))
            self.assertAlmostEqual(log_grad, (high - low) / (2 * step), delta=2e-6)

    def test_gradient_is_at_right_angles_to_the_raw_vector(self):
        _, image_grad, _, _ = clip_loss_and_gradients(IMAGES, TEXTS, 2.0)
        for grad, raw in zip(image_grad, IMAGES):
            self.assertAlmostEqual(sum(g * x for g, x in zip(grad, raw)), 0.0)


class DistributedTests(ClipTestCase):
    def test_weighted_shards_give_the_global_loss(self):
        rng = random.Random(9)
        images, texts = random_batch(rng, 7, 3), random_batch(rng, 7, 3)
        want = clip_loss(images, texts, 5.0)
        for cuts in ([0, 7], [0, 3, 7], [0, 1, 2, 6, 7]):
            total = sum((stop - start)
                        * local_clip_loss(images, texts, start, stop, 5.0)
                        for start, stop in zip(cuts, cuts[1:]))
            self.assert_close(total / 7, want)

    def test_single_pair_shards(self):
        self.assertAlmostEqual(local_clip_loss(IMAGES, TEXTS, 0, 1, 2.0),
                               (0.371101 + 0.126928) / 2, places=6)
        self.assertAlmostEqual(local_clip_loss(IMAGES, TEXTS, 1, 2, 2.0),
                               (0.183901 + 0.513015) / 2, places=6)

    def test_bad_ranges(self):
        for start, stop in ((-1, 1), (0, 0), (1, 1), (2, 1), (0, 3), (2, 3)):
            with self.assertRaises(ValueError):
                local_clip_loss(IMAGES, TEXTS, start, stop)


class GroupTests(ClipTestCase):
    def test_unique_groups_match_the_base_loss(self):
        self.assert_close(clip_loss_with_groups(IMAGES, TEXTS, ["a", "b"], 2.0),
                          clip_loss(IMAGES, TEXTS, 2.0))

    def test_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(60):
            size = rng.randint(1, 6)
            images, texts = random_batch(rng, size, 3), random_batch(rng, size, 3)
            groups = [rng.randint(0, 2) for _ in range(size)]
            self.assert_close(
                clip_loss_with_groups(images, texts, groups, 3.0),
                brute_grouped(images, texts, 3.0, groups))

    def test_identical_texts_in_a_group_change_nothing(self):
        rng = random.Random(4)
        images, texts = random_batch(rng, 4, 3), random_batch(rng, 4, 3)
        texts[2] = list(texts[0])
        self.assert_close(
            clip_loss_with_groups(images, texts, [0, 1, 0, 3], 6.0),
            clip_loss(images, texts, 6.0))

    def test_a_pair_matches_itself_even_with_a_nan_id(self):
        # NaN is not equal to NaN, so every pair is alone and the base loss remains.
        self.assert_close(
            clip_loss_with_groups(IMAGES, TEXTS, [math.nan, float("nan")], 2.0),
            clip_loss(IMAGES, TEXTS, 2.0))

    def test_wrong_number_of_groups(self):
        for groups in ([], ["a"], ["a", "b", "c"]):
            with self.assertRaises(ValueError):
                clip_loss_with_groups(IMAGES, TEXTS, groups)


class SigmoidTests(ClipTestCase):
    def test_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(60):
            size = rng.randint(1, 6)
            images, texts = random_batch(rng, size, 3), random_batch(rng, size, 3)
            scale, bias = rng.choice([1.0, 10.0]), rng.choice([-10.0, 0.0, 2.0])
            self.assert_close(sigmoid_pair_loss(images, texts, scale, bias),
                              brute_sigmoid(images, texts, scale, bias))

    def test_defaults_and_bad_bias(self):
        self.assert_close(sigmoid_pair_loss(IMAGES, TEXTS),
                          sigmoid_pair_loss(IMAGES, TEXTS, 10.0, -10.0))
        for bias in (math.nan, math.inf, -math.inf):
            with self.assertRaises(ValueError):
                sigmoid_pair_loss(EYE2, EYE2, 10.0, bias)

    def test_large_scale_does_not_overflow(self):
        self.assert_close(sigmoid_pair_loss(EYE2, EYE2[::-1], 1e5, 0.0),
                          1e5 + math.log(2))


if __name__ == "__main__":
    unittest.main()
