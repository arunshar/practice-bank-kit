import math
import unittest

import numpy as np

from solution import Linear, MultiHeadSelfAttention, causal_mask


def slow_forward(layer, x, allowed=None):
    """Reference: loops over batch, head, reader and key. allowed(b, i, j) is the mask rule."""
    B, T, D = x.shape
    H, d = layer.num_heads, D // layer.num_heads

    def project(linear, vector):
        return [
            sum(linear.weight[r][c] * vector[c] for c in range(D)) + linear.bias[r]
            for r in range(len(linear.bias))
        ]

    out = np.zeros((B, T, D))
    attention = np.zeros((B, H, T, T))
    for b in range(B):
        q = [project(layer.q_proj, x[b][t]) for t in range(T)]
        k = [project(layer.k_proj, x[b][t]) for t in range(T)]
        v = [project(layer.v_proj, x[b][t]) for t in range(T)]
        for i in range(T):
            joined = []
            for h in range(H):
                part = range(h * d, (h + 1) * d)
                raw = {}
                for j in range(T):
                    if allowed is None or allowed(b, i, j):
                        score = sum(q[i][c] * k[j][c] for c in part) / math.sqrt(d)
                        raw[j] = math.exp(score)
                total = sum(raw.values())
                for j in raw:
                    attention[b][h][i][j] = raw[j] / total
                joined += [sum(attention[b][h][i][j] * v[j][c] for j in range(T)) for c in part]
            out[b][i] = project(layer.out_proj, joined)
    return out, attention


def identity_layer(width, heads):
    layer = MultiHeadSelfAttention(width, heads)
    for linear in (layer.q_proj, layer.k_proj, layer.v_proj, layer.out_proj):
        linear.weight, linear.bias = np.eye(width), np.zeros(width)
    return layer


def sample(shape, seed=0):
    return np.random.default_rng(seed).normal(size=shape)


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        layer = MultiHeadSelfAttention(16, 4)
        self.assertEqual(layer.head_dim, 4)
        out = layer(sample((2, 5, 16)))
        self.assertEqual(out.shape, (2, 5, 16))
        self.assertEqual(layer.attention.shape, (2, 4, 5, 5))
        np.testing.assert_allclose(layer.attention.sum(axis=-1), 1)
        self.assertTrue((layer.attention > 0).all())

    def test_identity_examples(self):
        x = np.array([[[1.0, 0.0], [0.0, 1.0]]])
        one = [[[0.6698, 0.3302], [0.3302, 0.6698]]]
        two = [[[0.7311, 0.5], [0.5, 0.7311]]]
        np.testing.assert_allclose(identity_layer(2, 1)(x), one, atol=5e-5)
        np.testing.assert_allclose(identity_layer(2, 2)(x), two, atol=5e-5)

    def test_causal_example(self):
        layer = identity_layer(2, 1)
        out = layer(np.array([[[1.0, 0.0], [0.0, 1.0]]]), causal_mask(2))
        np.testing.assert_allclose(out, [[[1, 0], [0.3302, 0.6698]]], atol=5e-5)
        self.assertEqual(causal_mask(3).tolist(), [[[True, False, False], [True, True, False], [True] * 3]])
        self.assertEqual(causal_mask(1).tolist(), [[[True]]])


class RandomTests(unittest.TestCase):
    def test_against_loops(self):
        rng = np.random.default_rng(144)
        for _ in range(60):
            heads, width = int(rng.integers(1, 4)), int(rng.integers(1, 4))
            B, T, D = int(rng.integers(1, 4)), int(rng.integers(1, 5)), heads * width
            layer = MultiHeadSelfAttention(D, heads, seed=int(rng.integers(100)))
            x = rng.normal(size=(B, T, D))
            padding = rng.random((B, T)) < 0.6
            padding[:, 0] = True  # every row keeps at least one readable token
            full = rng.random((B, T, T)) < 0.6
            full[:, np.arange(T), np.arange(T)] = True
            cases = [
                (None, None),
                (padding, lambda b, i, j: padding[b][j]),
                (full, lambda b, i, j: full[b][i][j]),
                (causal_mask(T), lambda b, i, j: j <= i),
                (padding[:1], lambda b, i, j: padding[0][j]),
            ]
            for mask, rule in cases:
                want, attention = slow_forward(layer, x, rule)
                np.testing.assert_allclose(layer(x, mask), want, atol=1e-10)
                np.testing.assert_allclose(layer.attention, attention, atol=1e-12)


