"""Tests for b080. Run with: practicebank test b080 --target solution"""
import random
import tracemalloc
import unittest

from solution import (
    NaryNode,
    TreeNode,
    build_tree,
    left_side_view,
    right_side_nodes,
    right_side_view,
    right_side_view_constant_space,
    right_side_view_dfs,
    right_side_view_nary,
    right_side_view_recursive,
)

LOOP_VIEWS = (right_side_view, right_side_view_dfs, right_side_view_constant_space)
ALL_VIEWS = LOOP_VIEWS + (right_side_view_recursive,)
DEEP = 50_000

# (level-order list, nested literal, right view, left view)
EXAMPLES = (
    ([6, 2, 9, None, 4, None, 8], (6, (2, None, 4), (9, None, 8)), [6, 9, 8], [6, 2, 4]),
    ([6, 2, 9, 4], (6, (2, 4, None), 9), [6, 9, 4], [6, 2, 4]),
    ([5, 3, 7, 1, 4, None, None, None, 2], (5, (3, (1, None, 2), 4), 7),
     [5, 7, 4, 2], [5, 3, 1, 2]),
    # The source names the next two shapes and the single node. The values are ours.
    ([1, 2, None, 3, None, 4], (1, (2, (3, 4, None), None), None), [1, 2, 3, 4], [1, 2, 3, 4]),
    ([1, 2, 3, 4, 5, 6, 7], (1, (2, 4, 5), (3, 6, 7)), [1, 3, 7], [1, 2, 4]),
    ([7, 7, 7, None, 7], (7, (7, None, 7), 7), [7, 7, 7], [7, 7, 7]),
    ([0], 0, [0], [0]),
    ([], None, [], []),
)


def tree(spec):
    """Build a tree from nested literals: None, a value, or (value, left, right)."""
    if spec is None:
        return None
    if isinstance(spec, tuple):
        value, left, right = spec
        return TreeNode(value, tree(left), tree(right))
    return TreeNode(spec)


def spec_of(node):
    """Turn a small tree back into full (value, left, right) tuples."""
    return None if node is None else (node.val, spec_of(node.left), spec_of(node.right))


def random_tree(rng, size):
    """Hang each new node from a random free child slot. Values repeat and include 0."""
    if size == 0:
        return None
    root = TreeNode(rng.randint(-3, 3))
    free = [(root, "left"), (root, "right")]
    for _ in range(size - 1):
        parent, side = free.pop(rng.randrange(len(free)))
        child = TreeNode(rng.randint(-3, 3))
        setattr(parent, side, child)
        free += [(child, "left"), (child, "right")]
    return root


def brute_levels(root):
    """Give each node its slot in a full tree (children 2p and 2p + 1), and sort each depth."""
    slots = {}

    def number(node, depth, slot):
        if node is not None:
            slots.setdefault(depth, []).append((slot, node))
            number(node.left, depth + 1, 2 * slot)
            number(node.right, depth + 1, 2 * slot + 1)

    number(root, 0, 0)
    return [[node for _, node in sorted(slots[depth], key=lambda pair: pair[0])]
            for depth in range(len(slots))]


def links(root):
    """Record every node and its two links by identity, without recursion."""
    seen, stack = [], [root] if root else []
    while stack:
        node = stack.pop()
        seen.append((id(node), id(node.left), id(node.right), node.val))
        stack += [child for child in (node.left, node.right) if child is not None]
    return seen


def chain(size, side_of):
    """Build a one-node-per-level tree. side_of(depth) names the side of the next child."""
    root = node = TreeNode(0)
    for value in range(1, size):
        child = TreeNode(value)
        setattr(node, side_of(value), child)
        node = child
    return root


