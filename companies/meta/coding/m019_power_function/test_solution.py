"""Tests for m019. Run with: practicebank test m019 --target solution"""

import math
import random
import sys
import unittest
from fractions import Fraction

from solution import power, power_mod, power_recursive

INT_MIN = -(2**31)
INT_MAX = 2**31 - 1
BOTH = (power, power_recursive)


def brute_power(x, n):
    """Multiply |n| exact fractions one at a time, then invert if n < 0."""
    product = Fraction(1)
    for _ in range(abs(n)):
        product *= Fraction(x)
    return product if n >= 0 else 1 / product


def brute_mod(x, n, p):
    """Return the modular power, or None when the needed inverse is missing."""
    base = x % p
    if n < 0:
        inverses = [y for y in range(p) if (x * y - 1) % p == 0]
        if not inverses:
            return None
        base = inverses[0]
    result = 1 % p
    for _ in range(abs(n)):
        result = result * base % p
    return result


class FloatPowerTest(unittest.TestCase):
    def check(self, x, n, expected):
        for function in BOTH:
            with self.subTest(function=function.__name__, x=x, n=n):
                actual = function(x, n)
                self.assertIsInstance(actual, float)
                self.assertEqual(actual, expected)

    def test_question_examples(self):
        for x, n, expected in [
            (3.0, 4, 81.0),
            (-1.5, 3, -3.375),
            (2.0, -3, 0.125),
            (-2.0, -3, -0.125),
            (5.0, 0, 1.0),
            (0.0, 5, 0.0),
        ]:
            self.check(x, n, expected)

    def test_smallest_32_bit_exponent(self):
        self.check(1.0, INT_MIN, 1.0)
        self.check(-1.0, INT_MIN, 1.0)
        self.check(2.0, INT_MIN, 0.0)
        self.check(0.5, INT_MIN, math.inf)

    def test_neighbours_of_the_32_bit_limits(self):
        self.check(-1.0, INT_MIN + 1, -1.0)
        self.check(-1.0, INT_MAX, -1.0)
        self.check(2.0, INT_MAX, math.inf)

    def test_exponents_near_zero(self):
        for x in (4.0, -4.0):
            self.check(x, 0, 1.0)
            self.check(x, 1, x)
            self.check(x, -1, 1 / x)
            self.check(x, 2, 16.0)

    def test_zero_base(self):
        self.check(0.0, 0, 1.0)
        self.check(0.0, 1, 0.0)
        for function in BOTH:
            for x in (0.0, -0.0, 0):
                for n in (-1, -2, INT_MIN):
                    with self.subTest(function=function.__name__, x=x, n=n):
                        with self.assertRaises(ValueError):
                            function(x, n)

    def test_integer_base_returns_float(self):
        self.check(3, 5, 243.0)
        self.check(4, -1, 0.25)

    def test_all_powers_of_two_in_float_range(self):
        # Every one of these is exact, including the smallest positive floats.
        for n in range(-1074, 1024):
            self.assertEqual(power(2.0, n), math.ldexp(1.0, n))
            self.assertEqual(power_recursive(2.0, n), math.ldexp(1.0, n))

    def test_results_outside_float_range(self):
        self.check(2.0, 1024, math.inf)
        self.check(2.0, -1075, 0.0)
        self.check(-10.0, 309, -math.inf)

    def test_special_values(self):
        self.check(math.nan, 0, 1.0)
        self.check(math.inf, -1, 0.0)
        for function in BOTH:
            self.assertTrue(math.isnan(function(math.nan, 3)))

    def test_64_bit_exponent(self):
        self.check(-1.0, 2**63 - 1, -1.0)
        self.check(-1.0, -(2**63), 1.0)

    def test_large_exponent_with_finite_result(self):
        # (1 + 1/n) ** n is within e / n of e, plus rounding error.
        n = 2**30
        for function in BOTH:
            self.assertAlmostEqual(function(1 + 1 / n, n), math.e, places=6)

    def test_recursion_depth_for_64_bit_exponents(self):
        # The contract covers 64-bit exponents, so a small stack must be enough.
        def depth_now():
            frame, depth = sys._getframe(), 0
            while frame:
                frame, depth = frame.f_back, depth + 1
            return depth

        old = sys.getrecursionlimit()
        sys.setrecursionlimit(depth_now() + 120)
        try:
            self.assertEqual(power_recursive(-1.0, -(2**63)), 1.0)
        finally:
            sys.setrecursionlimit(old)

    def test_sign_of_negative_base_with_overflow_and_underflow(self):
        self.check(-2.0, 1025, -math.inf)
        self.check(-2.0, 1026, math.inf)
        for function in BOTH:
            self.assertEqual(math.copysign(1, function(-2.0, -1077)), -1.0)
            self.assertEqual(math.copysign(1, function(-2.0, -1078)), 1.0)

    def test_both_forms_agree_up_to_rounding(self):
        for function in BOTH:
            self.assertTrue(math.isclose(function(1.9, 6), 47.045881, rel_tol=1e-14))

    def test_bad_types(self):
        for function in BOTH:
            for x, n in [
                (2.0, 2.0), (2.0, "3"), (2.0, None), (2.0, True),
                ("2", 3), (None, 3), (True, 3), (1j, 2), (10**400, 1),
            ]:
                with self.subTest(function=function.__name__, x=type(x), n=n):
                    with self.assertRaises(ValueError):
                        function(x, n)

    def test_random_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(2000):
            x = rng.choice([-1, 1]) * rng.uniform(0.05, 20.0)
            n = rng.randint(-60, 60)
            exact = brute_power(x, n)
            tolerance = Fraction(3 * abs(n) + 1, 2**53)
            for function in BOTH:
                error = abs(Fraction(function(x, n)) - exact) / abs(exact)
                self.assertLessEqual(error, tolerance, (function.__name__, x, n))


