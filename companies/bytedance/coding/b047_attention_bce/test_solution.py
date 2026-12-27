"""Tests for b047. The brute forces use plain loops and share no formula trick with the solution."""
import math
import random
import unittest
import warnings
from dataclasses import replace
from decimal import Decimal, localcontext

import numpy as np

from solution import (
    attention_weights,
    bce_gradient,
    bce_per_sample,
    binary_cross_entropy,
    causal_mask,
    cross_entropy,
    decoder_block,
    init_decoder,
    layer_norm,
    merge_heads,
    multi_head_attention,
    padding_mask,
    self_attention,
    sigmoid,
    softmax,
    split_heads,
)


# ------------------------------------------------------------------ brute forces

def brute_attention(q, k, v, mask=None):
    """One batch item as nested lists. weight_j = 1 / sum_l exp(s_l - s_j) over the allowed keys l."""
    d_k = len(q[0])
    output = []
    for i, query in enumerate(q):
        allowed = [j for j in range(len(k)) if mask is None or mask[i][j]]
        scores = {j: sum(a * b for a, b in zip(query, k[j])) / math.sqrt(d_k) for j in allowed}
        row = [0.0] * len(v[0])
        for j in allowed:
            try:
                weight = 1.0 / math.fsum(math.exp(scores[other] - scores[j]) for other in allowed)
            except OverflowError:  # another key is ahead by more than about 709
                weight = 0.0
            for c in range(len(row)):
                row[c] += weight * v[j][c]
        output.append(row)
    return output


def brute_bce(logits, labels):
    """-log(p) or -log(1 - p) with 60 digits, so the textbook formula is safe."""
    with localcontext() as ctx:
        ctx.prec = 60
        total = Decimal(0)
        for z, y in zip(logits, labels):
            p = 1 / (1 + (-Decimal(z)).exp())
            total -= p.ln() if y == 1 else (1 - p).ln()
        return float(total / len(logits))


def brute_multi_head(x, w_q, w_k, w_v, w_o, heads, mask=None):
    """Slice the projected columns of each head, run the loop version, and join the head outputs."""
    size = x.shape[-1] // heads
    result = []
    for b, item in enumerate(x):
        q, k, v = item @ w_q, item @ w_k, item @ w_v
        parts = []
        for h in range(heads):
            cols = slice(h * size, (h + 1) * size)
            parts.append(brute_attention(q[:, cols].tolist(), k[:, cols].tolist(), v[:, cols].tolist(),
                                         None if mask is None else mask[b]))
        joined = [[value for part in parts for value in part[t]] for t in range(len(item))]
        result.append(np.array(joined) @ w_o)
    return np.array(result)


class WarningsAreErrors(unittest.TestCase):
    """Overflow and invalid-value warnings fail the test."""

    def setUp(self):
        catcher = warnings.catch_warnings()
        catcher.__enter__()
        self.addCleanup(catcher.__exit__, None, None, None)
        warnings.simplefilter("error")

    def close(self, actual, expected, atol=1e-9):
        np.testing.assert_allclose(actual, expected, rtol=0, atol=atol)


# ------------------------------------------------------------------ attention

