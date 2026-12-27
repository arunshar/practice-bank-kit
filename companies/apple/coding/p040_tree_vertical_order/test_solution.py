import random
import unittest
from math import comb

from solution import (
    TreeNode,
    build_tree,
    top_view,
    vertical_order,
    vertical_order_by_value,
    vertical_order_from_array,
)


def N(val, left=None, right=None):
    return TreeNode(val, left, right)


def example_1():
    return N(3, N(9), N(20, N(15), N(7)))


def example_2():
    return N(3, N(9, N(4), N(0)), N(8, N(1), N(7)))


def example_3():
    return N(1, N(2, N(4), N(6)), N(3, N(5), N(7)))


def example_4():
    return N(1, N(2, None, N(4, None, N(5))), N(3))


def chain(size, sides):
    """A chain 0, 1, 2, ... where node i hangs on sides[(i - 1) % len(sides)]."""
    nodes = [TreeNode(i) for i in range(size)]
    for i in range(1, size):
        setattr(nodes[i - 1], sides[(i - 1) % len(sides)], nodes[i])
    return nodes[0]


def random_tree(rng, size, low, high):
    if size == 0:
        return None
    root = TreeNode(rng.randint(low, high))
    free = [(root, "left"), (root, "right")]
    for _ in range(size - 1):
        parent, side = free.pop(rng.randrange(len(free)))
        node = TreeNode(rng.randint(low, high))
        setattr(parent, side, node)
        free += [(node, "left"), (node, "right")]
    return root


def records(node, path=""):
    """List (column, row, path, value) for each node, straight from the rules."""
    if node is None:
        return []
    col = path.count("R") - path.count("L")
    return (
        [(col, len(path), path, node.val)]
        + records(node.left, path + "L")
        + records(node.right, path + "R")
    )


def brute(root, key):
    """Sort all nodes by the full rule, then cut the list into columns."""
    rows = sorted(records(root), key=key)
    return [[r[3] for r in rows if r[0] == c] for c in sorted({r[0] for r in rows})]


def left_to_right(record):
    # Two nodes in one row have paths of equal length, and "L" < "R".
    return record[:3]


def smaller_value(record):
    return (record[0], record[1], record[3])


def to_array(root):
    """Write the compact level-order array, with every trailing null kept."""
    out, queue = [], [root]
    for node in queue:
        out.append(None if node is None else node.val)
        if node is not None:
            queue += [node.left, node.right]
    return out