class RightViewTests(unittest.TestCase):
    def test_examples(self):
        for _, spec, right, _ in EXAMPLES:
            for view in ALL_VIEWS:
                with self.subTest(view=view.__name__, spec=spec):
                    self.assertEqual(view(tree(spec)), right)

    def test_deeper_left_subtree_shows_below_the_right_one(self):
        spec = (1, (2, (4, (6, None, 8), 7), None), (3, None, 5))
        for view in ALL_VIEWS:
            with self.subTest(view=view.__name__):
                self.assertEqual(view(tree(spec)), [1, 3, 5, 7, 8])

    def test_perfect_tree(self):
        spec = (1, (2, 4, 5), (3, 6, 7))
        for view in ALL_VIEWS:
            with self.subTest(view=view.__name__):
                self.assertEqual(view(tree(spec)), [1, 3, 7])

    def test_random_against_brute_force(self):
        rng = random.Random(80)
        for trial in range(1500):
            root = random_tree(rng, rng.randint(0, 14))
            levels = brute_levels(root)
            before = links(root)
            for view in ALL_VIEWS:
                self.assertEqual(view(root), [level[-1].val for level in levels],
                                 (trial, view.__name__, spec_of(root)))
                self.assertEqual(links(root), before, (trial, view.__name__))

    def test_deep_trees(self):
        shapes = {
            "left": lambda depth: "left",
            "right": lambda depth: "right",
            "zigzag": lambda depth: "left" if depth % 2 else "right",
        }
        for name, side_of in shapes.items():
            root = chain(DEEP, side_of)
            for view in LOOP_VIEWS + (left_side_view,):
                with self.subTest(shape=name, view=view.__name__):
                    self.assertEqual(view(root), list(range(DEEP)))


class ConstantSpaceTests(unittest.TestCase):
    def test_restores_links(self):
        root = tree((1, (2, 4, 5), (3, (6, 8, None), 7)))
        before = links(root)
        self.assertEqual(right_side_view_constant_space(root), [1, 3, 7, 8])
        self.assertEqual(links(root), before)

    def test_memory_on_a_wide_tree(self):
        root = build_tree(list(range(2**14 - 1)))  # a perfect tree with 14 levels
        expected = [2**level - 2 for level in range(1, 15)]
        peaks = {}
        for view in (right_side_view, right_side_view_constant_space):
            tracemalloc.start()
            try:
                self.assertEqual(view(root), expected)
                peaks[view] = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
        self.assertLess(peaks[right_side_view_constant_space], 4_000)
        self.assertGreater(peaks[right_side_view], 40_000)  # one level has 8192 nodes


class CombTests(unittest.TestCase):
    def test_left_leaf_on_every_level_of_a_right_chain(self):
        for spine, leaf in (("right", "left"), ("left", "right")):
            root = node = TreeNode(0)
            for depth in range(1, 3000):
                setattr(node, leaf, TreeNode(-depth))
                child = TreeNode(depth)
                setattr(node, spine, child)
                node = child
            sign = 1 if spine == "right" else -1
            for view in LOOP_VIEWS:
                with self.subTest(spine=spine, view=view.__name__):
                    self.assertEqual(view(root), [sign * depth for depth in range(3000)])

    def test_recursive_form_fails_on_a_deep_tree(self):
        with self.assertRaises(RecursionError):
            right_side_view_recursive(chain(5000, lambda depth: "left"))


class VariantTests(unittest.TestCase):
    def test_nodes_are_the_same_objects(self):
        root = tree((7, (7, None, 7), 7))
        visible = right_side_nodes(root)
        self.assertEqual(len(visible), 3)
        self.assertIs(visible[0], root)
        self.assertIs(visible[1], root.right)
        self.assertIs(visible[2], root.left.right)
        self.assertEqual(right_side_nodes(None), [])

    def test_left_view_examples(self):
        for _, spec, _, left in EXAMPLES:
            with self.subTest(spec=spec):
                self.assertEqual(left_side_view(tree(spec)), left)

    def test_random_nodes_and_left_view(self):
        rng = random.Random(81)
        for _ in range(500):
            root = random_tree(rng, rng.randint(0, 14))
            levels = brute_levels(root)
            self.assertEqual([id(node) for node in right_side_nodes(root)],
                             [id(level[-1]) for level in levels])
            self.assertEqual(left_side_view(root), [level[0].val for level in levels])