class AttentionTest(WarningsAreErrors):
    def test_batch_example_with_and_without_causal_mask(self):
        x = [[[1.0, 0.0], [0.0, 1.0]]]
        high, low = 0.669762, 0.330238
        self.close(self_attention(x, x, x), [[[high, low], [low, high]]], atol=1e-6)
        mask = [[True, False], [True, True]]
        self.close(self_attention(x, x, x, mask), [[[1.0, 0.0], [low, high]]], atol=1e-6)

    def test_equal_scores_share_the_weight(self):
        self.close(attention_weights([[0.0, 0.0]], [[1, 2], [3, 4], [5, 6]]), [[1 / 3] * 3])
        self.close(self_attention([[0.0]], [[1], [2]], [[2.0], [6.0]]), [[4.0]])

    def test_scale_is_square_root_of_d_k(self):
        weights = attention_weights([[1.0] * 4], [[1.0] * 4, [0.0] * 4])
        self.close(weights, [[math.exp(2) / (math.exp(2) + 1), 1 / (math.exp(2) + 1)]])

    def test_scale_uses_d_k_and_not_d_v(self):
        got = self_attention([[1.0]], [[0.0], [2.0]], [[0.0] * 4, [1.0] * 4])
        self.close(got, [[1 / (1 + math.exp(-2))] * 4])

    def test_softmax_runs_over_the_keys(self):
        weights = attention_weights([[1.0], [2.0], [0.0]], [[1.0], [3.0]])
        self.assertEqual(weights.shape, (3, 2))
        self.close(weights.sum(axis=-1), [1.0, 1.0, 1.0])

    def test_single_position(self):
        self.close(self_attention([[[5.0]]], [[[7.0]]], [[[3.0, 4.0]]]), [[[3.0, 4.0]]])

    def test_large_scores_stay_finite(self):
        self.close(self_attention([[1000.0]], [[1000.0], [-1000.0]], [[1.0], [2.0]]), [[1.0]])
        self.close(self_attention([[1000.0]], [[-1000.0], [-1001.0]], [[1.0], [2.0]]), [[1.0]])

    def test_hidden_key_has_no_effect_even_with_a_huge_score(self):
        q, mask = [[1e6]], [[True, False]]
        got = self_attention(q, [[-1e6], [1e6]], [[1.0], [1e9]], mask)
        np.testing.assert_array_equal(got, [[1.0]])
        np.testing.assert_array_equal(attention_weights(q, [[-1e6], [1e6]], mask), [[1.0, 0.0]])

    def test_fully_hidden_row_is_zero_and_other_rows_are_normal(self):
        q, k, v = [[1.0], [1.0]], [[0.0], [2.0]], [[10.0], [20.0]]
        mask = [[False, False], [True, True]]
        self.close(self_attention(q, k, v, mask), [[0.0], [18.807971]], atol=1e-6)
        np.testing.assert_array_equal(attention_weights(q, k, mask)[0], [0.0, 0.0])

    def test_all_true_mask_equals_no_mask(self):
        x = [[1.0, 2.0], [0.5, -1.0]]
        np.testing.assert_array_equal(self_attention(x, x, x, [[True] * 2] * 2), self_attention(x, x, x))

    def test_padding_mask_is_per_sample(self):
        mask = padding_mask([1, 3, 0], 3)
        self.assertEqual(mask.shape, (3, 1, 3))
        self.assertEqual(mask[:, 0].tolist(), [[True, False, False], [True] * 3, [False] * 3])
        x = np.arange(9.0).reshape(3, 3, 1)
        got = self_attention(np.zeros_like(x), x, x, mask)
        self.close(got[:, :, 0], [[0.0] * 3, [4.0] * 3, [0.0] * 3])

    def test_float32_is_kept_and_inputs_are_not_changed(self):
        x = np.array([[1.0, 2.0], [3.0, 4.0]], dtype=np.float32)
        before = x.copy()
        self.assertEqual(self_attention(x, x, x, causal_mask(2)).dtype, np.float32)
        np.testing.assert_array_equal(x, before)

    def test_softmax_direct(self):
        self.close(softmax([[0.0, 0.0], [0.0, math.log(3)]]), [[0.5, 0.5], [0.25, 0.75]])

    def test_bad_shapes_and_values(self):
        good = [[1.0, 2.0]]
        bad_calls = [
            (good, [[1.0]], good),                      # d_k differs
            (good, [[1.0, 2.0], [3.0, 4.0]], good),     # K and V have different row counts
            ([1.0, 2.0], good, good),                   # Q has one axis
            (good, good, [1.0]),                        # V has one axis
            ([good, good], [good], [good]),             # batch axes differ
            ([good], [good], good),                     # V has no batch axis
            ([[]], [[]], [[1.0]]),                      # empty
            ([[math.nan, 1.0]], good, good),
            (good, good, [[math.inf]]),
            ([["1", "2"]], good, good),
            ([[True, False]], good, good),
        ]
        for q, k, v in bad_calls:
            with self.subTest(q=q, k=k, v=v), self.assertRaises(ValueError):
                self_attention(q, k, v)

    def test_bad_masks(self):
        x = [[1.0], [2.0]]
        for mask in ([[0.0, -1e9], [0.0, 0.0]], [[1, 0], [1, 1]], [[True] * 3] * 2, [[[[True]]]]):
            with self.subTest(mask=mask), self.assertRaises(ValueError):
                self_attention(x, x, x, mask)

    def test_random_against_brute_force(self):
        rng = random.Random(47)
        for _ in range(300):
            batch, n, m, d_k, d_v = (rng.randint(1, 5) for _ in range(5))
            scale = rng.choice([1, 10, 100])

            def tensor(rows, cols):
                return [[[rng.uniform(-scale, scale) for _ in range(cols)] for _ in range(rows)]
                        for _ in range(batch)]

            q, k, v = tensor(n, d_k), tensor(m, d_k), tensor(m, d_v)
            mask = None
            if rng.random() < 0.7:
                mask = [[[rng.random() < 0.6 for _ in range(m)] for _ in range(n)] for _ in range(batch)]
            expected = [brute_attention(q[b], k[b], v[b], mask and mask[b]) for b in range(batch)]
            self.close(self_attention(q, k, v, mask), expected, atol=1e-8)

    def test_larger_matrices(self):
        rng = np.random.default_rng(1)
        q, k, v = rng.normal(0, 4, (90, 60)), rng.normal(0, 4, (110, 60)), rng.normal(0, 4, (110, 40))
        self.close(self_attention(q, k, v)[:3], brute_attention(q[:3].tolist(), k.tolist(), v.tolist()), 1e-6)


