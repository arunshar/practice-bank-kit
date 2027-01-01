"""Tests for g152. Run with: practicebank test g152 --target solution"""

import random
import re
import unittest
from fractions import Fraction

from solution import evaluate, evaluate_exact, evaluate_variadic

LIMIT = 2 ** 63  # values run from -LIMIT to LIMIT - 1

# ---------------------------------------------------------------------------
# Slow reference: cut the argument list at its top-level commas and recurse
# ---------------------------------------------------------------------------

CALL = re.compile(r"([a-z]+) *\((.*)\)")


def top_level_parts(text):
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(text):
        depth += (ch == "(") - (ch == ")")
        if depth < 0:
            raise ValueError(text)
        if ch == "," and depth == 0:
            parts.append(text[start:i])
            start = i + 1
    if depth:
        raise ValueError(text)
    return parts + [text[start:]]


def in_range(x):
    x = Fraction(x)
    if not -LIMIT <= x.numerator < LIMIT or x.denominator >= LIMIT:
        raise OverflowError
    return x


def combine(name, a, b, exact):
    if name == "add":
        return a + b
    if name == "sub":
        return a - b
    if name == "mul":
        return a * b
    if name == "div":
        quotient = a / b
        return quotient if exact else Fraction(int(quotient))  # int drops the fraction
    if b.denominator != 1 or (b < 0 and not exact):
        raise ValueError("exponent")
    if abs(b) > 200 and abs(a) not in (0, 1):
        raise OverflowError
    return a ** b.numerator


def brute(text, mode):
    """mode is "two", "any" or "exact"."""
    text = text.strip(" ")
    if re.fullmatch("-?[0-9]+", text):
        return in_range(int(text))
    match = CALL.fullmatch(text)
    if match is None or match.group(1) not in ("add", "sub", "mul", "div", "pow"):
        raise ValueError(text)
    name, parts = match.group(1), top_level_parts(match.group(2))
    if mode == "any" and name != "pow":
        good = len(parts) >= (1 if name in ("add", "mul") else 2)
    else:
        good = len(parts) == 2
    if not good:
        raise ValueError(text)
    result = None
    for k, part in enumerate(parts):
        x = brute(part, mode)
        result = x if k == 0 else in_range(combine(name, result, x, mode == "exact"))
    return result


FUNCTIONS = (("two", evaluate), ("any", evaluate_variadic), ("exact", evaluate_exact))


def outcome(function, *args):
    """Return the value, or the name of the error."""
    try:
        return function(*args)
    except (ValueError, ZeroDivisionError, OverflowError) as error:
        return type(error).__name__


# ---------------------------------------------------------------------------
# Random inputs
# ---------------------------------------------------------------------------


def pad(rng):
    return " " * rng.choice((0, 0, 0, 1, 2))


def random_call(rng, depth, most):
    if depth == 0 or rng.random() < 0.3:
        return str(rng.randint(-9, 9))
    name = rng.choice(("add", "sub", "mul", "div", "pow"))
    count = 2 if name == "pow" else rng.randint(2, most)
    arguments = [pad(rng) + random_call(rng, depth - 1, most) + pad(rng) for _ in range(count)]
    return f"{name}{pad(rng)}({','.join(arguments)})"


def damage(rng, text):
    i = rng.randrange(len(text) + 1)
    new = rng.choice("adsubmlivpow(),- 019")
    return rng.choice((text[:i] + text[i + 1:], text[:i] + new + text[i:], text[:i] + new + text[i + 1:]))


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class Base(unittest.TestCase):
    def check(self, function, cases):
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(function(text), expected)

    def check_raises(self, function, error, texts):
        for text in texts:
            with self.subTest(text=text):
                self.assertRaises(error, function, text)


