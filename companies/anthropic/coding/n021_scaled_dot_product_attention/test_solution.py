"""Tests for n021. Run with: practicebank test n021 --target solution"""

from __future__ import annotations

import math
import tracemalloc
import unittest
import warnings

import numpy as np

from solution import (
    attention,
    attention_backward,
    attention_half,
    attention_mask,
    attention_step,
    attention_with_bias,
    block_logits,
    block_loss_and_grads,
    init_block,
    multi_head_attention,
    multi_head_attention_matmul,
    small_einsum,
    softmax_free_attention,
    train_block,
)

LN3 = math.log(3.0)
HIGH = math.e / (math.e + 1)  # softmax weight of score 1 against score 0

# Two heads of width 1. Head h reads coordinate h of a token and writes it back.
TWO_IN = [[[1.0], [0.0]], [[0.0], [1.0]]]
TWO_OUT = [[[1.0, 0.0]], [[0.0, 1.0]]]
# One head of width 2 with identity projections.
ONE = [[[1.0, 0.0], [0.0, 1.0]]]


def close(actual, expected, rtol=1e-9, atol=1e-11):
    actual, expected = np.asarray(actual), np.asarray(expected)
    if actual.shape != expected.shape:
        raise AssertionError(f"shape {actual.shape} is not {expected.shape}")
    np.testing.assert_allclose(actual, expected, rtol=rtol, atol=atol)


def loop_attention(q, k, v, mask=None):
    """Brute force for 2-D inputs, with scalar loops only."""
    out, weights = [], []
    for i, query in enumerate(q):
        allowed = [j for j in range(len(k)) if mask is None or mask[i][j]]
        scores = {j: sum(float(a) * float(b) for a, b in zip(query, k[j])) / math.sqrt(len(query))
                  for j in allowed}
        top = max(scores.values(), default=0.0)
        exps = {j: math.exp(s - top) for j, s in scores.items()}
        total = math.fsum(exps.values())
        row = [exps[j] / total if j in exps else 0.0 for j in range(len(k))]
        weights.append(row)
        out.append([math.fsum(row[j] * float(v[j][c]) for j in range(len(k)))
                    for c in range(len(v[0]))])
    return np.array(out), np.array(weights)


def loop_multi_head(x, w_q, w_k, w_v, w_o, mask=None, context=None):
    """Brute force: one sequence and one head at a time, then add the heads."""
    context = x if context is None else context
    result = np.zeros((x.shape[0], x.shape[1], w_o.shape[2]))
    for b in range(x.shape[0]):
        row_mask = mask if mask is None or mask.ndim == 2 else mask[b]
        for h in range(w_q.shape[0]):
            head, _ = loop_attention(x[b] @ w_q[h], context[b] @ w_k[h], context[b] @ w_v[h],
                                     row_mask)
            result[b] += head @ w_o[h]
    return result


def loop_softmax_free(q, k, v, causal=False):
    """Brute force for 2-D inputs: write out every pairwise weight."""
    def phi(t):
        return t + 1.0 if t > 0 else math.exp(t)

    out = []
    for i, query in enumerate(q):
        last = i + 1 if causal else len(k)
        raw = [sum(phi(a) * phi(b) for a, b in zip(query, k[j])) for j in range(last)]
        total = math.fsum(raw)
        out.append([math.fsum(raw[j] * v[j][c] for j in range(last)) / total
                    for c in range(len(v[0]))])
    return np.array(out)


def random_weights(rng, heads, width, head_width, value_width, out_width, context_width=None):
    context_width = width if context_width is None else context_width
    return (rng.normal(size=(heads, width, head_width)),
            rng.normal(size=(heads, context_width, head_width)),
            rng.normal(size=(heads, context_width, value_width)),
            rng.normal(size=(heads, value_width, out_width)))


def peak_bytes(call):
    tracemalloc.start()
    try:
        call()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