# ------------------------------------------------------------------ losses

class BinaryCrossEntropyTest(WarningsAreErrors):
    def test_examples(self):
        self.assertAlmostEqual(binary_cross_entropy([0, 0], [0, 1]), math.log(2), places=12)
        self.assertAlmostEqual(binary_cross_entropy([2, -1], [1, 0]), 0.220095, places=6)
        self.close(bce_per_sample([2, -1], [1, 0]), [0.126928, 0.313262], atol=1e-6)

    def test_extreme_logits(self):
        self.assertEqual(binary_cross_entropy([1000, -1000], [1, 0]), 0.0)
        self.assertEqual(binary_cross_entropy([1000, -1000], [0, 1]), 1000.0)
        # The tiny loss of a confident correct answer keeps its relative accuracy.
        self.assertTrue(math.isclose(binary_cross_entropy([40.0], [1]), math.exp(-40), rel_tol=1e-9))
        self.assertTrue(math.isclose(binary_cross_entropy([-40.0], [0]), math.exp(-40), rel_tol=1e-9))

    def test_sigmoid(self):
        self.close(sigmoid([0.0, 2.0, -2.0]), [0.5, 0.880797, 0.119203], atol=1e-6)
        self.assertEqual(sigmoid([1000.0, -1000.0]).tolist(), [1.0, 0.0])
        self.assertTrue(math.isclose(float(sigmoid([-50.0])[0]), math.exp(-50), rel_tol=1e-12))

    def test_label_types(self):
        for labels in ([1, 0], [1.0, 0.0], [True, False]):
            self.assertAlmostEqual(binary_cross_entropy([2, -1], labels), 0.220095, places=6)

    def test_bad_inputs(self):
        bad = [([1.0], [2]), ([1.0], [-1]), ([1.0], [0.5]), ([1.0], [math.nan]), ([1.0], ["1"]),
               ([], []), ([1.0, 2.0], [1]), ([[1.0], [2.0]], [1, 0]), ([1.0, 2.0], [[1], [0]]),
               ([math.inf], [1]), ([math.nan], [1]), (1.0, 1)]
        for logits, labels in bad:
            with self.subTest(logits=logits, labels=labels), self.assertRaises(ValueError):
                binary_cross_entropy(logits, labels)

    def test_random_against_exact_decimal(self):
        rng = random.Random(11)
        for _ in range(200):
            size = rng.randint(1, 8)
            limit = rng.choice([1, 20, 100])
            logits = [rng.uniform(-limit, limit) for _ in range(size)]
            labels = [rng.randint(0, 1) for _ in range(size)]
            self.assertTrue(math.isclose(binary_cross_entropy(logits, labels), brute_bce(logits, labels),
                                         rel_tol=1e-11))

    def test_gradient_against_finite_difference(self):
        logits, labels = [-3.0, -0.2, 0.0, 1.5, 4.0], [0, 1, 1, 0, 1]
        step, numeric = 1e-6, []
        for i in range(len(logits)):
            up, down = logits.copy(), logits.copy()
            up[i] += step
            down[i] -= step
            numeric.append((binary_cross_entropy(up, labels) - binary_cross_entropy(down, labels)) / (2 * step))
        self.close(bce_gradient(logits, labels), numeric, atol=1e-8)


