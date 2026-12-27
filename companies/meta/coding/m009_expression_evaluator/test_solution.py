"""Tests for m009. They use only the public names of the module solution."""

import itertools
import random
import re
import unittest
from fractions import Fraction

from solution import (
    INVALID,
    MAX_DECIMAL_PLACES,
    Operator,
    calculate,
    calculate_with_parentheses,
    calculate_with_power,
    evaluate_line,
    evaluate_with_operators,
)

MAX_POWER_BITS = 100_000  # Assumption 12 in question.md.

FLAT_GRAMMAR = re.compile(r" *[0-9]+( *[-+*/] *[0-9]+)* *")


def truncate(numerator, denominator):
    """Independent truncating division through an exact fraction."""
    if denominator == 0:
        raise ValueError("division by zero")
    return int(Fraction(numerator) / denominator)


def real_divide(numerator, denominator):
    if denominator == 0:
        raise ValueError("division by zero")
    return Fraction(numerator) / denominator


def brute_flat(text, divide):
    """Quadratic brute force: split at the last operator that runs last."""
    for symbols in ("+-", "*/"):
        cut = max(text.rfind(symbol) for symbol in symbols)
        if cut >= 0:
            left = brute_flat(text[:cut], divide)
            right = brute_flat(text[cut + 1:], divide)
            symbol = text[cut]
            if symbol == "+":
                return left + right
            if symbol == "-":
                return left - right
            return left * right if symbol == "*" else divide(left, right)
    return int(text)


class Oracle:
    """An integer whose Python operators follow the rules of the question."""

    def __init__(self, value):
        self.value = value

    def __add__(self, other):
        return Oracle(self.value + other.value)

    def __sub__(self, other):
        return Oracle(self.value - other.value)

    def __mul__(self, other):
        return Oracle(self.value * other.value)

    def __truediv__(self, other):
        return Oracle(truncate(self.value, other.value))

    def __neg__(self):
        return Oracle(-self.value)

    def __pow__(self, other):
        base, exponent = self.value, other.value
        if exponent < 0:
            raise ValueError("negative exponent")
        if abs(base) > 1 and exponent * base.bit_length() > MAX_POWER_BITS:
            raise ValueError("too large")
        return Oracle(base**exponent)


def python_value(text):
    """Let Python's own parser fix the grouping. The text is built here."""
    source = re.sub(r"([0-9]+)", r"Oracle(\1)", text).replace("^", "**")
    return eval(source.strip(), {"Oracle": Oracle}).value


def outcome(function, *arguments):
    try:
        return function(*arguments)
    except ValueError:
        return "ValueError"


def random_flat(rng):
    parts = [str(rng.randint(0, 30))]
    for _ in range(rng.randint(0, 8)):
        parts += [rng.choice("+-*/"), str(rng.randint(0, 12))]
    return "".join(part + " " * rng.choice((0, 0, 1, 2)) for part in parts)


def random_nested(rng, depth, symbols):
    choice = rng.random()
    if depth == 0 or choice < 0.2:
        return str(rng.randint(0, 9))
    if choice < 0.35:
        return "-" + random_nested(rng, depth - 1, symbols)
    if choice < 0.55:
        return "( " + random_nested(rng, depth - 1, symbols) + ")"
    left = random_nested(rng, depth - 1, symbols)
    right = random_nested(rng, depth - 1, symbols)
    return left + rng.choice(("", " ")) + rng.choice(symbols) + right


