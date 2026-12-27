"""Tests for b014. Run with: practicebank test b014 --target solution"""
import random
import unittest

from solution import (
    TreeNode,
    build_tree,
    has_downward_sum,
    max_leaf_to_leaf,
    max_path,
    max_path_avoiding_root,
    max_path_recursive,
    max_path_sum,
    max_path_sum_recursive,
    max_path_without_leaves,
    max_root_to_leaf,
)

SUM_FUNCTIONS = (max_path_sum, max_path_sum_recursive)
PATH_FUNCTIONS = (max_path, max_path_recursive)
SOURCE_TREE = (-10, 9, (20, 15, 7))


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


def random_tree(rng, size, low, high):
    """Hang each new node from a random free child slot."""
    root = TreeNode(rng.randint(low, high))
    free = [(root, "left"), (root, "right")]
    for _ in range(size - 1):
        parent, side = free.pop(rng.randrange(len(free)))
        child = TreeNode(rng.randint(low, high))
        setattr(parent, side, child)
        free += [(child, "left"), (child, "right")]
    return root


def chain(values, sides):
    """Build a tree with one node per level. sides[i] says where node i + 1 hangs."""
    root = node = TreeNode(values[0])
    for value, side in zip(values[1:], sides):
        child = TreeNode(value)
        setattr(node, side, child)
        node = child
    return root


def inorder(node):
    return [] if node is None else inorder(node.left) + [node] + inorder(node.right)


def all_paths(root):
    """List every path once, as nodes from its left end to its right end.

    From each start node this walks over plain adjacency lists, so it shares no idea with
    the solution. An inorder rank decides which end of a path is the left one.
    """
    nodes = inorder(root)
    near = {id(node): [] for node in nodes}
    for node in nodes:
        for child in (node.left, node.right):
            if child is not None:
                near[id(node)].append(child)
                near[id(child)].append(node)
    rank = {id(node): i for i, node in enumerate(nodes)}
    paths = []
    for start in nodes:
        stack = [[start]]
        while stack:
            path = stack.pop()
            if rank[id(start)] <= rank[id(path[-1])]:
                paths.append(path)
            for other in near[id(path[-1])]:
                if len(path) == 1 or other is not path[-2]:
                    stack.append(path + [other])
    return paths


def is_leaf(node):
    return node.left is None and node.right is None


def is_downward(path):
    """True when the path, or its reverse, goes from parent to child at every step."""
    def falls(nodes):
        return all(b is a.left or b is a.right for a, b in zip(nodes, nodes[1:]))
    return falls(path) or falls(path[::-1])


def top_down(path):
    """Return a downward path with its highest node first."""
    if len(path) > 1 and (path[0] is path[1].left or path[0] is path[1].right):
        return path[::-1]
    return path


class PathCase(unittest.TestCase):
    def assert_best(self, function, root, paths):
        """The result must be the best sum over paths and one of the paths that reach it."""
        if not paths:
            with self.assertRaises(ValueError):
                function(root)
            return
        best = max(sum(n.val for n in p) for p in paths)
        winners = [[n.val for n in p] for p in paths if sum(n.val for n in p) == best]
        total, values = function(root)
        message = f"{function.__name__} on {spec_of(root)}"
        self.assertEqual(total, best, message)
        self.assertIn(values, winners, message)


