"""Tests for w035. The references below use plain Python loops and math.exp."""
import math
import unittest

import numpy as np

from solution import (
    attention,
    attention_second_way,
    causal_mask,
    feed_forward,
    layer_norm,
    multi_head_attention,
    padding_mask,
    softmax,
    transformer_block,
)

WAYS = (attention, attention_second_way)
I2 = [[1.0, 0.0], [0.0, 1.0]]


def make_params(rng, d, f):
    """Random block parameters as NumPy arrays."""
    p = {n: rng.normal(size=(d, d)) for n in ("w_q", "w_k", "w_v", "w_o")}
    p.update(ff_in=rng.normal(size=(d, f)), ff_in_bias=rng.normal(size=f))
    p.update(ff_out=rng.normal(size=(f, d)), ff_out_bias=rng.normal(size=d))
    for n in ("norm1", "norm2"):
        p[n + "_scale"] = rng.normal(size=d)
        p[n + "_shift"] = rng.normal(size=d)
    return p


def zero_params(d, f):
    """Every map is zero, and both norms have scale 1 and shift 0."""
    p = {n: np.zeros((d, d)) for n in ("w_q", "w_k", "w_v", "w_o")}
    p.update(ff_in=np.zeros((d, f)), ff_in_bias=np.zeros(f), ff_out=np.zeros((f, d)), ff_out_bias=np.zeros(d))
    for n in ("norm1", "norm2"):
        p[n + "_scale"] = np.ones(d)
        p[n + "_shift"] = np.zeros(d)
    return p


def slow_attention(q, k, v, mask=None):
    """Loop reference for one sequence. mask is a full q by k table or None."""
    out, weights = [], []
    for i, qi in enumerate(q):
        exps = []
        for j, kj in enumerate(k):
            score = sum(a * b for a, b in zip(qi, kj)) / math.sqrt(len(qi))
            exps.append(math.exp(score) if mask is None or mask[i][j] else 0.0)
        total = sum(exps)
        w = [e / total if total else 0.0 for e in exps]
        weights.append(w)
        out.append([sum(w[j] * v[j][c] for j in range(len(v))) for c in range(len(v[0]))])
    return out, weights


def slow_rows(x, w):
    return [[sum(r[i] * w[i][j] for i in range(len(r))) for j in range(len(w[0]))] for r in x]


def slow_heads(x, c, p, heads, mask=None):
    """Loop reference for one sequence with several heads."""
    q, k, v = slow_rows(x, p["w_q"]), slow_rows(c, p["w_k"]), slow_rows(c, p["w_v"])
    size = len(x[0]) // heads
    joined, weights = [[] for _ in x], []
    for h in range(heads):
        part = slice(h * size, (h + 1) * size)
        o, w = slow_attention([r[part] for r in q], [r[part] for r in k], [r[part] for r in v], mask)
        weights.append(w)
        for row, piece in zip(joined, o):
            row.extend(piece)
    return slow_rows(joined, p["w_o"]), weights


def slow_norm(x, g, b, eps=1e-5):
    out = []
    for r in x:
        m = sum(r) / len(r)
        s = math.sqrt(sum((a - m) ** 2 for a in r) / len(r) + eps)
        out.append([(a - m) / s * gi + bi for a, gi, bi in zip(r, g, b)])
    return out


def slow_ff(x, p):
    hidden = [[max(0.0, a + b) for a, b in zip(r, p["ff_in_bias"])] for r in slow_rows(x, p["ff_in"])]
    return [[a + b for a, b in zip(r, p["ff_out_bias"])] for r in slow_rows(hidden, p["ff_out"])]


def slow_add(x, y):
    return [[a + b for a, b in zip(r, s)] for r, s in zip(x, y)]


def slow_block(x, p, heads, mask, norm_first):
    n1 = (p["norm1_scale"], p["norm1_shift"])
    n2 = (p["norm2_scale"], p["norm2_shift"])
    if norm_first:
        z = slow_norm(x, *n1)
        y = slow_add(x, slow_heads(z, z, p, heads, mask)[0])
        return slow_add(y, slow_ff(slow_norm(y, *n2), p))
    y = slow_norm(slow_add(x, slow_heads(x, x, p, heads, mask)[0]), *n1)
    return slow_norm(slow_add(y, slow_ff(y, p)), *n2)


class Close(unittest.TestCase):
    def close(self, got, want, tol=1e-9):
        got, want = np.asarray(got), np.asarray(want)
        self.assertEqual(got.shape, want.shape)
        np.testing.assert_allclose(got, want, rtol=tol, atol=tol)


