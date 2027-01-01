"""Tests for u137. Trees are built by helpers here, except in the build_tree tests."""
import random
import unittest

from solution import (
    TreeNode,
    build_tree,
    vertical_order,
    vertical_order_by_position,
    vertical_order_second_method,
)

N = None
BY_VALUE = (vertical_order, vertical_order_second_method)
ALL = BY_VALUE + (vertical_order_by_position,)


def t(val, left=None, right=None):
    return TreeNode(val, left, right)


def shared_cell(a, b):
    """Nodes a and b share row 2 and column 0, with a on the left."""
    return t(1, t(2, None, t(a)), t(3, t(b)))


def chain(n, side):
    root = node = t(0)
    for i in range(1, n):
        child = t(i)
        setattr(node, side(i), child)
        node = child
    return root


def random_tree(rng, n, low, high):
    """Attach n nodes one at a time to random free slots."""
    if n == 0:
        return None
    root = t(rng.randint(low, high))
    slots = [(root, "left"), (root, "right")]
    for _ in range(n - 1):
        parent, side = slots.pop(rng.randrange(len(slots)))
        child = t(rng.randint(low, high))
        setattr(parent, side, child)
        slots += [(child, "left"), (child, "right")]
    return root


def paths(root):
    """Map each root-to-node path, written with L and R, to the node value."""
    out = {}
    todo = [(root, "")] if root else []
    while todo:
        node, path = todo.pop()
        out[path] = node.val
        if node.left:
            todo.append((node.left, path + "L"))
        if node.right:
            todo.append((node.right, path + "R"))
    return out


def brute(root, by_value):
    """Rescan every node for every (column, row) pair. Paths in one row sort left to right."""
    nodes = paths(root)
    col = {p: p.count("R") - p.count("L") for p in nodes}
    result = []
    for c in sorted(set(col.values())):
        column = []
        for r in range(max(map(len, nodes)) + 1):
            cell = [nodes[p] for p in sorted(nodes) if col[p] == c and len(p) == r]
            column += sorted(cell) if by_value else cell
        result.append(column)
    return result


def level_list(root):
    """Write a tree as a level-order list with no None at the end."""
    out, row = [], [root]
    while row:
        out += [node.val if node else None for node in row]
        row = [child for node in row if node for child in (node.left, node.right)]
    while out and out[-1] is None:
        out.pop()
    return out


