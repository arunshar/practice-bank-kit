import random
import unittest
from collections import deque

from solution import TreeNode, boundary_sum, boundary_sum_perfect, boundary_values


def make_tree(items):
    """Build a tree from a level-order list, where None marks a missing child."""
    if not items:
        return None
    root = TreeNode(items[0])
    queue = deque([root])
    i = 1
    while i < len(items):
        parent = queue.popleft()
        for side in ("left", "right"):
            if i < len(items):
                if items[i] is not None:
                    child = TreeNode(items[i])
                    setattr(parent, side, child)
                    queue.append(child)
                i += 1
    return root


def random_tree(rng, size, low, high):
    """Attach each new node at a random free slot."""
    root = TreeNode(rng.randint(low, high))
    slots = [(root, "left"), (root, "right")]
    for _ in range(size - 1):
        parent, side = slots.pop(rng.randrange(len(slots)))
        child = TreeNode(rng.randint(low, high))
        setattr(parent, side, child)
        slots += [(child, "left"), (child, "right")]
    return root


def mirror(node):
    if node is None:
        return None
    return TreeNode(node.val, mirror(node.right), mirror(node.left))


def brute_force(root):
    """Classify every node on its own, from its full path of L and R steps."""
    nodes = {}

    def record(node, path):
        if node is not None:
            nodes[path] = node.val
            record(node.left, path + "L")
            record(node.right, path + "R")

    record(root, "")

    def is_leaf(path):
        return path + "L" not in nodes and path + "R" not in nodes

    def on_edge(path, outer):
        # An inner step is allowed only where the outer sibling is missing.
        return path[0] == outer and all(
            step == outer or path[:i] + outer not in nodes
            for i, step in enumerate(path)
        )

    rest = [p for p in nodes if p]
    left = sorted((p for p in rest if not is_leaf(p) and on_edge(p, "L")), key=len)
    leaves = sorted(p for p in rest if is_leaf(p))
    right = sorted(
        (p for p in rest if not is_leaf(p) and on_edge(p, "R")), key=len, reverse=True
    )
    return [nodes[p] for p in [""] + left + leaves + right]


SOURCE_1 = [1, None, 2, 3, 4]
SOURCE_2 = [1, 2, 3, 4, 5, 6, None, None, None, 7, 8, 9, 10]


class BoundaryValuesTest(unittest.TestCase):
    def check(self, items, expected):
        self.assertEqual(boundary_values(make_tree(items)), expected)

    def test_source_example_1(self):
        self.check(SOURCE_1, [1, 3, 4, 2])

    def test_source_example_2(self):
        self.check(SOURCE_2, [1, 2, 4, 7, 8, 9, 10, 6, 3])

    def test_lone_root(self):
        self.check([5], [5])

    def test_empty_tree(self):
        self.assertEqual(boundary_values(None), [])

    def test_left_chain(self):
        self.check([1, 2, None, 3], [1, 2, 3])

    def test_right_chain(self):
        self.check([1, None, 2, None, 3], [1, 3, 2])

    def test_equal_values_are_all_kept(self):
        self.check([7, 7, 7], [7, 7, 7])

    def test_leftmost_child_is_a_leaf(self):
        self.check([1, 2, 3, None, None, 4, 5], [1, 2, 4, 5, 3])

    def test_left_edge_turns_right_when_it_must(self):
        self.check([1, 2, 3, None, 4, None, None, 5, 6], [1, 2, 4, 5, 6, 3])

    def test_right_edge_turns_left_when_it_must(self):
        self.check([1, 2, 3, None, None, 4, None, 5, 6], [1, 2, 5, 6, 4, 3])

    def test_deeper_inner_nodes_are_not_on_the_edge(self):
        # Node 5 and node 6 are inside, although 6 is the first on its level.
        self.check([1, 2, 3, 4, 5, None, None, None, None, 6, None, 7],
                   [1, 2, 4, 7, 3])

    def test_input_is_not_changed(self):
        root = make_tree(SOURCE_2)
        first = boundary_values(root)
        self.assertEqual(boundary_values(root), first)


