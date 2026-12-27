import math
import random
import unittest
from decimal import Decimal, localcontext

from solution import (
    attention,
    causal_mask,
    log_softmax,
    sigmoid,
    sigmoid_derivative,
    softmax,
    softmax_jacobian,
    softmax_with_temperature,
)

INF = math.inf
NAN = math.nan


def slow_sigmoid(x):
    """The textbook formula in 60-digit decimal arithmetic."""
    with localcontext() as ctx:
        ctx.prec = 60
        return float(1 / (1 + (-Decimal(x)).exp()))


def slow_softmax(values, temperature=1.0):
    with localcontext() as ctx:
        ctx.prec = 60
        exps = [(Decimal(v) / Decimal(temperature)).exp() for v in values]
        return [float(e / sum(exps)) for e in exps]


def slow_log_softmax(values):
    with localcontext() as ctx:
        ctx.prec = 60
        exps = [Decimal(v).exp() for v in values]
        return [float((e / sum(exps)).ln()) for e in exps]


def slow_attention(queries, keys, values, mask):
    """Direct formula in decimal arithmetic, one output cell at a time."""
    outputs, weights = [], []
    with localcontext() as ctx:
        ctx.prec = 60
        root = Decimal(len(keys[0])).sqrt()
        for i, q in enumerate(queries):
            exps = []
            for j, k in enumerate(keys):
                if mask is not None and not mask[i][j]:
                    exps.append(Decimal(0))
                    continue
                dot = Decimal(0)
                for a in range(len(q)):
                    dot += Decimal(q[a]) * Decimal(k[a])
                exps.append((dot / root).exp())
            total = sum(exps)
            row = [e / total if total else Decimal(0) for e in exps]
            weights.append([float(w) for w in row])
            outputs.append([
                float(sum(row[j] * Decimal(values[j][c]) for j in range(len(keys))))
                for c in range(len(values[0]))
            ])
    return outputs, weights


class Base(unittest.TestCase):
    def close(self, got, want, rel=1e-10, abs_tol=1e-12):
        self.assertTrue(
            math.isclose(got, want, rel_tol=rel, abs_tol=abs_tol), f"{got} != {want}"
        )

    def close_vec(self, got, want, **kw):
        self.assertEqual(len(got), len(want))
        for g, w in zip(got, want):
            self.close(g, w, **kw)

    def close_mat(self, got, want, **kw):
        self.assertEqual(len(got), len(want))
        for g, w in zip(got, want):
            self.close_vec(g, w, **kw)


class SigmoidTests(Base):
    def test_example_1(self):
        self.assertEqual(sigmoid(0), 0.5)
        self.close(sigmoid(2), 0.8807970779778823)
        self.close(sigmoid(-2), 0.11920292202211755)

    def test_large_inputs(self):
        self.assertEqual(sigmoid(1000), 1.0)
        self.assertEqual(sigmoid(-1000), 0.0)
        self.assertEqual(sigmoid(1e308), 1.0)
        self.assertEqual(sigmoid(-1e308), 0.0)
        self.assertEqual(sigmoid(INF), 1.0)
        self.assertEqual(sigmoid(-INF), 0.0)

    def test_small_result_keeps_its_digits(self):
        self.close(sigmoid(-50), slow_sigmoid(-50), abs_tol=0.0)
        self.close(sigmoid(-700), slow_sigmoid(-700), abs_tol=0.0)

    def test_nan(self):
        with self.assertRaises(ValueError):
            sigmoid(NAN)

    def test_random(self):
        rng = random.Random(1)
        for _ in range(500):
            x = rng.uniform(-700, 700) if rng.random() < 0.5 else rng.uniform(-5, 5)
            self.close(sigmoid(x), slow_sigmoid(x), abs_tol=0.0)

    def test_derivative(self):
        self.assertEqual(sigmoid_derivative(0), 0.25)
        for x in (-3.0, -0.5, 0.7, 4.0):
            h = 1e-5
            self.close(
                sigmoid_derivative(x),
                (sigmoid(x + h) - sigmoid(x - h)) / (2 * h),
                rel=1e-6,
            )

    def test_derivative_far_from_zero(self):
        self.close(sigmoid_derivative(50), math.exp(-50), abs_tol=0.0)
        self.close(sigmoid_derivative(-50), math.exp(-50), abs_tol=0.0)
        self.assertEqual(sigmoid_derivative(INF), 0.0)
        self.assertEqual(sigmoid_derivative(-INF), 0.0)
        with self.assertRaises(ValueError):
            sigmoid_derivative(NAN)


