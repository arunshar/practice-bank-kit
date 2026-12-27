"""Tests for b006. Two independent oracles live in this file.

rewrite_oracle   reduces a token list step by step, the way a person does on paper
parser_oracle    lets Python's own parser set the structure and swaps in truncating division
"""

import random
import re
import time
import unittest
import warnings

from solution import calculate, calculate_no_parentheses, calculate_with_power

ALL_THREE = (calculate, calculate_no_parentheses, calculate_with_power)
WITH_PARENS = (calculate, calculate_with_power)


def truncate(a, b):
    q = abs(a) // abs(b)  # Raises ZeroDivisionError when b is 0.
    return q if a * b >= 0 else -q


def rewrite_flat(tokens):
    """Reduce a valid token list without parentheses. Binary operators only."""
    tokens = list(tokens)
    for group in ("*/", "+-"):
        while True:
            spots = [k for k, t in enumerate(tokens) if isinstance(t, str) and t in group]
            if not spots:
                break
            k = spots[0]
            a, op, b = tokens[k - 1 : k + 2]
            result = {
                "+": lambda: a + b,
                "-": lambda: a - b,
                "*": lambda: a * b,
                "/": lambda: truncate(a, b),
            }[op]()
            tokens[k - 1 : k + 2] = [result]
    (value,) = tokens
    return value


def rewrite_oracle(text):
    """Replace the innermost bracket by its value until no bracket is left."""
    tokens = [int(t) if t[0] in "0123456789" else t for t in re.findall(r"[0-9]+|[-+*/()]", text)]
    while ")" in tokens:
        close = tokens.index(")")
        start = max(k for k in range(close) if tokens[k] == "(")
        tokens[start : close + 1] = [rewrite_flat(tokens[start + 1 : close])]
    return rewrite_flat(tokens)


class Whole:
    """An integer whose / truncates and whose ** needs an exponent of at least zero."""

    def __init__(self, v):
        self.v = v

    def __add__(self, o):
        return Whole(self.v + o.v)

    def __sub__(self, o):
        return Whole(self.v - o.v)

    def __mul__(self, o):
        return Whole(self.v * o.v)

    def __truediv__(self, o):
        return Whole(truncate(self.v, o.v))

    def __pow__(self, o):
        if o.v < 0:
            raise ValueError("negative exponent")
        return Whole(self.v**o.v)

    def __neg__(self):
        return Whole(-self.v)

    def __pos__(self):
        return self


def parser_oracle(text):
    """Return the value, or raise SyntaxError for text that is not an expression."""
    # Spaces keep "**" and "//" from turning into Python operators.
    code = re.sub(r"([*/])", r" \1 ", text).replace("^", " ** ")
    code = re.sub(r"[0-9]+", lambda m: f"Whole({int(m.group())})", code)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)  # Text such as "()(1)" warns first.
            result = eval(code.strip(" "), {"__builtins__": {}, "Whole": Whole})
    except (TypeError, AttributeError) as error:  # For example "2 (3)" or "() + 1".
        raise SyntaxError(text) from error
    if not isinstance(result, Whole):  # For example "()".
        raise SyntaxError(text)
    return result.v


def random_expression(rng, depth, signs, operators="+-*/", exponent=False):
    """Build valid text with random spacing. It may divide by zero."""
    if exponent:  # Keep exponents small, so powers stay cheap.
        return str(rng.randint(0, 2))
    parts = []
    for k in range(rng.randint(1, 5)):
        if k:
            parts.append(rng.choice(operators))
        is_exponent = bool(parts) and parts[-1] == "^"
        if signs and not is_exponent:
            parts.append(rng.choice(["", "", "", "-", "+", "- -"]))
        if depth and not is_exponent and rng.random() < 0.4:
            parts.append("(" + random_expression(rng, depth - 1, signs, operators) + ")")
        else:
            parts.append(random_expression(rng, 0, signs, exponent=True) if is_exponent
                         else str(rng.choice([0, 1, 2, 3, 7, 10, 45, 999])))
    return "".join(p + " " * rng.choice([0, 0, 1, 2]) for p in parts)