class TestBaseAndPath(PathCase):
    def check(self, spec, expected_sum, expected_path):
        for function in SUM_FUNCTIONS:
            self.assertEqual(function(tree(spec)), expected_sum, function.__name__)
        for function in PATH_FUNCTIONS:
            self.assertEqual(function(tree(spec)), (expected_sum, expected_path), function.__name__)

    def test_source_example(self):
        self.check(SOURCE_TREE, 42, [15, 20, 7])

    def test_bend_at_root(self):
        self.check((1, 2, 3), 6, [2, 1, 3])

    def test_one_node(self):
        self.check(5, 5, [5])
        self.check(-3, -3, [-3])
        self.check(0, 0, [0])

    def test_all_negative_picks_the_largest_node(self):
        self.check((-3, -2, -5), -2, [-2])
        self.check((-1, -2, -3), -1, [-1])

    def test_negative_child_is_dropped(self):
        self.check((2, -1, None), 2, [2])
        self.check((2, None, -1), 2, [2])

    def test_negative_node_is_crossed_when_both_sides_pay(self):
        self.check((-1, 4, 5), 8, [4, -1, 5])

    def test_parent_extends_only_one_arm(self):
        # Adding both arms of node 4 to the root would wrongly give 5 + 4 + 11 + 13 = 33.
        self.check((5, (4, 11, 13), None), 28, [11, 4, 13])
        self.check((5, (4, 11, 13), 8), 30, [13, 4, 5, 8])

    def test_long_arms_keep_left_to_right_order(self):
        self.check((1, (2, 4, None), (3, None, (6, 7, None))), 23, [4, 2, 1, 3, 6, 7])

    def test_one_sided_paths(self):
        self.check((1, (2, 3, None), None), 6, [3, 2, 1])
        self.check((1, None, (2, None, 3)), 6, [1, 2, 3])

    def test_empty_tree_is_rejected(self):
        for function in SUM_FUNCTIONS + PATH_FUNCTIONS:
            with self.assertRaises(ValueError):
                function(None)

    def test_tree_is_not_changed(self):
        root = tree(SOURCE_TREE)
        before = spec_of(root)
        max_path(root)
        max_path_recursive(root)
        self.assertEqual(spec_of(root), before)

    def test_random_against_all_paths(self):
        rng = random.Random(14)
        for _ in range(1500):
            root = random_tree(rng, rng.randint(1, 10), *rng.choice([(-5, 5), (-9, 2), (-1, 1), (1, 9)]))
            paths = all_paths(root)
            for function in PATH_FUNCTIONS:
                self.assert_best(function, root, paths)
            best = max(sum(n.val for n in p) for p in paths)
            for function in SUM_FUNCTIONS:
                self.assertEqual(function(root), best)

    def test_deep_trees(self):
        size = 50_000
        rng = random.Random(41)
        for sides in (["left"] * size, ["right"] * size,
                      [rng.choice(["left", "right"]) for _ in range(size)]):
            root = chain([1] * size, sides)
            total, values = max_path(root)
            self.assertEqual((total, len(values)), (size, size))
            self.assertEqual(max_path_sum(root), size)


class TestTieRule(unittest.TestCase):
    """These tests pin the exact tie rule from the Assumptions section."""

    def check(self, spec, expected):
        for function in PATH_FUNCTIONS:
            self.assertEqual(function(tree(spec)), expected, function.__name__)

    def test_arm_that_adds_zero_is_dropped(self):
        self.check((5, 0, 0), (5, [5]))
        self.check((5, (3, -3, None), (-2, 2, None)), (8, [3, 5]))

    def test_equal_arms_go_left(self):
        # Both children of -6 have gain 8, and node 9 can extend only one of those arms.
        self.check((9, (-6, (7, 1, None), (7, 0, 1)), None), (11, [1, 7, -6, 9]))
        self.check((10, None, (-3, 4, (1, 3, None))), (11, [10, -3, 4]))

    def test_equal_tops_go_to_the_first_in_postorder(self):
        self.check((-9, 4, 4), (4, [4]))
        self.check((-9, (4, None, None), (1, 1, 2)), (4, [4]))
        self.check((-9, (1, 1, 2), 4), (4, [1, 1, 2]))
        # The leaf 3 is finished before its parent 0, so the path stays at the leaf.
        self.check((0, 3, None), (3, [3]))


class TestRootToLeaf(PathCase):
    def test_examples(self):
        self.assertEqual(max_root_to_leaf(tree((5, (4, 11, 2), 8))), (20, [5, 4, 11]))
        self.assertEqual(max_root_to_leaf(tree(7)), (7, [7]))

    def test_must_reach_a_leaf_through_a_negative_child(self):
        self.assertEqual(max_root_to_leaf(tree((5, -2, None))), (3, [5, -2]))
        self.assertEqual(max_root_to_leaf(tree((5, None, -2))), (3, [5, -2]))

    def test_tie_goes_left(self):
        self.assertEqual(max_root_to_leaf(tree((1, (2, None, 2), 4))), (5, [1, 2, 2]))

    def test_empty_tree_is_rejected(self):
        with self.assertRaises(ValueError):
            max_root_to_leaf(None)

    def test_random(self):
        rng = random.Random(15)
        for _ in range(500):
            root = random_tree(rng, rng.randint(1, 10), *rng.choice([(1, 6), (-6, 6)]))
            down = [top_down(p) for p in all_paths(root) if is_downward(p)]
            self.assert_best(max_root_to_leaf, root,
                             [p for p in down if p[0] is root and is_leaf(p[-1])])
            if min(n.val for n in inorder(root)) > 0:
                # With positive values, no other downward path can beat it.
                self.assertEqual(max_root_to_leaf(root)[0],
                                 max(sum(n.val for n in p) for p in down))

    def test_deep(self):
        size = 50_000
        total, values = max_root_to_leaf(chain([1] * size, ["left", "right"] * size))
        self.assertEqual((total, len(values)), (size, size))