class NaryTests(unittest.TestCase):
    def test_example_and_edges(self):
        root = NaryNode(1, [NaryNode(2, [NaryNode(5)]), NaryNode(3), NaryNode(4)])
        self.assertEqual(right_side_view_nary(root), [1, 4, 5])
        self.assertEqual(right_side_view_nary(NaryNode(0)), [0])
        self.assertEqual(right_side_view_nary(None), [])

    def test_rejects_missing_child_entry(self):
        for children in ([None], [NaryNode(2), None], [None, NaryNode(2)]):
            with self.assertRaises(ValueError):
                right_side_view_nary(NaryNode(1, children))

    def test_deep_chain(self):
        root = node = NaryNode(0)
        for value in range(1, DEEP):
            child = NaryNode(value)
            node.children.append(child)
            node = child
        self.assertEqual(right_side_view_nary(root), list(range(DEEP)))

    def test_random_against_brute_force(self):
        rng = random.Random(82)
        for _ in range(500):
            root = NaryNode(0)
            nodes = [root]
            for value in range(1, rng.randint(1, 15)):
                child = NaryNode(value)
                rng.choice(nodes).children.append(child)
                nodes.append(child)
            paths = {}  # depth -> (child positions from the root, value)

            def walk(node, path):
                paths.setdefault(len(path), []).append((path, node.val))
                for position, child in enumerate(node.children):
                    walk(child, path + (position,))

            walk(root, ())
            expected = [max(paths[depth])[1] for depth in range(len(paths))]
            self.assertEqual(right_side_view_nary(root), expected)


class BuilderTests(unittest.TestCase):
    def test_examples(self):
        for values, spec, right, _ in EXAMPLES:
            with self.subTest(values=values):
                root = build_tree(values)
                self.assertEqual(spec_of(root), spec_of(tree(spec)))
                self.assertEqual(right_side_view(root), right)

    def test_missing_and_trailing_entries(self):
        self.assertIsNone(build_tree([None]))
        self.assertIsNone(build_tree([None, None]))
        for values in ([1, None, None], [1, None, None, None], [1, None, None, None, None, None]):
            self.assertEqual(spec_of(build_tree(values)), (1, None, None))
        self.assertEqual(spec_of(build_tree([1, 0])), (1, (0, None, None), None))

    def test_value_without_parent(self):
        for values in ([None, 1], [None, None, 0], [1, None, None, 2], [1, None, None, None, 0]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                build_tree(values)

    def test_random_round_trip(self):
        rng = random.Random(83)
        for _ in range(300):
            root = random_tree(rng, rng.randint(0, 14))
            values, row = [], [root]
            while row:  # write the level-order list
                values += [None if node is None else node.val for node in row]
                row = [child for node in row if node for child in (node.left, node.right)]
            self.assertEqual(spec_of(build_tree(values)), spec_of(root))


class ReviewTests(unittest.TestCase):
    def test_mirrored_tree_swaps_the_two_views(self):
        def mirror(node):
            return None if node is None else TreeNode(node.val, mirror(node.right),
                                                      mirror(node.left))

        rng = random.Random(84)
        for _ in range(400):
            root = random_tree(rng, rng.randint(0, 16))
            flipped = mirror(root)
            for view in ALL_VIEWS:
                self.assertEqual(view(flipped), left_side_view(root), (view.__name__, spec_of(root)))

    def test_each_level_is_won_by_a_different_subtree(self):
        # The right subtree ends first, then the middle one, and a left chain under the
        # leftmost leaf is the only part that reaches the last two levels.
        root = build_tree([0, 0, 0, 0, None, None, 5, 0, 7, None, None, 8, None, None, None, 9])
        for view in ALL_VIEWS:
            with self.subTest(view=view.__name__):
                before = links(root)
                self.assertEqual(view(root), [0, 0, 5, 7, 8, 9])
                self.assertEqual(view(root), [0, 0, 5, 7, 8, 9])  # a second call agrees
                self.assertEqual(links(root), before)


if __name__ == "__main__":
    unittest.main()