class SoftmaxTests(Close):
    def test_known_values(self):
        self.close(softmax([0.0, math.log(3.0)]), [0.25, 0.75])
        self.close(softmax([[0.0, 0.0], [5.0, 5.0]]), [[0.5, 0.5], [0.5, 0.5]])

    def test_large_scores_stay_finite(self):
        self.close(softmax([1e6, 1e6]), [0.5, 0.5])
        self.close(softmax([-1e6, -1e6]), [0.5, 0.5])
        self.close(softmax([1e6, -1e6]), [1.0, 0.0])

    def test_masked_large_entry_does_not_hide_the_rest(self):
        self.close(softmax([1e6, 0.0, 0.0], [False, True, True]), [0.0, 0.5, 0.5])

    def test_extreme_gap_gives_no_warning(self):
        # The gap between the two scores overflows to -inf, and its weight must be 0.
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            self.close(softmax([1e308, -1e308]), [1.0, 0.0])
            self.close(softmax([[1.0, 2.0]], [[False, False]]), [[0.0, 0.0]])

    def test_mask_with_fewer_axes(self):
        self.close(softmax([[0.0, 0.0], [1.0, 1.0]], True), [[0.5, 0.5], [0.5, 0.5]])
        self.close(softmax([[0.0, 0.0], [1.0, 1.0]], [False, True]), [[0, 1], [0, 1]])
        self.close(softmax([[0.0, 0.0], [1.0, 1.0]], [[False], [True]]), [[0, 0], [0.5, 0.5]])

    def test_empty_row_is_zero(self):
        self.close(softmax([[1.0, 2.0], [3.0, 3.0]], [[False, False], [True, True]]), [[0, 0], [0.5, 0.5]])

    def test_bad_input(self):
        for bad in ([], [math.nan], [math.inf], [-math.inf, 0.0], 3.0):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                softmax(bad)


class AttentionTests(Close):
    def test_example_1(self):
        for f in WAYS:
            out, w = f([[1, 0]], I2, [[10, 0], [0, 10]])
            self.close(w, [[0.66976155, 0.33023845]], 1e-7)
            self.close(out, [[6.6976155, 3.3023845]], 1e-7)

    def test_example_2_mask(self):
        for f in WAYS:
            out, w = f([[1, 0]], I2, [[10, 0], [0, 10]], np.array([[False, True]]))
            self.close(w, [[0, 1]])
            self.close(out, [[0, 10]])

    def test_example_3_equal_keys_average_the_values(self):
        for f in WAYS:
            out, w = f([[7, -2]], [[1, 1]] * 4, [[1], [2], [3], [6]])
            self.close(w, [[0.25] * 4])
            self.close(out, [[3]])

    def test_row_with_nothing_allowed(self):
        mask = np.array([[True, True], [False, False]])
        for f in WAYS:
            out, w = f(I2, I2, [[4, 4], [4, 4]], mask)
            self.close(w[1], [0, 0])
            self.close(out, [[4, 4], [0, 0]])

    def test_masked_value_has_no_effect(self):
        mask = np.array([True, False, True])
        for f in WAYS:
            a = f(I2, [[1, 2], [3, 4], [5, 6]], [[1], [2], [3]], mask)[0]
            b = f(I2, [[1, 2], [900, 900], [5, 6]], [[1], [-1e6], [3]], mask)[0]
            self.close(a, b)

    def test_single_token(self):
        for f in WAYS:
            out, w = f([[3.0]], [[2.0]], [[5.0, 6.0]])
            self.close(w, [[1]])
            self.close(out, [[5, 6]])

    def test_large_inputs_stay_finite(self):
        for f in WAYS:
            out, _ = f([[1e6]], [[1e6], [-1e6]], [[1.0], [2.0]])
            self.close(out, [[1]])

    def test_random_against_loops(self):
        rng = np.random.default_rng(35)
        for _ in range(80):
            b, nq, nk, d, dv = (int(t) for t in rng.integers(1, 6, size=5))
            q, k = rng.normal(size=(b, nq, d)), rng.normal(size=(b, nk, d))
            v = rng.normal(size=(b, nk, dv))
            mask = rng.random((b, nq, nk)) < 0.6 if rng.random() < 0.7 else None
            for f in WAYS:
                out, w = f(q, k, v, mask)
                self.assertEqual((out.shape, w.shape), ((b, nq, dv), (b, nq, nk)))
                for i in range(b):
                    so, sw = slow_attention(q[i], k[i], v[i], None if mask is None else mask[i])
                    self.close(out[i], so)
                    self.close(w[i], sw)

    def test_two_leading_axes(self):
        x = np.random.default_rng(1).normal(size=(2, 3, 4, 5))
        for f in WAYS:
            out, w = f(x, x, x)
            self.assertEqual((out.shape, w.shape), ((2, 3, 4, 5), (2, 3, 4, 4)))
            self.close(out[1, 2], slow_attention(x[1, 2], x[1, 2], x[1, 2])[0])

    def test_inputs_are_not_changed(self):
        x = np.random.default_rng(2).normal(size=(3, 4))
        mask = causal_mask(3)
        x0, m0 = x.copy(), mask.copy()
        for f in WAYS:
            f(x, x, x, mask)
        np.testing.assert_array_equal(x, x0)
        np.testing.assert_array_equal(mask, m0)

    def test_bad_input(self):
        ok = [[1.0, 2.0]]
        cases = [
            ([1.0, 2.0], ok, ok, None),  # one axis only
            ([[1.0]], ok, ok, None),  # feature counts differ
            (ok, ok, [[1.0], [2.0]], None),  # key and value rows differ
            ([ok, ok], [ok], [ok], None),  # leading axes differ
            (np.zeros((0, 2)), ok, ok, None),
            ([[math.nan, 0.0]], ok, ok, None),
            (ok, ok, [[math.inf]], None),
            (ok, ok, ok, [[1]]),  # integer mask
            (ok, ok, ok, [[0.0]]),  # additive float mask
            (ok, ok, ok, [[True, True]]),  # wrong mask width
            (ok, ok, ok, [[[True]], [[True]]]),  # the mask would add an axis
        ]
        for f in WAYS:
            for q, k, v, m in cases:
                with self.subTest(f=f.__name__, q=q, m=m), self.assertRaises(ValueError):
                    f(q, k, v, m)


