"""Tests for d022. The reference below rewrites a token list step by step."""

import random
import unittest
from fractions import Fraction

from solution import (
    calculate,
    calculate_exact,
    calculate_signed,
    calculate_with_parentheses,
)

ALL_FUNCTIONS = (
    calculate,
    calculate_exact,
    calculate_signed,
    calculate_with_parentheses,
)


def truncated(left, right):
    # int() on a Fraction drops the fraction exactly, without floats.
    return int(Fraction(left, right))


def exact(left, right):
    return Fraction(left) / Fraction(right)


def reduce_flat(tokens, divide):
    """Replace one 'a op b' at a time, high rank first, leftmost first."""
    tokens = list(tokens)
    for rank in ("*/", "+-"):
        index = 1
        while index < len(tokens):
            if tokens[index] not in rank:
                index += 2
                continue
            left, operator, right = tokens[index - 1:index + 2]
            if operator == "*":
                value = left * right
            elif operator == "/":
                value = divide(left, right)
            elif operator == "+":
                value = left + right
            else:
                value = left - right
            tokens[index - 1:index + 2] = [value]
    return tokens[0]


def reference(tokens, divide):
    """Evaluate the innermost group first, then the flat list that is left."""
    tokens = list(tokens)
    while ")" in tokens:
        close = tokens.index(")")
        start = close
        while tokens[start] != "(":
            start -= 1
        tokens[start:close + 1] = [reduce_flat(tokens[start + 1:close], divide)]
    return reduce_flat(tokens, divide)


def outcome(function, *args):
    try:
        return function(*args)
    except ZeroDivisionError:
        return "division by zero"


def random_flat(rng, low, high, max_numbers=8):
    tokens = [rng.randint(low, high)]
    for _ in range(rng.randrange(max_numbers)):
        tokens += [rng.choice("+-*/"), rng.randint(low, high)]
    return tokens


def random_grouped(rng, depth):
    tokens = []
    for position in range(rng.randint(1, 4)):
        if position:
            tokens.append(rng.choice("+-*/"))
        if depth and rng.random() < 0.4:
            tokens += ["("] + random_grouped(rng, depth - 1) + [")"]
        else:
            tokens.append(rng.randint(0, 12))
    return tokens


def render(rng, tokens):
    """Write tokens with random spaces and random operator spellings."""
    spellings = {"-": "-\u2212", "*": "*\u00d7", "/": "/\u00f7"}
    parts = []
    for token in tokens:
        text = str(token)
        parts.append(rng.choice(spellings.get(text, [text])))
        parts.append(" " * rng.choice((0, 0, 1, 2)))
    return "".join(parts)


