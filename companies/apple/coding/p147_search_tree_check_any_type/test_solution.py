import random
import unittest

from solution import (
    TreeNode,
    is_search_tree,
    is_search_tree_few_compares,
    is_search_tree_from_less,
    is_search_tree_shallow,
    is_search_tree_with_repeats,
)


def by_number(a, b):
    return (a > b) - (a < b)


def by_length(a, b):
    """Shorter strings come first, and equal lengths use the alphabet."""
    return by_number((len(a), a), (len(b), b))


class Sealed:
    """A value that fails on every direct comparison. Only compare_sealed may look inside."""

    def __init__(self, key):
        self.key = key

    def _refuse(self, other):
        raise AssertionError("a value was compared without the given function")

    __lt__ = __le__ = __gt__ = __ge__ = __eq__ = __ne__ = _refuse
    __hash__ = None

    def __bool__(self):
        raise AssertionError("the truth value of a node value was used")


def compare_sealed(a, b):
    return 37 * (a.key - b.key)  # only the sign has a meaning


STRICT = {
    "base": is_search_tree,
    "shallow": is_search_tree_shallow,
    "few": is_search_tree_few_compares,
    "less": lambda root, compare: is_search_tree_from_less(root, lambda a, b: compare(a, b) < 0),
}


def values(node):
    return [] if node is None else values(node.left) + [node.val] + values(node.right)


def brute(node, compare, repeats=False):
    """Check every pair of a node and a descendant, straight from the definition."""
    if node is None:
        return True
    limit = 0 if repeats else -1
    return (all(compare(v, node.val) < 0 for v in values(node.left))
            and all((compare(node.val, v) > 0) - (compare(node.val, v) < 0) <= limit
                    for v in values(node.right))
            and brute(node.left, compare, repeats) and brute(node.right, compare, repeats))


def random_shape(rng, n):
    """Return a tree with n nodes and no values yet."""
    if n == 0:
        return None
    k = rng.randint(0, n - 1)
    return TreeNode(None, random_shape(rng, k), random_shape(rng, n - 1 - k))


def fill(node, supply):
    """Assign values from left to right."""
    if node is not None:
        fill(node.left, supply)
        node.val = next(supply)
        fill(node.right, supply)


def chain(keys, side):
    """The first key is at the root, and each next one hangs on the given side."""
    root = None
    for key in reversed(keys):
        root = TreeNode(key, **{side: root})
    return root


TREES = {
    "A": (TreeNode(2, TreeNode(1), TreeNode(3)), True),
    "B": (TreeNode(5, TreeNode(1), TreeNode(8, TreeNode(6), TreeNode(9))), True),
    "C": (TreeNode(5, TreeNode(3), TreeNode(8, TreeNode(4), TreeNode(9))), False),
    "D": (TreeNode(2, TreeNode(2), TreeNode(3)), False),
}


class TestStrict(unittest.TestCase):
    def check(self, root, compare, expected):
        for name, function in STRICT.items():
            with self.subTest(function=name):
                self.assertIs(function(root, compare), expected)

    def test_integer_examples(self):
        for name, (root, expected) in TREES.items():
            with self.subTest(tree=name):
                self.check(root, by_number, expected)

    def test_string_examples(self):
        self.check(TreeNode("fig", TreeNode("kiwi"), TreeNode("apple")), by_number, False)
        self.check(TreeNode("kiwi", TreeNode("fig"), TreeNode("apple")), by_length, True)
        self.check(TreeNode("kiwi", TreeNode("fig"), TreeNode("apple")), by_number, False)

    def test_empty_and_single_node(self):
        def never(a, b):
            raise AssertionError("nothing to compare")

        self.check(None, never, True)
        self.check(TreeNode(None), never, True)
        self.check(TreeNode(0), never, True)

    def test_equal_values(self):
        for root in (TreeNode(1, TreeNode(1)), TreeNode(1, None, TreeNode(1)),
                     TreeNode(3, TreeNode(1, None, TreeNode(3))),
                     TreeNode(3, None, TreeNode(5, TreeNode(3)))):
            self.check(root, by_number, False)

    def test_error_deep_inside(self):
        # 9 fits its parent, but it lies on the left side of 8.
        self.check(TreeNode(8, TreeNode(4, TreeNode(2), TreeNode(9))), by_number, False)
        # 7 fits its parent, but it lies on the right side of 8.
        self.check(TreeNode(8, None, TreeNode(12, TreeNode(7))), by_number, False)

    def test_none_is_a_real_value(self):
        def none_first(a, b):
            return by_number(-1 if a is None else a, -1 if b is None else b)

        self.check(TreeNode(None, None, TreeNode(0)), none_first, True)
        self.check(TreeNode(None, TreeNode(0)), none_first, False)
        self.check(TreeNode(None, None, TreeNode(None)), none_first, False)
        self.check(TreeNode(None, None, TreeNode(4, TreeNode(None))), none_first, False)
        self.check(TreeNode(4, TreeNode(None, None, TreeNode(2))), none_first, True)

    def test_reversed_order(self):
        self.check(TreeNode(2, TreeNode(3), TreeNode(1)), lambda a, b: b - a, True)
        self.check(TREES["A"][0], lambda a, b: b - a, False)

    def test_errors_reach_the_caller(self):
        root = TreeNode(1, TreeNode("x"))
        for name, function in STRICT.items():
            with self.subTest(function=name):
                with self.assertRaises(TypeError):
                    function(root, by_number)

    def test_random_against_brute_force(self):
        rng = random.Random(147)
        seen = {True: 0, False: 0}
        for _ in range(1200):
            n = rng.randint(0, 9)
            root = random_shape(rng, n)
            keys = sorted(rng.sample(range(20), n))
            if n and rng.random() < 0.6:  # one wrong value
                keys[rng.randrange(n)] = rng.randrange(20)
            fill(root, iter([Sealed(k) for k in keys]))
            expected = brute(root, compare_sealed)
            seen[expected] += 1
            for name, function in STRICT.items():
                self.assertIs(function(root, compare_sealed), expected, (name, keys))
        self.assertGreater(min(seen.values()), 300)


