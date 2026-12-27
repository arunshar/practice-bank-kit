"""Tests for u008. The brute force lives here, and only solution is imported."""

import math
import random
import unittest

from solution import (
    descend_in_box,
    minimize_convex,
    minimize_convex_integer,
    minimize_convex_integer_few_calls,
    minimize_convex_newton,
    minimize_convex_rectangle,
    minimize_convex_rectangle_fast,
    minimize_convex_with_budget,
    minimize_convex_with_slope,
    minimize_quadratic,
)

NAN, INF = float("nan"), float("inf")


class Counted:
    """Count calls and check that every probe stays inside the allowed box."""

    def __init__(self, f, *ranges):
        self.f, self.ranges, self.calls = f, ranges, 0

    def __call__(self, *args):
        self.calls += 1
        for value, (low, high) in zip(args, self.ranges):
            if not low <= value <= high:
                raise AssertionError(f"probe {value} is outside [{low}, {high}]")
        return self.f(*args)


def brute_integer(g, lo, hi):
    return min(range(lo, hi + 1), key=lambda x: (g(x), x))


def brute_rectangle(f, xlb, xub, ylb, yub):
    points = [(x, y) for x in range(xlb, xub + 1) for y in range(ylb, yub + 1)]
    return min(points, key=lambda p: (f(*p), p))


class TestContinuous(unittest.TestCase):
    def test_interior_minimum(self):
        f = Counted(lambda x: (x - 2) ** 2 + 1, (0, 5))
        self.assertAlmostEqual(minimize_convex(f, 0, 5, 1e-5), 2, delta=1e-5)

    def test_kink(self):
        self.assertAlmostEqual(
            minimize_convex(lambda x: abs(x - 0.3), -1, 1, 1e-9), 0.3, delta=1e-9)

    def test_minimum_at_each_end(self):
        self.assertAlmostEqual(minimize_convex(math.exp, 1, 4, 1e-6), 1, delta=1e-6)
        self.assertAlmostEqual(
            minimize_convex(lambda x: -x, 1, 4, 1e-6), 4, delta=1e-6)

    def test_flat_bottom(self):
        x = minimize_convex(lambda x: max(0, abs(x - 3) - 0.25), 0, 10, 1e-6)
        self.assertTrue(2.75 - 1e-6 <= x <= 3.25 + 1e-6)

    def test_constant(self):
        self.assertTrue(-2 <= minimize_convex(lambda x: 7, -2, 9) <= 9)

    def test_symmetric_tie_keeps_the_middle(self):
        self.assertAlmostEqual(minimize_convex(abs, -1, 1, 1e-8), 0, delta=1e-8)

    def test_point_interval_makes_no_call(self):
        f = Counted(lambda x: x)
        self.assertEqual(minimize_convex(f, 3, 3), 3)
        self.assertEqual(f.calls, 0)

    def test_far_fewer_calls_than_a_scan(self):
        f = Counted(lambda x: abs(x - 0.7), (0, 1))
        minimize_convex(f, 0, 1, 1e-6)
        self.assertLessEqual(f.calls, 70)

    def test_eps_below_float_spacing_still_ends(self):
        f = Counted(lambda x: abs(x - 1e6 - 0.5))
        x = minimize_convex(f, 1e6, 1e6 + 1, 1e-300)
        self.assertAlmostEqual(x, 1e6 + 0.5, delta=1e-6)
        self.assertLess(f.calls, 1000)

    def test_bad_input(self):
        for a, b, eps in [(1, 0, 1), (NAN, 1, 1), (0, INF, 1), (-1e308, 1e308, 1),
                          (0, 1, 0), (0, 1, -1), (0, 1, NAN), (0, 1, INF)]:
            with self.subTest(a=a, b=b, eps=eps):
                with self.assertRaises(ValueError):
                    minimize_convex(abs, a, b, eps)
                with self.assertRaises(ValueError):
                    minimize_convex_with_slope(lambda x: x, a, b, eps)
                with self.assertRaises(ValueError):
                    minimize_convex_newton(lambda x: x, lambda x: 1, a, b, eps)
        for bad in (NAN, INF, -INF):
            with self.assertRaises(ValueError):
                minimize_convex(lambda x: bad, 0, 1)

    def test_random_piecewise_functions(self):
        rng = random.Random(8)
        for _ in range(400):
            a = rng.uniform(-50, 50)
            b = a + rng.uniform(0, 80)
            c = rng.uniform(a - 10, b + 10)
            left, right, bend = rng.uniform(0.1, 9), rng.uniform(0.1, 9), rng.uniform(0, 3)
            f = Counted(lambda x: (left * (c - x) if x < c else right * (x - c))
                        + bend * (x - c) ** 2, (a, b))
            eps = 10 ** rng.uniform(-7, 0)
            truth = min(max(c, a), b)
            self.assertLessEqual(abs(minimize_convex(f, a, b, eps) - truth), eps * (1 + 1e-6))