class TestDownwardTarget(unittest.TestCase):
    def test_four_readings(self):
        root = tree((5, (4, 11, 2), 8))
        # (target, any path, from the root, to a leaf, from the root to a leaf)
        for target, anywhere, start, end, both in [
            (20, True, True, True, True),     # 5, 4, 11
            (9, True, True, False, False),    # 5, 4 stops above the leaves
            (15, True, False, True, False),   # 4, 11 starts below the root
            (4, True, False, False, False),   # only the inner node 4
            (17, False, False, False, False),  # 11, 4, 2 bends, so it does not count
        ]:
            with self.subTest(target=target):
                self.assertIs(has_downward_sum(root, target), anywhere)
                self.assertIs(has_downward_sum(root, target, from_root=True), start)
                self.assertIs(has_downward_sum(root, target, to_leaf=True), end)
                self.assertIs(has_downward_sum(root, target, from_root=True, to_leaf=True), both)

    def test_empty_path_does_not_count(self):
        self.assertIs(has_downward_sum(None, 0), False)
        self.assertIs(has_downward_sum(tree((1, 2, 3)), 0), False)
        self.assertIs(has_downward_sum(tree((1, 0, None)), 0), True)

    def test_sibling_branch_does_not_leak(self):
        # The sum 1 + 6 = 7 opened in the left branch must be closed before the right branch.
        self.assertIs(has_downward_sum(tree((1, 6, (8, None, None))), 2), False)

    def test_repeated_prefix_stays_open(self):
        # The zero repeats the prefix 2. Leaving it must not close the root's own prefix.
        self.assertIs(has_downward_sum(tree((2, 0, 9)), 9, to_leaf=True), True)
        self.assertIs(has_downward_sum(tree((2, (3, 0, 4), None)), 4), True)

    def test_random(self):
        rng = random.Random(16)
        for _ in range(600):
            root = random_tree(rng, rng.randint(1, 9), *rng.choice([(1, 5), (-3, 3)]))
            down = [top_down(p) for p in all_paths(root) if is_downward(p)]
            for from_root in (False, True):
                for to_leaf in (False, True):
                    sums = {sum(n.val for n in p) for p in down
                            if (not from_root or p[0] is root) and (not to_leaf or is_leaf(p[-1]))}
                    for target in range(-12, 26):
                        self.assertIs(
                            has_downward_sum(root, target, from_root=from_root, to_leaf=to_leaf),
                            target in sums, (spec_of(root), target, from_root, to_leaf))

    def test_deep(self):
        root = chain([1] * 50_000, ["left"] * 50_000)
        self.assertIs(has_downward_sum(root, 50_000), True)
        self.assertIs(has_downward_sum(root, 50_001), False)


class TestExtraRules(PathCase):
    def test_avoiding_root(self):
        self.assertEqual(max_path_avoiding_root(tree((100, (1, 2, 3), 4))), (6, [2, 1, 3]))
        self.assertEqual(max_path_avoiding_root(tree((100, -7, -4))), (-4, [-4]))
        # A second node with the root's value is still allowed.
        self.assertEqual(max_path_avoiding_root(tree((5, 5, None))), (5, [5]))

    def test_without_leaves(self):
        self.assertEqual(max_path_without_leaves(tree((1, (2, 50, None), (3, None, 60)))), (6, [2, 1, 3]))
        self.assertEqual(max_path_without_leaves(tree((-1, 50, 60))), (-1, [-1]))

    def test_leaf_to_leaf(self):
        self.assertEqual(max_leaf_to_leaf(tree(SOURCE_TREE)), (42, [15, 20, 7]))
        # Both ends must be leaves, so the negative leaf stays on the path.
        self.assertEqual(max_leaf_to_leaf(tree((10, -4, (3, None, -1)))), (8, [-4, 10, 3, -1]))

    def test_no_legal_path(self):
        for function, spec in [
            (max_path_avoiding_root, None), (max_path_avoiding_root, 1),
            (max_path_without_leaves, None), (max_path_without_leaves, 1),
            (max_leaf_to_leaf, None), (max_leaf_to_leaf, 1),
            (max_leaf_to_leaf, (1, (2, None, 3), None)),
        ]:
            with self.subTest(function=function.__name__, spec=spec), self.assertRaises(ValueError):
                function(tree(spec))

    def test_random(self):
        rng = random.Random(17)
        for _ in range(800):
            root = random_tree(rng, rng.randint(1, 10), -6, 6)
            paths = all_paths(root)
            self.assert_best(max_path_avoiding_root, root,
                             [p for p in paths if all(n is not root for n in p)])
            self.assert_best(max_path_without_leaves, root,
                             [p for p in paths if not any(is_leaf(n) for n in p)])
            self.assert_best(max_leaf_to_leaf, root,
                             [p for p in paths if len(p) > 1 and is_leaf(p[0]) and is_leaf(p[-1])])