class VerticalOrderTests(unittest.TestCase):
    def check(self, functions, root, expected):
        for fn in functions:
            with self.subTest(fn=fn.__name__):
                self.assertEqual(fn(root), expected)

    def test_source_example(self):
        self.check(ALL, t(3, t(9), t(20, t(15), t(7))), [[9], [3, 15], [20], [7]])

    def test_larger_value_on_the_left_of_a_shared_cell(self):
        self.check(BY_VALUE, shared_cell(5, 4), [[2], [1, 4, 5], [3]])
        self.check((vertical_order_by_position,), shared_cell(5, 4), [[2], [1, 5, 4], [3]])

    def test_smaller_value_on_the_left_of_a_shared_cell(self):
        self.check(ALL, shared_cell(4, 5), [[2], [1, 4, 5], [3]])

    def test_equal_values_are_all_kept(self):
        self.check(ALL, shared_cell(5, 5), [[2], [1, 5, 5], [3]])

    def test_row_comes_before_value(self):
        # Column 0 holds 9 at the top and then 5 and 7 in one cell.
        root = t(9, t(8, None, t(7)), t(6, t(5)))
        self.check(BY_VALUE, root, [[8], [9, 5, 7], [6]])
        self.check((vertical_order_by_position,), root, [[8], [9, 7, 5], [6]])

    def test_high_node_in_right_subtree_beats_low_node_in_left_subtree(self):
        # Value 0 is at row 3, column 1 inside the left subtree. Value 3 is at row 1.
        root = t(1, t(2, None, t(5, None, t(0))), t(3))
        self.check(ALL, root, [[2], [1, 5], [3, 0]])

    def test_empty_and_single(self):
        self.check(ALL, None, [])
        self.check(ALL, t(0), [[0]])

    def test_one_sided_trees(self):
        self.check(ALL, t(1, t(2, t(3))), [[3], [2], [1]])
        self.check(ALL, t(1, None, t(2, None, t(3))), [[1], [2], [3]])

    def test_perfect_tree(self):
        root = t(1, t(2, t(4), t(6)), t(3, t(5), t(7)))
        self.check(BY_VALUE, root, [[4], [2], [1, 5, 6], [3], [7]])
        self.check((vertical_order_by_position,), root, [[4], [2], [1, 6, 5], [3], [7]])

    def test_ties_deep_inside_a_wide_row(self):
        # Row 3 of a full tree puts three nodes in each of two cells, largest first.
        row_3 = [t(v) for v in (90, 80, 70, 60, 50, 40, 30, 20)]
        row_2 = [t(0, row_3[2 * i], row_3[2 * i + 1]) for i in range(4)]
        root = t(5, t(6, row_2[0], row_2[1]), t(7, row_2[2], row_2[3]))
        self.check(BY_VALUE, root,
                   [[90], [0], [6, 50, 70, 80], [5, 0, 0], [7, 30, 40, 60], [0], [20]])
        self.check((vertical_order_by_position,), root,
                   [[90], [0], [6, 80, 70, 50], [5, 0, 0], [7, 60, 40, 30], [0], [20]])

    def test_distant_cousins_share_a_cell(self):
        # The left arm turns right and the right arm turns left. They meet in row 4
        # at column 0 (nodes 7 and 6), and then they cross (nodes 9 and 8).
        left = t(2, None, t(0, None, t(7, None, t(9))))
        right = t(3, t(0, t(6, t(8))))
        root = t(1, t(4, left), t(4, None, right))
        self.check(BY_VALUE, root, [[2], [4, 0, 8], [1, 6, 7], [4, 0, 9], [3]])
        self.check((vertical_order_by_position,), root,
                   [[2], [4, 0, 8], [1, 7, 6], [4, 0, 9], [3]])

    def test_deep_chains(self):
        n = 10_000
        everything = list(range(n))
        sides = {
            "left": (lambda i: "left", [[v] for v in reversed(everything)]),
            "right": (lambda i: "right", [[v] for v in everything]),
            "zigzag": (lambda i: "left" if i % 2 else "right",
                       [everything[1::2], everything[0::2]]),
        }
        for name, (side, expected) in sides.items():
            root = chain(n, side)
            for fn in ALL:
                # assertTrue keeps a failure from printing all the values.
                self.assertTrue(fn(root) == expected, f"{fn.__name__} on {name}")

    def test_random_against_brute_force(self):
        rng = random.Random(137)
        for _ in range(500):
            root = random_tree(rng, rng.randint(0, 25), 0, 6)
            with self.subTest(values=level_list(root)):
                self.assertEqual(vertical_order(root), brute(root, True))
                self.assertEqual(vertical_order_second_method(root), brute(root, True))
                self.assertEqual(vertical_order_by_position(root), brute(root, False))

    def test_tree_is_not_changed(self):
        values = [1, 2, 3, N, 5, 4]
        root = build_tree(values)
        for fn in ALL:
            fn(root)
        self.assertEqual(level_list(root), values)


class BuildTreeTests(unittest.TestCase):
    def test_round_trip_of_examples(self):
        for values in ([3, 9, 20, N, N, 15, 7], [1, 2, 3, N, 5, 4], [1, 2, 3, 4],
                       [1, N, 2, N, 3], [0], [-1, 0]):
            with self.subTest(values=values):
                self.assertEqual(level_list(build_tree(values)), values)

    def test_children_attach_to_the_right_parent(self):
        root = build_tree([1, N, 2, 3])
        self.assertIsNone(root.left)
        self.assertEqual((root.right.val, root.right.left.val, root.right.right), (2, 3, None))

    def test_empty_forms_and_none_at_the_end(self):
        self.assertIsNone(build_tree([]))
        self.assertIsNone(build_tree([N]))
        self.assertIsNone(build_tree([N, N]))
        self.assertEqual(level_list(build_tree([1, N, N, N, N])), [1])

    def test_value_without_a_parent(self):
        for values in ([N, 1], [1, N, N, 2], [1, 2, N, N, N, 3]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                build_tree(values)

    def test_values_that_are_not_integers(self):
        for values in (["1"], [1.0], [True], [1, "2"], [1, N, False]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                build_tree(values)


if __name__ == "__main__":
    unittest.main()
