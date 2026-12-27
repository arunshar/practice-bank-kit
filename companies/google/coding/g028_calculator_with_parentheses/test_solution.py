"""Tests for g028: Calculator with parentheses."""

import ast
import random
import unittest
from fractions import Fraction

from solution import calculate, compile_expression, evaluate, to_rpn, tokenize


# ---------------------------------------------------------------------------
# Independent reference: Python's own parser builds the tree, and a small
# walker evaluates it with truncating division. No eval() is used.
# ---------------------------------------------------------------------------

def _trunc(a: int, b: int) -> int:
    if b == 0:
        raise ZeroDivisionError
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def reference(expr: str) -> int:
    def walk(node: ast.AST) -> int:
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return node.value
        if isinstance(node, ast.UnaryOp):
            v = walk(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.BinOp):
            a, b = walk(node.left), walk(node.right)
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div):
                return _trunc(a, b)
        raise ValueError("unsupported node")

    return walk(ast.parse(expr.strip(), mode="eval"))


def brute_force(expr: str) -> int:
    """Quadratic brute force: repeatedly reduce the innermost bracket.

    Each flat segment is evaluated by two scans over a token list, first
    for * and /, then for + and -. Unary signs are folded into numbers.
    """
    s = expr.replace(" ", "")
    while "(" in s:
        close = s.index(")")
        open_ = s.rindex("(", 0, close)
        value = _flat(s[open_ + 1:close])
        s = s[:open_] + f"[{value}]" + s[close + 1:]
    return _flat(s)


def _flat(seg: str) -> int:
    toks: list = []
    i = 0
    sign = 1
    while i < len(seg):
        c = seg[i]
        expecting = not toks or isinstance(toks[-1], str)
        if c in "+-" and expecting:
            if c == "-":
                sign = -sign
            i += 1
        elif c.isdigit() or c == "[":
            if c == "[":
                j = seg.index("]", i)
                val = int(seg[i + 1:j])
                i = j + 1
            else:
                j = i
                while j < len(seg) and seg[j].isdigit():
                    j += 1
                val = int(seg[i:j])
                i = j
            toks.append(sign * val)
            sign = 1
        else:
            toks.append(c)
            i += 1
    # Pass 1: * and / from left to right.
    out = [toks[0]]
    k = 1
    while k < len(toks):
        op, val = toks[k], toks[k + 1]
        if op == "*":
            out[-1] = out[-1] * val
        elif op == "/":
            out[-1] = _trunc(out[-1], val)
        else:
            out += [op, val]
        k += 2
    # Pass 2: + and - from left to right.
    total = out[0]
    for k in range(1, len(out), 2):
        total = total + out[k + 1] if out[k] == "+" else total - out[k + 1]
    return total


def random_expr(rng: random.Random, depth: int = 0) -> str:
    """Random valid expression with brackets, unary minus and spaces."""
    parts = []
    for idx in range(rng.randint(1, 4)):
        if idx:
            parts.append(rng.choice(["+", "-", "*", "/", " + ", " * "]))
        prefix = "-" if rng.random() < 0.2 else ""
        if depth < 3 and rng.random() < 0.3:
            parts.append(prefix + "(" + random_expr(rng, depth + 1) + ")")
        else:
            parts.append(prefix + str(rng.randint(0, 30)))
    return "".join(parts)


EXAMPLES = [
    ("1 + 1", 2),
    (" 2-1 + 2 ", 3),
    ("(1+(4+5+2)-3)+(6+8)", 23),
    ("2*(5+5*2)/3+(6/2+8)", 21),
    ("(2+6*3+5-(3*14/7+2)*5)+3", -12),
    ("6-4/2", 4),
    ("-(2+3)", -5),
    ("2*-3", -6),
    ("7/-2", -3),
    ("0", 0),
]


class TestBaseExamples(unittest.TestCase):
    def test_examples_calculate(self):
        for expr, want in EXAMPLES:
            with self.subTest(expr=expr):
                self.assertEqual(calculate(expr), want)

    def test_examples_evaluate_and_compile(self):
        for expr, want in EXAMPLES:
            with self.subTest(expr=expr):
                self.assertEqual(evaluate(expr), want)
                self.assertEqual(compile_expression(expr, exact=False)(), want)

    def test_examples_match_references(self):
        for expr, want in EXAMPLES:
            with self.subTest(expr=expr):
                self.assertEqual(reference(expr), want)
                self.assertEqual(brute_force(expr), want)


