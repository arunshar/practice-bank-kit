"""Tests for u009. The reference evaluators below are slow on purpose."""

import random
import re
import unittest

from solution import (
    calculate,
    calculate_four_operators,
    evaluate,
    evaluate_or_none,
)

# ---------------------------------------------------------------------------
# Slow references
# ---------------------------------------------------------------------------

_ARG = r"(-?[0-9]+|#[0-9]+#)"
_INNERMOST = re.compile(r"(add|sub) *\( *" + _ARG + " *, *" + _ARG + r" *\)")
_WHOLE = re.compile(" *" + _ARG + " *")


def brute_calls(text):
    """Rewrite one innermost call at a time. Return None for malformed text.

    Each finished call becomes a marker such as #0#, so its value can never
    merge with the characters next to it.
    """
    if "#" in text:
        return None
    values = []

    def number(token):
        return values[int(token[1:-1])] if token[0] == "#" else int(token)

    while True:
        match = _INNERMOST.search(text)
        if match is None:
            break
        a, b = number(match.group(2)), number(match.group(3))
        values.append(a + b if match.group(1) == "add" else a - b)
        text = f"{text[:match.start()]}#{len(values) - 1}#{text[match.end():]}"
    whole = _WHOLE.fullmatch(text)
    return None if whole is None else number(whole.group(1))


def brute_infix(text, operators, sign_allowed=True):
    """Split at the last top-level operator of the lowest rank."""
    text = text.strip(" ")
    if re.fullmatch("[0-9]+", text):
        return int(text)
    depth = 0
    before = ""  # last character that is not a space
    cuts = {"+-": None, "*/": None}
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                raise ValueError(text)
        elif ch in operators and depth == 0 and before and before in "0123456789)":
            cuts["+-" if ch in "+-" else "*/"] = i
        if ch != " ":
            before = ch
    if depth:
        raise ValueError(text)
    cut = cuts["+-"] if cuts["+-"] is not None else cuts["*/"]
    if cut is not None:
        a = brute_infix(text[:cut], operators, sign_allowed)
        b = brute_infix(text[cut + 1:], operators, False)
        if text[cut] == "+":
            return a + b
        if text[cut] == "-":
            return a - b
        if text[cut] == "*":
            return a * b
        if b == 0:
            raise ZeroDivisionError
        return abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
    if sign_allowed and text.startswith("-"):
        return -brute_infix(text[1:], operators, False)
    if text.startswith("(") and text.endswith(")"):
        return brute_infix(text[1:-1], operators, True)
    raise ValueError(text)


def outcome(function, *args):
    """The returned value, or the word error. Both error types count alike."""
    try:
        return function(*args)
    except (ValueError, ZeroDivisionError):
        return "error"


# ---------------------------------------------------------------------------
# Random inputs
# ---------------------------------------------------------------------------

def pad(rng):
    return " " * rng.choice((0, 0, 0, 1, 2))


def random_call(rng, depth):
    if depth == 0 or rng.random() < 0.25:
        return str(rng.randint(-120, 120))
    a, b = random_call(rng, depth - 1), random_call(rng, depth - 1)
    p = [pad(rng) for _ in range(5)]
    name = rng.choice(("add", "sub"))
    return f"{name}{p[0]}({p[1]}{a}{p[2]},{p[3]}{b}{p[4]})"


def random_infix(rng, depth, operators):
    parts = []
    for k in range(rng.randint(1, 4)):
        if k:
            parts.append(rng.choice(operators))
        elif rng.random() < 0.25:
            parts.append("-")
        if depth and rng.random() < 0.4:
            parts.append("(" + random_infix(rng, depth - 1, operators) + ")")
        else:
            parts.append(str(rng.randint(0, 40)))
        parts.append(pad(rng))
    return "".join(parts)