class TestExamples(unittest.TestCase):
    def test_report_examples(self):
        for f in WITH_PARENS:
            self.assertEqual(f("2*(3+4)-5/2"), 12)
        for f in ALL_THREE:
            self.assertEqual(f(" 6-4 / 2"), 4)
            self.assertEqual(f("-3 / 2"), -1)

    def test_question_page_examples(self):
        for f in WITH_PARENS:
            self.assertEqual(f("(2+3)*(4-1)"), 15)
        for f in ALL_THREE:
            self.assertEqual(f("3+5/2"), 5)
            self.assertEqual(f("3+ -2"), 1)

    def test_own_examples(self):
        for f in ALL_THREE:
            self.assertEqual(f("8-3-2"), 3)
            self.assertEqual(f("100/10/5"), 2)
        for f in WITH_PARENS:
            self.assertEqual(f("-(2+3)*2"), -10)
            self.assertEqual(f("20/(2+3)*(1-3)"), -8)


class TestArithmetic(unittest.TestCase):
    def test_single_values(self):
        for f in ALL_THREE:
            for text, value in (("0", 0), ("7", 7), ("  42  ", 42), ("007", 7), ("-5", -5),
                                ("+5", 5), ("-0", 0), ("2147483647", 2147483647),
                                ("-2147483648", -2147483648)):
                self.assertEqual(f(text), value, text)

    def test_each_digit_is_read(self):
        for f in ALL_THREE:
            self.assertEqual(f("1234567890"), 1234567890)

    def test_equal_rank_goes_left_to_right(self):
        for f in ALL_THREE:
            self.assertEqual(f("7/2*2"), 6)
            self.assertEqual(f("2*7/4"), 3)
            self.assertEqual(f("1-2+3"), 2)
            self.assertEqual(f("2+3*4-6/4"), 13)

    def test_division_drops_the_fraction_for_all_signs(self):
        for f in ALL_THREE:
            self.assertEqual(f("7/2"), 3)
            self.assertEqual(f("-7/2"), -3)
            self.assertEqual(f("7/-2"), -3)
            self.assertEqual(f("-7/-2"), 3)
            self.assertEqual(f("1/2"), 0)
            self.assertEqual(f("-1/2"), 0)
            self.assertEqual(f("0/-5"), 0)
            self.assertEqual(f("6/-3"), -2)  # Exact division has no fraction to drop.
            self.assertEqual(f("1-7/2"), -2)  # The minus belongs to the whole term.
        for f in WITH_PARENS:
            self.assertEqual(f("(1-8)/2"), -3)

    def test_large_intermediate_value_stays_exact(self):
        # Float division would give 4611686014132420608, which is off by one.
        for f in ALL_THREE:
            self.assertEqual(f("2147483647*2147483647/1-2147483647*2147483647"), 0)

    def test_zero_divisor(self):
        for f in ALL_THREE:
            for text in ("1/0", "0/0", "5/-0"):
                with self.assertRaises(ZeroDivisionError):
                    f(text)
        for f in WITH_PARENS:
            with self.assertRaises(ZeroDivisionError):
                f("4/(2-2)")


class TestSigns(unittest.TestCase):
    def test_sign_after_any_operator(self):
        for f in ALL_THREE:
            self.assertEqual(f("2--3"), 5)
            self.assertEqual(f("2*-3"), -6)
            self.assertEqual(f("2- + -3"), 5)
            self.assertEqual(f("--4"), 4)
            self.assertEqual(f("---4"), -4)
            self.assertEqual(f("-2+3"), 1)  # The sign covers one operand only.

    def test_sign_and_brackets(self):
        for f in WITH_PARENS:
            self.assertEqual(f("(-2)"), -2)
            self.assertEqual(f("-(-2)"), 2)
            self.assertEqual(f("-(2)+3"), 1)
            self.assertEqual(f("3*-(2+1)"), -9)
            self.assertEqual(f("-(1+(2-(3)))"), 0)