class TestEdgeCases(unittest.TestCase):
    def test_single_values(self):
        self.assertEqual(calculate("7"), 7)
        self.assertEqual(calculate("(7)"), 7)
        self.assertEqual(calculate("((((7))))"), 7)
        self.assertEqual(calculate("-7"), -7)
        self.assertEqual(calculate("+7"), 7)

    def test_unary_signs(self):
        self.assertEqual(calculate("--3"), 3)
        self.assertEqual(calculate("-(-(3))"), 3)
        self.assertEqual(calculate("1 - -1"), 2)
        self.assertEqual(calculate("-2*-3"), 6)
        self.assertEqual(calculate("-(2)*3"), -6)
        self.assertEqual(calculate("- 3"), -3)

    def test_truncation_toward_zero(self):
        self.assertEqual(calculate("7/2"), 3)
        self.assertEqual(calculate("-7/2"), -3)
        self.assertEqual(calculate("7/-2"), -3)
        self.assertEqual(calculate("-7/-2"), 3)
        self.assertEqual(calculate("1-7/2"), -2)
        self.assertEqual(calculate("14/3*2"), 8)  # left to right, ties in precedence

    def test_equal_precedence_left_to_right(self):
        self.assertEqual(calculate("10-3-2"), 5)
        self.assertEqual(calculate("100/10/5"), 2)
        self.assertEqual(calculate("10-(3-2)"), 9)

    def test_large_values(self):
        big = "999999999999 * 999999999999 * 999999999999"
        self.assertEqual(calculate(big), 999999999999 ** 3)
        self.assertEqual(calculate("2147483647+1"), 2147483648)

    def test_long_flat_input(self):
        expr = "+".join(["1"] * 100000)
        self.assertEqual(calculate(expr), 100000)

    def test_deep_nesting_no_recursion(self):
        depth = 100000
        expr = "(" * depth + "1+2" + ")" * depth
        self.assertEqual(calculate(expr), 3)

    def test_division_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            calculate("1/0")
        with self.assertRaises(ZeroDivisionError):
            calculate("5/(3-3)")
        with self.assertRaises(ZeroDivisionError):
            evaluate("1/(2-2)")

    def test_invalid_inputs(self):
        for bad in ["", "   ", "1+", "*2", "(1+2", "1+2)", "()", "1 2",
                    "(1)(2)", "2(3)", "1+*2", "a+1", "1)+(2"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    calculate(bad)

    def test_invalid_inputs_extended(self):
        for bad in ["", "1+", "(1", "1)", "1 2"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    evaluate(bad)
                with self.assertRaises(ValueError):
                    to_rpn(bad)


class TestVariants(unittest.TestCase):
    def test_variant1_add_sub_only(self):
        self.assertEqual(calculate("1-(5-(2+3))"), 1)
        self.assertEqual(calculate("-(1+2)-(-3)"), 0)

    def test_variant2_no_brackets(self):
        self.assertEqual(calculate("3+2*2"), 7)
        self.assertEqual(calculate(" 3/2 "), 1)
        self.assertEqual(calculate(" 3+5 / 2 "), 5)

    def test_variant4_power(self):
        self.assertEqual(evaluate("2^3^2"), 512)
        self.assertEqual(evaluate("(2^3)^2"), 64)
        self.assertEqual(evaluate("-2^2"), -4)
        self.assertEqual(evaluate("(-2)^2"), 4)
        self.assertEqual(evaluate("2*3^2"), 18)
        self.assertEqual(evaluate("2^-1", exact=True), Fraction(1, 2))
        with self.assertRaises(ValueError):
            evaluate("2^-1")

    def test_variant5_variables(self):
        self.assertEqual(evaluate("x*(y+1)", {"x": 3, "y": 4}), 15)
        self.assertEqual(evaluate("rate_2 - x", {"rate_2": 10, "x": 4}), 6)
        with self.assertRaises(KeyError):
            evaluate("x+1")

    def test_variant6_exact(self):
        self.assertEqual(evaluate("7/2", exact=True), Fraction(7, 2))
        self.assertEqual(evaluate("1/3+1/6", exact=True), Fraction(1, 2))
        self.assertEqual(evaluate("1.5*4", exact=True), 6)
        self.assertEqual(evaluate("0.1+0.2", exact=True), Fraction(3, 10))
        with self.assertRaises(ValueError):
            evaluate("1.5")
        with self.assertRaises(ValueError):
            tokenize("1.2.3", exact=True)

    def test_compile_reuse(self):
        f = compile_expression("a*x^2 + b*x + c")
        self.assertEqual(f(a=1, b=-3, c=2, x=1), 0)
        self.assertEqual(f(a=1, b=-3, c=2, x=5), 12)
        self.assertEqual(f(a=2, b=0, c=0, x=Fraction(1, 2)), Fraction(1, 2))
        g = compile_expression("2*-3^2+-2^-1")
        self.assertEqual(g(), evaluate("2*-3^2+-2^-1", exact=True))


class TestRandomized(unittest.TestCase):
    def test_against_brute_force_and_reference(self):
        rng = random.Random(28)
        checked = 0
        for _ in range(3000):
            expr = random_expr(rng)
            try:
                want = brute_force(expr)
            except ZeroDivisionError:
                with self.assertRaises(ZeroDivisionError):
                    calculate(expr)
                continue
            with self.subTest(expr=expr):
                self.assertEqual(reference(expr), want)
                self.assertEqual(calculate(expr), want)
                self.assertEqual(evaluate(expr), want)
                self.assertEqual(compile_expression(expr, exact=False)(), want)
            checked += 1
        self.assertGreater(checked, 2000)

    def test_exact_mode_against_fraction_reference(self):
        rng = random.Random(2028)
        for _ in range(500):
            expr = random_expr(rng)
            tree = ast.parse(expr.strip(), mode="eval")

            def walk(node):
                if isinstance(node, ast.Expression):
                    return walk(node.body)
                if isinstance(node, ast.Constant):
                    return Fraction(node.value)
                if isinstance(node, ast.UnaryOp):
                    return -walk(node.operand)
                a, b = walk(node.left), walk(node.right)
                op = type(node.op)
                if op is ast.Add:
                    return a + b
                if op is ast.Sub:
                    return a - b
                if op is ast.Mult:
                    return a * b
                return a / b

            try:
                want = walk(tree)
            except ZeroDivisionError:
                continue
            with self.subTest(expr=expr):
                self.assertEqual(evaluate(expr, exact=True), want)


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review pass."""

    def test_non_ascii_digits_are_rejected(self):
        for bad in ["\u00b2", "1+\u0663", "\u0663", "\uff11+1"]:
            with self.assertRaises(ValueError):
                calculate(bad)
            with self.assertRaises(ValueError):
                evaluate(bad)

    def test_unary_chains_and_bracketed_divisions(self):
        self.assertEqual(calculate("--3"), 3)
        self.assertEqual(calculate("-+-3"), 3)
        self.assertEqual(calculate("1-7/2"), -2)
        self.assertEqual(calculate("-(7)/2"), -3)
        self.assertEqual(calculate("(0-7)/(0-2)*-1"), -3)
        self.assertEqual(calculate("2*(3+4)"), 14)
        self.assertEqual(calculate("((2))*((3))-((((4))))"), 2)
        with self.assertRaises(ValueError):
            calculate("()")
        with self.assertRaises(ValueError):
            calculate("(1)(2)")
        with self.assertRaises(ValueError):
            calculate("1\t+1")

    def test_deep_nesting_with_unary_and_large_result(self):
        depth = 50_000
        s = "-(" * depth + "2" + ")" * depth
        self.assertEqual(calculate(s), 2)  # an even number of minus signs
        s = "(" * depth + "1" + "*3)" * depth
        self.assertEqual(calculate(s), 3 ** depth)
        self.assertEqual(compile_expression("-2^2")(), -4)


if __name__ == "__main__":
    unittest.main()
