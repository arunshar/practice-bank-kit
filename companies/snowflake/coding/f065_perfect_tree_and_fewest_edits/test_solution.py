"""Tests for f065. Trees are built from sets of positions.

The root has position 1, and the children of position p are 2p and 2p + 1.
"""

import heapq
import random
import unittest

from solution import (
    EditPlan,
    TreeNode,
    best_edit_plan,
    is_perfect,
    make_perfect,
    min_additions,
    min_cost,
    min_edits,
    min_edits_with_free_moves,
    min_removals,
)


def build(positions):
    """Build a tree whose node values are their positions."""
    nodes = {p: TreeNode(p) for p in positions}
    for p, node in nodes.items():
        node.left = nodes.get(2 * p)
        node.right = nodes.get(2 * p + 1)
    return nodes.get(1)


def read(root):
    """Return {position: value} for a tree."""
    found, stack = {}, [(1, root)] if root else []
    while stack:
        p, node = stack.pop()
        found[p] = node.val
        for q, child in ((2 * p, node.left), (2 * p + 1, node.right)):
            if child is not None:
                stack.append((q, child))
    return found


def perfect(levels):
    return frozenset(range(1, 2**levels))


def all_shapes(levels, root=1):
    """Return every tree shape with at most the given number of levels."""
    if levels == 0:
        return [frozenset()]
    lefts = all_shapes(levels - 1, 2 * root)
    rights = all_shapes(levels - 1, 2 * root + 1)
    return [frozenset()] + [a | b | {root} for a in lefts for b in rights]