class EvaluateTest(Base):
    def test_reported_examples(self):
        self.check(evaluate, [
            ("add(1, sub(1, 0))", 2),
            ("add(2, mul(3, pow(4, 5)))", 3074),
        ])

    def test_operators_and_argument_order(self):
        self.check(evaluate, [
            ("sub(add(1, 2), 10)", -7),
            ("sub(10, sub(1, 2))", 11),
            ("div(20, 4)", 5),
            ("pow(2, 10)", 1024),
            ("pow(-2, 3)", -8),
            ("mul(add(1, 2), add(3, 4))", 21),
        ])

    def test_zero_is_a_real_argument(self):
        self.check(evaluate, [("add(0, 1)", 1), ("add(1, 0)", 1), ("mul(0, 5)", 0),
                              ("sub(sub(3, 3), 2)", -2), ("0", 0), ("div(0, 5)", 0)])

    def test_division_rounds_toward_zero(self):
        self.check(evaluate, [("div(7, 2)", 3), ("div(-7, 2)", -3), ("div(7, -2)", -3),
                              ("div(-7, -2)", 3), ("div(-1, 2)", 0),
                              # A float quotient would lose the last digits here.
                              ("div(9007199254740993, 1)", 9007199254740993)])
        self.check_raises(evaluate, ZeroDivisionError, ["div(1, 0)", "div(0, sub(2, 2))"])

    def test_powers(self):
        self.check(evaluate, [("pow(0, 0)", 1), ("pow(5, 0)", 1), ("pow(0, 5)", 0),
                              ("pow(1, 1000000000000)", 1), ("pow(-1, 1000000000001)", -1)])
        self.check_raises(evaluate, ValueError, ["pow(2, -1)", "pow(1, -1)"])

    def test_numbers_and_spaces(self):
        self.check(evaluate, [("42", 42), (" -42 ", -42), ("add(-0, 007)", 7),
                              ("  mul ( 0 ,5 ) ", 0), ("add(1,2)", 3),
                              ("add(" + "0" * 5000 + "7,1)", 8)])

    def test_sixty_four_bit_limit(self):
        self.check(evaluate, [
            (str(LIMIT - 1), LIMIT - 1), (str(-LIMIT), -LIMIT),
            ("pow(-2, 63)", -LIMIT), ("pow(2, 62)", 2 ** 62),
        ])
        self.check_raises(evaluate, OverflowError, [
            str(LIMIT), str(-LIMIT - 1), "9" * 5000, f"add({LIMIT - 1}, 1)", "pow(2, 63)",
            "pow(-2, 64)", "pow(10, pow(10, 10))", f"div({-LIMIT}, -1)", f"mul({LIMIT - 1}, 2)",
        ])

    def test_malformed(self):
        texts = [
            "", "   ", "add", "add(", "add()", "add(1", "add(1)", "add(1,", "add(1,)", "add(,1)",
            "add(1,2", "add(1,2))", "add(1,2,3)", "add(1 2)", "add(1,2)3", "add(1,2) add(1,2)",
            "(1)", ")", ",", "mod(1,2)", "ADD(1,2)", "addd(1,2)", "ad d(1,2)", "add1(1,2)",
            "add(1.5,2)", "add(x,2)", "add(+1,2)", "add(- 1,2)", "add(--1,2)", "add(-,2)", "-",
            "-add(1,2)", "1 2", "add[1,2]", "add(1;2)", "add(1,\t2)", "add(1,2)\n",
            "add(\u0661,2)", "add(\u00b2,2)", "add(1\u0661,2)", "\u0430dd(1,2)", "add((1),2)",
        ]
        self.check_raises(evaluate, ValueError, texts)
        # These two argument counts are legal in the follow-up.
        self.check_raises(evaluate_variadic, ValueError,
                          [t for t in texts if t not in ("add(1)", "add(1,2,3)")])

    def test_deep_nesting(self):
        n = 100_000
        self.assertEqual(evaluate("add(1," * n + "0" + ")" * n), n)
        self.assertEqual(evaluate("sub(" * n + "0" + ",1)" * n), -n)
        self.assertRaises(ValueError, evaluate, "add(1," * n + "0" + ")" * (n - 1))
        self.assertEqual(evaluate_variadic("add(" * n + "7" + ")" * n), 7)


    def test_long_tokens(self):
        n = 200_000
        self.assertEqual(evaluate("add(" + " " * n + "1," + " " * n + "2)"), 3)
        self.assertRaises(ValueError, evaluate, "a" * n)
        self.assertRaises(ValueError, evaluate, "add(1,2" + " " * n)


