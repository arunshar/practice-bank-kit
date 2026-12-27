import math
import random
import unittest
from decimal import Decimal, localcontext

from solution import StreamingEntropy, running_entropies, softmax_entropy

INF = math.inf


def brute_force(logits):
    """Apply -sum(p * ln p) literally, in 80-digit decimal arithmetic."""
    with localcontext() as context:
        context.prec = 80
        weights = [Decimal(z).exp() for z in logits if z != -INF]
        total = sum(weights)
        result = Decimal(0)
        for weight in weights:
            p = weight / total
            if p > 0:
                result -= p * p.ln()
        return float(result)


def stream_of(logits):
    stream = StreamingEntropy()
    for z in logits:
        stream.update(z)
    return stream


class EntropyTestCase(unittest.TestCase):
    def assert_close(self, actual, expected, rel=1e-12):
        self.assertTrue(
            math.isclose(actual, expected, rel_tol=rel, abs_tol=0.0),
            f"{actual!r} is not close to {expected!r}",
        )

    def check(self, logits, expected, rel=1e-12):
        """The full-list, streaming and split-then-merge answers must agree."""
        self.assert_close(softmax_entropy(logits), expected, rel)
        self.assert_close(stream_of(logits).entropy(), expected, rel)
        self.assert_close(stream_of(logits[::-1]).entropy(), expected, rel)
        for cut in {0, 1, len(logits) // 2, len(logits)}:
            merged = stream_of(logits[:cut]).merge(stream_of(logits[cut:]))
            self.assert_close(merged.entropy(), expected, rel)


class TestExamples(EntropyTestCase):
    def test_two_equal(self):
        self.check([0.0, 0.0], math.log(2))

    def test_quarter_and_three_quarters(self):
        self.check([0.0, math.log(3)], 0.5623351446188083)

    def test_one_two_three(self):
        self.check([1.0, 2.0, 3.0], 0.8323955818399389)

    def test_large_equal_logits(self):
        self.check([1000.0] * 3, math.log(3))

    def test_very_negative_equal_logits(self):
        self.check([-1000.0] * 3, math.log(3))

    def test_masked_logit(self):
        self.check([-INF, 5.0, 5.0], math.log(2))

    def test_small_entropy_is_not_rounded_to_zero(self):
        self.check([0.0, -40.0], 1.7418252446695514e-16)

    def test_running(self):
        actual = running_entropies([1.0, 2.0, 3.0])
        self.assertEqual(len(actual), 3)
        self.assertEqual(actual[0], 0.0)
        self.assert_close(actual[1], 0.5822031088882179)
        self.assert_close(actual[2], 0.8323955818399389)


class TestEdges(EntropyTestCase):
    def test_single_logit_is_exactly_zero(self):
        for z in (0.0, 1e308, -1e308, 7):
            self.assertEqual(softmax_entropy([z]), 0.0)
            self.assertEqual(stream_of([z]).entropy(), 0.0)

    def test_tied_maximum(self):
        self.check([5.0, 1.0, 5.0], brute_force([5.0, 1.0, 5.0]))

    def test_uniform(self):
        self.check([3.25] * 1000, math.log(1000))

    def test_huge_equal_logits_keep_their_entropy(self):
        self.check([1e16, 1e16], math.log(2))

    def test_gap_beyond_double_exponent_range(self):
        for logits in ([1000.0, 0.0], [0.0, -1000.0, -2000.0]):
            self.assertEqual(softmax_entropy(logits), 0.0)
            self.assertEqual(stream_of(logits).entropy(), 0.0)
            self.assertEqual(stream_of(logits[::-1]).entropy(), 0.0)

    def test_gap_that_overflows(self):
        for logits in ([1.7e308, -1.7e308], [-1.7e308, 1.7e308]):
            self.assertEqual(softmax_entropy(logits), 0.0)
            self.assertEqual(stream_of(logits).entropy(), 0.0)

    def test_tiny_entropy_has_small_relative_error(self):
        # H = log1p(w) + 700 w / (1 + w) with w = exp(-700), so H is 701 w.
        self.check([0.0, -700.0], 701.0 * math.exp(-700.0))

    def test_new_maximum_after_wide_gap(self):
        self.check([0.0, 0.0, 2000.0, 2000.0], math.log(2))

    def test_masks_do_not_change_entropy(self):
        self.check([1.0, -INF, 2.0, -INF, 3.0], 0.8323955818399389)

    def test_shift_does_not_change_entropy(self):
        base = [0.0, 1.5, -2.25, 4.0]
        self.check([z + 1024.0 for z in base], softmax_entropy(base))

    def test_input_list_is_not_changed(self):
        logits = [3.0, 1.0, 2.0]
        softmax_entropy(logits)
        self.assertEqual(logits, [3.0, 1.0, 2.0])


    def test_many_tiny_weights_below_one_maximum(self):
        # H = log1p(w) + 40 w / (1 + w), where w is the sum of the tiny weights.
        w = 10_000 * math.exp(-40.0)
        self.check([0.0] + [-40.0] * 10_000, math.log1p(w) + 40.0 * w / (1.0 + w), rel=1e-11)

    def test_subnormal_weight_stays_close(self):
        # The weight w = exp(-720) has fewer digits than a normal double, and H is 721 w.
        self.check([0.0, -720.0], 721.0 * math.exp(-720.0), rel=1e-9)

    def test_signed_zeros_and_integers(self):
        self.check([-0.0, 0.0, 0], math.log(3))


class TestInvalid(unittest.TestCase):
    def test_no_finite_logit(self):
        for logits in ([], [-INF], [-INF, -INF]):
            with self.assertRaises(ValueError):
                softmax_entropy(logits)
            with self.assertRaises(ValueError):
                stream_of(logits).entropy()

    def test_bad_logits(self):
        for bad in (math.nan, INF, 10**400):
            with self.assertRaises(ValueError):
                softmax_entropy([1.0, bad])
            with self.assertRaises(ValueError):
                running_entropies([1.0, bad])

    def test_rejected_logit_leaves_stream_unchanged(self):
        stream = stream_of([1.0, 2.0])
        before = stream.entropy()
        for bad in (math.nan, INF):
            with self.assertRaises(ValueError):
                stream.update(bad)
        self.assertEqual(stream.count, 2)
        self.assertEqual(stream.entropy(), before)

    def test_running(self):
        self.assertEqual(running_entropies([]), [])
        with self.assertRaises(ValueError):
            running_entropies([-INF, 1.0])


class TestStream(EntropyTestCase):
    def test_count_includes_masks(self):
        stream = StreamingEntropy()
        self.assertEqual(stream.count, 0)
        stream.update(-INF)
        stream.update(4.0)
        self.assertEqual(stream.count, 2)
        self.assertEqual(stream.entropy(), 0.0)

    def test_entropy_can_be_read_repeatedly(self):
        stream = stream_of([1.0, 2.0])
        self.assertEqual(stream.entropy(), stream.entropy())
        stream.update(3.0)
        self.assert_close(stream.entropy(), 0.8323955818399389)

    def test_merge_leaves_inputs_unchanged(self):
        left, right = stream_of([1.0]), stream_of([2.0, 3.0])
        before = right.entropy()
        merged = left.merge(right)
        self.assertEqual(merged.count, 3)
        merged.update(9.0)
        self.assertEqual((left.count, right.count), (1, 2))
        self.assertEqual(left.entropy(), 0.0)
        self.assertEqual(right.entropy(), before)

    def test_merge_of_two_empty_streams(self):
        merged = StreamingEntropy().merge(StreamingEntropy())
        self.assertEqual(merged.count, 0)
        with self.assertRaises(ValueError):
            merged.entropy()

    def test_long_rising_stream(self):
        # Every arrival is a new maximum, which is the hardest order.
        logits = [i * 0.001 for i in range(100_000)]
        self.assert_close(
            stream_of(logits).entropy(), softmax_entropy(logits), rel=1e-10
        )


class TestRandom(EntropyTestCase):
    def test_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(400):
            size = rng.randint(1, 12)
            spread = rng.choice([0.01, 1.0, 10.0, 60.0])
            offset = rng.choice([0.0, 900.0, -900.0])
            logits = [offset + rng.uniform(-spread, spread) for _ in range(size)]
            if rng.random() < 0.3:
                logits += [rng.choice(logits), -INF]
                rng.shuffle(logits)
            finite = [z for z in logits if z != -INF]
            if len(finite) == 1:
                self.assertEqual(softmax_entropy(logits), 0.0)
                self.assertEqual(stream_of(logits).entropy(), 0.0)
            else:
                self.check(logits, brute_force(logits), rel=1e-11)

    def test_every_prefix(self):
        rng = random.Random(20)
        for _ in range(40):
            logits = [rng.gauss(0.0, 5.0) for _ in range(10)]
            actual = running_entropies(logits)
            self.assertEqual(len(actual), 10)
            for end in range(2, 11):
                self.assert_close(actual[end - 1], brute_force(logits[:end]), 1e-11)


if __name__ == "__main__":
    unittest.main()
