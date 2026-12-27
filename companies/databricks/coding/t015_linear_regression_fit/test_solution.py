import math
import random
import unittest
from fractions import Fraction

from solution import (
    critical_learning_rate,
    fit_line,
    fit_line_early_stopping,
    fit_line_from_chunks,
    fit_line_standardized,
    fit_linear,
    mse,
    mse_gradient,
    numeric_gradient,
)

LINE_X, LINE_Y = [0, 1, 2], [1, 3, 5]


def exact_descent(xs, ys, lr, steps):
    """Reference: the training rule in exact fractions, one row at a time."""
    n, lr = len(xs), Fraction(lr)
    w = b = Fraction(0)
    losses = []
    for step in range(steps + 1):
        loss = d_w = d_b = Fraction(0)
        for x, y in zip(xs, ys):
            error = w * x + b - y
            loss += error ** 2 / n
            d_w += 2 * error * x / n
            d_b += 2 * error / n
        losses.append(float(loss))
        if step < steps:
            w, b = w - lr * d_w, b - lr * d_b
    return float(w), float(b), losses


def exact_best_line(xs, ys):
    """Reference: the least squares line, or None when all xs are equal."""
    n, sx, sy = len(xs), Fraction(sum(xs)), Fraction(sum(ys))
    below = n * sum(Fraction(x) ** 2 for x in xs) - sx ** 2
    if below == 0:
        return None
    w = (n * sum(Fraction(x) * y for x, y in zip(xs, ys)) - sx * sy) / below
    return float(w), float((sy - w * sx) / n)


def slow_descent(X, y, lr, steps):
    """Reference for several features: explicit loops over rows and columns."""
    n, d = len(X), len(X[0])
    w, b, losses = [0.0] * d, 0.0, []
    for step in range(steps + 1):
        loss, d_w, d_b = 0.0, [0.0] * d, 0.0
        for i in range(n):
            error = b - y[i]
            for j in range(d):
                error += w[j] * X[i][j]
            loss += error * error / n
            d_b += 2 * error / n
            for j in range(d):
                d_w[j] += 2 * error * X[i][j] / n
        losses.append(loss)
        if step < steps:
            w, b = [w[j] - lr * d_w[j] for j in range(d)], b - lr * d_b
    return w, b, losses


class Base(unittest.TestCase):
    def close(self, actual, expected, tol=1e-9):
        self.assertEqual(len(actual), len(expected))
        for a, e in zip(actual, expected):
            self.assertLessEqual(abs(a - e), tol * max(1.0, abs(e)), f"{actual} != {expected}")


class TestLossAndGradient(Base):
    def test_examples(self):
        self.close([mse(LINE_X, LINE_Y, 0, 0)], [35 / 3])
        self.close(mse_gradient(LINE_X, LINE_Y, 0, 0), [-26 / 3, -6])
        self.assertEqual(mse(LINE_X, LINE_Y, 2, 1), 0)
        self.assertEqual(tuple(mse_gradient(LINE_X, LINE_Y, 2, 1)), (0, 0))

    def test_numeric_gradient(self):
        self.close(numeric_gradient(LINE_X, LINE_Y, 0, 0), [-26 / 3, -6], 1e-7)
        # The definition with a large step also gives exact values for these inputs.
        self.assertEqual(tuple(numeric_gradient([2], [0], 1, 0, step=1)), (8, 4))
        rng = random.Random(3)
        for _ in range(100):
            n = rng.randint(1, 6)
            xs = [rng.uniform(-3, 3) for _ in range(n)]
            ys = [rng.uniform(-3, 3) for _ in range(n)]
            at = rng.uniform(-2, 2), rng.uniform(-2, 2)
            self.close(numeric_gradient(xs, ys, *at), mse_gradient(xs, ys, *at), 1e-7)