class CrossEntropyTest(WarningsAreErrors):
    def test_examples(self):
        self.assertAlmostEqual(cross_entropy([[1, 2, 3]], [2]), 0.407606, places=6)
        self.assertAlmostEqual(cross_entropy([[0, 0, 0, 0]] * 2, [0, 3]), math.log(4), places=12)
        self.assertEqual(cross_entropy([[1000.0, 0.0]], [1]), 1000.0)
        self.assertEqual(cross_entropy([[5.0]], [0]), 0.0)

    def test_labels_and_shapes_are_checked(self):
        two = [[1.0, 2.0], [3.0, 4.0]]
        for labels in ([-1, 0], [0, 2], [0.0, 1.0], [True, False], [0], [[0], [1]]):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                cross_entropy(two, labels)
        with self.assertRaises(ValueError):
            cross_entropy([1.0, 2.0], [0, 1])

    def test_two_classes_match_binary_loss(self):
        rng = random.Random(5)
        for _ in range(50):
            logits = [rng.uniform(-30, 30) for _ in range(4)]
            labels = [rng.randint(0, 1) for _ in range(4)]
            two_class = cross_entropy([[0.0, z] for z in logits], labels)
            self.assertAlmostEqual(two_class, binary_cross_entropy(logits, labels), places=12)

    def test_random_against_loops(self):
        rng = random.Random(6)
        for _ in range(100):
            batch, classes = rng.randint(1, 5), rng.randint(1, 6)
            logits = [[rng.uniform(-5, 5) for _ in range(classes)] for _ in range(batch)]
            labels = [rng.randrange(classes) for _ in range(batch)]
            expected = sum(-math.log(math.exp(row[y]) / sum(map(math.exp, row)))
                           for row, y in zip(logits, labels)) / batch
            self.assertAlmostEqual(cross_entropy(logits, labels), expected, places=10)


# ------------------------------------------------------------------ multi-head and decoder

