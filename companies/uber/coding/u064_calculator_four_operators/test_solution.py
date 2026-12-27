"""Tests for u064. They import only public names from the module solution."""

import math
import random
import re
import unittest
from fractions import Fraction

from solution import (
    Operator,
    calculate,
    calculate_exact,
    calculate_stream,
    calculate_with_operators,
    calculate_with_parentheses,
)

EXAMPLES = [
    ("3+2*2", 7),
    (" 3/2 ", 1),
    (" 3+5 / 2 ", 5),
    ("10-2-3", 5),
    ("7/2*2", 6),
    ("1-7/2", -2),
    ("1-2*9/4", -3),
    ("42", 42),
]
INVALID = [
    "", "   ", "+", "1+", "*2", "-3", "+3", "2*-3", "1++2", "1 2", "1 + 2 3", "1 2+3",
    "1.5", "1a", "a", "1_0", "2^3", "1\t+2", "1\n", "1//2", "1**2", "\u0661+1", "1+\u00b2",
]
VALID_SHAPE = re.compile(r" *[0-9]+ *(?:[-+*/] *[0-9]+ *)*")


def truncate(left, right):
    return math.trunc(Fraction(left, right))


def exact(left, right):
    return Fraction(left, right)


def brute_force(text, divide):
    """Split at the last operator of the weakest kind and solve both sides."""
    for kind in ("+-", "*/"):
        cut = max(text.rfind(symbol) for symbol in kind)
        if cut >= 0:
            left = brute_force(text[:cut], divide)
            right = brute_force(text[cut + 1:], divide)
            symbol = text[cut]
            if symbol == "+":
                return left + right
            if symbol == "-":
                return left - right
            if symbol == "*":
                return left * right
            return divide(left, right)
    return int(text)


def outcome(function, *args):
    try:
        return function(*args)
    except (ValueError, ZeroDivisionError) as error:
        return type(error)


def spaced(rng, parts):
    return "".join(" " * rng.choice((0, 0, 1, 2)) + part for part in parts) + " " * rng.randrange(2)


def random_flat(rng):
    parts = [str(rng.randrange(13))]
    for _ in range(rng.randrange(9)):
        parts += [rng.choice("+-*/"), str(rng.randrange(13))]
    return spaced(rng, parts)


def random_tree(rng, depth):
    """Return (tokens, value, strength). Strength is 1 for a sum, 2 for a product, 3 for a unit."""
    if depth == 0 or rng.random() < 0.2:
        number = rng.randrange(10)
        return [str(number)], number, 3
    if rng.random() < 0.2:
        tokens, value, strength = random_tree(rng, depth - 1)
        if strength < 3:
            tokens = ["("] + tokens + [")"]
        sign = rng.choice("+-")
        return [sign] + tokens, -value if sign == "-" else value, 3
    left, left_value, left_strength = random_tree(rng, depth - 1)
    right, right_value, right_strength = random_tree(rng, depth - 1)
    symbol = rng.choice("+-*/")
    strength = 1 if symbol in "+-" else 2
    if left_strength < strength or rng.random() < 0.1:
        left = ["("] + left + [")"]
    if right_strength <= strength or rng.random() < 0.1:
        right = ["("] + right + [")"]
    if symbol == "+":
        value = left_value + right_value
    elif symbol == "-":
        value = left_value - right_value
    elif symbol == "*":
        value = left_value * right_value
    else:
        value = truncate(left_value, right_value)
    return left + [symbol] + right, value, strength