class TestFitLine(Base):
    def test_one_step_example(self):
        slope, intercept, losses = fit_line(LINE_X, LINE_Y, lr=0.1, n_iter=1)
        self.close([slope, intercept], [13 / 15, 0.6])
        self.close(losses, [35 / 3, 433 / 135])

    def test_long_run_example(self):
        slope, intercept, losses = fit_line(LINE_X, LINE_Y)
        self.close([slope, intercept], [2, 1])
        self.assertEqual(len(losses), 1001)

    def test_noisy_example(self):
        slope, intercept, losses = fit_line([1, 2, 3], [1, 2, 2], n_iter=5000)
        self.close([slope, intercept, losses[-1]], [0.5, 2 / 3, 1 / 18])

    def test_rate_examples(self):
        xs, ys = [1, -1], [1, -1]
        self.assertEqual(fit_line(xs, ys, lr=0.5, n_iter=1), (1, 0, [1, 0]))
        self.assertEqual(fit_line(xs, ys, lr=1, n_iter=4), (0, 0, [1, 1, 1, 1, 1]))
        self.assertEqual(fit_line(xs, ys, lr=1.5, n_iter=3)[2], [1, 4, 16, 64])
        with self.assertRaises(FloatingPointError):
            fit_line(xs, ys, lr=1.5)

    def test_zero_steps(self):
        self.assertEqual(fit_line([2], [3], n_iter=0), (0, 0, [9]))

    def test_stopping_rule(self):
        # The first derivatives are (-2, -2). A tie with tol stops the run.
        self.assertEqual(len(fit_line([1], [1], n_iter=5, tol=2)[2]), 1)
        self.assertEqual(len(fit_line([1], [1], lr=0.01, n_iter=5, tol=1.999)[2]), 2)
        # Only one of the two derivatives is nonzero here, and it must keep the run going.
        self.close(fit_line([1, -1], [3, 3], tol=1e-9)[:2], [0, 3], 1e-8)
        self.close(fit_line([1, -1], [3, -3], tol=1e-9)[:2], [3, 0], 1e-8)
        # With tol = 0, an exactly zero derivative pair stops the run.
        self.assertEqual(fit_line([1, 2], [0, 0], n_iter=50), (0, 0, [0]))

    def test_duplicated_rows_do_not_change_the_run(self):
        # This holds for a mean and fails for a sum.
        self.close(fit_line(LINE_X * 10, LINE_Y * 10, n_iter=50)[2],
                   fit_line(LINE_X, LINE_Y, n_iter=50)[2])

    def test_all_zero_inputs_train_only_the_intercept(self):
        slope, intercept, losses = fit_line([0, 0], [-4, -2])
        self.close([slope, intercept, losses[-1]], [0, -3, 1])

    def test_equal_inputs(self):
        # Many lines are best. From zero the run reaches slope = x * intercept.
        slope, intercept, losses = fit_line([2, 2], [4, 6], lr=0.05, n_iter=2000)
        self.close([slope, intercept, losses[-1]], [2, 1, 1])

    def test_random_against_exact_reference(self):
        rng = random.Random(15)
        for _ in range(200):
            n = rng.randint(1, 6)
            xs = [rng.randint(-3, 3) for _ in range(n)]
            ys = [rng.randint(-5, 5) for _ in range(n)]
            lr, steps = rng.choice([1 / 64, 1 / 32]), rng.randint(0, 12)
            slope, intercept, losses = fit_line(xs, ys, lr=lr, n_iter=steps)
            want = exact_descent(xs, ys, lr, steps)
            self.close([slope, intercept], want[:2])
            # The run stops early at an exactly zero gradient, and the loss is constant from there.
            losses += [losses[-1]] * (steps + 1 - len(losses))
            self.close(losses, want[2])

    def test_random_reaches_the_best_line(self):
        rng = random.Random(16)
        checked = 0
        for _ in range(60):
            xs = [rng.randint(-2, 2) for _ in range(6)]
            ys = [rng.randint(-5, 5) for _ in range(6)]
            best = exact_best_line(xs, ys)
            if best is None:
                continue
            checked += 1
            lr = critical_learning_rate(xs) / 2
            slope, intercept, losses = fit_line(xs, ys, lr=lr, n_iter=4000, tol=1e-11)
            self.close([slope, intercept], best, 1e-7)
            for before, after in zip(losses, losses[1:]):
                self.assertLessEqual(after, before + 1e-9)
        self.assertGreater(checked, 40)

    def test_overflow_is_reported(self):
        with self.assertRaises(FloatingPointError):
            fit_line([1e200], [1e200], n_iter=1)
        with self.assertRaises(FloatingPointError):
            fit_line([2000 + i for i in range(11)], [3 * i + 2 for i in range(11)])