class ModularPowerTest(unittest.TestCase):
    def test_question_examples(self):
        self.assertEqual(power_mod(2, 10, 1000), 24)
        self.assertEqual(power_mod(3, 13, 7), 3)
        self.assertEqual(power_mod(-2, 3, 5), 2)
        self.assertEqual(power_mod(5, 0, 1), 0)
        self.assertEqual(power_mod(3, -1, 7), 5)
        with self.assertRaises(ValueError):
            power_mod(2, -1, 4)

    def test_modulus_one(self):
        for x in (-3, 0, 1, 8):
            for n in (-2, 0, 1, 9):
                self.assertEqual(power_mod(x, n, 1), 0)

    def test_zero_base(self):
        self.assertEqual(power_mod(0, 0, 7), 1)
        self.assertEqual(power_mod(0, 3, 7), 0)
        self.assertEqual(power_mod(14, 3, 7), 0)
        with self.assertRaises(ValueError):
            power_mod(0, -1, 7)

    def test_all_small_inputs(self):
        for p in range(1, 13):
            for x in range(-13, 14):
                for n in range(-6, 9):
                    expected = brute_mod(x, n, p)
                    with self.subTest(x=x, n=n, p=p):
                        if expected is None:
                            with self.assertRaises(ValueError):
                                power_mod(x, n, p)
                        else:
                            self.assertEqual(power_mod(x, n, p), expected)

    def test_random_large_against_builtin(self):
        rng = random.Random(50)
        prime = 10**9 + 7
        for _ in range(500):
            x = rng.randrange(1, prime)
            n = rng.randint(-(2**63), 2**63)
            self.assertEqual(power_mod(x, n, prime), pow(x, n, prime))

    def test_smallest_32_bit_exponent(self):
        self.assertEqual(power_mod(3, INT_MIN, 7), pow(5, 2**31, 7))

    def test_bad_input(self):
        for x, n, p in [
            (2, 3, 0), (2, 3, -5), (2.0, 3, 5), (2, 3.0, 5), (2, 3, 5.0),
            (True, 3, 5), (2, True, 5), (2, 3, True), ("2", 3, 5),
        ]:
            with self.subTest(x=x, n=n, p=p):
                with self.assertRaises(ValueError):
                    power_mod(x, n, p)


if __name__ == "__main__":
    unittest.main()