class MaskTests(Close):
    def test_causal(self):
        m = causal_mask(3)
        self.assertEqual(m.dtype, np.bool_)
        self.assertEqual(m.tolist(), [[True, False, False], [True, True, False], [True, True, True]])
        self.assertEqual(causal_mask(1).tolist(), [[True]])

    def test_padding(self):
        m = padding_mask([2, 0, 3], 3)
        self.assertEqual(m.dtype, np.bool_)
        self.assertEqual(m.tolist(), [[[True, True, False]], [[False] * 3], [[True] * 3]])

    def test_bad_input(self):
        for bad in (0, -1, 2.0, True):
            with self.subTest(length=bad), self.assertRaises(ValueError):
                causal_mask(bad)
        for lengths, n in (([-1], 3), ([4], 3), ([1.0], 3), ([True], 3), ([], 3), ([[1]], 3), ([0], 0)):
            with self.subTest(lengths=lengths), self.assertRaises(ValueError):
                padding_mask(lengths, n)


class MultiHeadTests(Close):
    P = {"w_q": I2, "w_k": I2, "w_v": I2, "w_o": I2}

    def test_example_4(self):
        out, w = multi_head_attention(I2, self.P, 1)
        self.close(out, [[0.66976155, 0.33023845], [0.33023845, 0.66976155]], 1e-7)
        self.assertEqual(w.shape, (1, 2, 2))
        out, w = multi_head_attention(I2, self.P, 2)
        self.close(out, [[0.73105858, 0.5], [0.5, 0.73105858]], 1e-7)
        self.assertEqual(w.shape, (2, 2, 2))

    def test_random_against_loops(self):
        rng = np.random.default_rng(350)
        for _ in range(60):
            b, t, s, h, size = (int(n) for n in rng.integers(1, 5, size=5))
            d = h * size
            p = make_params(rng, d, 2)
            x, c = rng.normal(size=(b, t, d)), rng.normal(size=(b, s, d))
            mask = rng.random((b, t, s)) < 0.7
            out, w = multi_head_attention(x, p, h, mask, c)
            self.assertEqual((out.shape, w.shape), ((b, t, d), (b, h, t, s)))
            for i in range(b):
                so, sw = slow_heads(x[i], c[i], p, h, mask[i])
                self.close(out[i], so)
                self.close(w[i], sw)

    def test_context_and_two_leading_axes(self):
        rng = np.random.default_rng(12)
        p = make_params(rng, 4, 2)
        x, c = rng.normal(size=(2, 3, 2, 4)), rng.normal(size=(2, 3, 5, 4))
        mask = rng.random((3, 1, 5)) < 0.6  # broadcasts over the first axis and the queries
        out, w = multi_head_attention(x, p, 2, mask, c)
        self.assertEqual((out.shape, w.shape), ((2, 3, 2, 4), (2, 3, 2, 2, 5)))
        for i in range(2):
            for j in range(3):
                so, sw = slow_heads(x[i, j], c[i, j], p, 2, [mask[j, 0]] * 2)
                self.close(out[i, j], so)
                self.close(w[i, j], sw)

    def test_batch_mask_is_not_read_as_a_head_mask(self):
        # Batch size equals the number of heads, so a wrong broadcast raises no error.
        rng = np.random.default_rng(4)
        x, p = rng.normal(size=(2, 3, 4)), make_params(rng, 4, 2)
        _, w = multi_head_attention(x, p, 2, padding_mask([3, 1], 3))
        self.assertTrue((w[0] > 0).all())
        self.close(w[1, :, :, 0], np.ones((2, 3)))
        self.close(w[1, :, :, 1:], np.zeros((2, 3, 2)))

    def test_bad_input(self):
        for heads in (0, -1, 3, True, 1.0):
            with self.subTest(heads=heads), self.assertRaises(ValueError):
                multi_head_attention(I2, self.P, heads)
        with self.assertRaises(ValueError):
            multi_head_attention(I2, {"w_q": I2}, 1)
        with self.assertRaises(ValueError):
            multi_head_attention(I2, {**self.P, "w_o": [[1.0, 0.0]]}, 1)
        with self.assertRaises(ValueError):
            multi_head_attention(I2, self.P, 1, None, [[1.0]])
        with self.assertRaises(ValueError):
            multi_head_attention(I2, self.P, 1, [[1, 0], [1, 1]])