class SoftmaxTests(Base):
    def test_example_2(self):
        self.close_vec(
            softmax([1, 2, 3]),
            [0.09003057317038046, 0.24472847105479764, 0.6652409557748218],
        )

    def test_example_3(self):
        self.assertEqual(softmax([1000, 1000]), [0.5, 0.5])

    def test_one_value(self):
        for v in (0, -5000.0, 5000.0):
            self.assertEqual(softmax([v]), [1.0])

    def test_extreme_values(self):
        self.assertEqual(softmax([1e308, -1e308]), [1.0, 0.0])
        self.assertEqual(softmax([-1000, -1000, -1000, -1000]), [0.25] * 4)

    def test_ties_get_equal_output(self):
        p = softmax([0.3, 1.7, 0.3, 1.7])
        self.assertEqual(p[0], p[2])
        self.assertEqual(p[1], p[3])

    def test_negative_infinity_gets_zero(self):
        self.assertEqual(softmax([-INF, 3, 3]), [0.0, 0.5, 0.5])

    def test_errors(self):
        for bad in ([], [NAN, 1.0], [1.0, NAN], [INF, 1.0], [-INF, -INF]):
            for f in (softmax, log_softmax, softmax_jacobian):
                with self.subTest(f=f.__name__, bad=bad), self.assertRaises(ValueError):
                    f(bad)
            with self.assertRaises(ValueError):
                softmax_with_temperature(bad, 2.0)

    def test_input_is_not_changed(self):
        values = [3.0, 1.0]
        softmax(values)
        self.assertEqual(values, [3.0, 1.0])

    def test_random(self):
        rng = random.Random(2)
        for _ in range(200):
            spread = rng.choice([1, 10, 2000])
            v = [rng.uniform(-spread, spread) for _ in range(rng.randint(1, 8))]
            p = softmax(v)
            self.close_vec(p, slow_softmax(v))
            self.close(sum(p), 1.0)
            # Adding one constant to every value leaves the answer unchanged.
            self.close_vec(softmax([a + 7.5 for a in v]), p, rel=1e-9)

    def test_temperature(self):
        self.close_vec(softmax_with_temperature([1, 2, 3], 1.0), softmax([1, 2, 3]))
        rng = random.Random(3)
        for _ in range(100):
            v = [rng.uniform(-5, 5) for _ in range(rng.randint(1, 6))]
            t = rng.uniform(0.1, 10)
            self.close_vec(softmax_with_temperature(v, t), slow_softmax(v, t))

    def test_temperature_extremes(self):
        self.assertEqual(softmax_with_temperature([1, 2, 2], 1e-300), [0.0, 0.5, 0.5])
        # Dividing these before the shift would give inf - inf.
        self.assertEqual(softmax_with_temperature([1e10, 2e10], 1e-300), [0.0, 1.0])
        self.close_vec(softmax_with_temperature([1, 2], 1e300), [0.5, 0.5])
        for t in (0, -1.0, INF, NAN):
            with self.subTest(t=t), self.assertRaises(ValueError):
                softmax_with_temperature([1.0, 2.0], t)

    def test_log_softmax(self):
        self.close_vec(log_softmax([0, -2000]), [0.0, -2000.0])
        self.assertEqual(log_softmax([-INF, 5]), [-INF, 0.0])
        rng = random.Random(4)
        for _ in range(100):
            v = [rng.uniform(-900, 900) for _ in range(rng.randint(1, 6))]
            self.close_vec(log_softmax(v), slow_log_softmax(v))

    def test_jacobian(self):
        v = [0.2, -1.0, 1.5]
        jac = softmax_jacobian(v)
        h = 1e-5
        for j in range(3):
            up = [a + h * (k == j) for k, a in enumerate(v)]
            down = [a - h * (k == j) for k, a in enumerate(v)]
            for i in range(3):
                slope = (softmax(up)[i] - softmax(down)[i]) / (2 * h)
                self.close(jac[i][j], slope, rel=1e-6, abs_tol=1e-9)
        for row in jac:
            self.close(sum(row), 0.0)