class Attention(unittest.TestCase):
    def test_equal_scores_give_the_mean(self):
        out, weights = attention([[0.0, 0.0]], [[1.0, 2.0], [3.0, 4.0]], [[2.0], [6.0]])
        close(weights, [[0.5, 0.5]])
        close(out, [[4.0]])

    def test_scores_are_scaled(self):
        # The raw dot product is 2 ln 3. Forgetting the scale gives 3.6.
        out, weights = attention([[2.0, 0, 0, 0]], [[0.0, 0, 0, 0], [LN3, 0, 0, 0]],
                                 [[0.0], [4.0]])
        close(weights, [[0.25, 0.75]])
        close(out, [[3.0]])

    def test_masked_example(self):
        zeros = np.zeros((3, 2))
        mask = np.array([[True, False, False], [True, True, False], [True, True, True]])
        out, weights = attention(zeros, zeros, [[3.0], [5.0], [10.0]], mask)
        close(out, [[3.0], [4.0], [6.0]])
        close(weights, [[1, 0, 0], [0.5, 0.5, 0], [1 / 3, 1 / 3, 1 / 3]])

    def test_large_scores_do_not_overflow(self):
        out, weights = attention([[1000.0]], [[1000.0], [999.0], [-1000.0]], [[1.0], [2.0], [3.0]])
        close(weights, [[1.0, 0.0, 0.0]])
        close(out, [[1.0]])

    def test_large_negative_scores_do_not_vanish(self):
        out, weights = attention([[1000.0]], [[-1000.0], [-1000.0]], [[1.0], [3.0]])
        close(weights, [[0.5, 0.5]])
        close(out, [[2.0]])

    def test_row_with_no_allowed_key_is_zero(self):
        mask = np.array([[False, False], [False, True]])
        out, weights = attention(np.ones((2, 1)), np.ones((2, 1)), [[7.0], [9.0]], mask)
        close(weights, [[0.0, 0.0], [0.0, 1.0]])
        close(out, [[0.0], [9.0]])

    def test_blocked_key_has_no_influence(self):
        out, weights = attention([[1.0]], [[1.0], [900.0]], [[2.0], [1e300]],
                                 np.array([[True, False]]))
        close(out, [[2.0]])
        self.assertEqual(weights[0, 1], 0.0)

    def test_reordering_keys_with_their_values_changes_nothing(self):
        rng = np.random.default_rng(5)
        q, k, v = rng.normal(size=(3, 4)), rng.normal(size=(6, 4)), rng.normal(size=(6, 2))
        order = rng.permutation(6)
        close(attention(q, k[order], v[order])[0], attention(q, k, v)[0])

    def test_any_leading_axes(self):
        rng = np.random.default_rng(1)
        q, k, v = (rng.normal(size=(2, 3, n, 4)) for n in (5, 6, 6))
        out, weights = attention(q, k, v)
        for a in range(2):
            for b in range(3):
                want_out, want_weights = loop_attention(q[a, b], k[a, b], v[a, b])
                close(out[a, b], want_out)
                close(weights[a, b], want_weights)

    def test_random_against_loops(self):
        rng = np.random.default_rng(3)
        for trial in range(80):
            lq, lk, d, e = (int(n) for n in rng.integers(1, 8, size=4))
            q, k = rng.normal(size=(lq, d)) * 20, rng.normal(size=(lk, d)) * 20
            v = rng.normal(size=(lk, e))
            mask = rng.random((lq, lk)) < 0.5 if trial % 2 else None
            want, want_weights = loop_attention(q, k, v, mask)
            with self.subTest(trial=trial):
                out, weights = attention(q, k, v, mask)
                close(out, want)
                close(weights, want_weights)

    def test_inputs_are_not_changed(self):
        q, k, v = np.ones((2, 2)), np.eye(2), np.eye(2)
        mask = np.tri(2, dtype=bool)
        attention(q, k, v, mask)
        close(q, np.ones((2, 2)))
        close(k, np.eye(2))
        close(v, np.eye(2))
        self.assertEqual(mask.tolist(), [[True, False], [True, True]])

    def test_bad_input_raises(self):
        good = np.ones((2, 3))
        cases = {
            "q and k widths differ": (np.ones((2, 4)), good, good),
            "q width 1 must not broadcast": (np.ones((2, 1)), good, good),
            "k and v lengths differ": (good, good, np.ones((3, 3))),
            "v length 1 must not broadcast": (good, good, np.ones((1, 3))),
            "leading axes differ": (np.ones((1, 2, 3)), good, good),
            "leading axis 1 must not broadcast": (np.ones((1, 2, 3)), *[np.ones((4, 2, 3))] * 2),
            "vector input": (np.ones(3), good, good),
            "no keys": (good, np.ones((0, 3)), np.ones((0, 3))),
            "nan": (good * np.nan, good, good),
            "infinity": (good, good, good * np.inf),
            "score overflow": (good * 1e200, good * 1e200, good),
            "complex": (good * 1j, good, good),
        }
        for name, (q, k, v) in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                attention(q, k, v)

    def test_widest_score_gap_gives_no_warning(self):
        # The gap between the two scores is itself too large for a float.
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            out, weights = attention([[1.0]], [[1.5e308], [-1.5e308]], [[2.0], [5.0]])
        close(weights, [[1.0, 0.0]])
        close(out, [[2.0]])

    def test_integer_above_the_float_range_raises(self):
        for slot in range(3):
            arrays = [[[1]], [[1]], [[1]]]
            arrays[slot] = [[10**400]]
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                attention(*arrays)

    def test_bad_mask_raises(self):
        good = np.ones((2, 3))
        for mask in (np.ones((2, 2)), np.ones((2, 2), dtype=int), np.ones((3, 2), dtype=bool)):
            with self.subTest(dtype=mask.dtype, shape=mask.shape), self.assertRaises(ValueError):
                attention(good, good, good, mask)