class VariadicTest(Base):
    def test_examples(self):
        self.check(evaluate_variadic, [
            ("add(1, 2, 3, mul(4, 5, 6))", 126),
            ("sub(10, 1, 2)", 7),
            ("div(100, 5, 2)", 10),
            ("div(-7, 2, 2)", -1),
            ("add(5)", 5),
            ("mul(-5)", -5),
            ("add(0, 0, 0)", 0),
            ("pow(2, 3)", 8),
            ("add(1, sub(1, 0))", 2),
            ("add(2, mul(3, pow(4, 5)))", 3074),
        ])

    def test_argument_counts(self):
        self.check_raises(evaluate_variadic, ValueError,
                          ["add()", "sub(1)", "div(1)", "pow(1)", "pow(2, 3, 2)", "add(1, 2, )"])

    def test_every_partial_result_is_checked(self):
        big = 2 ** 62
        self.check_raises(evaluate_variadic, OverflowError, [f"add({big}, {big}, -{big})"])
        self.assertEqual(evaluate_variadic(f"add({big}, -{big}, {big})"), big)

    def test_long_list(self):
        self.assertEqual(evaluate_variadic("add(" + ",".join(["1"] * 100_000) + ")"), 100_000)


class ExactTest(Base):
    def test_examples(self):
        self.check(evaluate_exact, [
            ("div(7, 2)", Fraction(7, 2)),
            ("mul(div(1, 3), 3)", Fraction(1)),
            ("pow(2, -1)", Fraction(1, 2)),
            ("pow(div(-2, 3), 3)", Fraction(-8, 27)),
            ("add(1, sub(1, 0))", Fraction(2)),
        ])

    def test_errors(self):
        self.check_raises(evaluate_exact, ValueError, ["pow(4, div(1, 2))", "add(1, 2, 3)", "add(1)"])
        self.check_raises(evaluate_exact, ZeroDivisionError, ["div(1, 0)", "pow(0, -1)", "pow(0, -100)"])
        self.check_raises(evaluate_exact, OverflowError, ["pow(2, -63)", "pow(div(1, 2), 64)"])
        self.assertEqual(evaluate_exact("pow(2, -62)"), Fraction(1, 2 ** 62))

    def test_huge_exponent_on_a_small_base(self):
        # The size check must let the bases -1, 0 and 1 through.
        top = LIMIT - 1  # an odd number
        self.check(evaluate_exact, [(f"pow(-1, {top})", Fraction(-1)), (f"pow(-1, -{top})", Fraction(-1)),
                                    (f"pow(div(3, 3), -{top})", Fraction(1)), (f"pow(0, {top})", Fraction(0))])
        self.check_raises(evaluate_exact, OverflowError, [f"pow(div(-1, 2), {top})"])


class RandomTest(unittest.TestCase):
    def test_well_formed(self):
        rng = random.Random(152)
        values = 0
        for _ in range(1200):
            for mode, function in FUNCTIONS:
                text = pad(rng) + random_call(rng, 3, 4 if mode == "any" else 2) + pad(rng)
                expected = outcome(brute, text, mode)
                values += not isinstance(expected, str)
                self.assertEqual(outcome(function, text), expected, (mode, text))
        self.assertGreater(values, 1000)

    def test_damaged(self):
        rng = random.Random(153)
        rejected = 0
        for _ in range(2000):
            text = random_call(rng, 2, 3)
            for _ in range(rng.randint(1, 2)):
                text = damage(rng, text)
            for mode, function in FUNCTIONS:
                expected, got = outcome(brute, text, mode), outcome(function, text)
                # Text with two problems may report either one.
                self.assertEqual(isinstance(got, str), isinstance(expected, str), (mode, text))
                if not isinstance(expected, str):
                    self.assertEqual(got, expected, (mode, text))
                rejected += expected == "ValueError"
        self.assertGreater(rejected, 2000)


if __name__ == "__main__":
    unittest.main()
