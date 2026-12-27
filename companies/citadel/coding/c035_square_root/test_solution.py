"""Tests for c035. Every check uses exact integer or Fraction arithmetic."""

import ast
import inspect
import math
import random
import sys
import unittest
from fractions import Fraction

from solution import (
    MAX_PLACES,
    RELATIVE_TOLERANCE,
    integer_square_root,
    is_perfect_square,
    square_root,
    square_root_digits,
    square_root_within,
)

LARGEST = sys.float_info.max
SMALLEST_NORMAL = sys.float_info.min
SMALLEST = 5e-324


def brute_integer_root(number):
    """Count up until the next square is too large."""
    root = 0
    while (root + 1) * (root + 1) <= number:
        root += 1
    return root


def root_is_between(value, low, high):
    """Compare exactly: is low <= root(value) <= high?"""
    exact = Fraction(value)
    return (low <= 0 or low * low <= exact) and high >= 0 and exact <= high * high


def random_float(rng):
    """A positive float with a random size, from subnormal to near the maximum."""
    return math.ldexp(rng.uniform(0.5, 1.0), rng.randint(-1073, 1024))


BAD_REALS = [-1, -1e-300, -SMALLEST, float("nan"), float("inf"), float("-inf"),
             10**400, True, "4", None]
BAD_WHOLES = [-1, -(10**30), 4.0, True, False, "4", None]


class SquareRootTest(unittest.TestCase):
    def assert_close(self, value):
        result = square_root(value)
        self.assertIsInstance(result, float)
        exact, slack = Fraction(result), Fraction(RELATIVE_TOLERANCE)
        ok = root_is_between(float(value), exact / (1 + slack), exact / (1 - slack))
        self.assertTrue(ok, f"square_root({value!r}) returned {result!r}")

    def test_examples(self):
        for value, expected in [(4, 2.0), (2, 1.4142135623730951), (0.25, 0.5), (1e-20, 1e-10)]:
            with self.subTest(value=value):
                self.assertTrue(math.isclose(square_root(value), expected, rel_tol=2e-12))
                self.assert_close(value)

    def test_zero(self):
        for zero in (0, 0.0, -0.0):
            self.assertEqual(square_root(zero), 0.0)

    def test_extreme_sizes(self):
        for value in (SMALLEST, 3 * SMALLEST, SMALLEST_NORMAL, 1e-200, 1e200, 10**300, LARGEST):
            with self.subTest(value=value):
                self.assert_close(value)

    def test_near_powers_of_two(self):
        for exponent in range(-1074, 1024):
            power = math.ldexp(1.0, exponent)
            for value in (math.nextafter(power, 0.0), power, math.nextafter(power, math.inf)):
                if value > 0:
                    self.assert_close(value)

    def test_random(self):
        rng = random.Random(35)
        for _ in range(5000):
            self.assert_close(random_float(rng))
            self.assert_close(rng.uniform(0, 100))

    def test_invalid(self):
        for value in BAD_REALS:
            with self.subTest(value=value), self.assertRaises(ValueError):
                square_root(value)


class SquareRootWithinTest(unittest.TestCase):
    def assert_within(self, value, tolerance):
        result = square_root_within(value, tolerance)
        exact, slack = Fraction(result), Fraction(tolerance)
        if root_is_between(value, exact - slack, exact + slack):
            return
        # Otherwise the result must be a float right next to a root that is not a float.
        below = Fraction(math.nextafter(result, 0.0))
        above = Fraction(math.nextafter(result, math.inf))
        ok = below * below < Fraction(value) < above * above
        self.assertTrue(ok, f"square_root_within({value!r}, {tolerance!r}) returned {result!r}")

    def test_examples(self):
        self.assertLessEqual(abs(square_root_within(10, 0.01) - 3.1622776601683795), 0.01)
        self.assertLessEqual(abs(square_root_within(0.25, 1e-6) - 0.5), 1e-6)

    def test_zero(self):
        self.assertEqual(square_root_within(0, 0.5), 0.0)

    def test_tolerance_finer_than_floats(self):
        for value in (SMALLEST, 1e-310, 0.1, 2.0, 1e20, 1e300, LARGEST,
                      math.nextafter(1.0, 0.0), math.nextafter(1.0, 2.0)):
            with self.subTest(value=value):
                self.assert_within(value, SMALLEST)

    def test_exact_root_with_finest_tolerance(self):
        for root in (0.5, 1.0, 1.5, 2.0, 3.0, 1024.0, 94906265.0):
            with self.subTest(root=root):
                self.assertEqual(square_root_within(root * root, SMALLEST), root)

    def test_ones_neighbors_and_coarse_tolerance(self):
        for value in (SMALLEST, math.nextafter(1.0, 0.0), 1, math.nextafter(1.0, 2.0), 4):
            for tolerance in (SMALLEST, 1e-16, 0.5, 1e300):
                with self.subTest(value=value, tolerance=tolerance):
                    self.assert_within(value, tolerance)

    def test_random(self):
        rng = random.Random(36)
        for _ in range(2000):
            tolerance = 10.0 ** rng.randint(-18, 1)
            self.assert_within(rng.uniform(0, 2), tolerance)
            self.assert_within(rng.uniform(0, 1e6), tolerance)
        for _ in range(500):
            self.assert_within(random_float(rng), 1e-9)

    def test_invalid(self):
        for value in BAD_REALS:
            with self.subTest(value=value), self.assertRaises(ValueError):
                square_root_within(value, 0.1)
        for tolerance in BAD_REALS + [0, 0.0]:
            with self.subTest(tolerance=tolerance), self.assertRaises(ValueError):
                square_root_within(4, tolerance)


