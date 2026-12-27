"""Tests for a058. Expected values are literals or come from loops in this file."""

import math
import unittest

import numpy as np

from solution import (
    KVCache,
    gqa_attention_forward,
    gqa_attention_forward_with_padding,
    gqa_layer_forward,
    gqa_step,
    mha_forward,
)

LN3 = math.log(3.0)
SHAPES = [  # (B, T, P, Hq, Hkv, D)
    (1, 1, 0, 1, 1, 1),
    (2, 3, 0, 4, 2, 3),
    (2, 3, 4, 4, 2, 3),
    (1, 5, 1, 6, 3, 2),
    (3, 2, 5, 6, 2, 4),
    (2, 4, 3, 4, 1, 2),
    (2, 4, 3, 4, 4, 2),
    (1, 1, 7, 8, 2, 5),
]


# ----------------------------------------------------- plain Python brute force
def slow_attention(q, keys, values, valid=None):
    """Attend one number at a time. keys and values already include the past."""
    q, keys, values = q.tolist(), keys.tolist(), values.tolist()
    batch, new, query_heads, dim = len(q), len(q[0]), len(q[0][0]), len(q[0][0][0])
    total, kv_heads = len(keys[0]), len(keys[0][0])
    # Write the head map as an explicit list, one block per KV head.
    owner = [kv for kv in range(kv_heads) for _ in range(query_heads // kv_heads)]
    out = np.zeros((batch, new, query_heads, dim))
    for b in range(batch):
        for t in range(new):
            for h in range(query_heads):
                seen = [
                    j
                    for j in range(total - new + t + 1)
                    if valid is None or valid[b][j]
                ]
                if not seen:
                    continue
                query = q[b][t][h]
                scores = [
                    sum(a * c for a, c in zip(query, keys[b][j][owner[h]])) / math.sqrt(dim)
                    for j in seen
                ]
                top = max(scores)
                exps = [math.exp(s - top) for s in scores]
                norm = math.fsum(exps)
                for d in range(dim):
                    out[b, t, h, d] = math.fsum(
                        e / norm * values[b][j][owner[h]][d] for e, j in zip(exps, seen)
                    )
    return out


def random_case(rng, shape):
    b, t, p, hq, hkv, d = shape
    return (
        rng.normal(size=(b, t, hq, d)),
        rng.normal(size=(b, p + t, hkv, d)),
        rng.normal(size=(b, p + t, hkv, d)),
    )


def column(numbers):
    """Values of one sequence with one head of width 1, as [1, T, 1, 1]."""
    return np.array(numbers, dtype=float).reshape(1, -1, 1, 1)


class ArrayCase(unittest.TestCase):
    def close(self, got, want, tol=1e-10):
        want = np.asarray(want, dtype=float)
        self.assertEqual(np.shape(got), want.shape)
        np.testing.assert_allclose(got, want, rtol=0, atol=tol)


class TestExamples(ArrayCase):
    def test_example_1_new_tokens_see_the_past(self):
        out, k, v = gqa_attention_forward(
            column([0, 0]), column([5, 6]), column([4, 9]), column([7]), column([2])
        )
        self.close(out, column([3, 5]))
        self.close(k, column([7, 5, 6]))
        self.close(v, column([2, 4, 9]))

    def test_example_2_head_blocks(self):
        q = np.zeros((1, 1, 4, 1))
        out, _, _ = gqa_attention_forward(q, [[[[1], [1]]]], [[[[10], [20]]]])
        self.close(out, [[[[10], [10], [20], [20]]]])

    def test_example_3_scale_and_softmax(self):
        out, _, _ = gqa_attention_forward(
            [[[[2 * LN3, 0, 0, 0]]]],
            [[[[1, 0, 0, 0]]]],
            [[[[8, 0, 0, 4]]]],
            [[[[0, 0, 0, 0]]]],
            [[[[0, 4, 0, 0]]]],
        )
        self.close(out, [[[[6, 1, 0, 3]]]])

    def test_example_4_multi_head_layer(self):
        eye = np.eye(2)
        s = math.sqrt(LN3)
        out, k, v = mha_forward([[[0, 0], [s, 0]]], eye, eye, eye, eye, 2)
        self.close(out, [[[0, 0], [0.75 * s, 0]]])
        self.close(k, [[[[0], [0]], [[s], [0]]]])
        self.close(v, [[[[0], [0]], [[s], [0]]]])


class TestForward(ArrayCase):
    def test_matches_brute_force(self):
        rng = np.random.default_rng(58)
        for shape in SHAPES * 4:
            with self.subTest(shape=shape):
                q, keys, values = random_case(rng, shape)
                p = shape[2]
                out, k, v = gqa_attention_forward(
                    q, keys[:, p:], values[:, p:], keys[:, :p], values[:, :p]
                )
                self.close(out, slow_attention(q, keys, values))
                np.testing.assert_array_equal(k, keys)
                np.testing.assert_array_equal(v, values)

    def test_random_shapes(self):
        rng = np.random.default_rng(580)
        for _ in range(60):
            b, t, p = int(rng.integers(1, 4)), int(rng.integers(1, 5)), int(rng.integers(0, 5))
            hkv, group, d = (int(n) for n in rng.integers(1, 4, size=3))
            q, keys, values = random_case(rng, (b, t, p, hkv * group, hkv, d))
            q *= 4
            out, _, _ = gqa_attention_forward(
                q, keys[:, p:], values[:, p:], keys[:, :p], values[:, :p]
            )
            self.close(out, slow_attention(q, keys, values))

    def test_any_chunking_equals_one_pass(self):
        rng = np.random.default_rng(1)
        q, keys, values = random_case(rng, (2, 7, 0, 6, 3, 4))
        whole, _, _ = gqa_attention_forward(q, keys, values)
        for cuts in ([1] * 7, [7], [3, 4], [1, 5, 1], [2, 2, 3]):
            with self.subTest(cuts=cuts):
                past_k = past_v = None
                parts, start = [], 0
                for size in cuts:
                    end = start + size
                    part, past_k, past_v = gqa_attention_forward(
                        q[:, start:end], keys[:, start:end], values[:, start:end], past_k, past_v
                    )
                    self.assertEqual(past_k.shape, (2, end, 3, 4))
                    parts.append(part)
                    start = end
                self.close(np.concatenate(parts, axis=1), whole)

    def test_empty_cache_equals_no_cache(self):
        rng = np.random.default_rng(2)
        q, keys, values = random_case(rng, (2, 3, 0, 4, 2, 3))
        empty = np.zeros((2, 0, 2, 3))
        a = gqa_attention_forward(q, keys, values)
        b = gqa_attention_forward(q, keys, values, empty, empty)
        for left, right in zip(a, b):
            self.close(left, right)

    def test_future_tokens_do_not_matter(self):
        rng = np.random.default_rng(3)
        q, keys, values = random_case(rng, (1, 4, 0, 2, 1, 3))
        before, _, _ = gqa_attention_forward(q, keys, values)
        keys[:, 2:] += 5
        values[:, 2:] -= 9
        after, _, _ = gqa_attention_forward(q, keys, values)
        self.close(after[:, :2], before[:, :2])
        self.assertGreater(np.abs(after[:, 2:] - before[:, 2:]).max(), 1e-3)

    def test_repeated_kv_heads_give_the_same_output(self):
        rng = np.random.default_rng(4)
        q, keys, values = random_case(rng, (2, 3, 0, 6, 2, 4))
        compact, k, _ = gqa_attention_forward(q, keys, values)
        full, big_k, _ = gqa_attention_forward(
            q, np.repeat(keys, 3, axis=2), np.repeat(values, 3, axis=2)
        )
        self.close(compact, full)
        self.assertEqual(big_k.size, 3 * k.size)

    def test_single_token_returns_its_value(self):
        out, _, _ = gqa_attention_forward([[[[3.0, 1.0]]]], [[[[2.0, 2.0]]]], [[[[7.0, -5.0]]]])
        self.close(out, [[[[7, -5]]]])

    def test_hidden_large_score_does_not_change_visible_weights(self):
        # The later key scores 1e6, so a peak taken before masking would turn every visible weight into 0.
        out, _, _ = gqa_attention_forward(
            column([1000, 0]), column([0, 1000]), column([5, 7]), column([0]), column([3])
        )
        self.close(out, column([4, 5]))

    def test_heads_and_batches_do_not_mix(self):
        # Every query is zero, so each output is a mean over its own batch and KV head.
        values = np.arange(12.0).reshape(2, 2, 3, 1)
        zero = np.zeros((2, 2, 6, 1))
        out, _, _ = gqa_attention_forward(zero, np.ones((2, 2, 3, 1)), values)
        self.close(out[0, 1, :, 0], [1.5, 1.5, 2.5, 2.5, 3.5, 3.5])
        self.close(out[1, 0, :, 0], [6, 6, 7, 7, 8, 8])

    def test_large_scores_stay_finite(self):
        out, _, _ = gqa_attention_forward(
            column([1000, -1000]), column([1000, 999]), column([1, 2])
        )
        # Token 1 has scores -1e6 and -999000, so key 1 takes all the weight.
        self.close(out, column([1, 2]))

    def test_inputs_are_neither_changed_nor_shared(self):
        rng = np.random.default_rng(5)
        q, keys, values = random_case(rng, (1, 2, 0, 2, 2, 2))
        saved = [a.copy() for a in (q, keys, values)]
        _, k, v = gqa_attention_forward(q, keys, values)
        _, k2, v2 = gqa_attention_forward(q, keys, values, k, v)
        k_before, v_before = k2.copy(), v2.copy()
        for array, old in zip((q, keys, values), saved):
            np.testing.assert_array_equal(array, old)
        k += 100
        v += 100
        np.testing.assert_array_equal(keys, saved[1])
        np.testing.assert_array_equal(values, saved[2])
        np.testing.assert_array_equal(k2, k_before)
        np.testing.assert_array_equal(v2, v_before)

    def test_integer_input_gives_float_output(self):
        zero = np.zeros((1, 2, 1, 1), dtype=int)
        out, k, _ = gqa_attention_forward(zero, zero, np.array([1, 2]).reshape(1, 2, 1, 1))
        self.close(out, column([1, 1.5]))
        self.assertEqual(out.dtype, np.float64)
        self.assertEqual(k.dtype, np.float64)


class TestBadInput(unittest.TestCase):
    def rejects(self, *args):
        with self.assertRaises(ValueError):
            gqa_attention_forward(*args)

    def test_shapes(self):
        def z(*shape):
            return np.zeros(shape)

        good = z(2, 3, 2, 4)
        self.rejects(z(2, 3, 3, 4), good, good)  # 3 heads over 2
        self.rejects(z(2, 3, 1, 4), good, good)  # fewer query heads than KV heads
        self.rejects(z(1, 3, 4, 4), good, good)  # batch
        self.rejects(z(2, 1, 4, 4), good, good)  # tokens
        self.rejects(z(2, 3, 4, 1), good, good)  # width
        self.rejects(z(2, 3, 4, 4), good, z(2, 3, 1, 4))  # k and v differ
        self.rejects(z(3, 4, 4), good, good)  # three axes
        self.rejects(z(2, 0, 2, 4), z(2, 0, 2, 4), z(2, 0, 2, 4))  # no new token
        self.rejects(z(2, 3, 2, 4), z(2, 3, 0, 4), z(2, 3, 0, 4))  # no KV head
        self.rejects(z(2, 3, 0, 4), good, good)  # no query head

    def test_past(self):
        new = np.zeros((2, 1, 2, 4))
        good = np.zeros((2, 5, 2, 4))
        self.rejects(new, new, new, good, None)
        self.rejects(new, new, new, None, good)
        self.rejects(new, new, new, good, good[:, :4])
        for bad in (good[:1], good[:, :, :1], good[..., :3], good[0]):
            self.rejects(new, new, new, bad, bad)

    def test_non_finite(self):
        good = np.zeros((1, 1, 1, 1))
        for value in (math.nan, math.inf, -math.inf):
            bad = np.full((1, 1, 1, 1), value)
            self.rejects(bad, good, good)
            self.rejects(good, bad, good)
            self.rejects(good, good, bad)
            self.rejects(good, good, good, bad, good)
            self.rejects(good, good, good, good, bad)

    def test_entries_that_are_not_real_numbers(self):
        good = np.zeros((1, 1, 1, 1))
        for bad in ([[[["1"]]]], [[[[None]]]], np.full((1, 1, 1, 1), 1 + 2j), [[[[1], [1, 2]]]]):
            self.rejects(bad, good, good)
            self.rejects(good, good, bad)


class TestLayers(ArrayCase):
    def weights(self, rng, width, hq, hkv, dim):
        return (
            rng.normal(size=(width, hq * dim)),
            rng.normal(size=(width, hkv * dim)),
            rng.normal(size=(width, hkv * dim)),
            rng.normal(size=(hq * dim, width)),
        )

    def slow_layer(self, x, weights, hq, hkv):
        w_q, w_k, w_v, w_o = weights
        b, t, _ = x.shape
        dim = w_q.shape[1] // hq

        def split(w, heads):
            # Head h owns columns h * dim to (h + 1) * dim.
            return np.stack([x @ w[:, h * dim : (h + 1) * dim] for h in range(heads)], axis=2)

        heads = slow_attention(split(w_q, hq), split(w_k, hkv), split(w_v, hkv))
        return sum(heads[:, :, h] @ w_o[h * dim : (h + 1) * dim] for h in range(hq))

    def test_layers_match_brute_force(self):
        rng = np.random.default_rng(6)
        for hq, hkv, dim in ((1, 1, 3), (4, 4, 2), (4, 2, 3), (6, 1, 1)):
            with self.subTest(hq=hq, hkv=hkv, dim=dim):
                w = self.weights(rng, 5, hq, hkv, dim)
                x = rng.normal(size=(2, 4, 5))
                want = self.slow_layer(x, w, hq, hkv)
                out, k, v = gqa_layer_forward(x, *w, hq, hkv)
                self.close(out, want)
                self.assertEqual(k.shape, (2, 4, hkv, dim))
                self.assertEqual(v.shape, (2, 4, hkv, dim))
                if hq == hkv:
                    self.close(mha_forward(x, *w, hq)[0], want)

    def test_token_by_token_equals_one_pass(self):
        rng = np.random.default_rng(7)
        x = rng.normal(size=(2, 5, 6))
        for hq, hkv in ((3, 3), (6, 2)):
            w = self.weights(rng, 6, hq, hkv, 2)
            whole = self.slow_layer(x, w, hq, hkv)
            k = v = None
            for t in range(5):
                if hq == hkv:
                    out, k, v = mha_forward(x[:, t : t + 1], *w, hq, k, v)
                else:
                    out, k, v = gqa_layer_forward(x[:, t : t + 1], *w, hq, hkv, k, v)
                self.close(out, whole[:, t : t + 1])

    def test_bad_layer_input(self):
        rng = np.random.default_rng(8)
        w = self.weights(rng, 4, 4, 2, 2)
        x = np.zeros((1, 2, 4))
        for hq, hkv in ((0, 2), (4, 0), (-4, 2), (4, -2), (True, 1), (4.0, 2), (3, 2), (4, 4), (4, 3)):
            with self.subTest(hq=hq, hkv=hkv), self.assertRaises(ValueError):
                gqa_layer_forward(x, *w, hq, hkv)
        with self.assertRaises(ValueError):
            gqa_layer_forward(np.zeros((1, 2, 3)), *w, 4, 2)
        with self.assertRaises(ValueError):
            gqa_layer_forward(x, w[0], w[1], w[2], w[3][:, :3], 4, 2)
        with self.assertRaises(ValueError):
            gqa_layer_forward(x, w[0], w[1], w[2][:, :2], w[3], 4, 2)
        with self.assertRaises(ValueError):
            mha_forward(x, *w, 4)


class TestPadding(ArrayCase):
    def test_example_5(self):
        zero = column([0, 0, 0])
        out, _, _ = gqa_attention_forward_with_padding(
            zero, zero, column([100, 4, 8]), [[0, 1, 1]]
        )
        self.close(out, column([0, 4, 6]))

    def test_matches_brute_force(self):
        rng = np.random.default_rng(9)
        for shape in SHAPES * 3:
            q, keys, values = random_case(rng, shape)
            p = shape[2]
            valid = rng.integers(0, 2, size=keys.shape[:2])
            out, k, v = gqa_attention_forward_with_padding(
                q, keys[:, p:], values[:, p:], valid, keys[:, :p], values[:, :p]
            )
            self.close(out, slow_attention(q, keys, values, valid.tolist()))
            np.testing.assert_array_equal(k, keys)
            np.testing.assert_array_equal(v, values)

    def test_left_padding_equals_the_short_sequence_alone(self):
        rng = np.random.default_rng(10)
        q, keys, values = random_case(rng, (2, 5, 0, 4, 2, 3))
        valid = np.array([[False, False, True, True, True], [True] * 5])
        out, _, _ = gqa_attention_forward_with_padding(q, keys, values, valid)
        alone, _, _ = gqa_attention_forward(q[:1, 2:], keys[:1, 2:], values[:1, 2:])
        plain, _, _ = gqa_attention_forward(q[1:], keys[1:], values[1:])
        self.close(out[:1, 2:], alone)
        self.close(out[1:], plain)
        self.close(out[:1, :2], np.zeros((1, 2, 4, 3)))

    def test_bad_mask(self):
        zero = column([0, 0])
        for bad in ([[1]], [[1, 1, 1]], [1, 1], [[1, 2]], [[1, -1]], [[0.5, 1]], [[math.nan, 1]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                gqa_attention_forward_with_padding(zero, zero, zero, bad)
        with self.assertRaises(ValueError):  # The mask must cover the past too.
            gqa_attention_forward_with_padding(zero, zero, zero, [[1, 1]], zero, zero)


class TestFixedCache(ArrayCase):
    def test_steps_match_one_pass_and_fill_exactly(self):
        rng = np.random.default_rng(11)
        q, keys, values = random_case(rng, (2, 6, 0, 4, 2, 3))
        want = slow_attention(q, keys, values)
        cache = KVCache(2, 6, 2, 3)
        self.assertEqual(cache.length, 0)
        self.assertEqual(cache.keys.shape, (2, 0, 2, 3))
        for start, end in ((0, 2), (2, 3), (3, 6)):
            out = gqa_step(q[:, start:end], keys[:, start:end], values[:, start:end], cache)
            self.close(out, want[:, start:end])
            self.assertEqual(cache.length, end)
        np.testing.assert_array_equal(cache.keys, keys)
        np.testing.assert_array_equal(cache.values, values)

    def test_failures_leave_the_cache_unchanged(self):
        cache = KVCache(1, 2, 2, 1)
        one = np.ones((1, 1, 2, 1))
        gqa_step(one, one, one, cache)
        two = np.ones((1, 2, 2, 1))
        bad_calls = [
            (two, two, two),  # too long
            (np.ones((1, 1, 3, 1)), one, one),  # head counts
            (np.full((1, 1, 2, 1), math.nan), one, one),
            (np.ones((1, 1, 2, 1)), np.ones((1, 1, 1, 1)), np.ones((1, 1, 1, 1))),
            (np.ones((2, 1, 2, 1)), np.ones((2, 1, 2, 1)), np.ones((2, 1, 2, 1))),
        ]
        for args in bad_calls:
            with self.assertRaises(ValueError):
                gqa_step(*args, cache)
            self.assertEqual(cache.length, 1)
            self.close(cache.keys, one)
        for k_new, v_new in ((one, two), (one[:, :0], one[:, :0]), (one[0], one[0]), (two, two)):
            with self.assertRaises(ValueError):
                cache.append(k_new, v_new)
            self.assertEqual(cache.length, 1)

    def test_views_are_read_only_and_input_is_copied(self):
        cache = KVCache(1, 3, 1, 1)
        k = column([1.0])
        cache.append(k, k)
        k += 50
        self.close(cache.keys, column([1]))
        for view in (cache.keys, cache.values):
            with self.assertRaises(ValueError):
                view[0, 0, 0, 0] = 9
        cache.append(column([2]), column([3]))
        self.close(cache.values, column([1, 3]))

    def test_bad_sizes(self):
        for args in ((0, 1, 1, 1), (1, 0, 1, 1), (1, 1, -1, 1), (1, 1, 1, 1.5), (True, 1, 1, 1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                KVCache(*args)


if __name__ == "__main__":
    unittest.main()
