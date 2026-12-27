import random
import unittest
from collections import deque
from fractions import Fraction
from math import floor

from solution import (
    TreeNode,
    count_average_nodes,
    count_average_nodes_from_parents,
    count_exact_average_nodes,
)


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


def subtree_values(node):
    if node is None:
        return []
    return [node.val] + subtree_values(node.left) + subtree_values(node.right)


def brute_tree(node, exact=False):
    """Collect the subtree of every node again and average it as a fraction."""
    if node is None:
        return 0
    values = subtree_values(node)
    average = Fraction(sum(values), len(values))
    here = node.val == (average if exact else floor(average))
    return int(here) + brute_tree(node.left, exact) + brute_tree(node.right, exact)


def brute_parents(parents, values):
    """For every node, test each other node for being below it."""
    count = 0
    for top in range(len(parents)):
        members = []
        for node in range(len(parents)):
            current = node
            while current not in (-1, top):
                current = parents[current]
            if current == top:
                members.append(values[node])
        count += values[top] == floor(Fraction(sum(members), len(members)))
    return count


class CountAverageNodes(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([4, 8, 5, 0, 1, None, 6], 5),
            ([1], 1),
            ([2, 1], 1),
            ([1, 1, 2], 3),
            ([0, 0, 0], 3),
        ]
        for items, expected in cases:
            with self.subTest(items=items):
                self.assertEqual(count_average_nodes(make_tree(items)), expected)

    def test_empty_tree(self):
        self.assertEqual(count_average_nodes(None), 0)

    def test_negative_average_rounds_down(self):
        self.assertEqual(count_average_nodes(make_tree([-2, -1])), 2)
        self.assertEqual(count_average_nodes(make_tree([-1, -2])), 1)

    def test_average_just_below_zero(self):
        # The root average is -1/2, which rounds down to -1 and not to 0.
        self.assertEqual(count_average_nodes(make_tree([0, -1])), 1)
        self.assertEqual(count_average_nodes(make_tree([-1, 0])), 2)

    def test_sum_one_short_of_the_next_average(self):
        # Sums 11 and 12 over 3 nodes give the averages 3 and 4.
        self.assertEqual(count_average_nodes(make_tree([4, 3, 4])), 2)
        self.assertEqual(count_average_nodes(make_tree([4, 4, 4])), 3)

    def test_large_values_need_integer_division(self):
        big = 10**17
        self.assertEqual(count_average_nodes(make_tree([big, big + 16])), 1)

    def test_average_of_child_averages_is_wrong(self):
        # The child averages are 0 and 8. With root 6 the sum is 30 over 5
        # nodes, so the root matches. With root 4 the average is 28 / 5, so the
        # root fails, although 4 is the average of 0 and 8.
        self.assertEqual(count_average_nodes(make_tree([6, 0, 8, None, None, 8, 8])), 5)
        self.assertEqual(count_average_nodes(make_tree([4, 0, 8, None, None, 8, 8])), 4)

    def test_one_sided_trees(self):
        self.assertEqual(count_average_nodes(make_tree([2, None, 3])), 2)
        self.assertEqual(count_average_nodes(make_tree([2, 3])), 2)

    def test_input_is_not_changed(self):
        root = make_tree([4, 8, 5, 0, 1, None, 6])
        count_average_nodes(root)
        self.assertEqual(subtree_values(root), [4, 8, 0, 1, 5, 6])

    def test_deep_chains(self):
        n = 20_000
        for side in ("left", "right"):
            root = node = TreeNode(7)
            for _ in range(n - 1):
                child = TreeNode(7)
                setattr(node, side, child)
                node = child
            self.assertEqual(count_average_nodes(root), n)
            self.assertEqual(count_exact_average_nodes(root), n)
            node.val = 8  # Only the last node changes, so averages stay below 8.
            self.assertEqual(count_average_nodes(root), n)
            self.assertEqual(count_exact_average_nodes(root), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(63)
        for _ in range(1500):
            low, high = rng.choice([(0, 1), (0, 4), (-3, 3), (0, 1000)])
            root = random_tree(rng, rng.randint(1, 25), low, high)
            self.assertEqual(count_average_nodes(root), brute_tree(root))


class CountExactAverageNodes(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([4, 8, 5, 0, 1, None, 6], 4),
            ([1], 1),
            ([1, 1, 2], 2),
            ([3, 1, 5], 3),
            ([-1, -2, 0], 3),
        ]
        for items, expected in cases:
            with self.subTest(items=items):
                self.assertEqual(count_exact_average_nodes(make_tree(items)), expected)

    def test_empty_tree(self):
        self.assertEqual(count_exact_average_nodes(None), 0)

    def test_large_values_need_exact_arithmetic(self):
        big = 10**17
        # The root average is big + 8, which a float rounds to big.
        self.assertEqual(count_exact_average_nodes(make_tree([big, big + 16])), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(64)
        for _ in range(1500):
            root = random_tree(rng, rng.randint(1, 25), *rng.choice([(0, 2), (-3, 3)]))
            self.assertEqual(count_exact_average_nodes(root), brute_tree(root, True))


class CountFromParents(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([-1, 0, 0, 1, 1, 2], [4, 8, 5, 0, 1, 6], 5),
            ([-1, -1, 1], [7, 3, 4], 3),
            ([-1, 0, 0, 0], [2, 1, 2, 3], 4),
            ([1, -1], [-1, -2], 2),
            ([-1], [5], 1),
            ([], [], 0),
        ]
        for parents, values, expected in cases:
            with self.subTest(parents=parents):
                self.assertEqual(
                    count_average_nodes_from_parents(parents, values), expected
                )

    def test_inputs_are_not_changed(self):
        parents, values = [-1, 0, 0], [4, 8, 5]
        count_average_nodes_from_parents(parents, values)
        self.assertEqual((parents, values), ([-1, 0, 0], [4, 8, 5]))

    def test_bad_input(self):
        cases = [
            ([-1, 0], [1]),
            ([-1], [1, 2]),
            ([-1, -2], [1, 2]),
            ([-1, 2], [1, 2]),
            ([0], [1]),
            ([1, 0], [1, 2]),
            ([-1, 2, 3, 1], [1, 2, 3, 4]),
        ]
        for parents, values in cases:
            with self.subTest(parents=parents):
                with self.assertRaises(ValueError):
                    count_average_nodes_from_parents(parents, values)

    def test_wide_star_and_cycle_beside_a_good_root(self):
        n = 50_000
        # The leaves hold 1 and the root holds 0, so the root average is below 1.
        self.assertEqual(
            count_average_nodes_from_parents([-1] + [0] * (n - 1), [0] + [1] * (n - 1)), n
        )
        with self.assertRaises(ValueError):
            count_average_nodes_from_parents([-1, 1], [1, 1])

    def test_deep_chain(self):
        n = 50_000
        parents = [i - 1 for i in range(n)]
        self.assertEqual(count_average_nodes_from_parents(parents, [3] * n), n)

    def test_random_against_brute_force(self):
        rng = random.Random(65)
        for _ in range(1500):
            n = rng.randint(1, 15)
            # Shuffled labels, so a parent can have a larger index than its child.
            labels = list(range(n))
            rng.shuffle(labels)
            parents = [-1] * n
            for i in range(1, n):
                if rng.random() < 0.9:
                    parents[labels[i]] = labels[rng.randrange(i)]
            values = [rng.randint(-3, 4) for _ in range(n)]
            self.assertEqual(
                count_average_nodes_from_parents(parents, values),
                brute_parents(parents, values),
            )


if __name__ == "__main__":
    unittest.main()