class AttentionTests(Base):
    Q = [[1, 0]]
    K = [[1, 0], [0, 1]]
    V = [[10, 0], [0, 10]]

    def test_example_4(self):
        out, w = attention(self.Q, self.K, self.V)
        self.close_mat(w, [[0.6697615493266569, 0.3302384506733431]])
        self.close_mat(out, [[6.697615493266569, 3.302384506733431]])

    def test_example_5(self):
        x = [[1, 0], [0, 1]]
        out, w = attention(x, x, self.V, causal_mask(2))
        self.close_mat(w, [[1, 0], [0.3302384506733431, 0.6697615493266569]])
        self.close_mat(out, [[10, 0], [3.302384506733431, 6.697615493266569]])
        self.assertEqual(w[0][1], 0.0)

    def test_width_one_and_equal_scores(self):
        out, w = attention([[0]], [[5], [-5]], [[1, 2, 3], [3, 4, 5]])
        self.assertEqual(w, [[0.5, 0.5]])
        self.assertEqual(out, [[2.0, 3.0, 4.0]])

    def test_fully_hidden_query(self):
        out, w = attention([[1, 0], [1, 0]], self.K, self.V,
                           [[False, False], [False, True]])
        self.assertEqual(w, [[0.0, 0.0], [0.0, 1.0]])
        self.assertEqual(out, [[0.0, 0.0], [0.0, 10.0]])

    def test_large_scores(self):
        _, w = attention([[1e4]], [[1e4], [-1e4]], [[1], [2]])
        self.assertEqual(w, [[1.0, 0.0]])

    def test_score_overflow(self):
        for sign in (1, -1):
            with self.assertRaises(ValueError):
                attention([[1e200]], [[sign * 1e200], [0]], [[1], [2]])
        # The same pair is harmless when the mask hides it.
        out, _ = attention([[1e200]], [[1e200], [0]], [[1], [2]], [[False, True]])
        self.assertEqual(out, [[2.0]])

    def test_score_overflow_from_integers(self):
        # Python ints do not overflow, so the product needs its own check.
        big = 10**200
        with self.assertRaises(ValueError):
            attention([[big]], [[big], [0]], [[1], [2]])
        out, _ = attention([[big]], [[big], [0]], [[1], [2]], [[False, True]])
        self.assertEqual(out, [[2.0]])

    def test_overflow_that_would_cancel(self):
        with self.assertRaises(ValueError):
            attention([[1e200, 1e200]], [[1e200, -1e200]], [[1]])

    def test_hidden_top_score_does_not_flatten_the_rest(self):
        # The hidden score is far above the others. A shift by it would lose them.
        out, w = attention([[1.0]], [[5000.0], [1.0], [1.0]], [[7], [2], [4]],
                           [[False, True, True]])
        self.assertEqual(w, [[0.0, 0.5, 0.5]])
        self.assertEqual(out, [[3.0]])

    def test_duplicate_keys_share_the_weight(self):
        _, w = attention([[2.0, 0.0]], [[1, 0], [1, 0], [1, 0]], [[1], [2], [3]])
        self.close_vec(w[0], [1 / 3] * 3)

    def test_hidden_row_cannot_leak(self):
        x = [[1, 2], [3, -1], [0, 1]]
        y = [[1, 2], [3, -1], [9, 9]]
        a, _ = attention(x, x, x, causal_mask(3))
        b, _ = attention(y, y, y, causal_mask(3))
        self.assertEqual(a[:2], b[:2])

    def test_shape_errors(self):
        q, k, v = self.Q, self.K, self.V
        bad = [
            ([], k, v, None),
            ([[]], [[]], [[1]], None),
            (q, [], [], None),
            (q, k, [[], []], None),
            (q, k, [[1, 2]], None),
            (q, k, [[1], [2], [3]], None),
            ([[1]], k, v, None),
            ([[1, 2, 3]], k, v, None),
            ([[1, 0], [1]], k, v, None),
            (q, [[1, 0], [1]], v, None),
            (q, k, [[1, 0], [1]], None),
            ([[NAN, 0]], k, v, None),
            (q, [[INF, 0], [0, 1]], v, None),
            (q, k, [[-INF, 0], [0, 1]], None),
            (q, k, v, []),
            (q, k, v, [[True]]),
            (q, k, v, [[True, True], [True, True]]),
            (q, k, v, [[True, True, True]]),
            (q, k, v, [[1, 0]]),
            (q, k, v, [[0.0, -INF]]),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                attention(*args)

    def test_causal_mask(self):
        self.assertEqual(causal_mask(1), [[True]])
        self.assertEqual(
            causal_mask(3),
            [[True, False, False], [True, True, False], [True, True, True]],
        )
        for n in (0, -1):
            with self.assertRaises(ValueError):
                causal_mask(n)

    def test_random(self):
        rng = random.Random(5)

        def mat(rows, cols, spread):
            return [[rng.uniform(-spread, spread) for _ in range(cols)]
                    for _ in range(rows)]

        for _ in range(200):
            m, n, d, c = (rng.randint(1, 5) for _ in range(4))
            spread = rng.choice([1, 30])
            q, k, v = mat(m, d, spread), mat(n, d, spread), mat(n, c, 5)
            mask = None
            if rng.random() < 0.6:
                mask = [[rng.random() < 0.6 for _ in range(n)] for _ in range(m)]
            out, w = attention(q, k, v, mask)
            want_out, want_w = slow_attention(q, k, v, mask)
            self.close_mat(w, want_w, rel=1e-9, abs_tol=1e-10)
            self.close_mat(out, want_out, rel=1e-9, abs_tol=1e-9)


if __name__ == "__main__":
    unittest.main()
