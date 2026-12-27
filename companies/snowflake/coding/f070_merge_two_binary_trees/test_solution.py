import random
import unittest
from collections import deque

from solution import TreeNode, merge_many_trees, merge_trees, merge_trees_in_place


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


def to_list(root):
    """Write a tree as a level-order list without trailing None entries."""
    items = []
    queue = deque([root])
    while queue:
        node = queue.popleft()
        items.append(None if node is None else node.val)
        if node is not None:
            queue.append(node.left)
            queue.append(node.right)
    while items and items[-1] is None:
        items.pop()
    return items


def all_nodes(root):
    nodes = []
    stack = [root]
    while stack:
        node = stack.pop()
        if node is not None:
            nodes.append(node)
            stack += [node.left, node.right]
    return nodes


def ids(root):
    return {id(node) for node in all_nodes(root)}


def random_tree(rng, size):
    """Attach each new node at a random free slot."""
    if size == 0:
        return None
    root = TreeNode(rng.randint(-5, 5))
    slots = [(root, "left"), (root, "right")]
    for _ in range(size - 1):
        parent, side = slots.pop(rng.randrange(len(slots)))
        child = TreeNode(rng.randint(-5, 5))
        setattr(parent, side, child)
        slots += [(child, "left"), (child, "right")]
    return root


def positions(root, path=""):
    """Map each path of L and R steps to the value found there."""
    if root is None:
        return {}
    found = {path: root.val}
    found.update(positions(root.left, path + "L"))
    found.update(positions(root.right, path + "R"))
    return found


def brute(roots):
    """Add the position maps of all trees."""
    total = {}
    for root in roots:
        for path, val in positions(root).items():
            total[path] = total.get(path, 0) + val
    return total


def chain(size, side, val):
    root = TreeNode(val)
    node = root
    for _ in range(size - 1):
        child = TreeNode(val)
        setattr(node, side, child)
        node = child
    return root


PAIRS = [
    ([1, 3, 2, 5], [2, 1, 3, None, 4, None, 7], [3, 4, 5, 5, 4, None, 7]),
    ([1], [1], [2]),
    ([1, 2], [1, None, 3], [2, 2, 3]),
    ([1, None, 2, None, 3], [4, 5], [5, 5, 2, None, None, None, 3]),
    ([5], [-5], [0]),
    ([], [1, 2], [1, 2]),
    ([], [], []),
    # Zero values are real nodes, also below a zero.
    ([0, 0, 0], [0, None, 0, 0], [0, 0, 0, None, None, 0]),
    ([0, 0], [], [0, 0]),
]


class MergeTreesTest(unittest.TestCase):
    def test_examples_in_both_orders(self):
        for first, second, merged in PAIRS:
            with self.subTest(first=first, second=second):
                self.assertEqual(
                    to_list(merge_trees(make_tree(first), make_tree(second))), merged)
                self.assertEqual(
                    to_list(merge_trees(make_tree(second), make_tree(first))), merged)

    def test_two_empty_trees_give_none(self):
        self.assertIsNone(merge_trees(None, None))

    def test_inputs_unchanged_and_nothing_shared(self):
        for first, second, _ in PAIRS:
            with self.subTest(first=first, second=second):
                a, b = make_tree(first), make_tree(second)
                out = merge_trees(a, b)
                self.assertEqual(to_list(a), first)
                self.assertEqual(to_list(b), second)
                self.assertFalse(ids(out) & (ids(a) | ids(b)))

    def test_same_tree_twice_doubles_values(self):
        tree = make_tree([1, 2, 3, None, 4])
        self.assertEqual(to_list(merge_trees(tree, tree)), [2, 4, 6, None, 8])
        self.assertEqual(to_list(tree), [1, 2, 3, None, 4])

    def test_random_against_brute_force(self):
        rng = random.Random(70)
        for _ in range(1500):
            a = random_tree(rng, rng.randint(0, 12))
            b = random_tree(rng, rng.randint(0, 12))
            before = positions(a), positions(b)
            out = merge_trees(a, b)
            self.assertEqual(positions(out), brute([a, b]))
            self.assertEqual((positions(a), positions(b)), before)
            self.assertFalse(ids(out) & (ids(a) | ids(b)))

    def test_deep_chains(self):
        a, b = chain(100_000, "left", 1), chain(60_000, "left", 2)
        node, values = merge_trees(a, b), []
        while node is not None:
            self.assertIsNone(node.right)
            values.append(node.val)
            node = node.left
        self.assertEqual(values, [3] * 60_000 + [1] * 40_000)