class MultiHead(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(21)

    def test_one_head_example(self):
        g = math.exp(1 / math.sqrt(2))
        p = g / (g + 1)
        close(multi_head_attention([[[1.0, 0.0], [0.0, 1.0]]], ONE, ONE, ONE, ONE),
              [[[p, 1 - p], [1 - p, p]]])

    def test_two_heads_example(self):
        close(multi_head_attention([[[1.0, 0.0], [0.0, 1.0]]], TWO_IN, TWO_IN, TWO_IN, TWO_OUT),
              [[[HIGH, 0.5], [0.5, HIGH]]])

    def test_single_token_is_value_then_output_projection(self):
        x = self.rng.normal(size=(2, 1, 6))
        w = random_weights(self.rng, 3, 6, 2, 5, 4)
        close(multi_head_attention(x, *w), sum(x @ w[2][h] @ w[3][h] for h in range(3)))

    def test_causal_mask_hides_the_future(self):
        x = self.rng.normal(size=(1, 5, 4))
        w = random_weights(self.rng, 2, 4, 2, 2, 4)
        mask = np.tri(5, dtype=bool)
        before = multi_head_attention(x, *w, mask)
        changed = x.copy()
        changed[0, 3:] += 10.0
        after = multi_head_attention(changed, *w, mask)
        close(after[:, :3], before[:, :3])
        self.assertGreater(np.abs(after[:, 3:] - before[:, 3:]).max(), 1e-3)

    def test_batch_mask_is_not_read_as_a_head_mask(self):
        # B equals H here, so a wrong axis would broadcast without an error.
        x = self.rng.normal(size=(2, 3, 4))
        w = random_weights(self.rng, 2, 4, 2, 2, 4)
        mask = np.ones((2, 3, 3), dtype=bool)
        mask[1, :, 2] = False
        close(multi_head_attention(x, *w, mask), loop_multi_head(x, *w, mask))

    def test_random_against_per_head_loop(self):
        for trial in range(60):
            heads, width, d, e, m, dc = (int(n) for n in self.rng.integers(1, 6, size=6))
            batch, length, other = (int(n) for n in self.rng.integers(1, 6, size=3))
            cross = bool(trial % 2)
            x = self.rng.normal(size=(batch, length, width))
            context = self.rng.normal(size=(batch, other, dc)) if cross else None
            keys = other if cross else length
            mask = [None, self.rng.random((length, keys)) < 0.6,
                    self.rng.random((batch, length, keys)) < 0.6][trial % 3]
            w = random_weights(self.rng, heads, width, d, e, m, dc if cross else None)
            with self.subTest(trial=trial):
                close(multi_head_attention(x, *w, mask, context),
                      loop_multi_head(x, *w, mask, context))

    def test_overflow_raises(self):
        x, one = np.full((1, 1, 1), 1e200), np.ones((1, 1, 1))
        with self.assertRaises(ValueError):  # in the output projection
            multi_head_attention(x, one * 1e-200, one * 1e-200, one, one * 1e200)
        with self.assertRaises(ValueError):  # in the value projection
            multi_head_attention(x, one * 1e-200, one * 1e-200, one * 1e200, one)

    def test_bad_input_raises(self):
        x = np.ones((1, 2, 4))
        good = [np.ones((2, 4, 3)), np.ones((2, 4, 3)), np.ones((2, 4, 5)), np.ones((2, 5, 4))]
        multi_head_attention(x, *good)
        for bad_x in (np.ones((2, 4)), np.ones((1, 0, 4)), np.ones((1, 1, 2, 4)), np.ones((1, 2, 1))):
            with self.subTest(shape=bad_x.shape), self.assertRaises(ValueError):
                multi_head_attention(bad_x, *good)
        bad_weights = [
            (0, (1, 4, 3)), (1, (1, 4, 3)), (2, (1, 4, 5)), (3, (1, 5, 4)),   # head counts
            (0, (2, 1, 3)), (1, (2, 1, 3)), (2, (2, 1, 5)),                   # model width
            (0, (2, 4, 1)), (1, (2, 4, 2)), (3, (2, 1, 4)),                   # head widths
            (0, (4, 3)), (3, (5, 4)),
        ]
        for slot, shape in bad_weights:
            w = list(good)
            w[slot] = np.ones(shape)
            with self.subTest(slot=slot, shape=shape), self.assertRaises(ValueError):
                multi_head_attention(x, *w)
        for context in (np.ones((2, 2, 4)), np.ones((1, 2, 6)), np.ones((2, 4))):
            with self.subTest(context=context.shape), self.assertRaises(ValueError):
                multi_head_attention(x, *good, None, context)
        for mask in (np.ones(2, dtype=bool), np.ones((1, 1, 2, 2), dtype=bool), np.ones((2, 2))):
            with self.subTest(mask=mask.shape), self.assertRaises(ValueError):
                multi_head_attention(x, *good, mask)


class Symmetry(unittest.TestCase):
    """Adversarial checks that compare two calls, so they need no reference values."""

    def setUp(self):
        rng = np.random.default_rng(50)
        self.x = rng.normal(size=(2, 5, 6))
        self.weights = [rng.normal(size=s) for s in ((3, 6, 2), (3, 6, 2), (3, 6, 4), (3, 4, 5))]
        self.joined = [np.concatenate(list(w), axis=axis) for w, axis in zip(self.weights, (1, 1, 1, 0))]

    def test_reordering_all_tokens_reorders_the_rows(self):
        order = [3, 0, 4, 1, 2]
        moved = self.x[:, order]
        close(multi_head_attention(moved, *self.weights), multi_head_attention(self.x, *self.weights)[:, order])
        close(multi_head_attention_matmul(moved, *self.joined, 3),
              multi_head_attention_matmul(self.x, *self.joined, 3)[:, order])

    def test_a_causal_mask_breaks_the_symmetry(self):
        order, causal = [3, 0, 4, 1, 2], np.tri(5, dtype=bool)
        gap = (multi_head_attention(self.x[:, order], *self.weights, mask=causal)
               - multi_head_attention(self.x, *self.weights, mask=causal)[:, order])
        self.assertGreater(np.abs(gap).max(), 1e-3)

    def test_reordering_heads_changes_nothing(self):
        swapped = [w[[2, 0, 1]] for w in self.weights]
        joined = [np.concatenate(list(w), axis=axis) for w, axis in zip(swapped, (1, 1, 1, 0))]
        close(multi_head_attention(self.x, *swapped), multi_head_attention(self.x, *self.weights))
        close(multi_head_attention_matmul(self.x, *joined, 3), multi_head_attention(self.x, *self.weights))


class PaddingMask(unittest.TestCase):
    def test_example(self):
        got = attention_mask([2, 3], 3)
        self.assertEqual(got.dtype, np.bool_)
        self.assertEqual(got.astype(int).tolist(), [[[1, 1, 0]] * 3, [[1, 1, 1]] * 3])
        got = attention_mask([2, 3], 3, causal=True)
        self.assertEqual(got.astype(int).tolist(),
                         [[[1, 0, 0], [1, 1, 0], [1, 1, 0]], [[1, 0, 0], [1, 1, 0], [1, 1, 1]]])

    def test_empty_sequence_allows_nothing(self):
        for causal in (False, True):
            self.assertFalse(attention_mask([0], 2, causal).any())

    def test_padded_batch_matches_single_sequences(self):
        rng = np.random.default_rng(31)
        w = random_weights(rng, 2, 4, 3, 2, 5)
        for causal in (False, True):
            lengths = [1, 4, 6, 3]
            x = rng.normal(size=(4, 6, 4)) * 50  # the padding holds large junk
            got = multi_head_attention(x, *w, attention_mask(lengths, 6, causal))
            for b, n in enumerate(lengths):
                alone = loop_multi_head(x[b : b + 1, :n], *w, np.tri(n, dtype=bool) if causal else None)
                with self.subTest(causal=causal, length=n):
                    close(got[b : b + 1, :n], alone)

    def test_bad_input_raises(self):
        for lengths, size in (([], 3), ([4], 3), ([-1], 3), ([1.0], 3), ([True], 3), ([[1]], 3),
                              ([1], 0), ([1], 2.0), ([1], True)):
            with self.subTest(lengths=lengths, size=size), self.assertRaises(ValueError):
                attention_mask(lengths, size)


class Bias(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(32)
        self.q, self.k, self.v = (rng.normal(size=(2, n, 3)) for n in (4, 5, 5))
        self.mask = rng.random((4, 5)) < 0.5
        self.mask[:, 0] = True

    def test_blocking_values_match_the_boolean_mask(self):
        want = attention(self.q, self.k, self.v, self.mask)
        for blocked in (-np.inf, -1e9):
            got = attention_with_bias(self.q, self.k, self.v, np.where(self.mask, 0.0, blocked))
            with self.subTest(blocked=blocked):
                close(got[0], want[0])
                close(got[1], want[1])

    def test_example_fully_blocked_row(self):
        q, k, v = [[0.0]], [[1.0], [1.0]], [[2.0], [6.0]]
        out, weights = attention_with_bias(q, k, v, [[-np.inf, -np.inf]])
        close(out, [[0.0]])
        close(weights, [[0.0, 0.0]])
        # A large finite value cancels in the softmax, so the blocked keys are used after all.
        out, weights = attention_with_bias(q, k, v, [[-1e9, -1e9]])
        close(out, [[4.0]])
        close(weights, [[0.5, 0.5]])

    def test_random_against_loops(self):
        rng = np.random.default_rng(33)
        for _ in range(40):
            bias = rng.normal(size=(4, 5)) * 3
            out, weights = attention_with_bias(self.q, self.k, self.v, bias)
            for b in range(2):
                for i in range(4):
                    raw = [math.exp(sum(self.q[b, i] * self.k[b, j]) / math.sqrt(3) + bias[i, j])
                           for j in range(5)]
                    close(weights[b, i], [r / sum(raw) for r in raw])
                    close(out[b, i], sum(r / sum(raw) * self.v[b, j] for j, r in enumerate(raw)))

    def test_bad_input_raises(self):
        for bias in (self.mask, np.full((4, 5), np.nan), np.full((4, 5), np.inf), np.zeros((4, 4)),
                     np.zeros((4, 5)) * 1j):
            with self.subTest(dtype=bias.dtype, shape=bias.shape), self.assertRaises(ValueError):
                attention_with_bias(self.q, self.k, self.v, bias)
        with self.assertRaises(ValueError):  # the sum overflows although both parts are finite
            attention_with_bias([[1.0]], [[-1.5e308]], [[1.0]], [[-1.5e308]])


def joined_weights(w):
    """Turn (H, D, d) weights into (D, H * d) matrices, and (H, e, M) into (H * e, M)."""
    w_q, w_k, w_v, w_o = (np.asarray(a) for a in w)
    flat = [a.transpose(1, 0, 2).reshape(a.shape[1], -1) for a in (w_q, w_k, w_v)]
    return (*flat, w_o.reshape(-1, w_o.shape[2]))


class Matmul(unittest.TestCase):
    def test_two_heads_example(self):
        w = joined_weights((TWO_IN, TWO_IN, TWO_IN, TWO_OUT))
        close(w[0], np.eye(2))
        close(multi_head_attention_matmul([[[1.0, 0.0], [0.0, 1.0]]], *w, heads=2),
              [[[HIGH, 0.5], [0.5, HIGH]]])

    def test_random_against_per_head_loop(self):
        rng = np.random.default_rng(34)
        for trial in range(40):
            batch, length, heads, width, d, e, m = (int(n) for n in rng.integers(1, 6, size=7))
            x = rng.normal(size=(batch, length, width))
            mask = [None, rng.random((length, length)) < 0.6,
                    rng.random((batch, length, length)) < 0.6][trial % 3]
            w = random_weights(rng, heads, width, d, e, m)
            with self.subTest(trial=trial):
                close(multi_head_attention_matmul(x, *joined_weights(w), heads, mask),
                      loop_multi_head(x, *w, mask))

    def test_reference_shapes(self):
        rng = np.random.default_rng(35)
        w = random_weights(rng, 8, 512, 64, 64, 512)
        flat = joined_weights(w)
        self.assertEqual([a.shape for a in flat], [(512, 512)] * 4)
        x = rng.normal(size=(2, 10, 512)) / 512
        got = multi_head_attention_matmul(x, *flat, heads=8)
        self.assertEqual(got.shape, (2, 10, 512))
        close(got, multi_head_attention(x, *w))

    def test_bad_input_raises(self):
        x, good = np.ones((1, 2, 4)), [np.ones((4, 6)), np.ones((4, 6)), np.ones((4, 2)), np.ones((2, 3))]
        multi_head_attention_matmul(x, *good, heads=2)
        for heads in (0, -1, 3, 4, True, 2.0):
            with self.subTest(heads=heads), self.assertRaises(ValueError):
                multi_head_attention_matmul(x, *good, heads=heads)
        for slot, shape in ((0, (3, 6)), (1, (4, 4)), (2, (3, 2)), (2, (4, 4)), (3, (4, 3)), (3, (2, 3, 1))):
            w = list(good)
            w[slot] = np.ones(shape)
            with self.subTest(slot=slot, shape=shape), self.assertRaises(ValueError):
                multi_head_attention_matmul(x, *w, heads=2)
        with self.assertRaises(ValueError):
            multi_head_attention_matmul(x, *good, heads=2, mask=np.ones((2, 3), dtype=bool))
        with self.assertRaises(ValueError):
            multi_head_attention_matmul(x * 1e200, *good, heads=2)


class Half(unittest.TestCase):
    def test_random_against_float64(self):
        rng = np.random.default_rng(36)
        for trial in range(40):
            lq, lk, d, e = (int(n) for n in rng.integers(1, 8, size=4))
            q, k, v = (rng.normal(size=s).astype(np.float16) for s in ((lq, d), (lk, d), (lk, e)))
            mask = rng.random((lq, lk)) < 0.5 if trial % 2 else None
            out, weights = attention_half(q, k, v, mask)
            want, want_weights = loop_attention(q, k, v, mask)
            with self.subTest(trial=trial):
                self.assertEqual((out.dtype, weights.dtype), (np.float16, np.float32))
                np.testing.assert_allclose(out, want, atol=0.03)
                np.testing.assert_allclose(weights, want_weights, atol=0.01)

    def test_example_more_keys_than_the_float16_range(self):
        # A float16 sum of 70000 equal terms is infinite, and the output would be 0.
        n = 70_000
        v = np.full((n, 1), 3.0, dtype=np.float16)
        zero = np.zeros((1, 1), dtype=np.float16)
        out, weights = attention_half(zero, np.zeros((n, 1), dtype=np.float16), v)
        self.assertAlmostEqual(float(out[0, 0]), 3.0, places=2)
        self.assertAlmostEqual(float(weights[0, 0]) * n, 1.0, places=5)

    def test_large_scores(self):
        q, k = np.array([[200.0]], dtype=np.float16), np.array([[200.0], [199.0]], dtype=np.float16)
        out, _ = attention_half(q, k, np.array([[1.0], [5.0]], dtype=np.float16))
        self.assertEqual(float(out[0, 0]), 1.0)

    def test_bad_input_raises(self):
        half, full = np.ones((1, 1), dtype=np.float16), np.ones((1, 1))
        for arrays in ((full, half, half), (half, full, half), (half, half, full), (half * 300,) * 3,
                       (half * np.float16(np.nan), half, half)):
            with self.subTest(arrays=arrays), self.assertRaises(ValueError):
                attention_half(*arrays)


class TransformerBlock(unittest.TestCase):
    SEQUENCE = np.array([[1, 1, 1, 2, 2, 2, 3, 3, 3]])

    def test_gradients_against_finite_differences(self):
        rng = np.random.default_rng(37)
        params = init_block(vocab=5, size=6, width=4, heads=2, seed=1)
        tokens = rng.integers(0, 5, size=(2, 6))
        loss, grads = block_loss_and_grads(params, tokens)
        self.assertEqual(set(grads), set(params))
        step = 1e-6
        for name, weight in params.items():
            self.assertEqual(grads[name].shape, weight.shape)
            for index in np.ndindex(weight.shape):
                if rng.random() < 0.6:
                    continue
                kept, losses = weight[index], []
                for sign in (1, -1):
                    weight[index] = kept + sign * step
                    losses.append(block_loss_and_grads(params, tokens)[0])
                weight[index] = kept
                with self.subTest(name=name, index=index):
                    self.assertAlmostEqual(grads[name][index], (losses[0] - losses[1]) / (2 * step), 6)

    def test_loss_matches_the_logits(self):
        params = init_block(vocab=4, size=8, width=6, heads=3, seed=2)
        scores = block_logits(params, self.SEQUENCE[:, :-1])
        self.assertEqual(scores.shape, (1, 8, 4))
        want = [math.log(sum(math.exp(x) for x in row)) - row[target]
                for row, target in zip(scores[0], self.SEQUENCE[0, 1:])]
        self.assertAlmostEqual(block_loss_and_grads(params, self.SEQUENCE)[0], sum(want) / 8)

    def test_logits_against_plain_loops(self):
        p = init_block(vocab=5, size=6, width=4, heads=2, seed=3)
        inputs = np.random.default_rng(38).integers(0, 5, size=(3, 5))
        x = p["tok"][inputs] + p["pos"][:5]
        x = x + loop_multi_head(x, p["w_q"], p["w_k"], p["w_v"], p["w_o"], np.tri(5, dtype=bool))
        x = x + np.maximum(x @ p["up"], 0.0) @ p["down"]
        close(block_logits(p, inputs), x @ p["head"])

    def test_sequences_in_a_batch_do_not_touch_each_other(self):
        rng = np.random.default_rng(51)
        params = init_block(4, 5, 6, 2, seed=3)
        tokens = rng.integers(0, 4, (3, 6))
        loss, grads = block_loss_and_grads(params, tokens)
        alone = [block_loss_and_grads(params, row[None]) for row in tokens]
        self.assertAlmostEqual(loss, sum(x for x, _ in alone) / 3, places=12)
        for name, grad in grads.items():
            np.testing.assert_allclose(grad, sum(g[name] for _, g in alone) / 3, atol=1e-12, err_msg=name)

    def test_later_tokens_do_not_change_earlier_scores(self):
        params = init_block(vocab=4, size=8, width=8, heads=2, seed=4)
        inputs = self.SEQUENCE[:, :-1].copy()
        before = block_logits(params, inputs)
        inputs[0, 5:] = 0
        after = block_logits(params, inputs)
        close(after[:, :5], before[:, :5])
        self.assertGreater(np.abs(after[:, 5:] - before[:, 5:]).max(), 1e-3)

    def test_example_training_learns_one_sequence(self):
        for seed in range(3):
            params = init_block(vocab=4, size=8, width=16, heads=2, seed=seed)
            losses = train_block(params, self.SEQUENCE, steps=200, learning_rate=0.1)
            self.assertEqual(len(losses), 200)
            self.assertLess(abs(losses[0] - math.log(4)), 0.2)
            self.assertLess(losses[-1], 0.01)
            best = block_logits(params, self.SEQUENCE[:, :-1]).argmax(axis=-1)
            self.assertEqual(best.tolist(), self.SEQUENCE[:, 1:].tolist())

    def test_one_step_is_plain_gradient_descent(self):
        params = init_block(vocab=4, size=8, width=4, heads=1, seed=5)
        before = {name: weight.copy() for name, weight in params.items()}
        loss, grads = block_loss_and_grads(params, self.SEQUENCE)
        self.assertEqual(train_block(params, self.SEQUENCE, steps=1, learning_rate=0.5), [loss])
        for name in before:
            close(params[name], before[name] - 0.5 * grads[name])

    def test_bad_input_raises(self):
        params = init_block(vocab=4, size=3, width=4, heads=2, seed=0)
        block_loss_and_grads(params, [[0, 1, 2, 3]])
        for tokens in ([[0]], [[0, 4]], [[0, -1]], [0, 1], [[0.0, 1.0]], [[0, 1, 2, 3, 0]], np.zeros((0, 2), int)):
            with self.subTest(tokens=tokens), self.assertRaises(ValueError):
                block_loss_and_grads(params, tokens)
        with self.assertRaises(ValueError):
            block_logits(params, [[0, 1, 2, 3]])
        for sizes in ((0, 3, 4, 2), (4, 0, 4, 2), (4, 3, 5, 2), (4, 3, 4, 0), (4, 3, 4.0, 2), (True, 3, 4, 2)):
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                init_block(*sizes, seed=0)


class Step(unittest.TestCase):
    def test_example(self):
        first, cache = attention_step([[1.0, 0.0]], TWO_IN, TWO_IN, TWO_IN, TWO_OUT)
        second, cache = attention_step([[0.0, 1.0]], TWO_IN, TWO_IN, TWO_IN, TWO_OUT, cache)
        close(first, [[1.0, 0.0]])
        close(second, [[0.5, HIGH]])
        close(cache[0], [[[[1.0], [0.0]], [[0.0], [1.0]]]])

    def test_random_steps_match_the_causal_pass(self):
        rng = np.random.default_rng(12)
        for trial in range(30):
            batch, length, heads, width, d, e, m = (int(n) for n in rng.integers(1, 6, size=7))
            x = rng.normal(size=(batch, length, width))
            w = random_weights(rng, heads, width, d, e, m)
            want = loop_multi_head(x, *w, np.tri(length, dtype=bool))
            cache = None
            with self.subTest(trial=trial):
                for t in range(length):
                    out, cache = attention_step(x[:, t], *w, cache)
                    close(out, want[:, t])
                    self.assertEqual(cache[0].shape, (batch, heads, t + 1, d))
                    self.assertEqual(cache[1].shape, (batch, heads, t + 1, e))

    def test_old_cache_can_be_used_twice(self):
        _, cache = attention_step([[1.0, 0.0]], TWO_IN, TWO_IN, TWO_IN, TWO_OUT)
        saved = cache[0].copy(), cache[1].copy()
        a, _ = attention_step([[0.0, 1.0]], TWO_IN, TWO_IN, TWO_IN, TWO_OUT, cache)
        attention_step([[5.0, 5.0]], TWO_IN, TWO_IN, TWO_IN, TWO_OUT, cache)
        b, _ = attention_step([[0.0, 1.0]], TWO_IN, TWO_IN, TWO_IN, TWO_OUT, cache)
        close(a, b)
        close(cache[0], saved[0])
        close(cache[1], saved[1])

    def test_bad_input_raises(self):
        w = (TWO_IN, TWO_IN, TWO_IN, TWO_OUT)
        ok = np.ones((1, 2, 3, 1))
        attention_step([[1.0, 0.0]], *w, (ok, ok))
        for token in ([1.0, 0.0], [[1.0]], [[[1.0, 0.0]]], np.ones((0, 2))):
            with self.subTest(token=np.shape(token)), self.assertRaises(ValueError):
                attention_step(token, *w)
        for cache in ((ok,), (ok, np.ones((1, 2, 2, 1))), (np.ones((1, 2, 3, 2)), ok),
                      (np.ones((2, 2, 3, 1)),) * 2, (np.ones((1, 1, 3, 1)),) * 2,
                      (np.ones((1, 2, 0, 1)),) * 2):
            with self.subTest(cache=[c.shape for c in cache]), self.assertRaises(ValueError):
                attention_step([[1.0, 0.0]], *w, cache)


class Backward(unittest.TestCase):
    def test_example(self):
        got = attention_backward([[0.0]], [[1.0], [-1.0]], [[0.0], [4.0]], [[1.0]])
        for actual, expected in zip(got, ([[-2.0]], [[0.0], [0.0]], [[0.5], [0.5]])):
            close(actual, expected)

    def test_random_against_finite_differences(self):
        rng = np.random.default_rng(13)
        step = 1e-5
        for trial in range(25):
            lq, lk, d, e = (int(n) for n in rng.integers(1, 5, size=4))
            arrays = [rng.normal(size=s) for s in ((lq, d), (lk, d), (lk, e))]
            grad_output = rng.normal(size=(lq, e))
            mask = rng.random((lq, lk)) < 0.6 if trial % 2 else None
            got = attention_backward(*arrays, grad_output, mask)
            for slot in range(3):
                want = np.zeros_like(arrays[slot])
                for index in np.ndindex(want.shape):
                    losses = []
                    for sign in (1, -1):
                        moved = [a.copy() for a in arrays]
                        moved[slot][index] += sign * step
                        losses.append((loop_attention(*moved, mask)[0] * grad_output).sum())
                    want[index] = (losses[0] - losses[1]) / (2 * step)
                with self.subTest(trial=trial, slot=slot):
                    close(got[slot], want, rtol=1e-6, atol=1e-8)

    def test_leading_axes(self):
        rng = np.random.default_rng(14)
        q, k, v = (rng.normal(size=(2, n, 3)) for n in (4, 5, 5))
        grad_output = rng.normal(size=(2, 4, 3))
        got = attention_backward(q, k, v, grad_output)
        for b in range(2):
            for actual, expected in zip(got, attention_backward(q[b], k[b], v[b], grad_output[b])):
                close(actual[b], expected)

    def test_blocked_key_and_empty_row_get_zero_gradient(self):
        mask = np.array([[True, False], [False, False]])
        grads = attention_backward(np.ones((2, 1)), [[1.0], [2.0]], [[3.0], [4.0]],
                                   np.ones((2, 1)), mask)
        close(grads[0], [[0.0], [0.0]])
        close(grads[1], [[0.0], [0.0]])
        close(grads[2], [[1.0], [0.0]])

    def test_bad_gradient_shape_raises(self):
        good = np.ones((2, 3))
        for shape in ((2, 1), (1, 3), (3,), (1, 2, 3)):
            with self.subTest(shape=shape), self.assertRaises(ValueError):
                attention_backward(good, good, good, np.ones(shape))


class SoftmaxFree(unittest.TestCase):
    def test_example(self):
        # phi(0) = 1, phi(2) = 3 and phi(-ln 3) = 1/3.
        q, k, v = [[0.0], [5.0]], [[0.0], [2.0]], [[4.0], [8.0]]
        close(softmax_free_attention(q, k, v), [[7.0], [7.0]])
        close(softmax_free_attention(q, k, v, causal=True), [[4.0], [7.0]])
        close(softmax_free_attention([[0.0]], [[0.0], [-LN3]], v), [[5.0]])

    def test_random_against_pairwise_weights(self):
        rng = np.random.default_rng(10)
        for trial in range(60):
            lq, lk, d, e = (int(n) for n in rng.integers(1, 8, size=4))
            causal = bool(trial % 2)
            lk = lq if causal else lk
            q, k = rng.normal(size=(2, lq, d)) * 2, rng.normal(size=(2, lk, d)) * 2
            v = rng.normal(size=(2, lk, e))
            got = softmax_free_attention(q, k, v, causal)
            with self.subTest(trial=trial):
                for b in range(2):
                    close(got[b], loop_softmax_free(q[b], k[b], v[b], causal))

    def test_memory_stays_far_below_a_pairwise_array(self):
        rng = np.random.default_rng(11)
        n = 1500  # All pairwise weights together would need 18 MB.
        q, k, v = (rng.normal(size=(n, 8)) for _ in range(3))
        for causal in (False, True):
            with self.subTest(causal=causal):
                self.assertLess(peak_bytes(lambda: softmax_free_attention(q, k, v, causal)),
                                3_000_000)

    def test_bad_input_raises(self):
        with self.assertRaises(ValueError):
            softmax_free_attention(np.ones((2, 1)), np.ones((3, 1)), np.ones((3, 1)), causal=True)
        for causal in (False, True):
            with self.subTest(causal=causal), self.assertRaises(ValueError):
                softmax_free_attention([[1e200]], [[1e200]], [[1.0]], causal)
        with self.assertRaises(ValueError):
            softmax_free_attention([[-2000.0]], [[0.0]], [[1.0]])
        with self.assertRaises(ValueError):
            softmax_free_attention(np.ones((2, 1)), np.ones((2, 2)), np.ones((2, 1)))


class SmallEinsum(unittest.TestCase):
    def test_examples(self):
        a = [[1.0, 2.0], [3.0, 4.0]]
        close(small_einsum("ij,jk->ik", a, [[5.0], [6.0]]), [[17.0], [39.0]])
        close(small_einsum("ij->ji", a), [[1.0, 3.0], [2.0, 4.0]])
        close(small_einsum("ii->i", a), [1.0, 4.0])
        close(small_einsum("ij->", a), 10.0)
        close(small_einsum("i,j->ij", [1.0, 2.0], [3.0, 4.0]), [[3.0, 4.0], [6.0, 8.0]])

    def test_spaces_capitals_and_scalars(self):
        close(small_einsum(" iI , I -> i ", [[1, 2], [3, 4]], [1, 10]), [21.0, 43.0])
        close(small_einsum(",i->i", 2.0, [1.0, 3.0]), [2.0, 6.0])

    def test_random_against_numpy(self):
        rng = np.random.default_rng(15)
        letters = "abcXY"
        for trial in range(120):
            sizes = {c: int(rng.integers(1, 4)) for c in letters}
            terms = ["".join(rng.choice(list(letters), size=int(rng.integers(0, 4))))
                     for _ in range(int(rng.integers(1, 4)))]
            used = sorted(set("".join(terms)))
            out = "".join(rng.permutation(used)[:int(rng.integers(0, len(used) + 1))])
            arrays = [rng.normal(size=[sizes[c] for c in term]) for term in terms]
            equation = ",".join(terms) + "->" + out
            with self.subTest(equation=equation):
                close(small_einsum(equation, *arrays), np.einsum(equation, *arrays))

    def test_score_contraction_against_loops(self):
        rng = np.random.default_rng(16)
        q, k = rng.normal(size=(2, 3, 4)), rng.normal(size=(2, 5, 4))
        want = np.zeros((2, 3, 5))
        for b in range(2):
            for i in range(3):
                for j in range(5):
                    want[b, i, j] = math.fsum(q[b, i, c] * k[b, j, c] for c in range(4))
        close(small_einsum("bqd,bkd->bqk", q, k), want)

    def test_bad_input_raises(self):
        two = np.ones((2, 2))
        cases = {
            "no arrow": ("ij,jk", two, two),
            "two arrows": ("ij->->i", two),
            "operand count": ("ij,jk->ik", two),
            "axis count": ("i->i", two),
            "size conflict": ("ij,jk->ik", two, np.ones((3, 2))),
            "size 1 must not broadcast": ("ij,jk->ik", two, np.ones((1, 2))),
            "repeated label with two sizes": ("ii->i", np.ones((2, 3))),
            "repeated output label": ("ij->ii", two),
            "unknown output label": ("ij->ik", two),
            "ellipsis": ("...j->...", two),
            "digit": ("1j->j", two),
            "non-ASCII letter": ("\u03b1j->j", two),
            "not a string": (5, two),
            "empty axis": ("ij->i", np.ones((2, 0))),
            "nan": ("ij->i", two * np.nan),
            "overflow": ("i,i->", [1e200], [1e200]),
        }
        for name, call in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                small_einsum(*call)


if __name__ == "__main__":
    unittest.main()