class CalculateTest(unittest.TestCase):
    def test_examples(self):
        for text, expected in EXAMPLES:
            with self.subTest(text=text):
                self.assertEqual(calculate(text), expected)

    def test_invalid(self):
        for text in INVALID:
            with self.subTest(text=text), self.assertRaises(ValueError):
                calculate(text)

    def test_wrong_type(self):
        for bad in (None, 12, b"1+2", ["1", "+", "2"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                calculate(bad)

    def test_zero(self):
        self.assertEqual(calculate("0"), 0)
        self.assertEqual(calculate("0/5"), 0)
        self.assertEqual(calculate("0*5-0"), 0)
        for text in ("4/0", "0/0", "1+4/0*2", "4/00"):
            with self.subTest(text=text), self.assertRaises(ZeroDivisionError):
                calculate(text)

    def test_leading_zeros(self):
        self.assertEqual(calculate("007+010"), 17)

    def test_rounding_after_a_minus(self):
        self.assertEqual(calculate("0-7/2"), -3)
        self.assertEqual(calculate("0-1/2"), 0)
        self.assertEqual(calculate("0-7/2*2"), -6)

    def test_large_values_stay_exact(self):
        big = 10**40 + 7
        self.assertEqual(calculate(f"{big}/3"), big // 3)
        self.assertEqual(calculate(f"0-{big}/3"), -(big // 3))
        self.assertEqual(calculate("9007199254740993/1"), 9007199254740993)

    def test_large_quotient_with_a_remainder(self):
        big = 10**60 + 1
        self.assertEqual(calculate(f"0-{big}/2"), -(big // 2))
        self.assertEqual(calculate(f"0-{big}*3/2"), -(3 * big // 2))

    def test_zero_term_is_still_divided(self):
        # A zero in the running term must not hide a zero divisor.
        for text in ("0*5/0", "1-0/0", "3-1/2/0"):
            with self.subTest(text=text), self.assertRaises(ZeroDivisionError):
                calculate(text)

    def test_number_with_many_digits(self):
        self.assertEqual(calculate("1" + "0" * 5000), 10**5000)

    def test_longest_expression(self):
        text = "1" + "+2*3-6/2" * 37_499
        text += " " * (300_000 - len(text))
        self.assertEqual(len(text), 300_000)
        self.assertEqual(calculate(text), 1 + 3 * 37_499)

    def test_32_bit_limits(self):
        self.assertEqual(calculate("2147483647"), 2**31 - 1)
        self.assertEqual(calculate("0-2147483647-1"), -(2**31))
        self.assertEqual(calculate("0-2147483647/2"), -1073741823)
        self.assertEqual(calculate("2147483646/2147483647"), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(64)
        for _ in range(4000):
            text = random_flat(rng)
            self.assertEqual(outcome(calculate, text), outcome(brute_force, text, truncate), text)

    def test_random_strings_are_accepted_only_when_valid(self):
        rng = random.Random(227)
        accepted = 0
        for _ in range(6000):
            text = "".join(rng.choice("123 +-*/") for _ in range(rng.randrange(7)))
            valid = VALID_SHAPE.fullmatch(text) is not None
            accepted += valid
            expected = brute_force(text, truncate) if valid else ValueError
            self.assertEqual(outcome(calculate, text), expected, repr(text))
        self.assertGreater(accepted, 200)


class StreamTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(calculate_stream(["1", "2+", "3"]), 15)

    def test_every_split(self):
        for text, expected in EXAMPLES:
            for i in range(len(text) + 1):
                for j in range(i, len(text) + 1):
                    chunks = [text[:i], text[i:j], text[j:]]
                    with self.subTest(chunks=chunks):
                        self.assertEqual(calculate_stream(iter(chunks)), expected)

    def test_space_between_chunks_still_splits_numbers(self):
        with self.assertRaises(ValueError):
            calculate_stream(["1 ", "2"])

    def test_invalid(self):
        for chunks in ([], [""], ["1+", ""], ["1+", 2], [None], [b"1"], ["1", ["2"]]):
            with self.subTest(chunks=chunks), self.assertRaises(ValueError):
                calculate_stream(chunks)
        with self.assertRaises(ZeroDivisionError):
            calculate_stream(["1/", "0", "0"])


class ExactTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(calculate_exact("1/3*3"), 1)
        self.assertEqual(calculate_exact("1-7/2"), Fraction(-5, 2))
        self.assertIsInstance(calculate_exact("4"), Fraction)

    def test_invalid(self):
        for text in INVALID + [None]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                calculate_exact(text)
        with self.assertRaises(ZeroDivisionError):
            calculate_exact("0/0")

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(1500):
            text = random_flat(rng)
            self.assertEqual(outcome(calculate_exact, text), outcome(brute_force, text, exact), text)


class ParenthesesTest(unittest.TestCase):
    def test_values(self):
        cases = EXAMPLES + [
            ("2*(3-5)", -4), ("-(1+2)", -3), ("2*-3", -6), ("--3", 3), ("2--3", 5), ("2-+-3", 5),
            ("(((7)))", 7), ("10-(2-3)", 11), ("8/(4/2)", 4), ("-7/2", -3), ("7/-2", -3),
            ("-7/-2", 3), ("(1-8)/2", -3), ("-(2)*(3)", -6), ("1-(2+3)*(4-6)/3", 4), (" ( 1 ) - 1 ", 0),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(calculate_with_parentheses(text), expected)

    def test_invalid(self):
        for text in (
            "", " ", "()", "(", ")", "(1", "1)", "(1))", "((1)", ")1(", "2(3)", "(2)(3)", "(2)3",
            "1+", "(1+)", "*1", "(*1)", "2*/3", "1 2", "-", "(-)", "[1]", "1^2", "\u0661", None, 5,
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                calculate_with_parentheses(text)

    def test_division_by_zero(self):
        for text in ("1/0", "1/(2-2)", "(1/0)", "1/-0"):
            with self.subTest(text=text), self.assertRaises(ZeroDivisionError):
                calculate_with_parentheses(text)

    def test_deep_nesting(self):
        depth = 100_000
        self.assertEqual(calculate_with_parentheses("(" * depth + "5" + ")" * depth), 5)
        self.assertEqual(calculate_with_parentheses("-(" * (depth + 1) + "5" + ")" * (depth + 1)), -5)
        self.assertEqual(calculate_with_parentheses("-" * (depth + 1) + "5"), -5)

    def test_random_trees(self):
        rng = random.Random(224)
        checked = 0
        while checked < 2500:
            try:
                tokens, value, _ = random_tree(rng, 5)
            except ZeroDivisionError:
                continue
            text = spaced(rng, tokens)
            self.assertEqual(calculate_with_parentheses(text), value, text)
            checked += 1


class OperatorTableTest(unittest.TestCase):
    def setUp(self):
        self.table = {
            "+": Operator(1, lambda a, b: a + b),
            "-": Operator(1, lambda a, b: a - b),
            "*": Operator(2, lambda a, b: a * b),
            "/": Operator(2, truncate),
            "^": Operator(3, lambda a, b: a**b, True),
        }

    def test_power_groups_from_the_right(self):
        cases = [("2^3^2", 512), ("2*3^2", 18), ("2^3*2", 16), ("10-2^3-1", 1), ("7", 7), ("1+2*3^2-4", 15)]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(calculate_with_operators(text, self.table), expected)

    def test_the_table_sets_the_precedence(self):
        table = {"+": Operator(5, lambda a, b: a + b), "*": Operator(-1, lambda a, b: a * b)}
        self.assertEqual(calculate_with_operators("2*3+4", table), 14)

    def test_long_chain_from_the_right(self):
        table = {"~": Operator(1, lambda a, b: b - a, True)}
        # Each step computes (rest - 1), so the final 7 loses one per symbol.
        self.assertEqual(calculate_with_operators("1~" * 50_000 + "7", table), 7 - 50_000)

    def test_invalid_expressions(self):
        for text in INVALID + ["(1)", "1%2", "1^", None]:
            if text == "2^3":
                continue
            with self.subTest(text=text), self.assertRaises(ValueError):
                calculate_with_operators(text, self.table)
        with self.assertRaises(ValueError):
            calculate_with_operators("1+2", {})
        with self.assertRaises(ZeroDivisionError):
            calculate_with_operators("1/0", self.table)

    def test_invalid_tables(self):
        def add(a, b):
            return a + b

        good = Operator(1, add)
        for table in (
            {"": good}, {"**": good}, {" ": good}, {"5": good}, {3: good}, {"+": add},
            {"+": Operator(True, add)}, {"+": Operator(1.5, add)}, {"+": Operator(1, None)},
            {"+": good, "-": Operator(1, add, True)},
        ):
            with self.subTest(table=table), self.assertRaises(ValueError):
                calculate_with_operators("1", table)

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(2000):
            text = random_flat(rng)
            actual = outcome(calculate_with_operators, text, self.table)
            self.assertEqual(actual, outcome(brute_force, text, truncate), text)


class AdversarialTest(unittest.TestCase):
    def test_lookalike_characters_are_invalid(self):
        # Full-width digits, a minus sign, a times sign and a no-break space.
        for text in ("\uff11+1", "3\u22121", "3\u00d72", "1\u00a0+2", "1+2\r\n"):
            for function in (calculate, calculate_exact, calculate_with_parentheses):
                with self.subTest(text=text, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(text)

    def test_long_product_chain_rounds_at_each_division(self):
        # Every pair maps 7 to 3 and then to 6, and after that 6 stays 6.
        self.assertEqual(calculate("7" + "/2*2" * 50_000), 6)
        self.assertEqual(calculate("0-7" + "/2*2" * 50_000), -6)

    def test_stream_of_single_characters(self):
        text = " 0070 / 8 - 12*3 "
        self.assertEqual(calculate_stream(iter(text)), 8 - 36)

    def test_outer_product_survives_a_parenthesis(self):
        self.assertEqual(calculate_with_parentheses("100-7*-(3-10)/2"), 100 - 24)
        self.assertEqual(calculate_with_parentheses("0-7/(1+1)*(2)"), -6)


if __name__ == "__main__":
    unittest.main()
