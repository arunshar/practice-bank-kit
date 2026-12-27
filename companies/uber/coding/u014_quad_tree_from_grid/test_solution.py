import random
import unittest

from solution import Node, construct, construct_values, rebuild_grid


def leaf(val):
    return Node(val, True, None, None, None, None)


def as_tuple(node):
    """Plain form with types, so that False and 0 are told apart."""
    if node is None:
        return None
    return (type(node.val).__name__, node.val, node.isLeaf,
            as_tuple(node.topLeft), as_tuple(node.topRight),
            as_tuple(node.bottomLeft), as_tuple(node.bottomRight))


def brute(grid, to_val, internal):
    """Copy each quadrant and rescan it in full."""
    cells = {cell for row in grid for cell in row}
    if len(cells) == 1:
        return (type(to_val(grid[0][0])).__name__, to_val(grid[0][0]), True,
                None, None, None, None)
    h = len(grid) // 2
    quadrants = ([r[:h] for r in grid[:h]], [r[h:] for r in grid[:h]],
                 [r[:h] for r in grid[h:]], [r[h:] for r in grid[h:]])
    return (type(internal).__name__, internal, False,
            *(brute(q, to_val, internal) for q in quadrants))


def random_grid(rng, side, values):
    """Paint random blocks, so that uniform regions of many sizes appear."""
    fill = rng.choice(values)
    grid = [[fill] * side for _ in range(side)]
    for _ in range(rng.randint(0, 6)):
        size = 2 ** rng.randint(0, side.bit_length() - 1)
        top = size * rng.randrange(side // size)
        left = size * rng.randrange(side // size)
        value = rng.choice(values)
        for r in range(top, top + size):
            for c in range(left, left + size):
                grid[r][c] = value
    return grid


def count_nodes(node):
    if node is None:
        return 0
    return 1 + sum(count_nodes(child) for child in (
        node.topLeft, node.topRight, node.bottomLeft, node.bottomRight))


class TestConstruct(unittest.TestCase):
    def test_source_example_1(self):
        want = Node(False, False, leaf(False), leaf(True), leaf(True), leaf(False))
        self.assertEqual(as_tuple(construct([[0, 1], [1, 0]])), as_tuple(want))

    def test_source_example_2(self):
        self.assertEqual(as_tuple(construct([[1, 1], [1, 1]])), as_tuple(leaf(True)))

    def test_single_cell(self):
        self.assertEqual(as_tuple(construct([[0]])), as_tuple(leaf(False)))
        self.assertEqual(as_tuple(construct([[1]])), as_tuple(leaf(True)))

    def test_quadrant_order(self):
        # Each quadrant pair is distinguishable: only one quadrant holds a 1.
        names = ("topLeft", "topRight", "bottomLeft", "bottomRight")
        for i, name in enumerate(names):
            grid = [[0, 0], [0, 0]]
            grid[i // 2][i % 2] = 1
            root = construct(grid)
            for other in names:
                self.assertIs(getattr(root, other).val, other == name)

    def test_mixed_depth(self):
        grid = [[1, 1, 0, 0], [1, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 1]]
        deep = Node(False, False, leaf(False), leaf(True), leaf(True), leaf(True))
        want = Node(False, False, leaf(True), leaf(False), leaf(False), deep)
        self.assertEqual(as_tuple(construct(grid)), as_tuple(want))

    def test_four_equal_internal_children_do_not_merge(self):
        grid = [[(r + c) % 2 for c in range(4)] for r in range(4)]
        root = construct(grid)
        self.assertFalse(root.isLeaf)
        self.assertEqual(count_nodes(root), 21)

    def test_internal_next_to_zero_leaves(self):
        # An internal node has val False and must not merge with 0 leaves.
        for r in range(4):
            for c in range(4):
                grid = [[0] * 4 for _ in range(4)]
                grid[r][c] = 1
                root = construct(grid)
                self.assertFalse(root.isLeaf)
                self.assertEqual(count_nodes(root), 9)

    def test_largest_side(self):
        n = 64
        self.assertEqual(count_nodes(construct([[1] * n for _ in range(n)])), 1)
        board = [[(r + c) % 2 for c in range(n)] for r in range(n)]
        self.assertEqual(count_nodes(construct(board)), (4 * n * n - 1) // 3)

    def test_input_is_not_changed(self):
        grid = [[0, 1], [1, 1]]
        construct(grid)
        self.assertEqual(grid, [[0, 1], [1, 1]])

    def test_bad_input(self):
        bad = ([], [[]], [[0, 1]], [[0], [1]], [[0, 1], [1]], [[0, 1], [1, 0, 1]],
               [[0] * 3 for _ in range(3)], [[0] * 6 for _ in range(6)],
               [[0, 2], [0, 0]], [[-1]])
        for grid in bad:
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                construct(grid)

    def test_random_against_brute(self):
        rng = random.Random(14)
        for _ in range(600):
            grid = random_grid(rng, 2 ** rng.randint(0, 4), [0, 1])
            root = construct(grid)
            self.assertEqual(as_tuple(root), brute(grid, bool, False))
            self.assertEqual(rebuild_grid(root, len(grid)), grid)


class TestConstructValues(unittest.TestCase):
    def test_same_sum_is_not_uniform(self):
        # The sum is 4 * 2, but the region is not uniform.
        root = construct_values([[1, 3], [2, 2]])
        want = Node(None, False, leaf(1), leaf(3), leaf(2), leaf(2))
        self.assertEqual(as_tuple(root), as_tuple(want))

    def test_uniform_negative_and_zero(self):
        for value in (-7, 0, 10 ** 12):
            root = construct_values([[value] * 4 for _ in range(4)])
            self.assertEqual(as_tuple(root), as_tuple(leaf(value)))

    def test_bad_shape(self):
        for grid in ([], [[1, 2]], [[5] * 3 for _ in range(3)], [[1, 2], [3]]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                construct_values(grid)

    def test_values_that_are_not_integers(self):
        # int() would turn 1.2 and 1.9 into the same leaf value.
        for grid in ([[1.2, 1.9], [1, 1]], [["1"]], [["\u0661"]], [[None]]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                construct_values(grid)

    def test_one_odd_cell_in_a_large_grid(self):
        # Each split leaves three uniform quarters, so 6 levels give 25 nodes.
        for r, c in ((0, 0), (0, 63), (31, 32), (63, 63)):
            grid = [[-1] * 64 for _ in range(64)]
            grid[r][c] = 0
            root = construct_values(grid)
            self.assertEqual(count_nodes(root), 25)
            self.assertEqual(rebuild_grid(root, 64), grid)

    def test_random_against_brute(self):
        rng = random.Random(427)
        for _ in range(600):
            grid = random_grid(rng, 2 ** rng.randint(0, 4), [-2, 0, 1, 5])
            root = construct_values(grid)
            self.assertEqual(as_tuple(root), brute(grid, int, None))
            self.assertEqual(rebuild_grid(root, len(grid)), grid)


class TestRebuild(unittest.TestCase):
    def test_leaf_fills_any_side(self):
        for side in (1, 2, 8, 64):
            got = rebuild_grid(leaf(True), side)
            self.assertEqual(got, [[1] * side for _ in range(side)])
            self.assertTrue(all(type(cell) is int for row in got for cell in row))

    def test_same_tree_at_a_larger_side(self):
        root = Node(False, False, leaf(False), leaf(True), leaf(True), leaf(False))
        self.assertEqual(rebuild_grid(root, 4),
                         [[0, 0, 1, 1], [0, 0, 1, 1], [1, 1, 0, 0], [1, 1, 0, 0]])

    def test_rows_are_independent(self):
        got = rebuild_grid(leaf(False), 2)
        got[0][0] = 9
        self.assertEqual(got, [[9, 0], [0, 0]])

    def test_bad_side(self):
        for side in (-2, 0, 3, 12):
            with self.subTest(side=side), self.assertRaises(ValueError):
                rebuild_grid(leaf(True), side)

    def test_tree_too_deep(self):
        root = Node(False, False, leaf(False), leaf(True), leaf(True), leaf(False))
        with self.assertRaises(ValueError):
            rebuild_grid(root, 1)

    def test_missing_child(self):
        root = Node(False, False, leaf(False), leaf(True), None, leaf(False))
        with self.assertRaises(ValueError):
            rebuild_grid(root, 2)

    def test_leaf_without_a_value(self):
        with self.assertRaises(ValueError):
            rebuild_grid(leaf(None), 2)


if __name__ == "__main__":
    unittest.main()