class TestFitLinear(Base):
    def test_example(self):
        X, y = [[0, 0], [1, 0], [0, 1], [1, 1]], [1, 3, 0, 2]
        weights, intercept, _ = fit_linear(X, y, n_iter=5000)
        self.close([*weights, intercept], [2, -1, 1])
        weights, intercept, losses = fit_linear(X, y, lr=0.5, n_iter=1)
        self.close([*weights, intercept], [1.25, 0.5, 1.5])
        self.close(losses[:1], [3.5])

    def test_one_feature_matches_fit_line(self):
        weights, intercept, losses = fit_linear([[v] for v in LINE_X], LINE_Y, n_iter=20)
        want = fit_line(LINE_X, LINE_Y, n_iter=20)
        self.close([*weights, intercept], want[:2])
        self.close(losses, want[2])

    def test_random_against_slow_reference(self):
        rng = random.Random(17)
        for _ in range(100):
            n, d = rng.randint(1, 6), rng.randint(1, 4)
            X = [[rng.uniform(-2, 2) for _ in range(d)] for _ in range(n)]
            y = [rng.uniform(-3, 3) for _ in range(n)]
            steps = rng.randint(0, 10)
            weights, intercept, losses = fit_linear(X, y, lr=0.03, n_iter=steps)
            want = slow_descent(X, y, 0.03, steps)
            self.close([*weights, intercept], [*want[0], want[1]])
            self.close(losses, want[2])

    def test_stopping_rule(self):
        self.assertEqual(fit_linear([[1, 2]], [3], n_iter=0), ([0, 0], 0, [9]))
        self.assertEqual(len(fit_linear([[1, 0]], [1], n_iter=5, tol=2)[2]), 1)
        self.assertEqual(len(fit_linear([[1, 0]], [1], lr=0.01, n_iter=5, tol=1.999)[2]), 2)
        weights, intercept, _ = fit_linear([[0, 1], [0, -1]], [3, -3], tol=1e-9)
        self.close([*weights, intercept], [0, 3, 0], 1e-8)

    def test_divergence_and_bad_data(self):
        with self.assertRaises(FloatingPointError):
            fit_linear([[100], [-100]], [1, -1], lr=1)
        for X, y in [([], []), ([[]], [1]), ([[1], [2]], [1]), ([[1, 2], [3]], [1, 2]),
                     ([1, 2], [1, 2]), ([[1]], [[1]]), ([[math.nan]], [1]), (3, [1])]:
            with self.subTest(X=X, y=y), self.assertRaises(ValueError):
                fit_linear(X, y)


class TestEarlyStopping(Base):
    def test_example(self):
        # The training row pulls the prediction to 1, and the validation row wants 0.5.
        got = fit_line_early_stopping([1], [1], [1], [0.5], lr=0.125, patience=2)
        self.assertEqual(tuple(got), (0.25, 0.25, 1, [0.25, 0, 0.0625, 0.140625]))
        self.assertEqual((got.slope, got.intercept, got.best_step), (0.25, 0.25, 1))

    def test_patience_boundary(self):
        def steps_taken(patience, max_iter=100):
            got = fit_line_early_stopping([1], [1], [1], [0.5], 0.125, max_iter, patience)
            self.assertEqual((got.slope, got.best_step), (0.25, 1))
            return len(got.val_losses) - 1
        self.assertEqual([steps_taken(p) for p in (1, 2, 5)], [2, 3, 6])
        self.assertEqual(steps_taken(50, max_iter=4), 4)

    def test_equal_loss_is_not_an_improvement(self):
        # At lr = 1 the validation loss is 1 at every step.
        got = fit_line_early_stopping([1, -1], [1, -1], [1, -1], [1, -1], lr=1, patience=3)
        self.assertEqual(tuple(got), (0, 0, 0, [1, 1, 1, 1]))

    def test_min_delta_boundary(self):
        # The validation losses are 1, 0.25, 0.0625, so the first gain is exactly 0.75.
        def best(min_delta):
            return fit_line_early_stopping(
                [1], [1], [1], [1], lr=0.125, max_iter=1, min_delta=min_delta).best_step
        self.assertEqual([best(0.75), best(0.74)], [0, 1])

    def test_gains_are_measured_from_the_best_step(self):
        # Each later gain is small, but two of them together pass min_delta.
        # The losses are 1, 0.5625, 0.3164, 0.1780, 0.1001.
        got = fit_line_early_stopping([1], [1], [1], [1], lr=0.0625, max_iter=4,
                                      patience=2, min_delta=0.3)
        self.assertEqual(got.best_step, 3)
        self.assertEqual(len(got.val_losses), 5)

    def test_random_against_full_history(self):
        rng = random.Random(18)
        stopped = 0
        for _ in range(150):
            data = [[rng.randint(-3, 3) for _ in range(4)] for _ in range(4)]
            patience, max_iter = rng.randint(1, 4), rng.randint(0, 40)
            got = fit_line_early_stopping(*data, lr=1 / 32, max_iter=max_iter, patience=patience)
            best, last = 0, 0
            history = []
            for step in range(max_iter + 1):
                w, b, _ = fit_line(data[0], data[1], lr=1 / 32, n_iter=step)
                history.append((mse(data[2], data[3], w, b), w, b))
                last = step
                if history[step][0] < history[best][0]:
                    best = step
                if step - best >= patience:
                    stopped += 1
                    break
            self.assertEqual(got.best_step, best)
            self.close([got.slope, got.intercept], history[best][1:])
            self.close(got.val_losses, [h[0] for h in history])
            self.assertEqual(len(got.val_losses), last + 1)
        self.assertGreater(stopped, 30)

    def test_bad_input(self):
        good = ([1], [1], [1], [1])
        for i in range(4):
            bad = list(good)
            bad[i] = []
            with self.subTest(empty=i), self.assertRaises(ValueError):
                fit_line_early_stopping(*bad)
        for name, values in {"lr": (0, -1), "max_iter": (-1, 1.5), "patience": (0, -1, True),
                             "min_delta": (-0.1, math.nan)}.items():
            for value in values:
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    fit_line_early_stopping(*good, **{name: value})
        with self.assertRaises(FloatingPointError):
            fit_line_early_stopping([100], [1], [1], [1], lr=10, patience=10**6)