class TestLongChains(unittest.TestCase):
    def test_base_handles_a_chain_of_100000_nodes(self):
        n = 100_000
        keys = list(range(n))
        for function in (is_search_tree, is_search_tree_few_compares, is_search_tree_with_repeats):
            with self.subTest(function=function.__name__):
                self.assertIs(function(chain(keys, "right"), by_number), True)
                self.assertIs(function(chain(keys[::-1], "left"), by_number), True)
                self.assertIs(function(chain(keys[:-1] + [n - 3], "right"), by_number), False)

    def test_zigzag_chain_where_both_limits_keep_moving(self):
        n = 100_000
        low, high, keys = 0, n - 1, []
        while low <= high:  # the keys run 0, n-1, 1, n-2, and so on toward the middle
            keys.append(low if len(keys) % 2 == 0 else high)
            low, high = (low + 1, high) if len(keys) % 2 else (low, high - 1)
        for last, expected in [(keys[-1], True), (0, False), (n - 1, False), (keys[-2], False)]:
            root = None
            for i in range(n - 1, -1, -1):
                key = last if i == n - 1 else keys[i]
                root = TreeNode(key, None, root) if i % 2 == 0 else TreeNode(key, root)
            for function in (is_search_tree, is_search_tree_few_compares):
                with self.subTest(function=function.__name__, last=last):
                    self.assertIs(function(root, by_number), expected)

    def test_shallow_handles_500_levels(self):
        self.assertIs(is_search_tree_shallow(chain(list(range(500)), "right"), by_number), True)


class TestRepeats(unittest.TestCase):
    def test_cases(self):
        for root, expected in [
            (None, True),
            (TreeNode(1, None, TreeNode(1)), True),
            (TreeNode(1, TreeNode(1)), False),
            (TreeNode(3, None, TreeNode(5, TreeNode(3))), True),
            (TreeNode(3, TreeNode(1, None, TreeNode(3))), False),
            (TreeNode(3, None, TreeNode(5, TreeNode(2))), False),
            (TREES["B"][0], True),
            (TREES["C"][0], False),
        ]:
            self.assertIs(is_search_tree_with_repeats(root, by_number), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        seen = {True: 0, False: 0}
        for _ in range(1200):
            root = random_shape(rng, rng.randint(0, 6))
            keys = sorted(rng.randrange(5) for _ in range(6))
            fill(root, iter([Sealed(k) for k in keys]))
            expected = brute(root, compare_sealed, repeats=True)
            seen[expected] += 1
            self.assertIs(is_search_tree_with_repeats(root, compare_sealed), expected, keys)
        self.assertGreater(min(seen.values()), 200)


class TestNumberOfCalls(unittest.TestCase):
    def count(self, function, root):
        calls = []

        def compare(a, b):
            calls.append((a, b))
            return by_number(a, b)

        self.assertIs(function(root, compare), True)
        return len(calls)

    def test_few_compares_keeps_its_limit_on_invalid_trees(self):
        rng = random.Random(6)
        for _ in range(500):
            n = rng.randint(1, 12)
            root = random_shape(rng, n)
            fill(root, iter([rng.randrange(6) for _ in range(n)]))
            calls = []

            def compare(a, b):
                calls.append((a, b))
                return (a - b) / 1000  # a small fraction also has a sign

            self.assertIs(is_search_tree_few_compares(root, compare), brute(root, by_number))
            self.assertLessEqual(len(calls), n - 1)

    def test_calls_on_valid_trees(self):
        rng = random.Random(5)
        for _ in range(300):
            n = rng.randint(1, 30)
            root = random_shape(rng, n)
            fill(root, iter(range(n)))
            left_edge = right_edge = 0
            node = root
            while node is not None:
                left_edge, node = left_edge + 1, node.left
            node = root
            while node is not None:
                right_edge, node = right_edge + 1, node.right
            self.assertEqual(self.count(is_search_tree, root), 2 * n - left_edge - right_edge)
            self.assertEqual(self.count(is_search_tree_few_compares, root), n - 1)


if __name__ == "__main__":
    unittest.main()
