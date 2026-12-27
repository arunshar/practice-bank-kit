"""Tests for m026. Run with: practicebank test m026 --target solution"""

from __future__ import annotations

import math
import tracemalloc
import unittest

import numpy as np

from solution import attention, attention_bounded, multi_head_attention, softmax_free_attention

LN3 = math.log(3.0)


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


def loop_multi_head(x, w_q, w_k, w_v, w_o, heads, mask=None, context=None):
    """Brute force: slice out each head by hand and call the scalar loops."""
    context = x if context is None else context
    d = x.shape[2] // heads
    result = np.zeros_like(x)
    for b in range(x.shape[0]):
        q, k, v = x[b] @ w_q, context[b] @ w_k, context[b] @ w_v
        row_mask = mask if mask is None or mask.ndim == 2 else mask[b]
        parts = [loop_attention(q[:, h * d:(h + 1) * d], k[:, h * d:(h + 1) * d],
                                v[:, h * d:(h + 1) * d], row_mask)[0] for h in range(heads)]
        result[b] = np.concatenate(parts, axis=1) @ w_o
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


def peak_bytes(call):
    tracemalloc.start()
    try:
        call()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


class AttentionExamples(unittest.TestCase):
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

    def test_two_heads_example(self):
        eye = np.eye(2)
        x = np.array([[[1.0, 0.0], [0.0, 1.0]]])
        high = math.e / (math.e + 1)
        close(multi_head_attention(x, eye, eye, eye, eye, 2), [[[high, 0.5], [0.5, high]]])

    def test_one_head_example(self):
        eye = np.eye(2)
        x = np.array([[[1.0, 0.0], [0.0, 1.0]]])
        g = math.exp(1 / math.sqrt(2))
        p = g / (g + 1)
        close(multi_head_attention(x, eye, eye, eye, eye, 1), [[[p, 1 - p], [1 - p, p]]])


class AttentionEdges(unittest.TestCase):
    def test_large_scores_do_not_overflow(self):
        out, weights = attention([[1000.0]], [[1000.0], [999.0], [-1000.0]], [[1.0], [2.0], [3.0]])
        close(weights, [[1.0, 0.0, 0.0]])
        close(out, [[1.0]])

    def test_large_negative_scores_do_not_vanish(self):
        out, weights = attention([[1000.0]], [[-1000.0], [-1000.0]], [[1.0], [3.0]])
        close(weights, [[0.5, 0.5]])
        close(out, [[2.0]])

    def test_weights_sum_to_one_over_keys(self):
        rng = np.random.default_rng(0)
        q, k, v = rng.normal(size=(5, 4)), rng.normal(size=(3, 4)), rng.normal(size=(3, 2))
        out, weights = attention(q, k, v)
        self.assertEqual(out.shape, (5, 2))
        self.assertEqual(weights.shape, (5, 3))
        close(weights.sum(axis=1), np.ones(5))

    def test_row_with_no_allowed_key_is_zero(self):
        mask = np.array([[False, False], [False, True]])
        out, weights = attention(np.ones((2, 1)), np.ones((2, 1)), [[7.0], [9.0]], mask)
        close(weights, [[0.0, 0.0], [0.0, 1.0]])
        close(out, [[0.0], [9.0]])

    def test_blocked_key_has_no_influence(self):
        mask = np.array([[True, False]])
        out, _ = attention([[1.0]], [[1.0], [900.0]], [[2.0], [1e300]], mask)
        close(out, [[2.0]])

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
            lq, lk, d, dv = (int(n) for n in rng.integers(1, 8, size=4))
            q, k = rng.normal(size=(lq, d)) * 20, rng.normal(size=(lk, d)) * 20
            v = rng.normal(size=(lk, dv))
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
            "k and v lengths differ": (good, good, np.ones((3, 3))),
            "leading axes differ": (np.ones((1, 2, 3)), good, good),
            "vector input": (np.ones(3), good, good),
            "no keys": (good, np.ones((0, 3)), np.ones((0, 3))),
            "nan": (good * np.nan, good, good),
            "infinity": (good, good, good * np.inf),
            "score overflow": (good * 1e200, good * 1e200, good),
        }
        for name, (q, k, v) in cases.items():
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    attention(q, k, v)

    def test_complex_input_raises(self):
        for slot in range(3):
            arrays = [np.ones((1, 1)) for _ in range(3)]
            arrays[slot] = np.array([[1 + 2j]])
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                attention(*arrays)

    def test_bad_mask_raises(self):
        good = np.ones((2, 3))
        for mask in (np.ones((2, 2)), np.ones((2, 2), dtype=int), np.ones((3, 2), dtype=bool)):
            with self.subTest(dtype=mask.dtype, shape=mask.shape):
                with self.assertRaises(ValueError):
                    attention(good, good, good, mask)