class TestStandardized(Base):
    def test_one_step_is_enough_at_one_half(self):
        slope, intercept, losses = fit_line_standardized(LINE_X, LINE_Y, lr=0.5, n_iter=1)
        self.close([slope, intercept, losses[1]], [2, 1, 0])

    def test_year_example(self):
        xs, ys = [2000 + i for i in range(11)], [3 * i + 2 for i in range(11)]
        slope, intercept, losses = fit_line_standardized(xs, ys, n_iter=200)
        self.close([slope, intercept], [3, -5998])
        self.assertLess(losses[-1], 1e-12)

    def test_equal_inputs_give_the_mean(self):
        # The rounded mean of several copies of 0.1 can differ from 0.1.
        for value in (0, 5, 0.1, 0.7, 1 / 3):
            for n in (1, 3, 6, 7, 12):
                with self.subTest(value=value, n=n):
                    slope, intercept, _ = fit_line_standardized([value] * n, range(n))
                    self.assertEqual(slope, 0)
                    self.close([intercept], [(n - 1) / 2])

    def test_zero_steps(self):
        self.assertEqual(fit_line_standardized([1, 3], [2, 4], n_iter=0), (0, 0, [10]))

    def test_random_against_best_line(self):
        rng = random.Random(19)
        for _ in range(100):
            xs = [rng.randint(-1000, 1000) for _ in range(5)]
            ys = [rng.randint(-50, 50) for _ in range(5)]
            best = exact_best_line(xs, ys)
            if best is not None:
                slope, intercept, losses = fit_line_standardized(xs, ys, n_iter=300)
                self.close([slope, intercept], best, 1e-8)
                self.close(losses[-1:], [mse(xs, ys, *best)], 1e-8)

    def test_too_large(self):
        with self.assertRaises(ValueError):
            fit_line_standardized([1.5e308, -1.5e308], [1, 2])

    def test_extreme_spreads(self):
        # The squares of these inputs underflow to 0 or overflow to infinity.
        for scale in (1e-300, 1e-200, 1e200, 1e300):
            with self.subTest(scale=scale):
                slope, intercept, losses = fit_line_standardized([0, scale], [0, 1])
                self.close([slope * scale, intercept], [1, 0])
                self.assertLess(losses[-1], 1e-12)

    def test_slope_that_does_not_fit_in_a_float(self):
        with self.assertRaises(FloatingPointError):
            fit_line_standardized([0, 5e-324], [0, 1])