class TestBudget(unittest.TestCase):
    def test_every_budget_is_respected(self):
        for budget in range(0, 40):
            f = Counted(lambda x: abs(x - 0.123), (0, 1))
            x = minimize_convex_with_budget(f, 0, 1, budget)
            self.assertTrue(0 <= x <= 1)
            self.assertLessEqual(f.calls, budget)

    def test_thirty_calls(self):
        rng = random.Random(30)
        for _ in range(300):
            a, width = rng.uniform(-9, 9), rng.uniform(0.5, 100)
            c = a + rng.random() * width
            f = Counted(lambda x: abs(x - c), (a, a + width))
            x = minimize_convex_with_budget(f, a, a + width, 30)
            self.assertLessEqual(abs(x - c), width * 1e-6)
            self.assertLessEqual(f.calls, 30)

    def test_bad_budget(self):
        for budget in (-1, 2.5, True):
            with self.assertRaises(ValueError):
                minimize_convex_with_budget(abs, 0, 1, budget)
        with self.assertRaises(ValueError):
            minimize_convex_with_budget(abs, 1, 0, 5)


class TestDerivatives(unittest.TestCase):
    def test_slope(self):
        s = Counted(lambda x: 2 * (x - 2), (0, 5))
        self.assertAlmostEqual(minimize_convex_with_slope(s, 0, 5, 1e-9), 2, delta=1e-9)
        self.assertLessEqual(s.calls, 40)

    def test_slope_ends_kink_and_point(self):
        self.assertAlmostEqual(minimize_convex_with_slope(math.exp, 1, 4), 1, delta=1e-6)
        self.assertAlmostEqual(minimize_convex_with_slope(lambda x: -1, 1, 4), 4, delta=1e-6)
        self.assertAlmostEqual(
            minimize_convex_with_slope(lambda x: 1 if x >= 0.3 else -5, 0, 1), 0.3, delta=1e-6)
        self.assertEqual(minimize_convex_with_slope(math.exp, 2, 2), 2)

    def test_slope_zero_is_a_minimizer(self):
        s = Counted(lambda x: x)
        self.assertEqual(minimize_convex_with_slope(s, -1, 1), 0)
        self.assertEqual(s.calls, 1)

    def test_newton_is_fast_on_a_smooth_function(self):
        s = Counted(lambda x: math.exp(x) - 3, (0, 5))
        x = minimize_convex_newton(s, math.exp, 0, 5, 1e-10)
        self.assertAlmostEqual(x, math.log(3), delta=1e-10)
        self.assertLessEqual(s.calls, 12)

    def test_newton_where_the_plain_step_diverges(self):
        # f(x) = sqrt(1 + x^2). A plain step maps x to -x^3, which diverges for |x| > 1.
        s = Counted(lambda x: x / math.sqrt(1 + x * x), (-40, 100))
        x = minimize_convex_newton(s, lambda x: (1 + x * x) ** -1.5, -40, 100, 1e-8)
        self.assertAlmostEqual(x, 0, delta=1e-8)
        self.assertLess(s.calls, 100)

    def test_newton_does_not_creep(self):
        # Far from 0, f' = sinh(k*x) gives plain steps of only about 1 / k.
        for k, a, b, eps, limit in [(50, -1, 9, 1e-6, 80), (200, -1, 2.9, 0.01, 30)]:
            s = Counted(lambda x: math.sinh(k * x), (a, b))
            x = minimize_convex_newton(s, lambda x: k * math.cosh(k * x), a, b, eps)
            self.assertAlmostEqual(x, 0, delta=eps)
            self.assertLessEqual(s.calls, limit)

    def test_newton_flat_curvature_and_ends(self):
        self.assertAlmostEqual(
            minimize_convex_newton(lambda x: 4 * (x - 1) ** 3, lambda x: 12 * (x - 1) ** 2,
                                   -3, 4, 1e-6), 1, delta=1e-6)
        self.assertAlmostEqual(
            minimize_convex_newton(lambda x: 1, lambda x: 0, 2, 7, 1e-6), 2, delta=1e-6)
        self.assertAlmostEqual(
            minimize_convex_newton(math.exp, math.exp, 2, 7, 1e-6), 2, delta=1e-6)

    def test_newton_random(self):
        rng = random.Random(5)
        for _ in range(400):
            a = rng.uniform(-6, 2)
            b = a + rng.uniform(0, 9)
            c, k = rng.uniform(a - 1, b + 1), rng.uniform(0.01, 5)
            s = Counted(lambda x: math.sinh(x - c) + k * (x - c), (a, b))
            eps = 10 ** rng.uniform(-9, -1)
            x = minimize_convex_newton(s, lambda x: math.cosh(x - c) + k, a, b, eps)
            self.assertLessEqual(abs(x - min(max(c, a), b)), eps * (1 + 1e-6) + 1e-14)
            self.assertLess(s.calls, 200)