class CalculateTests(unittest.TestCase):
    def check(self, function, cases):
        for expression, expected in cases:
            with self.subTest(expression=expression):
                self.assertEqual(function(expression), expected)

    def test_question_examples(self):
        self.check(calculate, [
            ("3+2*2", 7), ("3 + 2 \u00d7 2", 7), ("14-3/2", 13), ("8/3*3", 6),
            ("2-3-4", -5), ("0-7/2", -3), ("42", 42),
        ])

    def test_order_of_operations(self):
        self.check(calculate, [
            ("2*3+4", 10), ("2+3*4-5", 9), ("100/10/5", 2), ("2*3*4", 24),
            ("7-6/3*2", 3), ("1-2*3-4*5", -25), ("6/4*2", 2), ("2*6/4", 3),
        ])

    def test_printed_signs(self):
        self.check(calculate, [
            ("9\u22124", 5), ("9\u00d74", 36), ("9\u00f74", 2),
            ("9*2\u22128\u00f74\u00d73", 12),
        ])

    def test_spaces_zeros_and_long_numbers(self):
        self.check(calculate, [
            ("  12  ", 12), (" 1 +  1 ", 2), ("007+1", 8), ("0", 0),
            ("0*5", 0), ("0/5", 0), ("0-1/2", 0), ("10-10", 0), ("123+45", 168),
            ("9" * 100, 10 ** 100 - 1),
        ])

    def test_division_is_exact_for_large_numbers(self):
        # A float cannot hold these numbers.
        self.assertEqual(calculate("9007199254740993/1"), 9007199254740993)
        self.assertEqual(calculate("0-9007199254740993/1"), -9007199254740993)
        self.assertEqual(calculate_signed("-9007199254740993/1"), -9007199254740993)

    def test_division_by_zero(self):
        for function in ALL_FUNCTIONS:
            for expression in ("5/0", "0/0", "1+4/0*2", "3/00"):
                with self.subTest(function=function.__name__, expression=expression):
                    with self.assertRaises(ZeroDivisionError):
                        function(expression)

    def test_malformed_everywhere(self):
        bad = [
            "", "   ", "+", "3+", "3*", "*3", "/3", "3**2", "3*/2", "1 2",
            "1+2 3", "1.5", "2^3", "a", "1+a", "1,000", "1_000", "1\t+1", "1+1\n",
            "\u0663+1", "\u00b2", "\uff11", "3---2", "()", "(", ")", "1)", "(1",
            "2(3)", "(1)(2)", "(1)2", "1+()", "(1+)", ")1(", "((1)", "(1))",
            "(1+)2", "()2", "2(+3)", "(1)(+2)",
        ]
        for function in ALL_FUNCTIONS:
            for expression in bad:
                with self.subTest(function=function.__name__, expression=expression):
                    with self.assertRaises(ValueError):
                        function(expression)

    def test_grammar_limits_of_each_function(self):
        for function in (calculate, calculate_exact, calculate_with_parentheses):
            for expression in ("-3", "+3", "2*-3", "3--2", "3+-2"):
                with self.subTest(function=function.__name__, expression=expression):
                    with self.assertRaises(ValueError):
                        function(expression)
        for function in (calculate, calculate_exact, calculate_signed):
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function("(1+2)")
        for expression in ("(-3)", "-(3)", "2*(-3)"):
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    calculate_with_parentheses(expression)

    def test_exact(self):
        self.check(calculate_exact, [
            ("7/2", Fraction(7, 2)), ("1/3*3", Fraction(1)),
            ("1/2+1/3", Fraction(5, 6)), ("1-3/2", Fraction(-1, 2)),
            ("4\u00f72", Fraction(2)), ("5", Fraction(5)),
        ])
        self.assertIsInstance(calculate_exact("5"), Fraction)

    def test_signed(self):
        self.check(calculate_signed, [
            ("-7/2", -3), ("7/-2", -3), ("-7/-2", 3), ("3--2", 5), ("3+-2", 1),
            ("3-+2", 1), ("2*-3", -6), ("+4", 4), ("- 5 + 6", 1), ("-1/2", 0),
            ("\u22128\u00f7\u22123", 2), ("-6/3", -2), ("3+2*2", 7), ("-0", 0),
        ])
        for expression in ("--3", "3---2", "2*--3", "-", "3+-", "-*3", "*-3"):
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    calculate_signed(expression)

    def test_parentheses(self):
        self.check(calculate_with_parentheses, [
            ("2*(3+4)", 14), ("(1-8)/2", -3), ("((5))", 5), ("(2+3)*(4-6)", -10),
            ("10-(2-(3-4))", 7), ("8/(1+3)/2", 1), ("7/(1-3)", -3),
            ("(1-8)/(0-2)", 3), (" ( 1 + 2 ) \u00d7 3 ", 9), ("3+2*2", 7),
            ("20-2*(3+4)*1", 6), ("5-(1+2)", 2),
        ])
        with self.assertRaises(ZeroDivisionError):
            calculate_with_parentheses("1/(2-2)")

    def test_long_and_deep_inputs(self):
        count = 100_000
        self.assertEqual(calculate("+".join(["1"] * count)), count)
        self.assertEqual(calculate("5" + "-2*3/3" * count), 5 - 2 * count)
        deep = "(" * count + "1" + "+1)" * count
        self.assertEqual(calculate_with_parentheses(deep), count + 1)

    def test_lookalike_characters_are_rejected(self):
        # Blank characters, a fullwidth plus, an en dash, a fraction slash,
        # a middle dot and a Devanagari digit.
        for char in "\u00a0\u2003\r\uff0b\u2013\u2044\u00b7\u0967":
            for function in ALL_FUNCTIONS:
                with self.subTest(function=function.__name__, char=char):
                    with self.assertRaises(ValueError):
                        function("1" + char + "1")

    def test_state_is_reset_between_terms_and_groups(self):
        self.check(calculate, [("9/2-9/2", 0), ("0*9+9", 9), ("1-0*5-2", -1)])
        self.check(calculate_signed, [("0--0", 0), ("-7/2*2", -6), ("1--7/2", 4)])
        self.check(calculate_with_parentheses, [
            ("1-(2-3)/2*(4)", 1), ("9/(4-1)-(0-9)/2", 7), ("(0-7)/2*2", -6),
        ])

    def test_random_flat_against_reference(self):
        rng = random.Random(22)
        for _ in range(6000):
            tokens = random_flat(rng, 0, 15)
            text = render(rng, tokens)
            whole = outcome(reference, tokens, truncated)
            self.assertEqual(outcome(calculate, text), whole, text)
            self.assertEqual(outcome(calculate_with_parentheses, text), whole, text)
            self.assertEqual(
                outcome(calculate_exact, text), outcome(reference, tokens, exact), text)

    def test_random_signed_against_reference(self):
        rng = random.Random(23)
        for _ in range(6000):
            tokens = random_flat(rng, -12, 12)
            text = render(rng, tokens)
            self.assertEqual(
                outcome(calculate_signed, text),
                outcome(reference, tokens, truncated), text)

    def test_random_groups_against_reference(self):
        rng = random.Random(24)
        for _ in range(6000):
            tokens = random_grouped(rng, 3)
            text = render(rng, tokens)
            self.assertEqual(
                outcome(calculate_with_parentheses, text),
                outcome(reference, tokens, truncated), text)


if __name__ == "__main__":
    unittest.main()