class PropertyTests(unittest.TestCase):
    def test_square_batch_keeps_the_two_mask_forms_apart(self):
        # B = T = H = 3, so a missing axis would broadcast without an error.
        layer, x = MultiHeadSelfAttention(6, 3), sample((3, 3, 6))
        padding = np.array([[True, True, False], [True, False, False], [True, True, True]])
        layer(x, padding)
        for b in range(3):
            for token in range(3):
                column = layer.attention[b, :, :, token]
                self.assertEqual(bool((column > 0).all()), bool(padding[b][token]))

    def test_full_mask_belongs_to_its_own_sequence(self):
        # B = H = 2, so a full mask without a head axis would reach the heads, with no error.
        layer, x = MultiHeadSelfAttention(4, 2), sample((2, 3, 4))
        full = np.array([np.tril(np.ones((3, 3), dtype=bool)), np.eye(3, dtype=bool)])
        layer(x, full)
        for b in range(2):
            for head in range(2):
                self.assertEqual((layer.attention[b, head] > 0).tolist(), full[b].tolist())

    def test_causal_output_equals_the_output_of_each_prefix(self):
        layer, x = MultiHeadSelfAttention(6, 2), sample((2, 5, 6))
        whole = layer(x, causal_mask(5))
        for length in range(1, 6):
            last = layer(x[:, :length])[:, -1]  # the last token may read the whole prefix
            np.testing.assert_allclose(whole[:, length - 1], last)

    def test_hidden_tokens_do_not_change_the_result(self):
        layer, x = MultiHeadSelfAttention(8, 2), sample((1, 4, 8))
        changed = x.copy()
        changed[0, 3] += 100
        padding = np.array([[True, True, True, False]])
        np.testing.assert_allclose(layer(x, padding)[:, :3], layer(changed, padding)[:, :3])
        # Under the causal mask, a later token cannot change an earlier output.
        np.testing.assert_allclose(layer(x, causal_mask(4))[:, :3], layer(changed, causal_mask(4))[:, :3])
        self.assertFalse(np.allclose(layer(x)[:, :3], layer(changed)[:, :3]))

    def test_order_of_tokens_only_reorders_the_output(self):
        layer, x = MultiHeadSelfAttention(8, 4), sample((2, 5, 8))
        order = [3, 0, 4, 2, 1]
        np.testing.assert_allclose(layer(x[:, order]), layer(x)[:, order])

    def test_single_token_and_single_head(self):
        layer, x = MultiHeadSelfAttention(4, 1), sample((1, 1, 4))
        np.testing.assert_allclose(layer(x), layer.out_proj(layer.v_proj(x)))
        self.assertEqual(layer.attention.tolist(), [[[[1.0]]]])

    def test_row_without_a_readable_token(self):
        layer, x = MultiHeadSelfAttention(4, 2), sample((2, 3, 4))
        out = layer(x, np.array([[True] * 3, [False] * 3]))
        self.assertEqual(layer.attention[1].tolist(), np.zeros((2, 3, 3)).tolist())
        # The context is zero there, so only the bias of the last projection remains.
        np.testing.assert_allclose(out[1], np.tile(layer.out_proj.bias, (3, 1)))

    def test_large_scores_stay_finite(self):
        layer = identity_layer(4, 2)
        out = layer(sample((1, 3, 4)) * 1e4)
        self.assertTrue(np.isfinite(out).all())
        np.testing.assert_allclose(layer.attention.sum(axis=-1), 1)

    def test_seed_and_input_are_respected(self):
        x = sample((1, 2, 4))
        before = x.copy()
        first, again = MultiHeadSelfAttention(4, 2, seed=5)(x), MultiHeadSelfAttention(4, 2, seed=5)(x)
        self.assertEqual(first.tolist(), again.tolist())
        self.assertFalse(np.allclose(first, MultiHeadSelfAttention(4, 2, seed=6)(x)))
        self.assertEqual(x.tolist(), before.tolist())

    def test_linear(self):
        linear = Linear(3, 2, np.random.default_rng(0))
        linear.weight = np.array([[1.0, 0.0, 2.0], [0.0, 1.0, 0.0]])
        linear.bias = np.array([10.0, 20.0])
        self.assertEqual(linear(np.array([[1.0, 2.0, 3.0]])).tolist(), [[17.0, 22.0]])


class ValidationTests(unittest.TestCase):
    def test_bad_sizes(self):
        for args in [(16, 3), (4, 8), (0, 1), (4, 0), (-4, 2), (4.0, 2), (4, True), (True, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                MultiHeadSelfAttention(*args)
        for bad in (0, -1, 2.0, True):
            with self.assertRaises(ValueError):
                causal_mask(bad)

    def test_bad_inputs(self):
        layer = MultiHeadSelfAttention(4, 2)
        for x in (np.zeros((3, 4)), np.zeros((1, 3, 5)), np.zeros((1, 0, 4)), np.full((1, 1, 4), np.nan)):
            with self.subTest(shape=x.shape), self.assertRaises(ValueError):
                layer(x)

    def test_bad_masks(self):
        layer, x = MultiHeadSelfAttention(4, 2), np.zeros((2, 3, 4))
        bad = [
            np.ones((2, 3)), np.ones((2, 3), dtype=int), np.ones((3, 3), dtype=bool),
            np.ones((2, 4), dtype=bool), np.ones((2, 3, 4), dtype=bool), np.ones(3, dtype=bool),
            np.ones((2, 1, 3, 3), dtype=bool), np.ones((2, 1, 3), dtype=bool),
        ]
        for mask in bad:
            with self.subTest(shape=mask.shape, kind=mask.dtype), self.assertRaises(ValueError):
                layer(x, mask)


if __name__ == "__main__":
    unittest.main()