def search_costs(shapes, max_position, add_cost, remove_cost):
    """Dijkstra from the perfect trees over real single-leaf edits, reversed.

    A price of None forbids that edit.
    """
    best = {s: 0 for s in shapes if s == frozenset(range(1, len(s) + 1))
            and (len(s) + 1) & len(s) == 0}
    heap = [(0, i, s) for i, s in enumerate(best)]
    heapq.heapify(heap)
    tick = len(heap)
    while heap:
        cost, _, shape = heapq.heappop(heap)
        if cost > best[shape]:
            continue
        steps = []
        if add_cost is not None:  # The forward edit added leaf p.
            steps += [(shape - {p}, add_cost) for p in shape
                      if 2 * p not in shape and 2 * p + 1 not in shape]
        if remove_cost is not None:  # The forward edit removed leaf p.
            steps += [(shape | {p}, remove_cost) for p in range(1, max_position + 1)
                      if p not in shape and (p == 1 or p // 2 in shape)]
        for other, price in steps:
            if cost + price < best.get(other, float("inf")):
                best[other] = cost + price
                tick += 1
                heapq.heappush(heap, (cost + price, tick, other))
    return best


EXAMPLES = [
    (set(), True, (0, 0, 0)),
    ({1}, True, (1, 0, 0)),
    ({1, 2, 3, 4, 5, 6, 7}, True, (3, 0, 0)),
    ({1, 2}, False, (1, 0, 1)),
    ({1, 2, 3, 4, 5, 6}, False, (3, 1, 0)),
    ({1, 2, 3, 4, 8}, False, (2, 0, 2)),
    ({1, 2, 3, 4, 5, 6, 8}, False, (3, 1, 1)),
]


class TestExamples(unittest.TestCase):
    def test_examples(self):
        for positions, expected, plan in EXAMPLES:
            with self.subTest(positions=positions):
                root = build(positions)
                self.assertIs(is_perfect(root), expected)
                self.assertEqual(best_edit_plan(root), EditPlan(*plan))
                self.assertEqual(min_edits(root), plan[1] + plan[2])


class TestPerfectCheck(unittest.TestCase):
    def test_every_node_has_zero_or_two_children_but_depths_differ(self):
        self.assertFalse(is_perfect(build({1, 2, 3, 4, 5})))

    def test_equal_leaf_depth_but_single_children(self):
        self.assertFalse(is_perfect(build({1, 2, 3, 4, 7})))

    def test_right_child_only(self):
        self.assertFalse(is_perfect(build({1, 3})))

    def test_perfect_size_but_wrong_shape(self):
        self.assertFalse(is_perfect(build({1, 2, 4})))

    def test_falsy_values_are_real_nodes(self):
        self.assertTrue(is_perfect(TreeNode(0, TreeNode(0), TreeNode(0))))
        self.assertFalse(is_perfect(TreeNode(0, TreeNode(0))))


class TestEdits(unittest.TestCase):
    def test_exactly_half_full_level_is_a_tie(self):
        # Two of four nodes on the last level: add two or remove two.
        for last in ({4, 5}, {4, 6}, {5, 7}):
            self.assertEqual(best_edit_plan(build({1, 2, 3} | last)), (2, 0, 2))

    def test_one_node_above_half_is_kept(self):
        root = build(perfect(3) | {8, 9, 10, 11, 12})
        self.assertEqual(best_edit_plan(root), (4, 3, 0))

    def test_additions_on_two_levels(self):
        # Node 7 is missing together with both of its children.
        root = build(perfect(4) - {7, 14, 15})
        self.assertEqual(best_edit_plan(root), (4, 3, 0))

    def test_cut_two_levels_above_the_bottom(self):
        # The level sizes are 1, 2, 1 and 1, so one level less is not the best cut.
        root = build({1, 2, 3, 7, 15})
        self.assertEqual(best_edit_plan(root), (2, 0, 2))

    def test_long_tail_below_an_almost_full_top(self):
        tail = {16 << i for i in range(40)}
        root = build((perfect(4) - {15}) | tail)
        self.assertEqual(best_edit_plan(root), (4, 1, 40))

    def test_all_shapes_against_search(self):
        shapes = all_shapes(4)
        self.assertEqual(len(shapes), 677)
        both = search_costs(shapes, 15, 1, 1)
        adds = search_costs(shapes, 15, 1, None)
        removes = search_costs(shapes, 15, None, 1)
        for shape in shapes:
            root = build(shape)
            self.assertEqual(is_perfect(root), both[shape] == 0)
            self.assertEqual(min_edits(root), both[shape])
            self.assertEqual(min_additions(root), adds[shape])
            self.assertEqual(min_removals(root), removes[shape])

    def test_random_trees_against_every_height(self):
        rng = random.Random(65)
        for _ in range(400):
            positions, free = set(), [1]
            for _ in range(rng.randint(0, 60)):
                # A small window gives wide trees, and a full one gives ragged trees.
                p = free.pop(rng.randrange(min(len(free), rng.choice((1, 3, 99)))))
                positions.add(p)
                free += [2 * p, 2 * p + 1]
            top = max(positions, default=0).bit_length()
            options = []
            for levels in range(min(top, 9) + 1):
                goal = perfect(levels)
                extra, missing = len(positions - goal), len(goal - positions)
                options.append((extra + missing, levels, missing, extra))
            root = build(positions)
            self.assertEqual(best_edit_plan(root), min(options)[1:])
            self.assertEqual(min_edits(root), min(options)[0])

    def test_input_is_not_changed(self):
        positions = {1, 2, 3, 4, 5, 6, 8}
        root = build(positions)
        is_perfect(root), min_edits(root), min_additions(root), make_perfect(root)
        self.assertEqual(read(root), {p: p for p in positions})


class TestVariants(unittest.TestCase):
    def test_one_way_edits(self):
        root = build({1, 2, 3, 4, 5, 6, 8})
        self.assertEqual(min_additions(root), 8)
        self.assertEqual(min_removals(root), 4)
        self.assertEqual((min_additions(None), min_removals(None)), (0, 0))

    def test_prices_against_search(self):
        shapes = all_shapes(4)
        for add_cost, remove_cost in ((1, 3), (3, 1), (2, 3), (7, 1), (1, 7)):
            expected = search_costs(shapes, 15, add_cost, remove_cost)
            for shape in shapes:
                self.assertEqual(
                    min_cost(build(shape), add_cost, remove_cost), expected[shape]
                )

    def test_equal_total_for_unequal_prices(self):
        # The last level holds 1 of 4 nodes. Three additions at 1 cost the same
        # as one removal at 3, and one unit either way changes the choice.
        root = build({1, 2, 3, 4})
        self.assertEqual(min_cost(root, 1, 3), 3)
        self.assertEqual(min_cost(root, 1, 4), 3)
        self.assertEqual(min_cost(root, 1, 2), 2)

    def test_bad_prices(self):
        for bad in (0, -1, True, 1.5, "1", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_cost(TreeNode(1), bad, 1)
                with self.assertRaises(ValueError):
                    min_cost(None, 1, bad)

    def test_free_moves(self):
        expected = [0, 0, 1, 0, 1, 2, 1, 0, 1, 2, 3, 4, 3, 2, 1, 0, 1]
        for size, answer in enumerate(expected):
            chain = {1 << i for i in range(size)}
            packed = set(range(1, size + 1))
            self.assertEqual(min_edits_with_free_moves(build(chain)), answer)
            self.assertEqual(min_edits_with_free_moves(build(packed)), answer)

    def test_make_perfect_follows_the_plan(self):
        for shape in all_shapes(4):
            root = build(shape)
            goal = perfect(best_edit_plan(root).levels)
            self.assertEqual(
                read(make_perfect(root, -5)), {p: p if p in shape else -5 for p in goal}
            )

    def test_make_perfect_default_fill_and_new_nodes(self):
        root = build({1, 2, 3, 4, 5, 6})
        result = make_perfect(root)
        self.assertEqual(read(result)[7], 0)
        self.assertIsNot(result, root)
        self.assertIsNot(result.left, root.left)
        self.assertIsNone(make_perfect(None))


class TestLarge(unittest.TestCase):
    def test_deep_chain(self):
        size = 200_000
        root = None
        for _ in range(size):
            root = TreeNode(0, root)
        self.assertFalse(is_perfect(root))
        self.assertEqual(best_edit_plan(root), (1, 0, size - 1))
        self.assertEqual(min_removals(root), size - 1)
        self.assertEqual(min_additions(root), 2**size - 1 - size)
        self.assertEqual(read(make_perfect(root)), {1: 0})

    def test_wide_tree(self):
        full = perfect(17)
        self.assertTrue(is_perfect(build(full)))
        self.assertEqual(best_edit_plan(build(full - {2**17 - 1})), (17, 1, 0))


if __name__ == "__main__":
    unittest.main()