class TestChunks(Base):
    def test_example(self):
        chunks = [([0, 1], [1, 3]), ([], []), ([2], [5])]
        self.close(fit_line_from_chunks(chunks, n_iter=1), [13 / 15, 0.6])
        self.close(fit_line_from_chunks(chunks), [2, 1])
        self.assertEqual(fit_line_from_chunks(chunks, n_iter=0), (0, 0))

    def test_random_against_fit_line(self):
        rng = random.Random(20)
        for _ in range(100):
            chunks = []
            for _ in range(rng.randint(1, 4)):
                size = rng.randint(0, 4)
                chunks.append(([rng.uniform(-2, 2) for _ in range(size)],
                               [rng.uniform(-2, 2) for _ in range(size)]))
            chunks.append(([1.5], [-1]))
            xs = [v for c in chunks for v in c[0]]
            ys = [v for c in chunks for v in c[1]]
            steps = rng.randint(0, 40)
            self.close(fit_line_from_chunks(iter(chunks), lr=0.05, n_iter=steps),
                       fit_line(xs, ys, lr=0.05, n_iter=steps)[:2])

    def test_chunks_are_read_once(self):
        reads = []

        def source():
            for i in range(3):
                reads.append(i)
                yield [i], [2 * i + 1]

        self.close(fit_line_from_chunks(source()), [2, 1])
        self.assertEqual(reads, [0, 1, 2])

    def test_bad_input(self):
        for chunks in ([], None, 3, [([], [])], [([1], [1, 2])], [([1, 2], [1]), ([1], [1, 2])], [3],
                       [([1],)], [([math.nan], [1])]):
            with self.subTest(chunks=chunks), self.assertRaises(ValueError):
                fit_line_from_chunks(chunks)
        for settings in ({"lr": 0}, {"n_iter": -1}):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                fit_line_from_chunks([([1], [1])], **settings)
        with self.assertRaises(FloatingPointError):
            fit_line_from_chunks([([1, -1], [1, -1])], lr=1.5, n_iter=5000)


class TestCriticalRate(Base):
    def test_examples(self):
        self.assertEqual(critical_learning_rate([1, -1]), 1)
        self.assertEqual(critical_learning_rate([0]), 1)
        self.close([critical_learning_rate(LINE_X)], [3 / (4 + math.sqrt(10))])

    def test_rate_separates_the_two_behaviours(self):
        rng = random.Random(21)
        for _ in range(40):
            xs = [rng.randint(-4, 4) for _ in range(rng.randint(1, 5))]
            r = critical_learning_rate(xs)
            grew = 0
            for ys in ([rng.randint(1, 5) for _ in xs], [x + 1 for x in xs], [1 - x for x in xs]):
                below = fit_line(xs, ys, lr=0.99 * r, n_iter=300)[2]
                self.assertLessEqual(below[-1], below[0] + 1e-9)
                above = fit_line(xs, ys, lr=1.01 * r, n_iter=1000)[2]
                grew += above[-1] > 1000 * above[0]
            self.assertGreater(grew, 0, xs)

    def test_bad_input(self):
        for xs in ([], [math.inf], [1e200]):
            with self.subTest(xs=xs), self.assertRaises(ValueError):
                critical_learning_rate(xs)


class TestInputChecks(Base):
    def test_bad_data(self):
        cases = [([], []), ([1], []), ([1, 2], [1]), ([1], [1, 2]), ([math.nan], [1]),
                 ([1], [math.inf]), (["1"], [1]), ([True], [1]), ([[1]], [1]), ([1], [[1]]),
                 ([10**400], [1]), (3, [1]), ([1], None)]
        for xs, ys in cases:
            with self.subTest(xs=str(xs)[:20], ys=ys):
                for call in (lambda: fit_line(xs, ys), lambda: fit_line_standardized(xs, ys),
                             lambda: mse(xs, ys, 0, 0), lambda: mse_gradient(xs, ys, 0, 0),
                             lambda: numeric_gradient(xs, ys, 0, 0)):
                    with self.assertRaises(ValueError):
                        call()

    def test_bad_settings(self):
        for name, values in {"lr": (0, -1, math.nan, math.inf, "0.1"),
                             "n_iter": (-1, 1.5, True), "tol": (-1, math.nan)}.items():
            for value in values:
                with self.subTest(name=name, value=value):
                    with self.assertRaises(ValueError):
                        fit_line(LINE_X, LINE_Y, **{name: value})
                    with self.assertRaises(ValueError):
                        fit_line_standardized(LINE_X, LINE_Y, **{name: value})
                    with self.assertRaises(ValueError):
                        fit_linear([[0], [1]], [0, 1], **{name: value})
        with self.assertRaises(ValueError):
            mse([1], [1], math.nan, 0)
        with self.assertRaises(ValueError):
            numeric_gradient([1], [1], 0, 0, step=0)

    def test_inputs_are_not_changed(self):
        xs, ys, X = [3, 1, 2], [1, 0, 5], [[1, 0], [0, 2]]
        fit_line(xs, ys, lr=0.05, n_iter=3)
        fit_line_standardized(xs, ys, n_iter=3)
        fit_line_early_stopping(xs, ys, xs, ys, lr=0.05, max_iter=3)
        fit_line_from_chunks([(xs, ys)], lr=0.05, n_iter=3)
        fit_linear(X, [1, 2], n_iter=3)
        self.assertEqual((xs, ys, X), ([3, 1, 2], [1, 0, 5], [[1, 0], [0, 2]]))


if __name__ == "__main__":
    unittest.main()
