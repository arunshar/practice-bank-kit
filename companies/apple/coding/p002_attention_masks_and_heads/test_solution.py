import math
import random
import unittest

from solution import (
    MultiHeadAttention,
    causal_mask,
    combine_masks,
    merge_heads,
    padding_mask,
    scaled_dot_product_attention,
    softmax,
    split_heads,
)

INF = math.inf
EYE2 = [[1.0, 0.0], [0.0, 1.0]]


def eye(n):
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def rand(rng, *dims):
    """A nested list of the given shape with entries in [-2, 2]."""
    if not dims:
        return rng.uniform(-2, 2)
    return [rand(rng, *dims[1:]) for _ in range(dims[0])]


def shape(x):
    dims = []
    while isinstance(x, list):
        dims.append(len(x))
        x = x[0]
    return tuple(dims)


def flat(x):
    return [v for part in x for v in flat(part)] if isinstance(x, (list, tuple)) else [x]


def brute_force(x, context, wq, wk, wv, wo, heads, allowed):
    """Direct index formulas. Nothing is split, merged or reused.

    allowed(b, i, j) says whether query i may read key j in sequence b.
    """
    m = len(wq)
    d = m // heads
    out, weights = [], []
    for b in range(len(x)):
        tq, tk = len(x[b]), len(context[b])
        w = [[[0.0] * tk for _ in range(tq)] for _ in range(heads)]
        joined = [[0.0] * m for _ in range(tq)]
        for i in range(tq):
            for h in range(heads):
                mass = []
                for j in range(tk):
                    score = 0.0
                    for c in range(h * d, h * d + d):
                        qc = sum(x[b][i][a] * wq[a][c] for a in range(m))
                        kc = sum(context[b][j][a] * wk[a][c] for a in range(m))
                        score += qc * kc
                    mass.append(math.exp(score / d ** 0.5) if allowed(b, i, j) else 0.0)
                total = sum(mass)
                for j in range(tk):
                    w[h][i][j] = mass[j] / total if total else 0.0
                    for c in range(h * d, h * d + d):
                        vc = sum(context[b][j][a] * wv[a][c] for a in range(m))
                        joined[i][c] += w[h][i][j] * vc
        out.append([[sum(joined[i][a] * wo[a][c] for a in range(m)) for c in range(m)]
                    for i in range(tq)])
        weights.append(w)
    return out, weights


class Base(unittest.TestCase):
    def close(self, got, want, places=9):
        self.assertEqual(shape(got), shape(want))
        for g, w in zip(flat(got), flat(want)):
            self.assertAlmostEqual(g, w, places=places)


class SoftmaxTests(Base):
    def test_known_values(self):
        self.close(softmax([0.0, 0.0]), [0.5, 0.5])
        self.close(softmax([0.0, math.log(3.0)]), [0.25, 0.75])

    def test_blocked_entries_get_exact_zero(self):
        self.assertEqual(softmax([1.0, -INF, 1.0]), [0.5, 0.0, 0.5])

    def test_all_blocked_gives_zeros(self):
        self.assertEqual(softmax([-INF, -INF]), [0.0, 0.0])

    def test_large_scores_do_not_overflow(self):
        self.close(softmax([10000.0, 10000.0]), [0.5, 0.5])
        self.close(softmax([-10000.0, -10000.0]), [0.5, 0.5])

    def test_invalid(self):
        for bad in ([], [math.nan, 1.0], [INF, 1.0]):
            with self.assertRaises(ValueError):
                softmax(bad)