class MultiHead(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(26)

    def weights(self, width):
        return [self.rng.normal(size=(width, width)) for _ in range(4)]

    def test_single_token_is_value_then_output_projection(self):
        x = self.rng.normal(size=(2, 1, 6))
        w_q, w_k, w_v, w_o = self.weights(6)
        close(multi_head_attention(x, w_q, w_k, w_v, w_o, 3), x @ w_v @ w_o)

    def test_identical_tokens_give_identical_rows(self):
        token = self.rng.normal(size=(1, 1, 4))
        w_q, w_k, w_v, w_o = self.weights(4)
        got = multi_head_attention(np.repeat(token, 5, axis=1), w_q, w_k, w_v, w_o, 2)
        close(got, np.repeat(token @ w_v @ w_o, 5, axis=1))

    def test_batches_do_not_mix(self):
        x = self.rng.normal(size=(3, 4, 6))
        w = self.weights(6)
        full = multi_head_attention(x, *w, 2)
        for b in range(3):
            close(full[b:b + 1], multi_head_attention(x[b:b + 1], *w, 2))

    def test_causal_mask_hides_the_future(self):
        x = self.rng.normal(size=(1, 5, 4))
        w = self.weights(4)
        mask = np.tri(5, dtype=bool)
        before = multi_head_attention(x, *w, 2, mask)
        changed = x.copy()
        changed[0, 3:] += 10.0
        after = multi_head_attention(changed, *w, 2, mask)
        close(after[:, :3], before[:, :3])
        self.assertGreater(np.abs(after[:, 3:] - before[:, 3:]).max(), 1e-3)

    def test_batch_mask_is_not_read_as_a_head_mask(self):
        # B equals H here, so a wrong axis would broadcast without an error.
        x = self.rng.normal(size=(2, 3, 4))
        w = self.weights(4)
        mask = np.ones((2, 3, 3), dtype=bool)
        mask[1, :, 2] = False
        close(multi_head_attention(x, *w, 2, mask), loop_multi_head(x, *w, 2, mask))

    def test_random_against_per_head_loop(self):
        for trial in range(60):
            heads = int(self.rng.integers(1, 5))
            width = heads * int(self.rng.integers(1, 4))
            batch, length, other = (int(n) for n in self.rng.integers(1, 6, size=3))
            x = self.rng.normal(size=(batch, length, width))
            context = self.rng.normal(size=(batch, other, width)) if trial % 2 else None
            keys = other if trial % 2 else length
            mask = [None, self.rng.random((length, keys)) < 0.6,
                    self.rng.random((batch, length, keys)) < 0.6][trial % 3]
            w = self.weights(width)
            with self.subTest(trial=trial):
                close(multi_head_attention(x, *w, heads, mask, context),
                      loop_multi_head(x, *w, heads, mask, context))

    def test_overflow_raises(self):
        one = np.eye(1)
        x = np.full((1, 1, 1), 1e200)
        with self.assertRaises(ValueError):  # in the output projection
            multi_head_attention(x, one * 1e-200, one * 1e-200, one, one * 1e200, 1)
        with self.assertRaises(ValueError):  # in the value projection
            multi_head_attention(x, one * 1e-200, one * 1e-200, one * 1e200, one, 1)

    def test_bad_input_raises(self):
        x, eye = np.ones((1, 2, 4)), np.eye(4)
        for heads in (0, -1, -2, 3, 8, 2.0, True):
            with self.subTest(heads=heads), self.assertRaises(ValueError):
                multi_head_attention(x, eye, eye, eye, eye, heads)
        for bad_x in (np.ones((2, 4)), np.ones((1, 0, 4)), np.ones((1, 1, 2, 4))):
            with self.subTest(shape=bad_x.shape), self.assertRaises(ValueError):
                multi_head_attention(bad_x, eye, eye, eye, eye, 2)
        for slot in range(4):
            w = [eye] * 4
            w[slot] = np.ones((4, 2))
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                multi_head_attention(x, *w, 2)
        for context in (np.ones((2, 2, 4)), np.ones((1, 2, 6))):
            with self.subTest(context=context.shape), self.assertRaises(ValueError):
                multi_head_attention(x, eye, eye, eye, eye, 2, None, context)
        for mask in (np.ones(2, dtype=bool), np.ones((1, 1, 2, 2), dtype=bool), np.ones((2, 2))):
            with self.subTest(mask=mask.shape), self.assertRaises(ValueError):
                multi_head_attention(x, eye, eye, eye, eye, 2, mask)


class BoundedMemory(unittest.TestCase):
    def test_example(self):
        q, k = [[2.0, 0, 0, 0]], [[0.0, 0, 0, 0], [LN3, 0, 0, 0]]
        close(attention_bounded(q, k, [[0.0], [4.0]], 1, 1), [[3.0]])

    def test_largest_score_may_come_first_or_last(self):
        for keys in ([[1000.0], [0.0], [999.0]], [[-1000.0], [999.0], [1000.0]]):
            v = [[1.0], [2.0], [4.0]]
            want, _ = loop_attention([[1.0]], keys, v)
            close(attention_bounded([[1.0]], keys, v, 1, 1), want)

    def test_huge_values_do_not_overflow(self):
        # The average is 1e308, but the sum of the four values is not a finite float.
        q, k, v = np.zeros((1, 1)), np.zeros((4, 1)), np.full((4, 1), 1e308)
        for cols in (1, 2, 3, 4):
            with self.subTest(cols=cols):
                close(attention_bounded(q, k, v, 1, cols), attention(q, k, v)[0])

    def test_first_tiles_may_be_fully_blocked(self):
        mask = np.array([[False, False, True, False, True]])
        q, k = np.ones((1, 1)), np.array([[900.0], [5.0], [-800.0], [3.0], [-800.0]])
        v = np.array([[1e9], [1e9], [2.0], [1e9], [6.0]])
        for cols in range(1, 7):
            with self.subTest(cols=cols):
                close(attention_bounded(q, k, v, 1, cols, mask), [[4.0]])

    def test_random_against_loops(self):
        rng = np.random.default_rng(7)
        for trial in range(80):
            lq, lk, d, dv = (int(n) for n in rng.integers(1, 8, size=4))
            q, k = rng.normal(size=(lq, d)) * 20, rng.normal(size=(lk, d)) * 20
            v = rng.normal(size=(lk, dv))
            mask = rng.random((lq, lk)) < 0.5 if trial % 2 else None
            rows, cols = (int(n) for n in rng.integers(1, 10, size=2))
            want, _ = loop_attention(q, k, v, mask)
            with self.subTest(trial=trial):
                close(attention_bounded(q, k, v, rows, cols, mask), want)

    def test_leading_axes_and_broadcast_mask(self):
        rng = np.random.default_rng(8)
        q, k, v = (rng.normal(size=(2, 3, 5, 4)) for _ in range(3))
        mask = np.tri(5, dtype=bool)
        got = attention_bounded(q, k, v, 2, 3, mask)
        for a in range(2):
            for b in range(3):
                close(got[a, b], loop_attention(q[a, b], k[a, b], v[a, b], mask)[0])

    def test_memory_stays_far_below_the_full_score_array(self):
        rng = np.random.default_rng(9)
        n = 1500  # All scores together would need 18 MB.
        q, k, v = (rng.normal(size=(n, 8)) for _ in range(3))
        self.assertLess(peak_bytes(lambda: attention_bounded(q, k, v, 64, 64)), 3_000_000)

    def test_row_with_no_allowed_key_is_zero(self):
        mask = np.array([[False, False, False], [False, False, True]])
        got = attention_bounded(np.ones((2, 1)), np.ones((3, 1)), [[7.0], [8.0], [9.0]], 2, 1, mask)
        close(got, [[0.0], [9.0]])

    def test_bad_input_raises(self):
        good = np.ones((2, 3))
        bad_calls = (
            (np.ones((2, 4)), good, good, 1, 1),
            (good, good, np.ones((3, 3)), 1, 1),
            (good * np.nan, good, good, 1, 1),
            (good * 1e200, good * 1e200, good, 1, 1),
            (good, good, good, 1, 1, np.ones((2, 2), dtype=int)),
            (good, good, good, 1, 1, np.ones((3, 2), dtype=bool)),
        )
        for index, call in enumerate(bad_calls):
            with self.subTest(index=index), self.assertRaises(ValueError):
                attention_bounded(*call)

    def test_bad_block_sizes_raise(self):
        good = np.ones((2, 2))
        for bad in (0, -1, 1.5, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    attention_bounded(good, good, good, bad, 1)
                with self.assertRaises(ValueError):
                    attention_bounded(good, good, good, 1, bad)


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
            lq, lk, d, dv = (int(n) for n in rng.integers(1, 8, size=4))
            causal = bool(trial % 2)
            lk = lq if causal else lk
            q, k = rng.normal(size=(2, lq, d)) * 2, rng.normal(size=(2, lk, d)) * 2
            v = rng.normal(size=(2, lk, dv))
            got = softmax_free_attention(q, k, v, causal)
            with self.subTest(trial=trial):
                for b in range(2):
                    close(got[b], loop_softmax_free(q[b], k[b], v[b], causal))

    def test_differs_from_softmax(self):
        q, k, v = [[2.0]], [[0.0], [2.0]], [[0.0], [1.0]]
        close(softmax_free_attention(q, k, v), [[0.75]])
        close(attention(q, k, v)[0], [[1 / (1 + math.exp(-4))]])

    def test_memory_stays_far_below_a_pairwise_array(self):
        rng = np.random.default_rng(11)
        n = 1500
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


if __name__ == "__main__":
    unittest.main()