class TestInteger(unittest.TestCase):
    SOLVERS = (minimize_convex_integer, minimize_convex_integer_few_calls)

    def test_examples(self):
        for solve in self.SOLVERS:
            self.assertEqual(solve(lambda x: (x - 7) ** 2, -10, 20), 7)
            self.assertEqual(solve(lambda x: (2 * x - 5) ** 2, 0, 5), 2)  # 2 and 3 tie
            self.assertEqual(solve(lambda x: max(0, abs(x) - 3), -9, 9), -3)
            self.assertEqual(solve(lambda x: 4, -5, 5), -5)
            self.assertEqual(solve(lambda x: x, -5, 5), -5)
            self.assertEqual(solve(lambda x: -x, -5, 5), 5)

    def test_one_value_makes_no_call(self):
        for solve in self.SOLVERS:
            g = Counted(lambda x: x)
            self.assertEqual(solve(g, 4, 4), 4)
            self.assertEqual(g.calls, 0)

    def test_every_small_range(self):
        for solve in self.SOLVERS:
            for size in range(1, 40):
                for target in range(-1, 2 * size + 1):
                    g = Counted(lambda x: abs(2 * x - target), (0, size - 1))
                    self.assertEqual(solve(g, 0, size - 1),
                                     brute_integer(g.f, 0, size - 1))

    def test_random_slopes(self):
        rng = random.Random(1)
        for _ in range(500):
            lo, size = rng.randint(-30, 30), rng.randint(1, 60)
            slopes = sorted(rng.randint(-4, 4) for _ in range(size - 1))
            values = [rng.randint(-9, 9)]
            for s in slopes:
                values.append(values[-1] + s)
            g = Counted(lambda x: values[x - lo], (lo, lo + size - 1))
            truth = brute_integer(g.f, lo, lo + size - 1)
            for solve in self.SOLVERS:
                self.assertEqual(solve(g, lo, lo + size - 1), truth)

    def test_call_counts(self):
        for target in (1, 2, 333_333, 618_034, 999_999, 1_000_000):
            g = Counted(lambda x: (x - target) ** 2, (1, 1_000_000))
            self.assertEqual(minimize_convex_integer(g, 1, 1_000_000), target)
            self.assertLessEqual(g.calls, 40)
            g.calls = 0
            self.assertEqual(minimize_convex_integer_few_calls(g, 1, 1_000_000), target)
            self.assertLessEqual(g.calls, 30)

    def test_huge_range_stays_exact(self):
        target = 10 ** 30 + 7
        for solve in self.SOLVERS:
            self.assertEqual(solve(lambda x: (x - target) ** 2, -10 ** 31, 10 ** 31), target)

    def test_bad_input(self):
        for solve in self.SOLVERS:
            for lo, hi in [(2, 1), (0.0, 3), (0, 3.0), (False, 3)]:
                with self.assertRaises(ValueError):
                    solve(abs, lo, hi)
            with self.assertRaises(ValueError):
                solve(lambda x: NAN, 0, 3)
            with self.assertRaises(ValueError):
                solve(lambda x: INF, 0, 3)