class MultiHeadTest(WarningsAreErrors):
    def test_split_layout_and_round_trip(self):
        x = np.arange(12.0).reshape(1, 3, 4)
        split = split_heads(x, 2)
        self.assertEqual(split.tolist(), [[[[0, 1], [4, 5], [8, 9]], [[2, 3], [6, 7], [10, 11]]]])
        np.testing.assert_array_equal(merge_heads(split), x)

    def test_one_head_with_identity_weights_is_plain_attention(self):
        x = np.random.default_rng(2).normal(size=(2, 3, 4))
        eye = np.eye(4)
        self.close(multi_head_attention(x, eye, eye, eye, eye, 1), self_attention(x, x, x))

    def test_random_against_brute_force(self):
        rng = np.random.default_rng(3)
        for trial in range(60):
            heads, size = int(rng.integers(1, 5)), int(rng.integers(1, 4))
            batch, seq, d_model = int(rng.integers(1, 4)), int(rng.integers(1, 6)), heads * size
            x = rng.normal(size=(batch, seq, d_model))
            weights = [rng.normal(size=(d_model, d_model)) for _ in range(4)]
            mask = rng.random((batch, seq, seq)) < 0.6 if trial % 2 else None
            got = multi_head_attention(x, *weights, heads, mask)
            self.close(got, brute_multi_head(x, *weights, heads, mask), atol=1e-8)

    def test_batch_mask_is_not_read_as_a_head_mask(self):
        # batch == heads == 2, so a missing head axis would broadcast without an error.
        x = np.random.default_rng(4).normal(size=(2, 3, 4))
        weights = [np.eye(4)] * 4
        mask = padding_mask([1, 3], 3)
        full = np.broadcast_to(mask, (2, 3, 3))
        self.close(multi_head_attention(x, *weights, 2, mask), brute_multi_head(x, *weights, 2, full))

    def test_bad_arguments(self):
        x, eye = np.ones((1, 2, 4)), np.eye(4)
        for heads in (0, 3, -2, 8):
            with self.subTest(heads=heads), self.assertRaises(ValueError):
                multi_head_attention(x, eye, eye, eye, eye, heads)
        with self.assertRaises(ValueError):
            multi_head_attention(x[0], eye, eye, eye, eye, 2)
        with self.assertRaises(ValueError):
            multi_head_attention(x, eye, eye, eye, np.eye(3), 2)
        with self.assertRaises(ValueError):
            multi_head_attention(x, eye, eye, eye, eye, 2, np.ones((1, 1, 2, 2), dtype=bool))

    def test_mask_builders_with_one_position(self):
        self.assertEqual(causal_mask(1).tolist(), [[True]])
        self.assertEqual(padding_mask([0, 1], 1).tolist(), [[[False]], [[True]]])

    def test_mask_builders(self):
        self.assertEqual(causal_mask(3).tolist(), [[True, False, False], [True, True, False], [True] * 3])
        with self.assertRaises(ValueError):
            causal_mask(0)
        for lengths, seq in (([-1], 3), ([4], 3), ([1.0], 3), ([[1]], 3), ([0], 0)):
            with self.subTest(lengths=lengths, seq=seq), self.assertRaises(ValueError):
                padding_mask(lengths, seq)