class CalculateTest(unittest.TestCase):
    def test_source_examples(self):
        for text, expected in [
            ("3+2*2", 7),
            (" 3/2 ", 1),
            (" 3/2", 1),
            (" 3+5 / 2", 5),
            ("10/2+1*3+5", 13),
        ]:
            with self.subTest(text=text):
                self.assertEqual(calculate(text), expected)

    def test_values(self):
        for text, expected in [
            ("0", 0),
            ("  42  ", 42),
            ("007", 7),
            ("1-2-3", -4),
            ("100/10/5", 2),
            ("7/2*2", 6),
            ("2*7/2", 7),
            ("0-7/2", -3),
            ("1-7/2", -2),
            ("0/5", 0),
            ("2147483647", 2147483647),
            ("0-2147483647-1", -2147483648),
        ]:
            with self.subTest(text=text):
                self.assertEqual(calculate(text), expected)

    def test_invalid(self):
        for text in [
            "", "   ", "1++2", "*1+2", "1+", "-1+2", "+1", "1 2", "1 2+3",
            "1/0", "5/0*0", "1+2/(3)", "(1)", "1a", "1.5", "1\t+2", "1\n",
            "2^3", "\u0661", "\u00b2", "1+\u0661",
        ]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    calculate(text)

    def test_random_against_brute_force(self):
        rng = random.Random(9)
        for _ in range(4000):
            text = random_flat(rng)
            expected = outcome(brute_flat, text, truncate)
            self.assertEqual(outcome(calculate, text), expected, text)

    def test_random_strings_against_grammar(self):
        rng = random.Random(90)
        valid = 0
        for _ in range(8000):
            size = rng.randint(0, 7)
            text = "".join(rng.choice("012 +-*/") for _ in range(size))
            if FLAT_GRAMMAR.fullmatch(text):
                valid += 1
                expected = outcome(brute_flat, text, truncate)
            else:
                expected = "ValueError"
            self.assertEqual(outcome(calculate, text), expected, repr(text))
        self.assertGreater(valid, 300)

    def test_longest_inputs(self):
        self.assertEqual(calculate("1+" * 49_999 + "1"), 50_000)
        self.assertEqual(calculate("1*" * 49_999 + "1"), 1)
        self.assertEqual(calculate(" " * 99_999 + "8"), 8)


class DivideTest(unittest.TestCase):
    def test_signs(self):
        for pair, expected in [
            ((7, 2), 3), ((-7, 2), -3), ((7, -2), -3), ((-7, -2), 3),
            ((0, -5), 0), ((-1, 2), 0), ((6, -3), -2),
        ]:
            with self.subTest(pair=pair):
                self.assertEqual(calculate_with_parentheses("({})/({})".format(*pair)), expected)

    def test_large_values_stay_exact(self):
        self.assertEqual(calculate_with_parentheses(f"-{10**30 + 1}/1"), -(10**30 + 1))

    def test_zero_denominator(self):
        with self.assertRaises(ValueError):
            calculate_with_parentheses("1/0")


