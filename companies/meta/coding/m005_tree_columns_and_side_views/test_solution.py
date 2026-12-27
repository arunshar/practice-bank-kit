"""Tests for m005. Trees are built by helpers in this file, except in the build_tree tests."""
import random
import unittest

from solution import (
    TreeNode,
    build_tree,
    left_and_right_views,
    right_side_view,
    right_side_view_second_method,
    vertical_order,
    vertical_order_second_method,
    vertical_order_sorted_cells,
)

N = None
VERTICAL = (vertical_order, vertical_order_second_method)
RIGHT = (right_side_view, right_side_view_second_method)


def t(val, left=None, right=None):
    return TreeNode(val, left, right)


def perfect_seven():
    return t(1, t(2, t(4), t(5)), t(3, t(6), t(7)))


def shared_cell(a=5, b=4):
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


def brute_columns(root, by_value):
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


def brute_views(root):
    nodes = paths(root)
    depths = sorted({len(p) for p in nodes})
    left = [nodes[min(p for p in nodes if len(p) == d)] for d in depths]
    right = [nodes[max(p for p in nodes if len(p) == d)] for d in depths]
    return left, right


def level_list(root):
    """Write a tree as a level-order list with no trailing nulls."""
    out, row = [], [root]
    while row:
        out += [node.val if node else None for node in row]
        row = [child for node in row if node for child in (node.left, node.right)]
    while out and out[-1] is None:
        out.pop()
    return out


class VerticalOrderTests(unittest.TestCase):
    def check(self, root, expected):
        for fn in VERTICAL:
            with self.subTest(fn=fn.__name__):
                self.assertEqual(fn(root), expected)

    def test_source_example_mixed(self):
        self.check(t(3, t(9), t(20, t(15), t(7))), [[9], [3, 15], [20], [7]])

    def test_source_example_perfect(self):
        self.check(perfect_seven(), [[4], [2], [1, 5, 6], [3], [7]])

    def test_empty_and_single(self):
        self.check(None, [])
        self.check(t(0), [[0]])

    def test_shared_cell_keeps_left_to_right_not_value_order(self):
        self.check(shared_cell(5, 4), [[2], [1, 5, 4], [3]])
        self.check(shared_cell(4, 5), [[2], [1, 4, 5], [3]])

    def test_high_node_in_right_subtree_beats_low_node_in_left_subtree(self):
        # Value 8 is at row 3, column 1 inside the left subtree. Value 3 is at row 1, column 1.
        root = t(1, t(2, None, t(5, None, t(8))), t(3))
        self.check(root, [[2], [1, 5], [3, 8]])

    def test_left_subtree_crosses_to_the_far_right(self):
        root = t(1, t(2, None, t(3, None, t(4, None, t(5)))))
        self.check(root, [[2], [1, 3], [4], [5]])

    def test_duplicates_and_negative_values(self):
        self.check(t(-1, t(-1), t(-1)), [[-1], [-1], [-1]])

    def test_one_sided_trees(self):
        self.check(t(1, t(2, t(3))), [[3], [2], [1]])
        self.check(t(1, None, t(2, None, t(3))), [[1], [2], [3]])


class SortedCellTests(unittest.TestCase):
    def test_shared_cell_is_sorted(self):
        self.assertEqual(vertical_order_sorted_cells(shared_cell(5, 4)), [[2], [1, 4, 5], [3]])

    def test_equal_values_are_kept(self):
        self.assertEqual(vertical_order_sorted_cells(shared_cell(5, 5)), [[2], [1, 5, 5], [3]])

    def test_sorting_never_crosses_rows(self):
        root = t(9, t(8, None, t(7)), t(6, t(5)))
        self.assertEqual(vertical_order_sorted_cells(root), [[8], [9, 5, 7], [6]])

    def test_source_trees_and_empty(self):
        self.assertEqual(vertical_order_sorted_cells(perfect_seven()), [[4], [2], [1, 5, 6], [3], [7]])
        self.assertEqual(vertical_order_sorted_cells(None), [])
        self.assertEqual(vertical_order_sorted_cells(t(3)), [[3]])


