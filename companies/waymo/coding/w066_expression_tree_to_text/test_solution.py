"""Tests for w066. They import only public names from the solution module.

Python's own parser is the independent check, because Python gives + - * / the same
levels and the same grouping. The power sign ^ becomes ** for it.
"""

import ast
import itertools
import random
import unittest
from fractions import Fraction

from solution import Node, parse_infix, to_infix, to_infix_exact, to_infix_extended

# In this file a tree is a string, (operator, left, right) or ("neg", operand).
SYMBOL = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.Pow: "^"}


def node(tree):
    if isinstance(tree, str):
        return Node(tree)
    if tree[0] == "neg":
        return Node("-", None, node(tree[1]))
    return Node(tree[0], node(tree[1]), node(tree[2]))


def python_tree(text):
    """The tree that Python's parser sees in the text."""

    def convert(e):
        if isinstance(e, ast.Name):
            return e.id
        if isinstance(e, ast.Constant):
            return str(e.value)
        if isinstance(e, ast.UnaryOp):
            assert isinstance(e.op, ast.USub)
            return ("neg", convert(e.operand))
        return (SYMBOL[type(e.op)], convert(e.left), convert(e.right))

    return convert(ast.parse(text.replace("^", "**"), mode="eval").body)


def value(tree, env):
    if isinstance(tree, str):
        return env[tree]
    x, y = value(tree[1], env), value(tree[2], env)
    if tree[0] == "+":
        return x + y
    if tree[0] == "-":
        return x - y
    return x * y if tree[0] == "*" else x / y


def inner_nodes(tree, path=()):
    """Paths of all operator nodes except the root."""
    if isinstance(tree, str):
        return
    if path:
        yield path
    for i in range(1, len(tree)):
        yield from inner_nodes(tree[i], path + (i,))


def show(tree, wrapped, path=()):
    """Print the tree with a pair around each node whose path is in wrapped."""
    if isinstance(tree, str):
        return tree
    if tree[0] == "neg":
        text = "-" + show(tree[1], wrapped, path + (1,))
    else:
        text = f"{show(tree[1], wrapped, path + (1,))} {tree[0]} {show(tree[2], wrapped, path + (2,))}"
    return f"({text})" if path in wrapped else text


def fewest(tree, accepts):
    """Fewest pairs over every choice of subtrees to wrap, by trying all choices."""
    nodes = list(inner_nodes(tree))
    for count in range(len(nodes) + 1):
        for wrapped in itertools.combinations(nodes, count):
            if accepts(python_tree(show(tree, set(wrapped)))):
                return count
    raise AssertionError("a full set of pairs must work")


def all_trees(operators, names):
    """Every base tree with this many operators, whose leaves are names in order."""
    if operators == 0:
        yield names[0]
        return
    for left in range(operators):
        for x in all_trees(left, names[: left + 1]):
            for y in all_trees(operators - 1 - left, names[left + 1:]):
                for op in "+-*/":
                    yield (op, x, y)


def random_tree(rng, operators, symbols="+-*/", unary=False):
    if operators == 0:
        return rng.choice(["a", "b", "c", "d", "x1", "7"] if unary else ["a", "b", "c", "d"])
    if unary and rng.random() < 0.3:
        return ("neg", random_tree(rng, operators - 1, symbols, unary))
    left = rng.randrange(operators)
    return (
        rng.choice(symbols),
        random_tree(rng, left, symbols, unary),
        random_tree(rng, operators - 1 - left, symbols, unary),
    )


# tree, text with the same value, text with the same tree
EXAMPLES = [
    (("*", ("+", "a", "b"), "c"), "(a + b) * c", "(a + b) * c"),
    (("-", "a", ("-", "b", "c")), "a - (b - c)", "a - (b - c)"),
    (("-", ("-", "a", "b"), "c"), "a - b - c", "a - b - c"),
    (("/", "a", ("*", "b", "c")), "a / (b * c)", "a / (b * c)"),
    (("/", "a", ("/", "b", "c")), "a / (b / c)", "a / (b / c)"),
    (("+", "a", ("+", "b", "c")), "a + b + c", "a + (b + c)"),
    (("*", "a", ("/", "b", "c")), "a * b / c", "a * (b / c)"),
    (("+", "a", ("*", "b", "c")), "a + b * c", "a + b * c"),
    (("*", "a", ("-", "b", ("+", "c", "d"))), "a * (b - (c + d))", "a * (b - (c + d))"),
    (("+", "a", ("-", "b", "c")), "a + b - c", "a + (b - c)"),
    ("speed", "speed", "speed"),
]