class TestRectangle(unittest.TestCase):
    def test_separable(self):
        def f(x, y):
            return (x - 3) ** 2 + 2 * (y + 4) ** 2
        for solve in (minimize_convex_rectangle, minimize_convex_rectangle_fast):
            self.assertEqual(solve(f, -10, 10, -10, 10), (3, -4))
            self.assertEqual(solve(f, 5, 9, 0, 8), (5, 0))
            self.assertEqual(solve(f, 3, 3, -4, -4), (3, -4))

    def test_narrow_diagonal_valley(self):
        def f(x, y):
            return 100 * (x - 2 * y) ** 2 + (x - 6) ** 2
        self.assertEqual(minimize_convex_rectangle(f, 0, 10, 0, 5), (6, 3))
        self.assertEqual(minimize_convex_rectangle(f, 0, 10, 0, 50), (6, 3))

    def test_tie_order(self):
        def f(x, y):
            return (2 * x - 5) ** 2 + (2 * y - 3) ** 2
        for solve in (minimize_convex_rectangle, minimize_convex_rectangle_fast):
            self.assertEqual(solve(f, 0, 9, 0, 4), (2, 1))
            self.assertEqual(solve(f, 0, 4, 0, 9), (2, 1))

        def valley(x, y):
            return (x + y - 5) ** 2
        self.assertEqual(minimize_convex_rectangle(valley, 0, 9, 0, 4), (1, 4))
        self.assertEqual(minimize_convex_rectangle(valley, 0, 4, 0, 9), (0, 5))

    def test_random_general_convex(self):
        rng = random.Random(2)
        for _ in range(300):
            p, q, r, s = (rng.randint(-5, 5) for _ in range(4))
            c, d = rng.randint(-20, 20), rng.randint(-20, 20)
            xlb, ylb = rng.randint(-8, 8), rng.randint(-8, 8)
            box = (xlb, xlb + rng.randint(0, 12), ylb, ylb + rng.randint(0, 12))
            f = Counted(lambda x, y: (p * x + q * y - c) ** 2 + abs(r * x + s * y - d),
                        box[:2], box[2:])
            self.assertEqual(minimize_convex_rectangle(f, *box), brute_rectangle(f.f, *box))

    def test_fast_when_the_promise_holds(self):
        # A quadratic a*x*x + 2*b*x*y + c*y*y with |b| <= min(a, c) keeps the promise.
        rng = random.Random(3)
        for _ in range(300):
            b = rng.randint(-4, 4)
            a, c = abs(b) + rng.randint(0, 3) + 1, abs(b) + rng.randint(0, 3) + 1
            d, e = rng.randint(-60, 60), rng.randint(-60, 60)
            xlb, ylb = rng.randint(-8, 8), rng.randint(-8, 8)
            box = (xlb, xlb + rng.randint(0, 12), ylb, ylb + rng.randint(0, 12))

            def f(x, y):
                return a * x * x + 2 * b * x * y + c * y * y + d * x + e * y
            self.assertEqual(minimize_convex_rectangle_fast(f, *box), brute_rectangle(f, *box))

    def test_fast_call_count(self):
        f = Counted(lambda x, y: (x - 123_456) ** 2 + (y - 654_321) ** 2,
                    (1, 1_000_000), (1, 1_000_000))
        self.assertEqual(minimize_convex_rectangle_fast(f, 1, 1_000_000, 1, 1_000_000),
                         (123_456, 654_321))
        self.assertLessEqual(f.calls, 2000)

    def test_long_thin_rectangle_is_cheap(self):
        def f(x, y):
            return (x - 70_000) ** 2 + (y - 1) ** 2
        g = Counted(f)
        self.assertEqual(minimize_convex_rectangle(g, 0, 100_000, 0, 3), (70_000, 1))
        self.assertLess(g.calls, 1000)
        h = Counted(lambda x, y: f(y, x))
        self.assertEqual(minimize_convex_rectangle(h, 0, 3, 0, 100_000), (1, 70_000))
        self.assertLess(h.calls, 1000)

    def test_bad_input(self):
        for solve in (minimize_convex_rectangle, minimize_convex_rectangle_fast):
            for box in [(1, 0, 0, 1), (0, 1, 1, 0), (0, 1, 0, 1.5)]:
                with self.assertRaises(ValueError):
                    solve(lambda x, y: 0, *box)