class DecoderTest(WarningsAreErrors):
    def setUp(self):
        super().setUp()
        self.params = init_decoder(d_model=8, num_heads=2, d_ff=16, seed=7)
        self.x = np.random.default_rng(8).normal(size=(2, 5, 8))

    def test_shape_and_determinism(self):
        out = decoder_block(self.x, self.params)
        self.assertEqual(out.shape, self.x.shape)
        self.assertTrue(np.isfinite(out).all())
        again = decoder_block(self.x, init_decoder(8, 2, 16, seed=7))
        np.testing.assert_array_equal(out, again)

    def test_future_tokens_never_change_earlier_outputs(self):
        base = decoder_block(self.x, self.params)
        for t in range(5):
            changed = self.x.copy()
            changed[:, t] += np.arange(8.0)  # not a constant shift, which LayerNorm would remove
            out = decoder_block(changed, self.params)
            self.close(out[:, :t], base[:, :t], atol=1e-12)
            for later in range(t, 5):  # the token itself and every later token do see the change
                self.assertGreater(np.abs(out[:, later] - base[:, later]).max(), 1e-6)

    def test_matches_the_formula(self):
        p, x = self.params, self.x
        mask = np.broadcast_to(np.tri(5, dtype=bool), (2, 5, 5))
        hidden = x + brute_multi_head(layer_norm(x, p.norm1_scale, p.norm1_shift),
                                      p.w_q, p.w_k, p.w_v, p.w_o, 2, mask)
        inner = layer_norm(hidden, p.norm2_scale, p.norm2_shift) @ p.ffn_w1 + p.ffn_b1
        expected = hidden + np.where(inner > 0, inner, 0) @ p.ffn_w2 + p.ffn_b2
        self.close(decoder_block(x, p), expected)

    def test_every_bias_and_norm_weight_is_used(self):
        # The initial biases are 0 and the initial scales are 1, which would hide a wrong sign.
        rng = np.random.default_rng(9)
        p = replace(self.params, ffn_b1=rng.normal(size=16), ffn_b2=rng.normal(size=8),
                    norm1_scale=rng.normal(size=8), norm1_shift=rng.normal(size=8),
                    norm2_scale=rng.normal(size=8), norm2_shift=rng.normal(size=8))

        def norm(x, scale, shift):
            centered = x - x.sum(-1, keepdims=True) / 8
            return scale * centered / np.sqrt((centered**2).sum(-1, keepdims=True) / 8 + 1e-5) + shift

        mask = np.broadcast_to(np.tri(5, dtype=bool), (2, 5, 5))
        hidden = self.x + brute_multi_head(norm(self.x, p.norm1_scale, p.norm1_shift),
                                           p.w_q, p.w_k, p.w_v, p.w_o, 2, mask)
        inner = norm(hidden, p.norm2_scale, p.norm2_shift) @ p.ffn_w1 + p.ffn_b1
        expected = hidden + np.where(inner > 0, inner, 0) @ p.ffn_w2 + p.ffn_b2
        self.close(decoder_block(self.x, p), expected)

    def test_smallest_block(self):
        out = decoder_block([[[2.0]]], init_decoder(1, 1, 1))
        # LayerNorm maps a single feature to 0, so both sub-layers add nothing.
        self.close(out, [[[2.0]]])

    def test_padding_mask_is_combined_with_the_causal_mask(self):
        base = decoder_block(self.x, self.params, padding_mask([3, 5], 5))
        changed = self.x.copy()
        changed[0, 3:] += np.arange(8.0)
        out = decoder_block(changed, self.params, padding_mask([3, 5], 5))
        self.close(out[0, :3], base[0, :3], atol=1e-12)
        self.close(out[1], base[1], atol=1e-12)
        changed = self.x.copy()
        changed[1, 4] += np.arange(8.0)
        out = decoder_block(changed, self.params, padding_mask([3, 5], 5))
        self.close(out[1, :4], base[1, :4], atol=1e-12)

    def test_left_padding_gives_a_fully_hidden_row_without_nan(self):
        mask = np.array([[[False, True, True, True, True]]])
        out = decoder_block(self.x, self.params, mask)
        self.assertTrue(np.isfinite(out).all())

    def test_layer_norm_uses_each_token_alone(self):
        got = layer_norm(np.array([[[1.0, 3.0], [10.0, 30.0]]]), np.ones(2), np.zeros(2), eps=0.0)
        self.close(got, [[[-1.0, 1.0], [-1.0, 1.0]]])
        self.close(layer_norm(np.array([[[2.0, 2.0]]]), np.ones(2), np.array([0.5, 1.0])), [[[0.5, 1.0]]])

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            decoder_block(self.x[0], self.params)
        with self.assertRaises(ValueError):
            decoder_block(self.x, self.params, np.ones((5, 5)))
        for sizes in ((8, 3, 16), (0, 1, 4), (8, 2, 0), (8, 0, 4)):
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                init_decoder(*sizes)


if __name__ == "__main__":
    unittest.main()
