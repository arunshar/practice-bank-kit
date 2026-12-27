"""Tests for s071: Evaluate an expression with four operators and parentheses."""

import ast
import random
import unittest

from solution import calculate


# ---------------------------------------------------------------------------
# Two references that share no code with the solution
# ---------------------------------------------------------------------------

def whole_part(a, b):
    """Quotient rounded toward zero, found from the remainder."""
    if b == 0:
        raise ZeroDivisionError
    q, r = divmod(a, b)
    return q + 1 if r != 0 and (a < 0) != (b < 0) else q


def tree_reference(expr):
    """Let Python's own parser build the tree, then walk it."""
    def walk(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            v = walk(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        a, b = walk(node.left), walk(node.right)
        if isinstance(node.op, ast.Add):
            return a + b
        if isinstance(node.op, ast.Sub):
            return a - b
        if isinstance(node.op, ast.Mult):
            return a * b
        return whole_part(a, b)

    return walk(ast.parse(expr.strip(), mode="eval").body)


def brute_force(expr):
    """Reduce an innermost bracket to a number until no bracket is left.

    Works on a list of tokens and handles operators between operands only.
    """
    tokens, i = [], 0
    while i < len(expr):
        j = i
        while j < len(expr) and expr[j] in "0123456789":
            j += 1
        if j > i:
            tokens.append(int(expr[i:j]))
            i = j
        else:
            if expr[i] != " ":
                tokens.append(expr[i])
            i += 1
    while ")" in tokens:
        close = tokens.index(")")
        start = close
        while tokens[start] != "(":
            start -= 1
        tokens[start:close + 1] = [flat_value(tokens[start + 1:close])]
    return flat_value(tokens)


def flat_value(tokens):
    tokens = list(tokens)
    for rank in ("*/", "+-"):
        k = 1
        while k < len(tokens):
            if tokens[k] in rank:
                a, op, b = tokens[k - 1:k + 2]
                value = (a * b if op == "*" else a + b if op == "+"
                         else a - b if op == "-" else whole_part(a, b))
                tokens[k - 1:k + 2] = [value]
            else:
                k += 2
    return tokens[0]


def random_expression(rng, unary=False, depth=0):
    """A random valid expression with nested brackets and random spaces."""
    def gap():
        return " " * rng.choice([0, 0, 0, 1, 2])

    parts = []
    for k in range(rng.randint(1, 4)):
        if k:
            parts.append(rng.choice("+-*/"))
        if unary and rng.random() < 0.25:
            parts.append(rng.choice(["-", "-", "+", "--"]))
        if depth < 3 and rng.random() < 0.35:
            parts.append("(" + random_expression(rng, unary, depth + 1) + ")")
        else:
            parts.append(str(rng.choice([0, 1, 2, 3, 7, 10, 25, 104])))
    return gap() + "".join(p + gap() for p in parts)


SOURCE_EXAMPLES = [
    ("1 + 1", 2),
    ("6-4/2", 4),
    ("2*(5+5*2)/3+(6/2+8)", 21),
    ("(2+6* 3+5- (3*14/7+2)*5)+3", -12),
]
BANK_EXAMPLES = [
    ("14/3*2", 8),
    ("(1-8)/2", -3),
    ("10-(3-2)", 9),
    (" 42 ", 42),
]


class TestExamples(unittest.TestCase):
    def test_source_examples(self):
        for expr, want in SOURCE_EXAMPLES:
            with self.subTest(expr=expr):
                self.assertEqual(calculate(expr), want)

    def test_bank_examples(self):
        for expr, want in BANK_EXAMPLES:
            with self.subTest(expr=expr):
                self.assertEqual(calculate(expr), want)

    def test_references_agree_with_examples(self):
        for expr, want in SOURCE_EXAMPLES + BANK_EXAMPLES:
            with self.subTest(expr=expr):
                self.assertEqual(brute_force(expr), want)
                self.assertEqual(tree_reference(expr), want)


class TestBaseRules(unittest.TestCase):
    def check(self, cases):
        for expr, want in cases:
            with self.subTest(expr=expr):
                self.assertEqual(calculate(expr), want)

    def test_single_operand(self):
        self.check([("0", 0), ("9", 9), ("(7)", 7), ("((( 7 )))", 7), ("007", 7)])

    def test_equal_rank_goes_left_to_right(self):
        self.check([("10-3-2", 5), ("100/10/5", 2), ("2*7/3", 4),
                    ("7/3*2", 4), ("1-2+3", 2)])

    def test_rank_and_brackets(self):
        self.check([("2+3*4", 14), ("(2+3)*4", 20), ("2*(3+4)", 14),
                    ("20-2*(3+4)", 6), ("20/(7-3)", 5), ("1-(2-(3-4))", -2),
                    ("(1+2)*(3+4)-(5)", 16), ("2-3*4/5+6", 6)])

    def test_division_rounds_toward_zero(self):
        self.check([("7/2", 3), ("(0-7)/2", -3), ("7/(0-2)", -3),
                    ("(0-7)/(0-2)", 3), ("1/2", 0), ("(0-1)/2", 0),
                    ("(0-8)/2", -4), ("0/5", 0), ("0/(0-5)", 0),
                    ("1-7/2", -2)])

    def test_spaces(self):
        self.check([("   1+2", 3), ("1+2   ", 3), (" ( 12  *  ( 3 ) ) ", 36)])

    def test_32_bit_limits(self):
        self.check([("2147483647", 2147483647), ("0-2147483647-1", -2147483648),
                    ("(0-2147483647-1)/2", -1073741824)])

    def test_values_past_the_float_range_stay_exact(self):
        self.check([("9007199254740993/1", 9007199254740993)])


    def test_largest_value_from_the_smallest(self):
        # The inner bracket is -2**31, and its negation does not fit in 32 bits.
        self.check([("0-1-(0-2147483647-1)", 2147483647)])

    def test_outer_state_survives_brackets(self):
        self.check([("20/(1+1)/(4-(0-1))", 2), ("2-3*(4-5*(6-7))-1", -26),
                    ("(1)-(2)*(3)/(4)", 0), ("7-(8)/3*2", 3)])

    def test_number_longer_than_the_int_parsing_limit(self):
        # int() refuses strings above 4300 digits by default.
        self.assertEqual(calculate("9" * 5000), 10**5000 - 1)


class TestSize(unittest.TestCase):
    def test_flat_input_at_the_length_limit(self):
        expr = "1+" * 4999 + "10"
        self.assertEqual(len(expr), 10_000)
        self.assertEqual(calculate(expr), 5009)

    def test_nesting_at_the_length_limit(self):
        expr = "(" * 4999 + "42" + ")" * 4999
        self.assertEqual(len(expr), 10_000)
        self.assertEqual(calculate(expr), 42)

    def test_nesting_with_work_at_every_level(self):
        # 1-(1-(1-...(1))) alternates between 1 and 0.
        for depth, want in ((3000, 1), (3001, 0)):
            self.assertEqual(calculate("1-(" * depth + "1" + ")" * depth), want)


class TestInvalid(unittest.TestCase):
    def test_invalid_with_and_without_unary(self):
        bad = ["", "   ", "()", "1+()", "(", ")", "(1+2", "1+2)", "1)+(2",
               "1+", "(1+)", "*2", "/2", "(*2)", "1+*2", "1*/2", "1 2",
               "(1)(2)", "2(3)", "(2)3", "(2) 3", "a", "1+x", "1.5", "2^3",
               "1\t+1", "1\n", "[1]", "1,000"]
        for expr in bad:
            for unary in (False, True):
                with self.subTest(expr=expr, unary=unary):
                    with self.assertRaises(ValueError):
                        calculate(expr, allow_unary=unary)

    def test_other_digits_are_rejected(self):
        for expr in ("\u00b2", "1+\u0663", "\uff11"):
            with self.subTest(expr=expr):
                with self.assertRaises(ValueError):
                    calculate(expr)

    def test_leading_signs_are_invalid_by_default(self):
        for expr in ("-3", "+3", "2*-3", "-(2+3)", "(-1)", "1--1", "1-+1"):
            with self.subTest(expr=expr):
                with self.assertRaises(ValueError):
                    calculate(expr)

    def test_division_by_zero(self):
        for expr in ("1/0", "0/0", "5/(3-3)", "1+2/(4/5)"):
            with self.subTest(expr=expr):
                with self.assertRaises(ZeroDivisionError):
                    calculate(expr)


class TestUnaryVariant(unittest.TestCase):
    def test_signs_in_front_of_operands(self):
        cases = [("-3", -3), ("+3", 3), ("- 3", -3), ("--3", 3), ("-+-3", 3),
                 ("-(2+3)", -5), ("2*-3", -6), ("-2*-3", 6), ("1 - -1", 2),
                 ("-7/2", -3), ("7/-2", -3), ("-7/-2", 3), ("-(7)/2", -3),
                 ("4-(-(3))", 7), ("-(-(-(1)))", -1), ("-2+5", 3),
                 ("-(1)+2", 1)]
        for expr, want in cases:
            with self.subTest(expr=expr):
                self.assertEqual(calculate(expr, allow_unary=True), want)

    def test_sign_covers_one_operand_only(self):
        cases = [("-1-2", -3), ("-(1-2)*3", 3), ("2*-(3)-4", -10),
                 ("-(4)-(5)", -9), ("(-1)(2)", None)]
        for expr, want in cases:
            with self.subTest(expr=expr):
                if want is None:
                    with self.assertRaises(ValueError):
                        calculate(expr, allow_unary=True)
                else:
                    self.assertEqual(calculate(expr, allow_unary=True), want)
        self.assertEqual(calculate("-" * 9999 + "1", allow_unary=True), -1)
        self.assertEqual(calculate("-(" * 3001 + "1" + ")" * 3001, allow_unary=True), -1)

    def test_dangling_sign_is_invalid(self):
        for expr in ("-", "1+-", "(-)", "3-", "-*2"):
            with self.subTest(expr=expr):
                with self.assertRaises(ValueError):
                    calculate(expr, allow_unary=True)


class TestRandomized(unittest.TestCase):
    def compare(self, expr, reference, **options):
        """Return True when both sides gave a number."""
        try:
            want = reference(expr)
        except ZeroDivisionError:
            with self.assertRaises(ZeroDivisionError, msg=expr):
                calculate(expr, **options)
            return False
        self.assertEqual(calculate(expr, **options), want, msg=expr)
        return True

    def test_base_against_brute_force(self):
        rng = random.Random(71)
        numbers = 0
        for _ in range(4000):
            expr = random_expression(rng)
            numbers += self.compare(expr, brute_force)
            self.compare(expr, brute_force, allow_unary=True)
        self.assertGreater(numbers, 2000)

    def test_unary_against_the_tree(self):
        rng = random.Random(1071)
        numbers = 0
        for _ in range(4000):
            expr = random_expression(rng, unary=True)
            numbers += self.compare(expr, tree_reference, allow_unary=True)
        self.assertGreater(numbers, 2000)


if __name__ == "__main__":
    unittest.main()
