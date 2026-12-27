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
    attention_step,
    multi_head_attention,
    small_einsum,
    softmax_free_attention,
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
