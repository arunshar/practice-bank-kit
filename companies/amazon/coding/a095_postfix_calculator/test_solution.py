"""Tests for a095. The examples are the bank's own, because the source has none."""

import math
import random
import sys
import unittest
from fractions import Fraction

from solution import (
    PostfixCalculator,
    evaluate_exact,
    evaluate_postfix,
    evaluate_tokens,
    evaluate_with_operators,
    infix_to_postfix,
)

OPS = "+-*/"


def outcome(function, *args):
    """Return the value, or the error class, so two versions can be compared."""
    try:
        return function(*args)
    except ZeroDivisionError:
        return ZeroDivisionError
    except ValueError:
        return ValueError


def combine(op, left, right, rule="truncate"):
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    if op == "*":
        return left * right
    exact = Fraction(left, right)  # raises ZeroDivisionError on zero
    return math.trunc(exact) if rule == "truncate" else math.floor(exact)


def brute_force(tokens, rule="truncate"):
    """Rewrite the first 'number number operator' group until none is left."""
    items = list(tokens)
    while True:
        # Values already computed are ints. Literals are still strings.
        at = 0
        while at < len(items) and (
            isinstance(items[at], int) or items[at].lstrip("-").isdecimal()
        ):
            at += 1
        if at == len(items):
            break
        if items[at] not in OPS or at < 2:
            raise ValueError
        value = combine(items[at], int(items[at - 2]), int(items[at - 1]), rule)
        items[at - 2:at + 1] = [value]
    if len(items) != 1:
        raise ValueError
    return int(items[0])


def random_tree(rng, leaves):
    if leaves == 1:
        return rng.randint(-12, 12)
    split = rng.randint(1, leaves - 1)
    return rng.choice(OPS), random_tree(rng, split), random_tree(rng, leaves - split)


def tree_postfix(tree):
    if isinstance(tree, int):
        return [str(tree)]
    return tree_postfix(tree[1]) + tree_postfix(tree[2]) + [tree[0]]


def tree_infix(tree):
    if isinstance(tree, int):
        return [str(tree)]
    return ["(", *tree_infix(tree[1]), tree[0], *tree_infix(tree[2]), ")"]


def tree_value(tree, rule="truncate"):
    if isinstance(tree, int):
        return tree
    return combine(tree[0], tree_value(tree[1], rule), tree_value(tree[2], rule), rule)


def tree_exact(tree):
    if isinstance(tree, int):
        return Fraction(tree)
    left, right = tree_exact(tree[1]), tree_exact(tree[2])
    return left / right if tree[0] == "/" else combine(tree[0], left, right)


def parse_infix(tokens):
    """A small recursive parser that returns postfix, used as an oracle."""
    at = 0

    def peek():
        return tokens[at] if at < len(tokens) else None

    def atom():
        nonlocal at
        token = peek()
        at += 1
        if token == "(":
            inner = level(("+", "-"))
            if peek() != ")":
                raise ValueError
            at += 1
            return inner
        if token is None or token in ("+", "-", "*", "/", ")"):
            raise ValueError
        return [token]

    def level(symbols):
        nonlocal at
        below = atom if symbols == ("*", "/") else (lambda: level(("*", "/")))
        result = below()
        while peek() in symbols:
            op = peek()
            at += 1
            result = result + below() + [op]
        return result

    answer = level(("+", "-"))
    if at != len(tokens):
        raise ValueError
    return answer