class TestBrackets(unittest.TestCase):
    def test_bracket_after_each_operator(self):
        for f in WITH_PARENS:
            self.assertEqual(f("10+2+(3-1)"), 14)
            self.assertEqual(f("10+2-(3-1)"), 10)
            self.assertEqual(f("10+2*(3-1)"), 14)
            self.assertEqual(f("10+9/(3-1)"), 14)
            self.assertEqual(f("10-9/(3-1)*2"), 2)

    def test_nesting(self):
        for f in WITH_PARENS:
            self.assertEqual(f("((((5))))"), 5)
            self.assertEqual(f("2*(3*(4-(5-6)))"), 30)

    def test_long_and_deep_input(self):
        depth = 49_999
        nested = "(" * depth + "1" + ")" * depth
        negated = "-(" * 33_000 + "1" + ")" * 33_000
        flat = "1" + "-1" * 49_999
        started = time.perf_counter()
        for f in WITH_PARENS:
            self.assertEqual(f(nested), 1)
            self.assertEqual(f(negated), 1)
        for f in ALL_THREE:
            self.assertEqual(f(flat), -49_998)
            self.assertEqual(f("-" * 99_999 + "1"), -1)
        self.assertLess(time.perf_counter() - started, 5)


class TestInvalidText(unittest.TestCase):
    def test_empty_and_unfinished(self):
        for f in ALL_THREE:
            for text in ("", "   ", "+", "-", "1+", "1*", "3 -", "*1", "1+*2", "1 * / 2"):
                with self.assertRaises(ValueError, msg=repr(text)):
                    f(text)

    def test_touching_operands(self):
        for f in ALL_THREE:
            with self.assertRaises(ValueError):
                f("1 2")
        for f in WITH_PARENS:
            for text in ("2(3)", "(2)3", "(2)(3)"):
                with self.assertRaises(ValueError, msg=text):
                    f(text)

    def test_bad_brackets(self):
        for f in WITH_PARENS:
            for text in ("()", "1+()", "(", ")", "(1", "1)", "((1)", "(1))", ")1(", "(1+)", "(-)"):
                with self.assertRaises(ValueError, msg=text):
                    f(text)

    def test_bad_characters(self):
        # "\u0663" and "\u00b2" pass str.isdigit, but they are not ASCII digits.
        for f in ALL_THREE:
            for text in ("a", "1a", "1.5", "1%2", "1\t+2", "1+2\n", "\u0663", "1\u00b2", "1+\u0663"):
                with self.assertRaises(ValueError, msg=repr(text)):
                    f(text)

    def test_characters_of_other_variants(self):
        for text in ("(1)", "1+(2)", "1)"):
            with self.assertRaises(ValueError):
                calculate_no_parentheses(text)
        for f in (calculate, calculate_no_parentheses):
            with self.assertRaises(ValueError):
                f("2^3")


class TestPower(unittest.TestCase):
    def test_associativity_and_rank(self):
        for text, value in (("2^3", 8), ("2^3^2", 512), ("(2^3)^2", 64), ("2*3^2", 18),
                            ("2^3*2", 16), ("18/3^2", 2), ("1+2^2-1", 4), ("2^(1+2)", 8)):
            self.assertEqual(calculate_with_power(text), value, text)

    def test_unary_minus_binds_looser_than_power(self):
        for text, value in (("-2^2", -4), ("(-2)^2", 4), ("(-2)^3", -8), ("2*-3^2", -18),
                            ("5--2^2", 9), ("2^-(-3)", 8), ("2^+3", 8)):
            self.assertEqual(calculate_with_power(text), value, text)

    def test_zero_and_negative_exponents(self):
        self.assertEqual(calculate_with_power("0^0"), 1)
        self.assertEqual(calculate_with_power("5^0"), 1)
        self.assertEqual(calculate_with_power("2^-0"), 1)
        for text in ("2^-1", "1^-1", "2^(1-2)", "2^-3^2"):
            with self.assertRaises(ValueError, msg=text):
                calculate_with_power(text)

    def test_size_limit(self):
        self.assertEqual(calculate_with_power("2^50000/2^49999"), 2)  # Exactly at the limit.
        for text in ("2^50001", "9^9^9", "(-9)^9^9"):
            with self.assertRaises(OverflowError, msg=text):
                calculate_with_power(text)
        self.assertEqual(calculate_with_power("1^999999999"), 1)
        self.assertEqual(calculate_with_power("(-1)^999999999"), -1)
        self.assertEqual(calculate_with_power("0^999999999"), 0)