class TestQuadraticAndBox(unittest.TestCase):
    def test_quadratic(self):
        self.assertEqual(minimize_quadratic(1, -4, 0, 5), 2)
        self.assertEqual(minimize_quadratic(1, -4, 3, 5), 3)
        self.assertEqual(minimize_quadratic(1, -4, -5, 1), 1)
        self.assertEqual(minimize_quadratic(0, 2, -5, 1), -5)
        self.assertEqual(minimize_quadratic(0, -2, -5, 1), 1)
        self.assertEqual(minimize_quadratic(0, 0, -5, 1), -5)
        for p, q, a, b in [(-1, 0, 0, 1), (NAN, 0, 0, 1), (1, INF, 0, 1), (1, 0, 1, 0)]:
            with self.assertRaises(ValueError):
                minimize_quadratic(p, q, a, b)

    def test_box(self):
        def gradient(p):  # f = (x - 3)^2 + 5 * (y + 1)^2
            return [2 * (p[0] - 3), 10 * (p[1] + 1)]
        x, y = descend_in_box(gradient, [0, 0], [-5, -5], [5, 5], 0.1, 300)
        self.assertAlmostEqual(x, 3, places=9)
        self.assertAlmostEqual(y, -1, places=9)
        x, y = descend_in_box(gradient, [0, 9], [-5, 0], [2, 5], 0.1, 300)
        self.assertAlmostEqual(x, 2, places=9)
        self.assertAlmostEqual(y, 0, places=9)

    def test_box_start_and_one_step(self):
        self.assertEqual(descend_in_box(lambda p: [1], [9], [0], [4], 0.5, 0), [4])
        self.assertEqual(descend_in_box(lambda p: [1], [9], [0], [4], 0.5, 1), [3.5])

    def test_box_bad_input(self):
        for args in [([0, 0], [0], [1], 1, 1), ([0], [2], [1], 1, 1),
                     ([0], [0], [1], 0, 1), ([0], [0], [1], 1, -1)]:
            with self.assertRaises(ValueError):
                descend_in_box(lambda p: p, *args)


class TestAdversarial(unittest.TestCase):
    def test_eps_wider_than_the_interval_needs_no_call(self):
        f = Counted(lambda x: x)
        x = minimize_convex(f, 0, 5, 10)
        self.assertTrue(0 <= x <= 5)
        self.assertEqual(f.calls, 0)

    def test_very_uneven_kink_near_an_end(self):
        for c in (1e-7, 1 - 1e-7):
            for left, right in ((1e-9, 1e9), (1e9, 1e-9)):
                f = Counted(lambda x: left * (c - x) if x < c else right * (x - c), (0, 1))
                self.assertAlmostEqual(minimize_convex(f, 0, 1, 1e-8), c, delta=1.01e-8)

    def test_long_plateau_returns_its_left_end(self):
        for solve in (minimize_convex_integer, minimize_convex_integer_few_calls):
            for left in range(0, 25):
                for right in range(left, 25):
                    g = Counted(lambda x: max(left - x, 0, x - right), (0, 24))
                    self.assertEqual(solve(g, 0, 24), left)

    def test_rectangle_tie_across_rows_and_columns(self):
        # Every point with x + y == 4 is minimal, so the smallest x must win.
        for box in [(-3, 9, -2, 3), (-3, 2, -2, 9), (1, 1, 0, 9), (0, 9, 2, 2)]:
            def f(x, y):
                return abs(x + y - 4)
            self.assertEqual(minimize_convex_rectangle(f, *box), brute_rectangle(f, *box))


if __name__ == "__main__":
    unittest.main()