def mutate(rng, text, alphabet):
    i = rng.randrange(len(text) + 1)
    kind = rng.randrange(3)
    if kind == 0:
        return text[:i] + text[i + 1:]
    if kind == 1:
        return text[:i] + rng.choice(alphabet) + text[i:]
    return text[:i] + rng.choice(alphabet) + text[i + 1:]


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class EvaluateTest(unittest.TestCase):
    def check(self, cases):
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(evaluate(text), expected)

    def test_source_examples(self):
        self.check([
            ("add(1, 2)", 3),
            ("sub(3, 1)", 2),
            ("add(1, sub(3, 1))", 3),
            ("add(add(1, 1), 2)", 4),
            ("sub(add(2, 3), sub(4, 1))", 2),
        ])

    def test_argument_order(self):
        self.check([
            ("sub(1, 3)", -2),
            ("sub(sub(10, 1), 2)", 7),
            ("sub(10, sub(1, 2))", 11),
        ])

    def test_numbers(self):
        self.check([
            ("add(120, 45)", 165),
            ("sub(-3, -10)", 7),
            ("add(-0, 007)", 7),
            ("42", 42),
            (" -42 ", -42),
            ("add(2147483647, 1)", 2147483648),
        ])

    def test_spaces(self):
        self.check([
            ("add(1,2)", 3),
            ("  add ( 1 , sub( 3 ,1 ) )  ", 3),
        ])

    def test_malformed(self):
        for text in (
            "", "   ", "add", "add(", "add()", "add(1", "add(1)", "add(1,",
            "add(1,)", "add(,1)", "add(1,2", "add(1,2))", "add(1,2,3)",
            "add(1 2)", "add(1,2)3", "add(1,2) add(1,2)", "(1)", ")", ",",
            "mul(1,2)", "ADD(1,2)", "addd(1,2)", "ad d(1,2)", "add1(1,2)",
            "add(1.5,2)", "add(x,2)", "add(+1,2)", "add(- 1,2)", "add(--1,2)",
            "add(-,2)", "-", "-add(1,2)", "1 2", "add[1,2]", "add(1;2)",
            "add(1,\t2)", "add(1,2)\n",
            "add(\u0661,2)", "add(\u00b2,2)", "add(1\u0661,2)", "add(-\u0661,2)",
        ):
            with self.subTest(text=text):
                self.assertRaises(ValueError, evaluate, text)
                self.assertIsNone(evaluate_or_none(text))

    def test_or_none_keeps_zero(self):
        self.assertEqual(evaluate_or_none("sub(2, 2)"), 0)
        self.assertEqual(evaluate_or_none("add(1, sub(3, 1))"), 3)

    def test_deep_nesting(self):
        n = 100_000
        self.assertEqual(evaluate("add(1," * n + "0" + ")" * n), n)
        self.assertEqual(evaluate("sub(" * n + "0" + ",1)" * n), -n)
        # 1 - (1 - (1 - ... 0)) alternates between 0 and 1.
        self.assertEqual(evaluate("sub(1," * n + "0" + ")" * n), 0)
        self.assertRaises(ValueError, evaluate, "add(1," * n + "0" + ")" * (n - 1))

    def test_random_valid(self):
        rng = random.Random(9)
        for _ in range(1500):
            text = pad(rng) + random_call(rng, 5) + pad(rng)
            expected = brute_calls(text)
            self.assertIsNotNone(expected, text)
            self.assertEqual(evaluate(text), expected, text)

    def test_random_damaged(self):
        rng = random.Random(10)
        rejected = 0
        for _ in range(6000):
            text = random_call(rng, 3)
            for _ in range(rng.randint(1, 2)):
                text = mutate(rng, text, "adsub(),- 019")
            expected = brute_calls(text)
            rejected += expected is None
            self.assertEqual(evaluate_or_none(text), expected, repr(text))
        self.assertGreater(rejected, 1000)
        self.assertLess(rejected, 5900)