class TestBuildTree(unittest.TestCase):
    def test_shapes(self):
        self.assertIsNone(build_tree([]))
        self.assertIsNone(build_tree([None]))
        self.assertEqual(spec_of(build_tree([-10, 9, 20, None, None, 15, 7])),
                         spec_of(tree(SOURCE_TREE)))
        self.assertEqual(spec_of(build_tree([1, None, 2, 3])), spec_of(tree((1, None, (2, 3, None)))))
        self.assertEqual(spec_of(build_tree([1, None, None, None])), spec_of(tree(1)))
        self.assertEqual(spec_of(build_tree([0, 0])), spec_of(tree((0, 0, None))))

    def test_values_without_a_parent_are_rejected(self):
        for values in ([None, 1], [1, None, None, 2], [1, None, None, None, 2]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                build_tree(values)


class TestAdversarial(unittest.TestCase):
    def test_extra_rules_on_deep_trees(self):
        size = 50_000
        for sides in (["left"] * size, ["right"] * size):
            root = chain([1] * size, sides)
            for function in (max_path_avoiding_root, max_path_without_leaves):
                total, values = function(root)
                self.assertEqual((total, len(values)), (size - 1, size - 1), function.__name__)
            # One extra leaf beside the chain gives the root two leaves below it.
            setattr(root, "right" if root.right is None else "left", TreeNode(1))
            total, values = max_leaf_to_leaf(root)
            self.assertEqual((total, len(values)), (size + 1, size + 1))

    def test_deep_builder_input(self):
        size = 50_000
        # Each level holds a left child and a missing right child.
        root = build_tree([1] + [1, None] * (size - 1))
        self.assertEqual(max_path_sum(root), size)

    def test_ties_when_a_leaf_is_required(self):
        # A zero arm must stay, because these paths have to reach a leaf.
        self.assertEqual(max_root_to_leaf(tree((5, 0, None))), (5, [5, 0]))
        self.assertEqual(max_leaf_to_leaf(tree((5, 0, 0))), (5, [0, 5, 0]))
        # Nodes 0 (left) and 1 (right) both reach 6. The left one finishes first.
        self.assertEqual(max_leaf_to_leaf(tree((-50, (0, 2, 4), (1, 3, 2)))), (6, [2, 0, 4]))
        # The arm of node 1 has two equal continuations, so the left one is used.
        self.assertEqual(max_leaf_to_leaf(tree((9, (1, (2, None, 0), 2), 3))), (15, [0, 2, 1, 9, 3]))

    def test_ties_under_the_extra_rules(self):
        self.assertEqual(max_path_avoiding_root(tree((9, (3, 1, None), 4))), (4, [1, 3]))
        self.assertEqual(max_path_without_leaves(tree((-9, (4, 1, None), (4, None, 2)))), (4, [4]))
        # The forbidden root is worth more than any legal path and must not be used.
        self.assertEqual(max_path_avoiding_root(tree((10**12, -1, -1))), (-1, [-1]))

    def test_all_zero_tree_and_target_zero(self):
        root = tree((0, (0, 0, 0), 0))
        for function in PATH_FUNCTIONS:
            self.assertEqual(function(root), (0, [0]))
        self.assertIs(has_downward_sum(root, 0, from_root=True, to_leaf=True), True)
        self.assertIs(has_downward_sum(root, 1), False)


if __name__ == "__main__":
    unittest.main()
