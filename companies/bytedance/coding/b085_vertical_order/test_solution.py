"""Tests for b085. Run with: practicebank test b085 --target solution"""
import random
import unittest

from solution import (
    bottom_view,
    build_tree,
    column_sums,
    top_view,
    vertical_order,
    vertical_order_by_value,
    vertical_order_dfs,
)

DEEP = 50_000


class Node:
    """A local tree node, so the tests do not depend on the class in the solution."""

    def __init__(self, val, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


def tree(spec):
    """Build a tree from nested literals: None, a value, or (value, left, right)."""
    if spec is None:
        return None
    if isinstance(spec, tuple):
        value, left, right = spec
        return Node(value, tree(left), tree(right))
    return Node(spec)


def spec_of(node):
    """Turn a small tree back into full (value, left, right) tuples."""
    return None if node is None else (node.val, spec_of(node.left), spec_of(node.right))


# (level-order list, the same tree as nested literals, base answer)
EXAMPLES = (
    ([6, 2, 9, None, None, 4, 8], (6, 2, (9, 4, 8)), [[2], [6, 4], [9], [8]]),
    ([9, 5, 3, 7, 6, 2, 4], (9, (5, 7, 6), (3, 2, 4)), [[7], [5], [9, 6, 2], [3], [4]]),
    ([1, 2, 3, None, 4, None, None, None, 5], (1, (2, None, (4, None, 5)), 3),
     [[2], [1, 4], [3, 5]]),
    ([1, 2, None, 3], (1, (2, 3, None), None), [[3], [2], [1]]),
    ([7, 7, 7, None, 7], (7, (7, None, 7), 7), [[7], [7, 7], [7]]),
    ([5], 5, [[5]]),
    ([], None, []),
)

FULL = (9, (5, 7, 6), (3, 2, 4))

# Column 1 is first reached in row 5 by two nodes at once, which hold 90 and 10.
# The two nodes come from different subtrees of node 2, and 90 is the one on the left.
SHARED_TOP = (1,
              (2,
               (3, None, (5, None, (7, None, 90))),
               (4, (6, None, (8, None, 10)), None)),
              None)


def random_tree(rng, size, low, high):
    """Attach nodes one by one to random free places."""
    if size == 0:
        return None
    root = Node(rng.randint(low, high))
    free = [(root, "left"), (root, "right")]
    for _ in range(size - 1):
        index = rng.randrange(len(free))
        free[index], free[-1] = free[-1], free[index]
        parent, side = free.pop()
        child = Node(rng.randint(low, high))
        setattr(parent, side, child)
        free += [(child, "left"), (child, "right")]
    return root


def all_cells(node, path=""):
    """Yield (column, row, path, value). The path string is made of L and R steps."""
    if node is not None:
        yield path.count("R") - path.count("L"), len(path), path, node.val
        yield from all_cells(node.left, path + "L")
        yield from all_cells(node.right, path + "R")


def brute(root, by_value=False):
    """Sort every node by its full key. Paths of equal length compare from left to right."""
    cells = list(all_cells(root))
    cells.sort(key=(lambda c: (c[0], c[1], c[3])) if by_value else (lambda c: c[:3]))
    grouped = {}
    for column, _, _, value in cells:
        grouped.setdefault(column, []).append(value)
    return list(grouped.values())


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for _, spec, expected in EXAMPLES:
            for solve in (vertical_order, vertical_order_dfs):
                with self.subTest(spec=spec, solve=solve.__name__):
                    self.assertEqual(solve(tree(spec)), expected)

    def test_same_cell_is_left_to_right_and_not_by_value(self):
        self.assertEqual(vertical_order(tree(FULL))[2], [9, 6, 2])
        self.assertEqual(vertical_order_dfs(tree(FULL))[2], [9, 6, 2])

    def test_same_cell_from_far_apart_branches(self):
        expected = [[3], [2, 5, 6], [1, 4, 7, 8], [90, 10]]
        self.assertEqual(vertical_order(tree(SHARED_TOP)), expected)
        self.assertEqual(vertical_order_dfs(tree(SHARED_TOP)), expected)

    def test_all_right_chain(self):
        self.assertEqual(vertical_order(tree((1, None, (2, None, 3)))), [[1], [2], [3]])

    def test_zero_and_negative_values(self):
        self.assertEqual(vertical_order(tree((0, -1, (0, -5, None)))), [[-1], [0, -5], [0]])

    def test_tree_is_unchanged(self):
        for solve in (vertical_order, vertical_order_by_value, top_view, bottom_view,
                      column_sums, vertical_order_dfs):
            root = tree(FULL)
            before = spec_of(root)
            solve(root)
            self.assertEqual(spec_of(root), before)


class VariantTests(unittest.TestCase):
    def test_by_value_sorts_inside_one_cell_only(self):
        self.assertEqual(vertical_order_by_value(tree(FULL)), [[7], [5], [9, 2, 6], [3], [4]])
        self.assertEqual(vertical_order_by_value(tree(SHARED_TOP))[-1], [10, 90])

    def test_by_value_keeps_duplicates(self):
        root = tree((1, (2, None, 4), (3, 4, None)))
        self.assertEqual(vertical_order_by_value(root), [[2], [1, 4, 4], [3]])

    def test_views(self):
        self.assertEqual(top_view(tree(FULL)), [7, 5, 9, 3, 4])
        self.assertEqual(bottom_view(tree(FULL)), [7, 5, 2, 3, 4])

    def test_view_ties(self):
        self.assertEqual(top_view(tree(SHARED_TOP)), [3, 2, 1, 90])
        self.assertEqual(bottom_view(tree(SHARED_TOP)), [3, 6, 8, 10])

    def test_view_uses_the_row_and_not_the_visit_order(self):
        root = tree((1, (2, None, (4, None, 5)), 3))
        self.assertEqual(top_view(root), [2, 1, 3])
        self.assertEqual(bottom_view(root), [2, 4, 5])

    def test_column_sums(self):
        self.assertEqual(column_sums(tree(FULL)), [7, 5, 17, 3, 4])
        self.assertEqual(column_sums(tree((1, (2, None, -1), None))), [2, 0])

    def test_empty_and_single(self):
        for solve in (vertical_order_by_value, top_view, bottom_view, column_sums,
                      vertical_order_dfs):
            self.assertEqual(solve(None), [])
        self.assertEqual(vertical_order_by_value(Node(5)), [[5]])
        for solve in (top_view, bottom_view, column_sums):
            self.assertEqual(solve(Node(5)), [5])


class BuilderTests(unittest.TestCase):
    def test_examples(self):
        for values, spec, _ in EXAMPLES:
            with self.subTest(values=values):
                self.assertEqual(spec_of(build_tree(values)), spec_of(tree(spec)))

    def test_trailing_none(self):
        self.assertEqual(spec_of(build_tree([1, None, 2, None, None, None])),
                         spec_of(tree((1, None, 2))))
        self.assertIsNone(build_tree([None, None]))

    def test_zero_is_a_value(self):
        self.assertEqual(spec_of(build_tree([0, 0, 0, None, 0])),
                         spec_of(tree((0, (0, None, 0), 0))))

    def test_value_without_parent(self):
        for values in ([None, 1], [1, None, None, 2], [1, None, None, None, 0]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                build_tree(values)


class LargeTests(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(85)
        for trial in range(3000):
            # Half of the trials use few distinct values, so equal values are common.
            high = 3 if trial % 2 else 10_000
            root = random_tree(rng, rng.randint(0, 40), -high, high)
            expected = brute(root)
            self.assertEqual(vertical_order(root), expected)
            self.assertEqual(vertical_order_dfs(root), expected)
            self.assertEqual(vertical_order_by_value(root), brute(root, by_value=True))
            self.assertEqual(top_view(root), [column[0] for column in expected])
            self.assertEqual(bottom_view(root), [column[-1] for column in expected])
            self.assertEqual(column_sums(root), [sum(column) for column in expected])

    def check_all(self, root, expected):
        self.assertEqual(vertical_order(root), expected)
        self.assertEqual(vertical_order_dfs(root), expected)
        self.assertEqual(vertical_order_by_value(root), expected)
        self.assertEqual(top_view(root), [column[0] for column in expected])
        self.assertEqual(bottom_view(root), [column[-1] for column in expected])
        self.assertEqual(column_sums(root), [sum(column) for column in expected])

    def test_deep_left_chain(self):
        root = Node(DEEP - 1)
        for value in range(DEEP - 2, -1, -1):
            root = Node(value, left=root)
        self.check_all(root, [[value] for value in range(DEEP - 1, -1, -1)])

    def test_deep_zigzag(self):
        # Even rows sit in column 0 and odd rows sit in column -1.
        root = None
        for value in range(DEEP - 1, -1, -1):
            root = Node(value, left=root) if value % 2 == 0 else Node(value, right=root)
        self.check_all(root, [list(range(1, DEEP, 2)), list(range(0, DEEP, 2))])


class AdversarialTests(unittest.TestCase):
    def test_many_nodes_in_one_cell(self):
        # A full tree with 5 rows, numbered in level order from 1. Column 0 of the last
        # row holds the 6 nodes whose paths have two left steps and two right steps.
        root = build_tree(list(range(1, 32)))
        expected = brute(root)
        self.assertEqual(expected[4], [1, 5, 6, 19, 21, 22, 25, 26, 28])
        self.assertEqual(vertical_order(root), expected)
        self.assertEqual(vertical_order_dfs(root), expected)
        self.assertEqual(top_view(root), [16, 8, 4, 2, 1, 3, 7, 15, 31])
        self.assertEqual(bottom_view(root), [16, 8, 24, 12, 28, 14, 30, 15, 31])

    def test_zero_values_are_not_treated_as_missing(self):
        root = tree((0, (0, None, 4), (0, 7, None)))
        self.assertEqual(vertical_order(root), [[0], [0, 4, 7], [0]])
        self.assertEqual(vertical_order_dfs(root), [[0], [0, 4, 7], [0]])
        self.assertEqual(top_view(root), [0, 0, 0])
        self.assertEqual(bottom_view(root), [0, 7, 0])
        self.assertEqual(column_sums(root), [0, 11, 0])

    def test_left_subtree_reaches_past_the_right_edge(self):
        root = tree((1, (2, None, (3, None, (4, None, (5, None, 6)))), 9))
        expected = [[2], [1, 3], [9, 4], [5], [6]]
        self.assertEqual(vertical_order(root), expected)
        self.assertEqual(vertical_order_dfs(root), expected)
        self.assertEqual(vertical_order_by_value(root), expected)
        self.assertEqual(top_view(root), [2, 1, 9, 5, 6])
        self.assertEqual(bottom_view(root), [2, 3, 4, 5, 6])

    def test_by_value_keeps_rows_apart(self):
        # Sorting the whole column by value would put the lower and smaller value first.
        root = tree((5, (4, None, (3, None, -9)), 8))
        self.assertEqual(vertical_order_by_value(root), [[4], [5, 3], [8, -9]])


if __name__ == "__main__":
    unittest.main()