class InfixTest(unittest.TestCase):
    def test_source_examples(self):
        for text, expected in (
            ("1 + 1", 2),
            (" 2-1 + 2 ", 3),
            ("(1+(4+5+2)-3)+(6+8)", 23),
            ("-1", -1),
            ("-(2 + 3)", -5),
        ):
            for function in (calculate, calculate_four_operators):
                with self.subTest(text=text, function=function.__name__):
                    self.assertEqual(function(text), expected)

    def test_signs_and_brackets(self):
        for text, expected in (
            ("0", 0),
            ("((7))", 7),
            ("1-(-2)", 3),
            ("-(-(3))", 3),
            ("- 4 + 10", 6),
            ("10-(2-(3-4))", 7),
            ("123+456", 579),
        ):
            for function in (calculate, calculate_four_operators):
                with self.subTest(text=text, function=function.__name__):
                    self.assertEqual(function(text), expected)

    def test_malformed(self):
        for text in (
            "", "  ", "+1", "+(2 + 3)", "(+1)", "1+", "1-", "-", "--1", "1--2",
            "1+-2", "1 2", "1(2)", "(1)2", "(1)(2)", "()", "(", ")", "(1", "1)",
            "(1+)", "1a", "1.5", "1\t+1", "\u0661+1", "\u00b2", "1\u0661",
        ):
            for function in (calculate, calculate_four_operators):
                with self.subTest(text=text, function=function.__name__):
                    self.assertRaises(ValueError, function, text)

    def test_two_operator_form_rejects_the_other_two(self):
        self.assertRaises(ValueError, calculate, "2*3")
        self.assertRaises(ValueError, calculate, "6/3")

    def test_four_operators(self):
        for text, expected in (
            ("3+2*2", 7),
            ("14-3*2*2", 2),
            ("100/10/5", 2),
            ("2*(5+5*2)/3+(6/2+8)", 21),
            ("7/2", 3),
            ("-7/2", -3),
            ("7/(-2)", -3),
            ("(-7)/(-2)", 3),
            ("0/5", 0),
            ("-2*3+10", 4),
            # A float quotient would lose the last digits here.
            ("9007199254740993/1", 9007199254740993),
        ):
            with self.subTest(text=text):
                self.assertEqual(calculate_four_operators(text), expected)

    def test_four_operators_errors(self):
        for text in ("*2", "2*", "2**3", "2*-3", "2/+1", "(*2)", "-*2"):
            with self.subTest(text=text):
                self.assertRaises(ValueError, calculate_four_operators, text)
        self.assertRaises(ZeroDivisionError, calculate_four_operators, "4/(2-2)")

    def test_deep_and_long(self):
        n = 100_000
        for function in (calculate, calculate_four_operators):
            self.assertEqual(function("(" * n + "7" + ")" * n), 7)
            self.assertEqual(function("-(" * n + "7" + ")" * n), 7)
            self.assertEqual(function("1" + "+1" * (n - 1)), n)
            self.assertRaises(ValueError, function, "(" * n + "7" + ")" * (n + 1))

    def test_random(self):
        rng = random.Random(11)
        for function, operators in (
            (calculate, "+-"),
            (calculate_four_operators, "+-*/"),
        ):
            for _ in range(2500):
                text = random_infix(rng, 3, operators)
                self.assertEqual(
                    outcome(function, text), outcome(brute_infix, text, operators), text
                )
                text = mutate(rng, text, "01+-*/() ")
                self.assertEqual(
                    outcome(function, text),
                    outcome(brute_infix, text, operators),
                    repr(text),
                )


class AdversarialTest(unittest.TestCase):
    def test_thousands_of_leading_zeros(self):
        # The value is small, so the 32-bit promise holds, but int() alone would refuse the text.
        zeros = "0" * 5000
        self.assertEqual(evaluate(f"sub({zeros}7, -{zeros}2)"), 9)
        self.assertEqual(evaluate(zeros), 0)
        for function in (calculate, calculate_four_operators):
            self.assertEqual(function(f"{zeros}7-{zeros}"), 7)

    def test_both_arguments_nested_deeply(self):
        text, value = "1", 1
        for _ in range(14):
            text, value = f"sub(add({text},{text}),3)", 2 * value - 3
        self.assertEqual(evaluate(text), value)

    def test_names_that_only_start_like_an_operator(self):
        for text in ("adds(1,2)", "subadd(1,2)", "add sub(1,2)", "add(sub,1)", "add((1),2)",
                     "\u0430dd(1,2)", "add\uff081,2)", "add(1\u00a0,2)"):
            with self.subTest(text=text):
                self.assertRaises(ValueError, evaluate, text)

    def test_sign_after_a_closed_bracket(self):
        for function in (calculate, calculate_four_operators):
            self.assertEqual(function("-(1)-(-(2)-3)"), 4)
            self.assertEqual(function("5-(1-2)-3"), 3)

    def test_division_inside_a_negative_term(self):
        self.assertEqual(calculate_four_operators("10-7/2*2"), 4)
        self.assertEqual(calculate_four_operators("1-(2-9)/2"), 4)


if __name__ == "__main__":
    unittest.main()