class BoundarySumTest(unittest.TestCase):
    def test_source_trees(self):
        for items, expected in ((SOURCE_1, 10), (SOURCE_2, 50)):
            root = make_tree(items)
            self.assertEqual(boundary_sum(root), expected)
            self.assertEqual(boundary_sum(root, include_root=False), expected - 1)

    def test_lone_root(self):
        self.assertEqual(boundary_sum(make_tree([5])), 5)
        self.assertEqual(boundary_sum(make_tree([5]), include_root=False), 0)

    def test_empty_tree(self):
        self.assertEqual(boundary_sum(None), 0)

    def test_only_a_right_subtree(self):
        self.assertEqual(boundary_sum(make_tree([1, None, 2, None, 3])), 6)

    def test_leftmost_node_is_a_leaf(self):
        self.assertEqual(boundary_sum(make_tree([1, 2, 3, None, None, 4, 5])), 15)

    def test_interior_node_is_left_out(self):
        items = [1, 1, 1, 1, 100, 1, 1, 1, 1, 1, 1]
        self.assertEqual(boundary_sum(make_tree(items)), 10)

    def test_negative_values(self):
        self.assertEqual(boundary_sum(make_tree([-5, 3, -2])), -4)


class PerfectTreeTest(unittest.TestCase):
    def test_small_sizes(self):
        self.assertEqual(boundary_sum_perfect([]), 0)
        self.assertEqual(boundary_sum_perfect([5]), 5)
        self.assertEqual(boundary_sum_perfect([5], include_root=False), 0)
        self.assertEqual(boundary_sum_perfect([1, 2, 3]), 6)
        self.assertEqual(boundary_sum_perfect([1, 2, 3, 4, 5, 6, 7]), 28)

    def test_bad_lengths(self):
        for size in (2, 4, 5, 6, 8, 14, 16):
            with self.assertRaises(ValueError):
                boundary_sum_perfect([1] * size)

    def test_matches_the_node_version(self):
        rng = random.Random(3)
        for levels in range(1, 9):
            values = [rng.randint(-1000, 1000) for _ in range(2 ** levels - 1)]
            for flag in (True, False):
                self.assertEqual(
                    boundary_sum_perfect(values, include_root=flag),
                    boundary_sum(make_tree(values), include_root=flag),
                )


class RandomAndScaleTest(unittest.TestCase):
    def test_random_trees_match_brute_force(self):
        rng = random.Random(14)
        for trial in range(3000):
            # Half of the trials use few values, so repeats are common.
            low, high = (-1, 1) if trial % 2 else (-1000, 1000)
            root = random_tree(rng, rng.randint(1, 16), low, high)
            expected = brute_force(root)
            self.assertEqual(boundary_values(root), expected)
            self.assertEqual(boundary_sum(root), sum(expected))
            self.assertEqual(
                boundary_sum(root, include_root=False), sum(expected[1:]))

    def test_mirrored_tree_reverses_all_but_the_root(self):
        rng = random.Random(15)
        for _ in range(300):
            root = random_tree(rng, rng.randint(1, 30), -1000, 1000)
            values = boundary_values(root)
            self.assertEqual(
                boundary_values(mirror(root)), values[:1] + values[:0:-1])

    def test_chains_of_ten_thousand_nodes(self):
        n = 10_000
        for side in ("left", "right"):
            root = node = TreeNode(1)
            for value in range(2, n + 1):
                child = TreeNode(value)
                setattr(node, side, child)
                node = child
            tail = range(2, n + 1) if side == "left" else range(n, 1, -1)
            self.assertEqual(boundary_values(root), [1, *tail])
            self.assertEqual(boundary_sum(root), n * (n + 1) // 2)


class AdversarialTest(unittest.TestCase):
    def test_every_tree_shape_up_to_seven_nodes(self):
        def shapes(size):
            if size == 0:
                yield None
                return
            for left_size in range(size):
                for left in shapes(left_size):
                    for right in shapes(size - 1 - left_size):
                        yield (left, right)

        def build(shape, counter):
            if shape is None:
                return None
            node = TreeNode(next(counter))
            node.left = build(shape[0], counter)
            node.right = build(shape[1], counter)
            return node

        for size in range(1, 8):
            for shape in shapes(size):
                root = build(shape, iter(range(1, size + 1)))
                expected = brute_force(root)
                self.assertEqual(boundary_values(root), expected, shape)
                self.assertEqual(boundary_sum(root), sum(expected), shape)

    def test_deep_zigzag_below_a_right_only_root(self):
        # The one path turns at every step, and all of it is the right edge.
        n = 10_000
        root = node = TreeNode(0)
        for value in range(1, n):
            child = TreeNode(value)
            setattr(node, "right" if value % 2 else "left", child)
            node = child
        self.assertEqual(boundary_values(root), [0, *range(n - 1, 0, -1)])

    def test_zero_and_negative_values_are_not_treated_as_missing(self):
        self.assertEqual(boundary_values(make_tree([0, 0, -1, 0, None, None, 0])),
                         [0, 0, 0, 0, -1])
        self.assertEqual(boundary_sum_perfect([-1, 0, -3, 0, 0, 0, -4]), -8)


if __name__ == "__main__":
    unittest.main()