class SideViewTests(unittest.TestCase):
    def check(self, root, left, right):
        for fn in RIGHT:
            with self.subTest(fn=fn.__name__):
                self.assertEqual(fn(root), right)
        pair = left_and_right_views(root)
        self.assertEqual((list(pair[0]), list(pair[1])), (left, right))

    def test_source_example(self):
        self.check(perfect_seven(), [1, 2, 4], [1, 3, 7])

    def test_empty_and_single(self):
        self.check(None, [], [])
        self.check(t(0), [0], [0])

    def test_visible_node_can_sit_in_the_other_subtree(self):
        self.check(t(1, t(2, t(4)), t(3)), [1, 2, 4], [1, 3, 4])
        self.check(t(1, t(2), t(3, None, t(4))), [1, 2, 4], [1, 3, 4])

    def test_level_order_beats_horizontal_position(self):
        # Value 6 is in column 2 and value 7 is in column -2, but 7 is last on its level.
        left = t(2, None, t(4, None, t(5, None, t(6))))
        right = t(3, t(8, t(9, t(7))))
        self.check(t(1, left, right), [1, 2, 4, 5, 6], [1, 3, 8, 9, 7])

    def test_equal_values(self):
        self.check(t(1, t(1), t(1)), [1, 1], [1, 1])


class BuildTreeTests(unittest.TestCase):
    def test_round_trip_of_examples(self):
        for values in ([3, 9, 20, N, N, 15, 7], [1, 2, 3, 4, 5, 6, 7], [1, 2, 3, N, 5, 4],
                       [1, 2, 3, 4], [1, N, 2, N, 3], [0], [-1, 0]):
            with self.subTest(values=values):
                self.assertEqual(level_list(build_tree(values)), values)

    def test_children_attach_to_the_right_parent(self):
        root = build_tree([1, N, 2, 3])
        self.assertIsNone(root.left)
        self.assertEqual((root.right.val, root.right.left.val, root.right.right), (2, 3, None))

    def test_empty_forms_and_trailing_nulls(self):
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


class ScaleAndRandomTests(unittest.TestCase):
    def test_deep_chains(self):
        n = 10_000
        everything = list(range(n))
        sides = {
            "left": (lambda i: "left", [[v] for v in reversed(everything)]),
            "right": (lambda i: "right", [[v] for v in everything]),
            "zigzag": (lambda i: "left" if i % 2 else "right", [everything[1::2], everything[0::2]]),
        }
        for name, (side, columns) in sides.items():
            root = chain(n, side)
            # Compare outside subTest and assertEqual, so a failure does not print 10^4 values.
            for fn in VERTICAL + (vertical_order_sorted_cells,):
                self.assertTrue(fn(root) == columns, f"{fn.__name__} on {name}")
            for fn in RIGHT:
                self.assertTrue(fn(root) == everything, f"{fn.__name__} on {name}")
            left, right = left_and_right_views(root)
            self.assertTrue(list(left) == everything and list(right) == everything, name)

    def test_wide_perfect_tree(self):
        # The last of 10 levels holds 512 nodes, and many nodes share a cell.
        root = build_tree(list(range(1023, 0, -1)))
        left, right = brute_views(root)
        for fn in RIGHT:
            self.assertEqual(fn(root), right)
        pair = left_and_right_views(root)
        self.assertEqual((list(pair[0]), list(pair[1])), (left, right))
        for fn in VERTICAL:
            self.assertEqual(fn(root), brute_columns(root, by_value=False))
        self.assertEqual(vertical_order_sorted_cells(root), brute_columns(root, by_value=True))

    def test_deep_tree_of_zeros(self):
        # Zero is a valid value, so no function may treat it as a missing node.
        root = None
        for _ in range(3000):
            root = t(0, root, t(0))
        for fn in RIGHT:
            self.assertEqual(fn(root), [0] * 3001)
        self.assertEqual(sum(map(len, vertical_order(root))), 6000)

    def test_random_trees_match_brute_force(self):
        rng = random.Random(5)
        for trial in range(600):
            low, high = rng.choice([(-3, 3), (-1000, 1000)])
            root = random_tree(rng, rng.randint(0, 24), low, high)
            before = level_list(root)
            by_position = brute_columns(root, by_value=False)
            left, right = brute_views(root)
            for fn in VERTICAL:
                self.assertEqual(fn(root), by_position, (fn.__name__, before))
            self.assertEqual(vertical_order_sorted_cells(root), brute_columns(root, by_value=True), before)
            for fn in RIGHT:
                self.assertEqual(fn(root), right, (fn.__name__, before))
            pair = left_and_right_views(root)
            self.assertEqual((list(pair[0]), list(pair[1])), (left, right), before)
            self.assertEqual(level_list(root), before, "the input tree changed")

    def test_random_lists_rebuild_the_same_tree(self):
        rng = random.Random(6)
        for _ in range(300):
            values = level_list(random_tree(rng, rng.randint(0, 30), -9, 9))
            self.assertEqual(level_list(build_tree(values)), values)


if __name__ == "__main__":
    unittest.main()