class TestVerticalOrder(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(vertical_order(example_1()), [[9], [3, 15], [20], [7]])
        self.assertEqual(vertical_order(example_2()), [[4], [9], [3, 0, 1], [8], [7]])

    def test_tie_goes_left_first_even_when_value_is_larger(self):
        self.assertEqual(vertical_order(example_3()), [[4], [2], [1, 6, 5], [3], [7]])

    def test_higher_row_beats_left_subtree(self):
        self.assertEqual(vertical_order(example_4()), [[2], [1, 4], [3, 5]])

    def test_empty_and_single(self):
        self.assertEqual(vertical_order(None), [])
        self.assertEqual(vertical_order(N(-100)), [[-100]])

    def test_falsy_and_duplicate_values_are_kept(self):
        self.assertEqual(vertical_order(N(0, N(0, None, N(0)), N(0, N(0)))), [[0], [0, 0, 0], [0]])

    def test_one_sided_chains(self):
        self.assertEqual(vertical_order(chain(4, ["left"])), [[3], [2], [1], [0]])
        self.assertEqual(vertical_order(chain(4, ["right"])), [[0], [1], [2], [3]])

    def test_zigzag_chain(self):
        self.assertEqual(vertical_order(chain(5, ["left", "right"])), [[1, 3], [0, 2, 4]])

    def test_tree_is_not_changed(self):
        root = example_2()
        before = records(root)
        for function in (vertical_order, vertical_order_by_value, top_view):
            function(root)
            self.assertEqual(records(root), before)


class TestWideTies(unittest.TestCase):
    def test_full_tree_with_many_nodes_in_one_position(self):
        # In a full tree of height 10, row r puts C(r, k) nodes into column 2k - r.
        height = 10
        root = build_tree(list(range(2 ** (height + 1) - 1)))
        columns = vertical_order(root)
        sizes = {}
        for row in range(height + 1):
            for k in range(row + 1):
                sizes[2 * k - row] = sizes.get(2 * k - row, 0) + comb(row, k)
        self.assertEqual([len(c) for c in columns], [sizes[c] for c in sorted(sizes)])
        # Level-order numbers grow downward and to the right, so each column is sorted.
        self.assertEqual(columns, [sorted(c) for c in columns])

    def test_three_way_tie_with_falling_values(self):
        # Row 3 puts 9, 8 and 7 into column -1, from left to right.
        left = N(1, N(2, None, N(9)), N(3, N(8)))
        right = N(4, N(5, N(7)))
        root = N(0, left, right)
        self.assertEqual(vertical_order(root), [[2], [1, 9, 8, 7], [0, 3, 5], [4]])
        self.assertEqual(vertical_order_by_value(root), [[2], [1, 7, 8, 9], [0, 3, 5], [4]])

    def test_subtrees_cross_the_center(self):
        # The left child leads to the rightmost column, and the right child to the leftmost.
        crossed = N(0, chain(4, ["right"]), chain(4, ["left"]))
        self.assertEqual(vertical_order(crossed), [[3], [0, 2], [0, 1, 1], [0, 2], [3]])
        self.assertEqual(top_view(crossed), [3, 0, 0, 0, 3])


class TestVariants(unittest.TestCase):
    def test_by_value(self):
        self.assertEqual(vertical_order_by_value(example_3()), [[4], [2], [1, 5, 6], [3], [7]])
        self.assertEqual(vertical_order_by_value(example_2()), [[4], [9], [3, 0, 1], [8], [7]])
        self.assertEqual(vertical_order_by_value(None), [])

    def test_by_value_does_not_reorder_rows(self):
        # Column 1 holds 3 in row 1 and the smaller value -5 in row 3.
        root = N(1, N(2, None, N(4, None, N(-5))), N(3))
        self.assertEqual(vertical_order_by_value(root), [[2], [1, 4], [3, -5]])

    def test_top_view(self):
        self.assertEqual(top_view(example_1()), [9, 3, 20, 7])
        self.assertEqual(top_view(example_4()), [2, 1, 3])
        self.assertEqual(top_view(None), [])
        self.assertEqual(top_view(N(0)), [0])

    def test_top_view_tie_takes_the_left_node(self):
        # The nodes 9 and 8 share row 5 and column 1, and no node lies above them.
        left_path = N(2, None, N(4, None, N(5, None, N(9))))
        right_path = N(3, N(6, None, N(7, None, N(8))))
        root = N(0, N(1, left_path, right_path))
        self.assertEqual(vertical_order(root)[-1], [9, 8])
        self.assertEqual(top_view(root), [2, 1, 0, 9])


class TestArrays(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([3, 9, 20, None, None, 15, 7], [[9], [3, 15], [20], [7]]),
            ([3, 9, 8, 4, 0, 1, 7], [[4], [9], [3, 0, 1], [8], [7]]),
            ([1, 2, 3, 4, 6, 5, 7], [[4], [2], [1, 6, 5], [3], [7]]),
            ([1, 2, 3, None, 4, None, None, None, 5], [[2], [1, 4], [3, 5]]),
            ([], []),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertEqual(vertical_order_from_array(values), expected)

    def test_null_entries(self):
        self.assertIsNone(build_tree([]))
        self.assertIsNone(build_tree([None, None]))
        self.assertEqual(vertical_order_from_array([1, None, None, None, None]), [[1]])
        self.assertEqual(vertical_order_from_array([1, None, 2, 3]), [[1, 3], [2]])

    def test_value_without_parent(self):
        for values in ([None, 1], [1, None, None, 2], [1, 2, None, None, None, 3]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    vertical_order_from_array(values)


class TestLarge(unittest.TestCase):
    def test_deep_chains(self):
        size = 20000
        self.assertEqual(
            vertical_order(chain(size, ["left"])), [[i] for i in reversed(range(size))]
        )
        zigzag = chain(size, ["right", "left"])
        columns = [list(range(0, size, 2)), list(range(1, size, 2))]
        self.assertEqual(vertical_order(zigzag), columns)
        self.assertEqual(vertical_order_by_value(zigzag), columns)
        self.assertEqual(top_view(zigzag), [0, 1])


class TestRandom(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(40)
        for _ in range(1500):
            high = rng.choice([1, 5, 100])
            root = random_tree(rng, rng.randint(0, 40), -high, high)
            expected = brute(root, left_to_right)
            self.assertEqual(vertical_order(root), expected)
            self.assertEqual(vertical_order_by_value(root), brute(root, smaller_value))
            self.assertEqual(top_view(root), [column[0] for column in expected])
            self.assertEqual(vertical_order_from_array(to_array(root)), expected)


if __name__ == "__main__":
    unittest.main()
