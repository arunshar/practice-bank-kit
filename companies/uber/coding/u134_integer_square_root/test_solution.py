import ast
import inspect
import random
import unittest
from fractions import Fraction

from solution import (
    integer_square_root,
    integer_square_root_second_method,
    is_perfect_square,
    square_root_digits,
)

LARGEST = 2147483647
BOTH = (integer_square_root, integer_square_root_second_method)
BAD_WHOLES = (-1, -(10**30), 4.0, True, False, "4", None)


def brute(x):
    """Count up until the next square is too large."""
    root = 0
    while (root + 1) * (root + 1) <= x:
        root += 1
    return root


class RootTests(unittest.TestCase):
    def check(self, x, expected):
        for function in BOTH:
            with self.subTest(function=function.__name__, x=x):
                result = function(x)
                self.assertEqual(result, expected)
                self.assertIs(type(result), int)

    def test_source_examples(self):
        self.check(4, 2)
        self.check(8, 2)

    def test_own_examples_and_named_edge_cases(self):
        self.check(0, 0)
        self.check(1, 1)
        self.check(2, 1)
        self.check(3, 1)
        self.check(9, 3)
        self.check(LARGEST, 46340)

    def test_around_the_largest_square_in_range(self):
        self.check(46340 * 46340, 46340)
        self.check(46340 * 46340 - 1, 46339)

    def test_every_small_number(self):
        for x in range(3000):
            expected = brute(x)
            self.assertEqual(integer_square_root(x), expected)
            self.assertEqual(integer_square_root_second_method(x), expected)

    def test_random_against_counting_up(self):
        rng = random.Random(134)
        for _ in range(100):
            x = rng.randint(0, 10**7)
            self.check(x, brute(x))

    def test_next_to_squares_over_the_whole_range(self):
        rng = random.Random(69)
        for _ in range(1500):
            root = rng.randint(2, 46340)
            self.check(root * root - 1, root - 1)
            self.check(root * root, root)
            self.check(min(LARGEST, root * root + 2 * root), root)

    def test_next_to_every_power_of_two(self):
        # Halving steps and the first Newton guesses change their length here.
        for exponent in range(1, 64):
            power = 1
            for _ in range(exponent):
                power *= 2
            for x in (power - 1, power, power + 1):
                for function in BOTH:
                    root = function(x)
                    with self.subTest(function=function.__name__, x=x):
                        self.assertLessEqual(root * root, x)
                        self.assertGreater((root + 1) * (root + 1), x)

    def test_numbers_beyond_the_source_limit(self):
        for root in (2**32 + 1, 10**20, 3**100):
            self.check(root * root - 1, root - 1)
            self.check(root * root, root)

    def test_invalid(self):
        for x in BAD_WHOLES:
            for function in BOTH + (is_perfect_square,):
                with self.subTest(function=function.__name__, x=x):
                    with self.assertRaises(ValueError):
                        function(x)


class PerfectSquareTests(unittest.TestCase):
    def test_examples(self):
        self.assertIs(is_perfect_square(16), True)
        self.assertIs(is_perfect_square(8), False)
        self.assertIs(is_perfect_square(0), True)

    def test_small_numbers(self):
        squares = {root * root for root in range(60)}
        for x in range(3000):
            self.assertIs(is_perfect_square(x), x in squares)

    def test_where_a_float_root_rounds_up(self):
        root = 2**26 + 1
        self.assertIs(is_perfect_square(root * root), True)
        self.assertIs(is_perfect_square(root * root - 1), False)


class DigitsTests(unittest.TestCase):
    def test_examples(self):
        for x, places, expected in (
            (8, 2, "2.82"),
            (8, 0, "2"),
            (4, 3, "2.000"),
            (0, 2, "0.00"),
            (1, 1, "1.0"),
            (2, 30, "1.414213562373095048801688724209"),
            (99, 1, "9.9"),
        ):
            with self.subTest(x=x, places=places):
                self.assertEqual(square_root_digits(x, places), expected)

    def test_zeros_right_after_the_point_and_digits_near_the_next_integer(self):
        for x, places, expected in (
            (101, 1, "10.0"),
            (101, 3, "10.049"),
            (10001, 4, "100.0049"),
            (2147395599, 4, "46339.9999"),
            (2147395599, 5, "46339.99998"),
        ):
            with self.subTest(x=x, places=places):
                self.assertEqual(square_root_digits(x, places), expected)

    def test_random_digits_are_cut_off(self):
        rng = random.Random(39)
        for _ in range(300):
            x, places = rng.randint(0, LARGEST), rng.randint(1, 12)
            text = square_root_digits(x, places)
            self.assertEqual(len(text.split(".")[1]), places)
            shown, step = Fraction(text), Fraction("0." + "0" * (places - 1) + "1")
            self.assertLessEqual(shown * shown, x)
            self.assertGreater((shown + step) * (shown + step), x)

    def test_limits(self):
        self.assertEqual(len(square_root_digits(LARGEST, 1000)), 5 + 1 + 1000)
        for places in BAD_WHOLES + (1001,):
            with self.subTest(places=places), self.assertRaises(ValueError):
                square_root_digits(2, places)
        for x in BAD_WHOLES + (LARGEST + 1,):
            with self.subTest(x=x), self.assertRaises(ValueError):
                square_root_digits(x, 2)


class RuleTests(unittest.TestCase):
    def test_no_exponent_or_ready_made_root(self):
        """The task forbids exponent functions and operators."""
        with open(inspect.getsourcefile(integer_square_root), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        banned = {"pow", "sqrt", "isqrt", "cbrt", "exp", "exp2", "log", "log2", "hypot"}
        for node in ast.walk(tree):
            self.assertNotIsInstance(node, ast.Pow)
            if isinstance(node, ast.Attribute):
                self.assertNotIn(node.attr, banned)
            elif isinstance(node, ast.Name):
                self.assertNotIn(node.id, banned)
            elif isinstance(node, ast.alias):
                self.assertNotIn(node.name, banned)


if __name__ == "__main__":
    unittest.main()