class BaseProblem(unittest.TestCase):
    def test_examples(self):
        for expression, expected in [
            ("3 4 + 2 *", 14),
            ("7 2 -", 5),
            ("5 1 2 + 4 * + 3 -", 14),
            ("-7 2 /", -3),
            ("42", 42),
        ]:
            with self.subTest(expression):
                self.assertEqual(evaluate_postfix(expression), expected)

    def test_example_errors(self):
        for expression in ("1 +", "1 2"):
            with self.subTest(expression), self.assertRaises(ValueError):
                evaluate_postfix(expression)
        with self.assertRaises(ZeroDivisionError):
            evaluate_postfix("4 0 /")

    def test_invalid_shape(self):
        for expression in ("", "  \t\n", "+", "+ 1 2", "1 + 2", "1 2 + +", "1 2 3 +"):
            with self.subTest(expression), self.assertRaises(ValueError):
                evaluate_postfix(expression)

    def test_invalid_tokens(self):
        bad = ["+5", "--5", "1.5", "1_000", "x", "4+", "5-", "^", "(", "//", "**",
               "+-", "\u0663", "\u00b2", "-\u0663", "\uff15", "1e3", "0x1"]
        for token in bad:
            with self.subTest(token), self.assertRaises(ValueError):
                evaluate_postfix(token)
            with self.subTest(token, place="operator"), self.assertRaises(ValueError):
                evaluate_postfix("8 2 " + token)

    def test_number_forms_and_spacing(self):
        self.assertEqual(evaluate_postfix("007"), 7)
        self.assertEqual(evaluate_postfix("-0"), 0)
        self.assertEqual(evaluate_postfix("-12"), -12)
        self.assertEqual(evaluate_postfix(" \t3\n 4   - "), -1)
        self.assertEqual(evaluate_postfix("5 -3 -"), 8)

    def test_first_error_wins(self):
        with self.assertRaises(ZeroDivisionError):
            evaluate_postfix("1 0 / x")
        with self.assertRaises(ZeroDivisionError):
            evaluate_postfix("9 1 0 /")
        with self.assertRaises(ValueError):
            evaluate_postfix("x 1 0 /")
        with self.assertRaises(ZeroDivisionError):
            evaluate_postfix("0 0 /")

    def test_wrong_types(self):
        for value in (None, 5, ["1"], b"1"):
            with self.subTest(value), self.assertRaises(ValueError):
                evaluate_postfix(value)

    def test_large_values_stay_exact(self):
        big = 10**40 + 1
        self.assertEqual(evaluate_postfix(f"{big} 1 /"), big)
        self.assertEqual(evaluate_postfix(f"-{big} 3 /"), -(big // 3))
        self.assertEqual(evaluate_postfix(f"{big} {big} *"), big * big)

    def test_enough_values_in_total_but_not_yet(self):
        # The counts of numbers and operators are right, but the order is not.
        for expression in ("1 + 2 3 +", "1 2 + + 3", "- 1 2"):
            with self.subTest(expression), self.assertRaises(ValueError):
                evaluate_postfix(expression)

    def test_number_past_the_digit_limit(self):
        get_limit = getattr(sys, "get_int_max_str_digits", lambda: 0)
        if not get_limit():
            self.skipTest("this Python has no digit limit")
        with self.assertRaises(ValueError):
            evaluate_postfix("9" * (get_limit() + 1))

    def test_unicode_spaces_and_dashes(self):
        # str.split() treats a no-break space as a separator.
        self.assertEqual(evaluate_postfix("3\u00a04\u2003-"), -1)
        for expression in ("3 4 \u2212", "\u22123"):  # the minus sign U+2212
            with self.subTest(expression), self.assertRaises(ValueError):
                evaluate_postfix(expression)

    def test_long_expressions(self):
        n = 50_000
        self.assertEqual(evaluate_postfix("1 " * n + "+ " * (n - 1)), n)
        self.assertEqual(evaluate_postfix("0 " + "1 - " * n), -n)

    def test_random_valid(self):
        rng = random.Random(95)
        for _ in range(3000):
            tree = random_tree(rng, rng.randint(1, 9))
            tokens = tree_postfix(tree)
            for rule in ("truncate", "floor"):
                expected = outcome(tree_value, tree, rule)
                self.assertEqual(outcome(brute_force, tokens, rule), expected)
                self.assertEqual(
                    outcome(evaluate_postfix, " ".join(tokens), rule), expected, tokens)

    def test_random_token_mixes(self):
        rng = random.Random(1095)
        seen = set()
        for _ in range(8000):
            tokens = [rng.choice(["0", "1", "-2", "3", "7", *OPS, *OPS, "x"][: rng.choice([12, 14])])
                      for _ in range(rng.randint(0, 7))]
            expected = outcome(brute_force, tokens)
            seen.add(expected if isinstance(expected, type) else int)
            self.assertEqual(outcome(evaluate_tokens, tokens), expected, tokens)
        self.assertEqual(seen, {int, ValueError, ZeroDivisionError})


class TokensAndRounding(unittest.TestCase):
    def test_rounding_rules(self):
        for left, right, truncated, floored in [
            (7, 2, 3, 3), (-7, 2, -3, -4), (7, -2, -3, -4), (-7, -2, 3, 3),
            (-6, 2, -3, -3), (0, -5, 0, 0), (-1, 2, 0, -1),
        ]:
            tokens = [str(left), str(right), "/"]
            with self.subTest(tokens):
                self.assertEqual(evaluate_tokens(tokens), truncated)
                self.assertEqual(evaluate_tokens(tokens, "truncate"), truncated)
                self.assertEqual(evaluate_tokens(tokens, "floor"), floored)
                self.assertEqual(evaluate_postfix(" ".join(tokens), "floor"), floored)

    def test_unknown_rule(self):
        for rule in ("ceil", "", None):
            with self.subTest(rule), self.assertRaises(ValueError):
                evaluate_tokens(["1"], rule)
        with self.assertRaises(ValueError):
            evaluate_postfix("1", "round")

    def test_floor_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            evaluate_tokens(["1", "0", "/"], "floor")

    def test_token_types(self):
        for tokens in ("7", "34+", ["1", 2, "+"], [None], ["1", ""], [" 1"], []):
            with self.subTest(tokens), self.assertRaises(ValueError):
                evaluate_tokens(tokens)

    def test_iterator_input_and_no_mutation(self):
        tokens = ["8", "3", "-"]
        self.assertEqual(evaluate_tokens(iter(tokens)), 5)
        evaluate_tokens(tokens)
        self.assertEqual(tokens, ["8", "3", "-"])


class ExactValues(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(evaluate_exact("1 3 / 3 *"), 1)
        self.assertEqual(evaluate_exact("-7 2 /"), Fraction(-7, 2))
        self.assertIsInstance(evaluate_exact("4"), Fraction)

    def test_errors(self):
        for expression in ("", "1 2", "1 +", "1.5", "1/2", None):
            with self.subTest(expression), self.assertRaises(ValueError):
                evaluate_exact(expression)
        with self.assertRaises(ZeroDivisionError):
            evaluate_exact("1 2 2 - /")

    def test_random(self):
        rng = random.Random(295)
        for _ in range(1500):
            tree = random_tree(rng, rng.randint(1, 8))
            self.assertEqual(
                outcome(evaluate_exact, " ".join(tree_postfix(tree))),
                outcome(tree_exact, tree))


class OperatorTable(unittest.TestCase):
    TABLE = {
        "neg": (1, lambda a: -a),
        "-": (2, lambda a, b: a - b),
        "clamp": (3, lambda value, low, high: max(low, min(value, high))),
    }

    def test_operand_counts_and_order(self):
        run = evaluate_with_operators
        self.assertEqual(run(["5", "neg"], self.TABLE), -5)
        self.assertEqual(run(["9", "5", "neg", "-"], self.TABLE), 14)
        self.assertEqual(run(["15", "0", "10", "clamp"], self.TABLE), 10)
        self.assertEqual(run(["1", "15", "0", "10", "clamp", "-"], self.TABLE), -9)

    def test_invalid_expressions(self):
        for tokens in (["neg"], ["1", "-"], ["1", "2", "clamp"], ["1", "2", "+"],
                       ["1", "2"], [], "5", [5]):
            with self.subTest(tokens), self.assertRaises(ValueError):
                evaluate_with_operators(tokens, self.TABLE)

    def test_invalid_tables(self):
        def zero(*_):
            return 0
        for name, count in [("f", 0), ("f", -1), ("f", True), ("f", 1.0),
                            ("", 1), ("a b", 1), (" f", 1), ("12", 1), ("-3", 1), (7, 1)]:
            with self.subTest(name=name, count=count), self.assertRaises(ValueError):
                evaluate_with_operators(["1"], {name: (count, zero)})

    def test_function_must_be_callable(self):
        with self.assertRaises(ValueError):
            evaluate_with_operators(["1"], {"f": (1, None)})

    def test_function_error_reaches_caller(self):
        with self.assertRaises(ZeroDivisionError):
            evaluate_with_operators(["1", "0", "div"], {"div": (2, lambda a, b: a // b)})


class Interactive(unittest.TestCase):
    def test_session(self):
        calc = PostfixCalculator()
        self.assertEqual([calc.enter(t) for t in "3 4 + -2 /".split()], [3, 4, 7, -2, -3])
        self.assertEqual(calc.result(), -3)
        calc.enter("9")
        self.assertEqual(calc.pending(), [-3, 9])
        with self.assertRaises(ValueError):
            calc.result()
        calc.clear()
        self.assertEqual(calc.pending(), [])
        with self.assertRaises(ValueError):
            calc.result()

    def test_error_changes_nothing(self):
        calc = PostfixCalculator()
        calc.enter("6")
        for token in ("+", "x", "", None, 3):
            with self.subTest(token), self.assertRaises(ValueError):
                calc.enter(token)
            self.assertEqual(calc.pending(), [6])
        calc.enter("0")
        with self.assertRaises(ZeroDivisionError):
            calc.enter("/")
        self.assertEqual(calc.pending(), [6, 0])
        self.assertEqual(calc.enter("+"), 6)

    def test_pending_is_a_copy(self):
        calc = PostfixCalculator()
        calc.enter("1")
        calc.pending().append(99)
        self.assertEqual(calc.pending(), [1])


class OrdinaryNotation(unittest.TestCase):
    def test_known_conversions(self):
        for infix, postfix in [
            ("( 3 + 4 ) * 2", "3 4 + 2 *"),
            ("3 + 4 * 2", "3 4 2 * +"),
            ("8 - 3 - 2", "8 3 - 2 -"),
            ("8 / 4 * 2", "8 4 / 2 *"),
            ("8 - ( 3 - 2 )", "8 3 2 - -"),
            ("2 * 3 + 4", "2 3 * 4 +"),
            ("( ( 007 ) )", "007"),
            ("5 - -3", "5 -3 -"),
        ]:
            with self.subTest(infix):
                self.assertEqual(infix_to_postfix(infix.split()), postfix.split())

    def test_invalid(self):
        for infix in ("", "( )", "( 1", "1 )", "1 2", "1 +", "+ 1", "1 + * 2",
                      "2 ( 3 )", "( 1 ) 2", ") 1 (", "- ( 1 )", "x", "1 ^ 2"):
            with self.subTest(infix), self.assertRaises(ValueError):
                infix_to_postfix(infix.split())
        for tokens in ("1+2", [1]):
            with self.subTest(tokens), self.assertRaises(ValueError):
                infix_to_postfix(tokens)

    def test_deep_nesting(self):
        n = 20_000
        tokens = ["("] * n + ["1"] + [")"] * n
        self.assertEqual(infix_to_postfix(tokens), ["1"])

    def test_random_trees(self):
        rng = random.Random(395)
        for _ in range(1500):
            tree = random_tree(rng, rng.randint(1, 8))
            self.assertEqual(infix_to_postfix(tree_infix(tree)), tree_postfix(tree))

    def test_random_token_mixes(self):
        rng = random.Random(495)
        valid = 0
        for _ in range(8000):
            size = rng.randint(0, 9)
            if rng.random() < 0.5:  # alternate values and operators
                tokens = [rng.choice(OPS) if i % 2 else str(rng.randint(-9, 9))
                          for i in range(size)]
                for _ in range(rng.randint(0, 2)):
                    tokens.insert(rng.randint(0, len(tokens)), rng.choice("()"))
            else:
                tokens = [rng.choice(["1", "2", *OPS, "(", ")"]) for _ in range(size)]
            expected = outcome(parse_infix, tokens)
            valid += isinstance(expected, list)
            self.assertEqual(outcome(infix_to_postfix, tokens), expected, tokens)
        self.assertGreater(valid, 500)


if __name__ == "__main__":
    unittest.main()