class IntegerSquareRootTest(unittest.TestCase):
    def test_examples(self):
        for number, expected in [(0, 0), (1, 1), (8, 2), (9, 3), (10, 3)]:
            with self.subTest(number=number):
                self.assertEqual(integer_square_root(number), expected)

    def test_all_small_numbers_against_brute_force(self):
        for number in range(3000):
            self.assertEqual(integer_square_root(number), brute_integer_root(number))

    def test_random_against_brute_force(self):
        rng = random.Random(37)
        for _ in range(200):
            number = rng.randrange(10**7)
            self.assertEqual(integer_square_root(number), brute_integer_root(number))

    def test_around_large_squares(self):
        rng = random.Random(38)
        roots = [2**26 + 1, 2**31 - 1, 2**32, 10**8, 10**200]
        roots += [rng.getrandbits(rng.randint(2, 600)) + 2 for _ in range(500)]
        for root in roots:
            self.assertEqual(integer_square_root(root * root - 1), root - 1)
            self.assertEqual(integer_square_root(root * root), root)
            self.assertEqual(integer_square_root(root * root + 2 * root), root)

    def test_result_is_an_int(self):
        for number in (0, 1, 15, 16):
            self.assertIs(type(integer_square_root(number)), int)

    def test_invalid(self):
        for number in BAD_WHOLES:
            with self.subTest(number=number), self.assertRaises(ValueError):
                integer_square_root(number)


class PerfectSquareTest(unittest.TestCase):
    def test_small_numbers(self):
        squares = {root * root for root in range(50)}
        for number in range(2400):
            self.assertIs(is_perfect_square(number), number in squares)

    def test_large_numbers(self):
        root = 10**40 + 7
        self.assertIs(is_perfect_square(root * root), True)
        self.assertIs(is_perfect_square(root * root - 1), False)
        self.assertIs(is_perfect_square(root * root + 1), False)

    def test_invalid(self):
        for number in BAD_WHOLES:
            with self.subTest(number=number), self.assertRaises(ValueError):
                is_perfect_square(number)


class SquareRootDigitsTest(unittest.TestCase):
    def test_examples(self):
        for number, places, expected in [
            (2, 5, "1.41421"),
            (3, 3, "1.732"),
            (8, 0, "2"),
            (8, 1, "2.8"),
            (16, 2, "4.00"),
            (0, 3, "0.000"),
            (99, 1, "9.9"),
            (2, 30, "1.414213562373095048801688724209"),
        ]:
            with self.subTest(number=number, places=places):
                self.assertEqual(square_root_digits(number, places), expected)

    def test_random_digits_are_cut_off(self):
        rng = random.Random(39)
        for _ in range(500):
            number, places = rng.randrange(10**9), rng.randint(1, 40)
            text = square_root_digits(number, places)
            self.assertEqual(len(text.split(".")[1]), places)
            shown = Fraction(text)
            self.assertLessEqual(shown * shown, number)
            self.assertGreater((shown + Fraction(1, 10**places)) ** 2, number)

    def test_roots_longer_than_the_print_limit(self):
        root = 10**4500 + 7
        self.assertEqual(square_root_digits(root * root, 0), "1" + "0" * 4499 + "7")
        self.assertEqual(square_root_digits(root * root - 1, 1), "1" + "0" * 4499 + "6.9")

    def test_piece_boundaries(self):
        for size in (599, 600, 601, 1199, 1200, 1201):
            root = 10**size
            self.assertEqual(square_root_digits(root * root, 0), "1" + "0" * size)
            self.assertEqual(square_root_digits(root * root - 1, 0), "9" * size)

    def test_places_limits(self):
        self.assertEqual(len(square_root_digits(2, MAX_PLACES)), MAX_PLACES + 2)
        for places in BAD_WHOLES + [MAX_PLACES + 1]:
            with self.subTest(places=places), self.assertRaises(ValueError):
                square_root_digits(2, places)

    def test_invalid_number(self):
        for number in BAD_WHOLES:
            with self.subTest(number=number), self.assertRaises(ValueError):
                square_root_digits(number, 2)


class NoLibraryRootTest(unittest.TestCase):
    def test_source_has_no_ready_made_root(self):
        """The task forbids root functions and fractional powers."""
        with open(inspect.getsourcefile(square_root), encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        banned = {"sqrt", "isqrt", "cbrt", "hypot", "dist"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                self.assertNotIn(node.attr, banned)
            elif isinstance(node, ast.Name):
                self.assertNotIn(node.id, banned)
            elif isinstance(node, ast.alias):
                self.assertNotIn(node.name, banned)
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
                is_float = isinstance(node.right, ast.Constant) and isinstance(node.right.value, float)
                self.assertFalse(is_float, "a fractional power is a ready-made root")


if __name__ == "__main__":
    unittest.main()