class TestRandomized(unittest.TestCase):
    def check(self, functions, oracle, text):
        try:
            expected = oracle(text)
        except ZeroDivisionError:
            for f in functions:
                with self.assertRaises(ZeroDivisionError, msg=text):
                    f(text)
            return 0
        for f in functions:
            self.assertEqual(f(text), expected, f"{f.__name__}({text!r})")
        return 1

    def test_flat_against_rewriting(self):
        rng = random.Random(6)
        done = sum(self.check(ALL_THREE, rewrite_oracle, random_expression(rng, 0, False))
                   for _ in range(3000))
        self.assertGreater(done, 1500)

    def test_nested_against_rewriting(self):
        rng = random.Random(66)
        done = sum(self.check(WITH_PARENS, rewrite_oracle, random_expression(rng, 3, False))
                   for _ in range(3000))
        self.assertGreater(done, 1500)

    def test_signed_against_parser(self):
        rng = random.Random(666)
        done = sum(self.check(ALL_THREE, parser_oracle, random_expression(rng, 0, True))
                   for _ in range(2000))
        done += sum(self.check(WITH_PARENS, parser_oracle, random_expression(rng, 3, True))
                    for _ in range(2000))
        self.assertGreater(done, 2000)

    def test_power_against_parser(self):
        rng = random.Random(6666)
        done = sum(self.check((calculate_with_power,), parser_oracle,
                              random_expression(rng, 2, True, "+-*/^^"))
                   for _ in range(2000))
        self.assertGreater(done, 1000)

    def test_random_characters_accept_and_reject(self):
        """Short random strings are mostly malformed. Each verdict must match the parser."""
        rng = random.Random(60)
        valid = 0
        for _ in range(12000):
            text = "".join(rng.choice("0123+-*/() ") for _ in range(rng.randint(0, 7)))
            try:
                parser_oracle(text)
            except SyntaxError:
                # A left-to-right scan may meet a zero divisor before the bad character.
                allowed = (ValueError, ZeroDivisionError) if "/" in text else ValueError
                for f in WITH_PARENS:
                    with self.assertRaises(allowed, msg=repr(text)):
                        f(text)
            except ZeroDivisionError:
                self.check(WITH_PARENS, parser_oracle, text)
            else:
                valid += self.check(WITH_PARENS, parser_oracle, text)
        self.assertGreater(valid, 300)


class TestAdversarial(unittest.TestCase):
    """Cases added in the adversarial review."""

    def test_waiting_sign_and_operator_survive_brackets(self):
        for f in WITH_PARENS:
            self.assertEqual(f("100/-(2+3)/-(1+1)"), 10)
            self.assertEqual(f("-(1)-(2)"), -3)
            self.assertEqual(f("-(-(1)*2)*3"), 6)
            self.assertEqual(f("+(2)*+(3)"), 6)
            self.assertEqual(f("7-(-(9/(1-3)))"), 3)

    def test_doubled_operators_are_not_python_operators(self):
        for f in ALL_THREE:
            for text in ("2**3", "7//2", "2*/3", "2^^3", "^2", "2^"):
                with self.assertRaises(ValueError, msg=text):
                    f(text)

    def test_look_alike_characters(self):
        # Full-width digit, no-break space, Unicode minus, multiplication sign.
        for f in ALL_THREE:
            for text in ("\uff11", "1\u00a0+2", "3\u22122", "2\u00d73"):
                with self.assertRaises(ValueError, msg=repr(text)):
                    f(text)

    def test_number_longer_than_the_int_parsing_limit(self):
        # int() rejects text above 4300 digits by default, so the code must not rely on it.
        big = "9" * 5000
        for f in ALL_THREE:
            self.assertEqual(f(f"{big}-{big}+1"), 1)

    def test_power_with_nested_signs(self):
        for text, value in (("-(2)^2", -4), ("(-2)^3^2", -512), ("2^-(1-2)^3", 2),
                            ("-2^2/3", -1), ("2^(3-1)^2", 16)):
            self.assertEqual(calculate_with_power(text), value, text)

    def test_long_power_chain(self):
        self.assertEqual(calculate_with_power("1^" * 49_999 + "1"), 1)


if __name__ == "__main__":
    unittest.main()