class HeadLayoutTests(Base):
    def test_split_example(self):
        x = [[[0, 1, 2, 3], [4, 5, 6, 7]]]
        self.assertEqual(split_heads(x, 2), [[[[0, 1], [4, 5]], [[2, 3], [6, 7]]]])

    def test_merge_example(self):
        self.assertEqual(merge_heads([[[[0, 1], [4, 5]], [[2, 3], [6, 7]]]]),
                         [[[0, 1, 2, 3], [4, 5, 6, 7]]])

    def test_round_trip_with_distinct_sizes(self):
        x = rand(random.Random(1), 2, 5, 12)
        for heads in (1, 2, 3, 4, 6, 12):
            parts = split_heads(x, heads)
            self.assertEqual(shape(parts), (2, heads, 5, 12 // heads))
            self.assertEqual(merge_heads(parts), x)

    def test_invalid_heads(self):
        for heads in (0, -1, -2, 3, 8, True, 2.0):
            with self.assertRaises(ValueError):
                split_heads([[[1.0, 2.0, 3.0, 4.0]]], heads)

    def test_number_too_large_for_a_float(self):
        for bad in (10**400, -10**400, math.inf):
            with self.assertRaises(ValueError):
                split_heads([[[bad, 1.0]]], 1)

    def test_invalid_shapes(self):
        for bad in ([], [[]], [[[]]], [[1.0]], [[[1.0, 2.0], [3.0]]], [[[1.0], [math.nan]]]):
            with self.assertRaises(ValueError):
                split_heads(bad, 1)
        with self.assertRaises(ValueError):
            merge_heads([[[1.0]]])


class MaskTests(Base):
    def test_causal(self):
        self.assertEqual(causal_mask(3), [[True, False, False], [True, True, False], [True, True, True]])
        self.assertEqual(causal_mask(1), [[True]])

    def test_padding(self):
        self.assertEqual(padding_mask([3, 1, 0], 3),
                         [[True, True, True], [True, False, False], [False, False, False]])

    def test_combine_example(self):
        self.assertEqual(
            combine_masks(2, 3, 3, causal_mask(3), padding_mask([3, 2], 3)),
            [[[True, False, False], [True, True, False], [True, True, True]],
             [[True, False, False], [True, True, False], [True, True, False]]])

    def test_combine_optional_parts(self):
        self.assertEqual(combine_masks(1, 1, 2), [[[True, True]]])
        self.assertEqual(combine_masks(2, 2, 2, causal=causal_mask(2)), [causal_mask(2)] * 2)
        # Padding hides keys (columns). It does not hide queries (rows).
        self.assertEqual(combine_masks(1, 3, 2, padding=[[True, False]]), [[[True, False]] * 3])

    def test_square_batch_is_not_confused_with_queries(self):
        # B == Tq == Tk == 2, so a wrongly aligned padding mask would still have a legal shape.
        self.assertEqual(combine_masks(2, 2, 2, padding=[[True, False], [True, True]]),
                         [[[True, False], [True, False]], [[True, True], [True, True]]])

    def test_invalid(self):
        for bad in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                causal_mask(bad)
        for lengths, longest in (([-1], 3), ([4], 3), ([True], 3), ([], 3), ([1], 0), ([1.0], 3)):
            with self.assertRaises(ValueError):
                padding_mask(lengths, longest)
        with self.assertRaises(ValueError):
            combine_masks(0, 1, 1)
        with self.assertRaises(ValueError):
            combine_masks(1, 2, 3, causal=causal_mask(3))
        with self.assertRaises(ValueError):
            combine_masks(2, 3, 3, padding=padding_mask([1], 3))
        with self.assertRaises(ValueError):
            combine_masks(1, 1, 2, padding=[[1, 0]])


class AttentionTests(Base):
    def test_scale_uses_head_width(self):
        # One query [1,1,1,1] and keys of zeros and ones: scores are 0 and 4 / sqrt(4) = 2.
        q, k = [[[[1.0] * 4]]], [[[[0.0] * 4, [1.0] * 4]]]
        out, weights = scaled_dot_product_attention(q, k, [[[[0.0], [1.0]]]])
        p = math.exp(2) / (1 + math.exp(2))
        self.close(weights, [[[[1 - p, p]]]])
        self.close(out, [[[[p]]]])

    def test_value_width_may_differ(self):
        out, weights = scaled_dot_product_attention(
            [[[[0.0]]]], [[[[1.0], [2.0]]]], [[[[2.0, 4.0, 6.0], [4.0, 8.0, 0.0]]]])
        self.close(out, [[[[3.0, 6.0, 3.0]]]])
        self.close(weights, [[[[0.5, 0.5]]]])

    def test_mask_is_applied_before_normalizing(self):
        q = [[[[0.0]]]]
        k = [[[[0.0], [0.0], [0.0]]]]
        v = [[[[3.0], [6.0], [900.0]]]]
        out, weights = scaled_dot_product_attention(q, k, v, [[[True, True, False]]])
        self.close(weights, [[[[0.5, 0.5, 0.0]]]])
        self.close(out, [[[[4.5]]]])

    def test_shape_mismatches(self):
        q = [[[[1.0, 0.0]]]]
        with self.assertRaises(ValueError):
            scaled_dot_product_attention(q, [[[[1.0]]]], [[[[1.0]]]])
        with self.assertRaises(ValueError):
            scaled_dot_product_attention(q, q, [[[[1.0], [2.0]]]])
        with self.assertRaises(ValueError):
            scaled_dot_product_attention(q, q + q, q + q)

    def test_overflowing_score_is_refused(self):
        big = [[[[1e200]]]]
        with self.assertRaises(ValueError):
            scaled_dot_product_attention(big, big, [[[[1.0]]]])

    def test_each_sequence_uses_its_own_mask(self):
        # B == H == 2, so a mask aligned with heads instead of the batch would go unnoticed by shape.
        zero = [[[[0.0]], [[0.0]]], [[[0.0]], [[0.0]]]]
        keys = [[[[0.0], [0.0]]] * 2] * 2
        _, weights = scaled_dot_product_attention(
            zero, keys, keys, [[[True, False]], [[False, True]]])
        self.assertEqual(weights, [[[[1.0, 0.0]]] * 2, [[[0.0, 1.0]]] * 2])

    def test_mask_validation(self):
        q = [[[[1.0]]]]
        for bad in ([[[0.0]]], [[[1]]], [[[True, True]]], [[True]], [[[True], [True]]], [[[True]]] * 2):
            with self.assertRaises(ValueError):
                scaled_dot_product_attention(q, q, q, bad)


class MultiHeadTests(Base):
    def model(self, rng, width, heads):
        weights = [rand(rng, width, width) for _ in range(4)]
        return MultiHeadAttention(*weights, heads), weights

    def test_example_one_head(self):
        out, weights = MultiHeadAttention(EYE2, EYE2, EYE2, EYE2, 1).forward([EYE2])
        self.close(weights, [[[[0.6698, 0.3302], [0.3302, 0.6698]]]], places=4)
        self.close(out, [[[0.6698, 0.3302], [0.3302, 0.6698]]], places=4)

    def test_example_one_head_causal(self):
        layer = MultiHeadAttention(EYE2, EYE2, EYE2, EYE2, 1)
        out, weights = layer.forward([EYE2], mask=combine_masks(1, 2, 2, causal_mask(2)))
        self.close(weights, [[[[1.0, 0.0], [0.3302, 0.6698]]]], places=4)
        self.close(out, [[[1.0, 0.0], [0.3302, 0.6698]]], places=4)

    def test_example_two_heads(self):
        out, weights = MultiHeadAttention(EYE2, EYE2, EYE2, EYE2, 2).forward([EYE2])
        self.close(weights, [[[[0.7311, 0.2689], [0.5, 0.5]], [[0.5, 0.5], [0.2689, 0.7311]]]], places=4)
        self.close(out, [[[0.7311, 0.5], [0.5, 0.7311]]], places=4)

    def test_output_projection_is_row_vector_times_weight(self):
        swap_and_scale = [[0.0, 2.0], [1.0, 0.0]]
        out, _ = MultiHeadAttention(EYE2, EYE2, EYE2, swap_and_scale, 1).forward([[[3.0, 5.0]]])
        self.close(out, [[[5.0, 6.0]]])

    def test_fully_blocked_query_gives_zeros(self):
        layer, _ = self.model(random.Random(2), 4, 2)
        x = rand(random.Random(3), 2, 3, 4)
        out, weights = layer.forward(x, mask=combine_masks(2, 3, 3, padding=padding_mask([3, 0], 3)))
        self.assertEqual(flat(out[1]), [0.0] * 12)
        self.assertEqual(flat(weights[1]), [0.0] * 18)
        self.assertTrue(any(flat(out[0])))

    def test_future_tokens_do_not_change_the_past(self):
        rng = random.Random(4)
        layer, _ = self.model(rng, 6, 3)
        x = rand(rng, 1, 5, 6)
        mask = combine_masks(1, 5, 5, causal_mask(5))
        before, _ = layer.forward(x, mask=mask)
        changed = [x[0][:3] + rand(rng, 2, 6)]
        after, _ = layer.forward(changed, mask=mask)
        self.close(after[0][:3], before[0][:3])
        self.assertNotAlmostEqual(after[0][3][0], before[0][3][0])

    def test_padding_equals_running_the_short_sequence_alone(self):
        rng = random.Random(5)
        layer, _ = self.model(rng, 4, 2)
        short, long = rand(rng, 2, 4), rand(rng, 4, 4)
        padded = [short + [[500.0] * 4, [-500.0] * 4], long]
        out, _ = layer.forward(padded, mask=combine_masks(2, 4, 4, padding=padding_mask([2, 4], 4)))
        alone, _ = layer.forward([short])
        self.close(out[0][:2], alone[0])
        self.close(out[1], layer.forward([long])[0][0])

    def test_cross_attention_shapes(self):
        rng = random.Random(6)
        layer, _ = self.model(rng, 6, 2)
        out, weights = layer.forward(rand(rng, 2, 3, 6), rand(rng, 2, 5, 6))
        self.assertEqual(shape(out), (2, 3, 6))
        self.assertEqual(shape(weights), (2, 2, 3, 5))

    def test_input_is_not_changed(self):
        layer, _ = self.model(random.Random(7), 4, 2)
        x = rand(random.Random(8), 1, 3, 4)
        copy = [[row[:] for row in seq] for seq in x]
        layer.forward(x)
        self.assertEqual(x, copy)

    def test_invalid(self):
        for heads in (0, -1, 3, True):
            with self.assertRaises(ValueError):
                MultiHeadAttention(EYE2, EYE2, EYE2, EYE2, heads)
        with self.assertRaises(ValueError):
            MultiHeadAttention(EYE2, EYE2, eye(3), EYE2, 1)
        with self.assertRaises(ValueError):
            MultiHeadAttention(EYE2, [[1.0, 0.0]], EYE2, EYE2, 1)
        layer = MultiHeadAttention(EYE2, EYE2, EYE2, EYE2, 1)
        for args in (([[[1.0]]],), ([EYE2], [[[1.0]]]), ([EYE2], [EYE2, EYE2]), ([],), ([[]],)):
            with self.assertRaises(ValueError):
                layer.forward(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(20261223)
        for trial in range(150):
            heads = rng.randint(1, 3)
            width = heads * rng.randint(1, 3)
            batch, tq = rng.randint(1, 3), rng.randint(1, 4)
            layer, weights = self.model(rng, width, heads)
            x = rand(rng, batch, tq, width)
            self_attention = rng.random() < 0.6
            context = None if self_attention else rand(rng, batch, rng.randint(1, 4), width)
            source = x if self_attention else context
            tk = len(source[0])
            causal = self_attention and rng.random() < 0.5
            lengths = [rng.randint(0, tk) for _ in range(batch)] if rng.random() < 0.5 else [tk] * batch
            mask = combine_masks(batch, tq, tk, causal_mask(tq) if causal else None,
                                 padding_mask(lengths, tk))
            got = layer.forward(x, context, mask)
            want = brute_force(x, source, *weights, heads,
                               lambda b, i, j: j < lengths[b] and (not causal or j <= i))
            with self.subTest(trial=trial):
                self.close(got[0], want[0], places=7)
                self.close(got[1], want[1], places=7)


if __name__ == "__main__":
    unittest.main()