class BlockTests(Close):
    def test_layer_norm(self):
        self.close(layer_norm([1.0, 3.0], [1, 1], [0, 0], 1e-12), [-1, 1])
        self.close(layer_norm([1.0, 3.0], [2, 3], [5, 7], 1e-12), [3, 10])
        self.close(layer_norm([[4.0, 4.0]], [1, 1], [0, 2]), [[0, 2]])  # no spread
        # The eps term sits inside the square root: variance 1 plus eps 3 gives 2.
        self.close(layer_norm([1.0, 3.0], [1, 1], [0, 0], 3.0), [-0.5, 0.5])

    def test_layer_norm_bad_input(self):
        for args in (([1.0, 2.0], [1], [0, 0]), ([1.0, 2.0], [1, 1], [0]), ([1.0], [1], [0], 0.0),
                     ([1.0], [1], [0], -1.0), ([1.0], [1], [0], math.nan)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                layer_norm(*args)

    def test_feed_forward(self):
        p = {"ff_in": [[1, -1]], "ff_in_bias": [0, 1], "ff_out": [[1], [10]], "ff_out_bias": [100]}
        self.close(feed_forward([[2], [-3], [0]], p), [[102], [140], [110]])
        with self.assertRaises(ValueError):
            feed_forward([[2]], {**p, "ff_out": [[1]]})
        with self.assertRaises(ValueError):
            feed_forward([[2]], {})

    def test_example_5_zero_maps(self):
        x = [[1.0, 3.0], [8.0, 2.0]]
        self.close(transformer_block(x, zero_params(2, 4), 2), x)
        self.close(transformer_block(x, zero_params(2, 4), 2, None, False), [[-1, 1], [1, -1]], 1e-4)

    def test_random_against_loops(self):
        rng = np.random.default_rng(3500)
        for _ in range(40):
            b, t, h, size, f = (int(n) for n in rng.integers(1, 5, size=5))
            d = h * size
            p, x = make_params(rng, d, f), rng.normal(size=(b, t, d))
            for mask in (None, causal_mask(t)):
                for first in (True, False):
                    got = transformer_block(x, p, h, mask, first)
                    self.assertEqual(got.shape, x.shape)
                    for i in range(b):
                        self.close(got[i], slow_block(x[i], p, h, mask, first))

    def test_later_tokens_do_not_change_earlier_outputs(self):
        rng = np.random.default_rng(6)
        p, x = make_params(rng, 6, 8), rng.normal(size=(5, 6))
        y = x.copy()
        y[3:] = rng.normal(size=(2, 6))
        a, b = (transformer_block(z, p, 3, causal_mask(5)) for z in (x, y))
        self.close(a[:3], b[:3])
        self.assertFalse(np.allclose(a[3:], b[3:]))

    def test_token_order_without_a_mask(self):
        rng = np.random.default_rng(7)
        p, x = make_params(rng, 4, 8), rng.normal(size=(5, 4))
        order = [3, 0, 4, 1, 2]
        self.close(transformer_block(x[order], p, 2), transformer_block(x, p, 2)[order])

    def test_fully_padded_sequence_stays_finite(self):
        rng = np.random.default_rng(8)
        p, x = make_params(rng, 4, 8), rng.normal(size=(2, 3, 4))
        got = transformer_block(x, p, 2, padding_mask([0, 3], 3))
        self.assertTrue(np.isfinite(got).all())
        self.close(got[1], transformer_block(x[1], p, 2))

    def test_bad_input(self):
        good = zero_params(2, 4)
        for name in good:
            p = dict(good)
            del p[name]
            with self.subTest(missing=name), self.assertRaises(ValueError):
                transformer_block(I2, p, 1)
        with self.assertRaises(ValueError):
            transformer_block(I2, {**good, "norm2_scale": [1.0]}, 1)
        with self.assertRaises(ValueError):
            transformer_block([1.0, 2.0], good, 1)


if __name__ == "__main__":
    unittest.main()