class MergeInPlaceTest(unittest.TestCase):
    def test_examples_in_both_orders(self):
        for first, second, merged in PAIRS:
            with self.subTest(first=first, second=second):
                self.assertEqual(
                    to_list(merge_trees_in_place(make_tree(first), make_tree(second))),
                    merged)
                self.assertEqual(
                    to_list(merge_trees_in_place(make_tree(second), make_tree(first))),
                    merged)

    def test_returned_root_object(self):
        a, b = make_tree([1, 2]), make_tree([3])
        self.assertIs(merge_trees_in_place(a, b), a)
        c = make_tree([4])
        self.assertIs(merge_trees_in_place(None, c), c)
        self.assertIs(merge_trees_in_place(c, None), c)
        self.assertIsNone(merge_trees_in_place(None, None))

    def test_random_against_brute_force_without_new_nodes(self):
        rng = random.Random(71)
        for _ in range(1500):
            a = random_tree(rng, rng.randint(0, 12))
            b = random_tree(rng, rng.randint(0, 12))
            expected = brute([a, b])
            old = ids(a) | ids(b)
            # The lists keep every old node alive, so no id can be reused.
            keep = all_nodes(a) + all_nodes(b)
            out = merge_trees_in_place(a, b)
            self.assertEqual(positions(out), expected)
            self.assertLessEqual(ids(out), old)
            self.assertEqual(len(keep), len(old))

    def test_deep_chains(self):
        a, b = chain(60_000, "right", 1), chain(100_000, "right", 2)
        node, values = merge_trees_in_place(a, b), []
        while node is not None:
            self.assertIsNone(node.left)
            values.append(node.val)
            node = node.right
        self.assertEqual(values, [3] * 60_000 + [2] * 40_000)


class MergeManyTest(unittest.TestCase):
    def test_example(self):
        roots = [make_tree(t) for t in ([1, 2], [], [10, None, 3], [100, 20])]
        self.assertEqual(to_list(merge_many_trees(roots)), [111, 22, 3])

    def test_no_nodes(self):
        self.assertIsNone(merge_many_trees([]))
        self.assertIsNone(merge_many_trees([None, None]))

    def test_one_tree_is_copied(self):
        tree = make_tree([0, None, 0, 4])
        out = merge_many_trees([tree])
        self.assertEqual(to_list(out), [0, None, 0, 4])
        self.assertFalse(ids(out) & ids(tree))

    def test_random_against_brute_force(self):
        rng = random.Random(72)
        for _ in range(800):
            roots = [random_tree(rng, rng.randint(0, 9))
                     for _ in range(rng.randint(0, 5))]
            before = [positions(root) for root in roots]
            out = merge_many_trees(roots)
            self.assertEqual(positions(out), brute(roots))
            self.assertEqual([positions(root) for root in roots], before)
            for root in roots:
                self.assertFalse(ids(out) & ids(root))

    def test_deep_chains(self):
        roots = [chain(50_000, "left", 1), chain(30_000, "left", 1), None]
        node, values = merge_many_trees(roots), []
        while node is not None:
            values.append(node.val)
            node = node.left
        self.assertEqual(values, [2] * 30_000 + [1] * 20_000)


class AdversarialTest(unittest.TestCase):
    def test_zigzag_chains_that_part_ways_at_the_bottom(self):
        def zigzag(size, last_side):
            root = node = TreeNode(-1)
            for i in range(size - 1):
                side = last_side if i == size - 2 else ("left", "right")[i % 2]
                child = TreeNode(-1)
                setattr(node, side, child)
                node = child
            return root

        for merge in (merge_trees, merge_trees_in_place, lambda a, b: merge_many_trees([a, b])):
            out = merge(zigzag(5000, "left"), zigzag(5000, "right"))
            nodes = all_nodes(out)
            self.assertEqual(len(nodes), 5001)
            self.assertEqual(sum(node.val for node in nodes), -10_000)

    def test_later_change_to_an_input_does_not_reach_the_result(self):
        a, b = make_tree([0, 1]), make_tree([0, None, 2, 3])
        both, many = merge_trees(a, b), merge_many_trees([a, b])
        a.left.val = 99
        b.right.left = None
        self.assertEqual(to_list(both), [0, 1, 2, None, None, 3])
        self.assertEqual(to_list(many), [0, 1, 2, None, None, 3])

    def test_same_tree_many_times(self):
        tree = make_tree([1, None, -2, 0])
        self.assertEqual(to_list(merge_many_trees([tree] * 3)), [3, None, -6, 0])
        self.assertEqual(to_list(tree), [1, None, -2, 0])

    def test_in_place_moves_a_whole_subtree(self):
        a, b = make_tree([1, 2]), make_tree([1, None, 5, 6, 7])
        moved = b.right
        out = merge_trees_in_place(a, b)
        self.assertIs(out.right, moved)
        self.assertEqual(to_list(out), [2, 2, 5, None, None, 6, 7])


if __name__ == "__main__":
    unittest.main()