class BaseAndExactTests(unittest.TestCase):
    def test_examples(self):
        for tree, same_value, same_tree in EXAMPLES:
            with self.subTest(tree=tree):
                self.assertEqual(to_infix(node(tree)), same_value)
                self.assertEqual(to_infix_exact(node(tree)), same_tree)

    def test_integer_division_needs_the_exact_form(self):
        tree = ("*", "2", ("/", "3", "2"))
        self.assertEqual(to_infix(node(tree)), "2 * 3 / 2")
        self.assertEqual(to_infix_exact(node(tree)), "2 * (3 / 2)")
        self.assertEqual((2 * (3 // 2), 2 * 3 // 2), (2, 3))

    def test_moved_pairs_can_be_fewer(self):
        # The printed pairs go around whole subtrees. Another grouping has one pair.
        tree = ("-", "a", ("-", "b", ("-", "c", "d")))
        self.assertEqual(to_infix(node(tree)), "a - (b - (c - d))")
        env = {"a": 2, "b": 30, "c": 500, "d": 7000}
        self.assertEqual(value(tree, env), value(python_tree("a - (b - c) - d"), env))

    def check_small(self, trees):
        rng = random.Random(66)
        env = {name: Fraction(rng.randrange(10**6, 10**9), rng.randrange(10**6, 10**9)) for name in "abcde"}
        for tree in trees:
            want = value(tree, env)
            text = to_infix(node(tree))
            self.assertEqual(value(python_tree(text), env), want, text)
            self.assertEqual(text.count("("), fewest(tree, lambda t: value(t, env) == want), text)
            text = to_infix_exact(node(tree))
            self.assertEqual(python_tree(text), tree, text)
            self.assertEqual(text.count("("), fewest(tree, lambda t: t == tree), text)

    def test_every_tree_up_to_three_operators(self):
        for operators in range(4):
            self.check_small(all_trees(operators, "abcd"))

    def test_every_tree_with_four_operators(self):
        trees = list(all_trees(4, "abcde"))
        self.assertEqual(len(trees), 14 * 4**4)
        self.check_small(trees)

    def test_random_larger_trees(self):
        rng = random.Random(1)
        env = {name: Fraction(rng.randrange(10**6, 10**9), rng.randrange(10**6, 10**9)) for name in "abcd"}
        for _ in range(300):
            tree = random_tree(rng, rng.randrange(5, 25))
            try:
                want = value(tree, env)
            except ZeroDivisionError:
                continue
            self.assertEqual(value(python_tree(to_infix(node(tree))), env), want)
            self.assertEqual(python_tree(to_infix_exact(node(tree))), tree)

    def test_bad_trees(self):
        a, b = Node("a"), Node("b")
        bad = [
            None, "a", Node(""), Node("+"), Node("-3"), Node("a b"), Node("3a"), Node("\u0663"), Node("a\n"),
            Node("+", a), Node("-", None, b), Node("%", a, b), Node("^", a, b), Node("a", b, b),
            Node("+", a, Node("?")), Node("+", a, "b"), Node(7), Node("+-", a, b), Node("", a, b),
        ]
        for tree in bad:
            for function in (to_infix, to_infix_exact):
                with self.subTest(tree=tree, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(tree)

    def test_deep_trees(self):
        size = 30000
        left = right = Node("a")
        for _ in range(size):
            left, right = Node("-", left, Node("b")), Node("-", Node("b"), right)
        self.assertEqual(to_infix(left), "a" + " - b" * size)
        self.assertEqual(to_infix_exact(right), "b - (" * (size - 1) + "b - a" + ")" * (size - 1))

    def test_input_is_not_changed(self):
        tree = node(EXAMPLES[8][0])
        to_infix(tree), to_infix_exact(tree), to_infix_extended(tree)
        self.assertEqual(tree, node(EXAMPLES[8][0]))


EXTENDED = [
    (("^", ("^", "a", "b"), "c"), "(a ^ b) ^ c"),
    (("^", "a", ("^", "b", "c")), "a ^ b ^ c"),
    (("^", ("neg", "a"), "b"), "(-a) ^ b"),
    (("neg", ("^", "a", "b")), "-a ^ b"),
    (("^", "a", ("neg", "b")), "a ^ -b"),
    (("neg", ("*", "a", "b")), "-(a * b)"),
    (("*", ("neg", "a"), "b"), "-a * b"),
    (("-", "a", ("neg", "b")), "a - -b"),
    (("neg", ("neg", "a")), "--a"),
    (("^", "a", ("*", "b", "c")), "a ^ (b * c)"),
]


class ExtendedTests(unittest.TestCase):
    def test_examples(self):
        for tree, text in EXTENDED:
            with self.subTest(tree=tree):
                self.assertEqual(to_infix_extended(node(tree)), text)
                self.assertEqual(python_tree(text), tree)

    def test_same_as_exact_without_the_new_operators(self):
        for tree, _, same_tree in EXAMPLES:
            self.assertEqual(to_infix_extended(node(tree)), same_tree)

    def test_random_trees_keep_their_shape_with_fewest_pairs(self):
        rng = random.Random(2)
        for _ in range(700):
            tree = random_tree(rng, rng.randrange(6), "+-*/^^", unary=True)
            text = to_infix_extended(node(tree))
            self.assertEqual(python_tree(text), tree, text)
            self.assertEqual(text.count("("), fewest(tree, lambda t: t == tree), text)

    def test_bad_trees(self):
        for tree in (Node("-", Node("a")), Node("^", None, Node("a")), Node("+", None, Node("a"))):
            with self.assertRaises(ValueError):
                to_infix_extended(tree)


class ParseTests(unittest.TestCase):
    def test_examples(self):
        for tree, text in EXTENDED + [(t, s) for t, _, s in EXAMPLES]:
            with self.subTest(text=text):
                self.assertEqual(parse_infix(text), node(tree))

    def test_spaces_and_extra_pairs(self):
        self.assertEqual(parse_infix(" ((a))+\t( 12*b ) "), node(("+", "a", ("*", "12", "b"))))

    def test_matches_python_on_random_text(self):
        rng = random.Random(3)
        for _ in range(500):
            tree = random_tree(rng, rng.randrange(9), "+-*/^^", unary=True)
            nodes = list(inner_nodes(tree))
            text = show(tree, set(rng.sample(nodes, rng.randrange(len(nodes) + 1))))
            self.assertEqual(parse_infix(text), node(python_tree(text)), text)

    def test_bad_text(self):
        for text in ("", "  ", "a b", "a +", "+ a", "* a", "(a", "a)", "()", "a ()", "(a) b", "a + * b",
                     "a $ b", "a % b", "2(3)", "a\nb", "3a", "a - ", "(a + )", ")a("):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_infix(text)

    def test_deep_text(self):
        size = 30000
        text = "b - (" * size + "a" + ")" * size
        tree = parse_infix(text)
        for _ in range(size):
            self.assertEqual((tree.value, tree.left.value), ("-", "b"))
            tree = tree.right
        self.assertEqual(tree.value, "a")


class AdversarialTests(unittest.TestCase):
    def test_shared_subtree_is_written_at_each_place(self):
        shared = Node("-", Node("a"), Node("b"))  # one object that stands in three places
        tree = Node("-", Node("*", shared, shared), shared)
        self.assertEqual(to_infix(tree), "(a - b) * (a - b) - (a - b)")
        self.assertEqual(to_infix_extended(Node("^", shared, Node("-", None, shared))), "(a - b) ^ -(a - b)")

    def test_deep_chains_of_power_and_minus(self):
        size = 20000
        left = right = minus = Node("a")
        for _ in range(size):
            left, right = Node("^", left, Node("b")), Node("^", Node("b"), right)
            minus = Node("-", None, minus)
        self.assertEqual(to_infix_extended(left), "(" * (size - 1) + "a ^ b" + ") ^ b" * (size - 1))
        self.assertEqual(to_infix_extended(right), "b ^ " * size + "a")
        self.assertEqual(to_infix_extended(minus), "-" * size + "a")
        for text in ("b ^ " * size + "a", "-" * size + "a", "a" + " ^ -b" * size):
            self.assertEqual(to_infix_extended(parse_infix(text)), text)


if __name__ == "__main__":
    unittest.main()