class EvaluateLineTest(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(evaluate_line("10/2+1*3+5"), "13")
        for text in ("1++2", "*1+2", "1+", "-1+2"):
            with self.subTest(text=text):
                self.assertEqual(evaluate_line(text), "Invalid")
        self.assertEqual(INVALID, "Invalid")

    def test_formatting(self):
        self.assertEqual(MAX_DECIMAL_PLACES, 12)
        for text, expected in [
            (" 3/2 ", "1.5"),
            ("0-3/2", "-1.5"),
            ("1/8", "0.125"),
            ("1/20", "0.05"),
            ("1/3", "0.333333333333"),
            ("2/3", "0.666666666667"),
            ("1/3*3", "1"),
            ("1/10+2/10", "0.3"),
            ("1/3+1/3+1/3", "1"),
            ("7/2*2", "7"),
            ("0/7", "0"),
            ("0-0", "0"),
            ("1/1000000000000", "0.000000000001"),
            ("1/2000000000000", "0"),  # An exact tie goes to the even digit.
            ("3/2000000000000", "0.000000000002"),
            ("0-1/10000000000000", "0"),  # The text is never "-0".
            ("9007199254740993", "9007199254740993"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(evaluate_line(text), expected)

    def test_invalid(self):
        for text in ("", "  ", "1 2", "4/0", "4/0*0", "(1)", "1.5", "x",
                     "\u0661", "1\n"):
            with self.subTest(text=text):
                self.assertEqual(evaluate_line(text), "Invalid")

    def test_result_with_thousands_of_digits(self):
        text = "*".join(["1000000000"] * 1000)
        self.assertEqual(evaluate_line(text), "1" + "0" * 9000)
        self.assertEqual(evaluate_line(text + "+1/2"), "1" + "0" * 9000 + ".5")

    def test_random_against_brute_force(self):
        rng = random.Random(19)
        half_unit = Fraction(1, 2 * 10**12)
        for _ in range(3000):
            text = random_flat(rng)
            printed = evaluate_line(text)
            value = outcome(brute_flat, text, real_divide)
            if value == "ValueError":
                self.assertEqual(printed, "Invalid", text)
                continue
            self.assertRegex(printed, r"\A-?[0-9]+(\.[0-9]{0,11}[1-9])?\Z")
            self.assertLessEqual(abs(Fraction(printed) - value), half_unit)
            if value == int(value):
                self.assertEqual(printed, str(int(value)), text)

    def test_long_input(self):
        self.assertEqual(evaluate_line("1/2+" * 24_999 + "1/2"), "12500")


class ParenthesesTest(unittest.TestCase):
    def test_source_examples(self):
        for text, expected in [
            ("(1+(4+5+2)-3)+(6+8)", 23),
            ("3+2*2", 7),
            (" 3/2 ", 1),
            ("10/2+1*3+5", 13),
        ]:
            with self.subTest(text=text):
                self.assertEqual(calculate_with_parentheses(text), expected)

    def test_values(self):
        for text, expected in [
            ("((5))", 5),
            ("2*(3+4)*5", 70),
            ("10-(2-3)", 11),
            ("20/(2*5)", 2),
            ("(-3)", -3),
            ("1+(-2)*3", -5),
            ("-(2+3)", -5),
            ("1--2", 3),
            ("--5", 5),
            ("- - 5", 5),
            ("2*-3", -6),
            ("(0-7)/2", -3),
            ("-7/2", -3),
            ("7/-2", -3),
        ]:
            with self.subTest(text=text):
                self.assertEqual(calculate_with_parentheses(text), expected)

    def test_invalid(self):
        for text in [
            "", "()", "(", ")", "(1", "1)", "(1+2))", "((1+2)", "2(3)",
            "(1)(2)", "(1)2", "1+()", "(1+)", "+1", "1+ +2", "1-+2", "-",
            "1-", "1*/2", "1/(2-2)", "2^3", "1 2", "[1]", "\u0661",
        ]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    calculate_with_parentheses(text)

    def test_deep_input(self):
        deep = "(" * 49_000 + "7" + ")" * 49_000
        self.assertEqual(calculate_with_parentheses(deep), 7)
        nested = "1-(" * 20_000 + "1" + ")" * 20_000
        self.assertEqual(calculate_with_parentheses(nested), 1)
        self.assertEqual(calculate_with_parentheses("-" * 99_999 + "7"), -7)

    def test_agrees_with_flat_version(self):
        rng = random.Random(29)
        for _ in range(1500):
            text = random_flat(rng)
            self.assertEqual(
                outcome(calculate_with_parentheses, text),
                outcome(brute_flat, text, truncate),
                text,
            )

    def test_random_against_python_grouping(self):
        rng = random.Random(39)
        for _ in range(3000):
            text = random_nested(rng, 5, "+-*/")
            self.assertEqual(
                outcome(calculate_with_parentheses, text),
                outcome(python_value, text),
                text,
            )


class PowerTest(unittest.TestCase):
    def test_values(self):
        for text, expected in [
            ("2^3", 8),
            ("2^3^2", 512),
            ("(2^3)^2", 64),
            ("2*3^2", 18),
            ("-2^2", -4),
            ("(-2)^2", 4),
            ("(-2)^3", -8),
            ("0^0", 1),
            ("5^0", 1),
            ("2^(1+2)*2", 16),
            ("2^--3", 8),
            ("1^999999999", 1),
            ("(-1)^999999999", -1),
            ("0^999999999", 0),
        ]:
            with self.subTest(text=text):
                self.assertEqual(calculate_with_power(text), expected)

    def test_invalid(self):
        for text in ("2^-1", "1^-1", "2^", "^2", "2^^3", "9^9^9"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    calculate_with_power(text)

    def test_size_limit_boundary(self):
        # The base 2 has bit length 2, so the last allowed exponent is half.
        last = MAX_POWER_BITS // 2
        self.assertEqual(calculate_with_power(f"2^{last}"), 2**last)
        with self.assertRaises(ValueError):
            calculate_with_power(f"2^{last + 1}")

    def test_random_against_python_grouping(self):
        rng = random.Random(49)
        numbers = 0
        for _ in range(3000):
            text = random_nested(rng, 4, "+-*/^")
            actual = outcome(calculate_with_power, text)
            # Compare outside assertEqual, since a huge value cannot be printed.
            self.assertTrue(actual == outcome(python_value, text), text)
            numbers += actual != "ValueError"
        self.assertGreater(numbers, 1500)


class AdversarialTest(unittest.TestCase):
    def test_every_short_string(self):
        for size in range(6):
            for characters in itertools.product("02 -*/", repeat=size):
                text = "".join(characters)
                expected = "ValueError"
                if FLAT_GRAMMAR.fullmatch(text):
                    expected = outcome(brute_flat, text, truncate)
                if outcome(calculate, text) != expected:
                    self.fail(f"{text!r} should give {expected}")

    def test_lookalike_characters(self):
        # A full-width one, a no-break space, a minus sign and a vertical tab.
        for text in ("\uff11", "1\u00a0+2", "3\u22122", "1\v+2"):
            for function in (calculate, calculate_with_parentheses, calculate_with_power):
                with self.subTest(text=text, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(text)
            self.assertEqual(evaluate_line(text), "Invalid")

    def test_minus_next_to_power(self):
        for text, expected in [("2--2^2", 6), ("-(-2)^2", -4), ("2*-3^2", -18),
                               ("--2^2", 4), ("2^3-1", 7), ("-2^2*3", -12)]:
            with self.subTest(text=text):
                self.assertEqual(calculate_with_power(text), expected)

    def test_long_power_chain(self):
        self.assertEqual(calculate_with_power("1^" * 49_999 + "1"), 1)


class CustomOperatorTest(unittest.TestCase):
    def test_other_precedence(self):
        # Addition binds tighter than multiplication here.
        table = {
            "+": Operator(2, lambda left, right: left + right),
            "*": Operator(1, lambda left, right: left * right),
        }
        self.assertEqual(evaluate_with_operators("2*3+4", table), 14)
        self.assertEqual(evaluate_with_operators("(2*3)+4", table), 10)

    def test_associativity(self):
        def subtract(left, right):
            return left - right

        left = {"~": Operator(1, subtract)}
        right = {"~": Operator(1, subtract, True)}
        self.assertEqual(evaluate_with_operators("9~4~3", left), 2)
        self.assertEqual(evaluate_with_operators("9~4~3", right), 8)

    def test_unary_minus_needs_minus_in_table(self):
        plus = {"+": Operator(1, lambda left, right: left + right)}
        with self.assertRaises(ValueError):
            evaluate_with_operators("-1", plus)

    def test_unary_minus_precedence(self):
        def table(precedence):
            return {
                "-": Operator(1, lambda left, right: left - right),
                "@": Operator(precedence, lambda left, right: left * left + right),
            }

        level = 3  # Assumption 13 in question.md.
        self.assertEqual(evaluate_with_operators("-2@1", table(level)), 5)
        self.assertEqual(evaluate_with_operators("-2@1", table(level + 1)), -5)

    def test_zero_division_in_custom_function(self):
        table = {"%": Operator(2, lambda left, right: left % right)}
        self.assertEqual(evaluate_with_operators("17%5", table), 2)
        with self.assertRaises(ValueError):
            evaluate_with_operators("17%0", table)

    def test_bad_tables(self):
        def add(left, right):
            return left + right

        for symbol in ("", "++", "3", "(", ")", " ", "\t"):
            with self.subTest(symbol=symbol):
                with self.assertRaises(ValueError):
                    evaluate_with_operators("1", {symbol: Operator(1, add)})
        for precedence in (0, -1):
            with self.subTest(precedence=precedence):
                with self.assertRaises(ValueError):
                    evaluate_with_operators("1", {"+": Operator(precedence, add)})

    def test_mixed_grouping_at_one_precedence(self):
        def add(left, right):
            return left + right

        mixed = {"+": Operator(1, add), "~": Operator(1, add, True)}
        with self.assertRaises(ValueError):
            evaluate_with_operators("1", mixed)
        split = {"+": Operator(1, add), "~": Operator(2, add, True)}
        self.assertEqual(evaluate_with_operators("1+2~3", split), 6)

    def test_empty_table(self):
        self.assertEqual(evaluate_with_operators("(4)", {}), 4)
        with self.assertRaises(ValueError):
            evaluate_with_operators("1+2", {})


if __name__ == "__main__":
    unittest.main()
