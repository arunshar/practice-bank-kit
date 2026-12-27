import random
import unittest

from solution import (
    count_any_tree,
    count_from_checker,
    count_nodes,
    is_complete,
    node_exists,
)


class Node:
    """A plain tree node owned by the tests."""

    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


class CountingNode:
    """A node that records how many child links are read."""

    reads = 0

    def __init__(self):
        self.val = 0
        self._left = self._right = None

    @property
    def left(self):
        CountingNode.reads += 1
        return self._left

    @property
    def right(self):
        CountingNode.reads += 1
        return self._right


def from_positions(positions):
    """Build a tree from a set of positions that is closed under 'parent'."""
    nodes = {p: Node(p) for p in positions}
    for p, node in nodes.items():
        if p > 1:
            setattr(nodes[p // 2], "right" if p % 2 else "left", node)
    return nodes.get(1)


def complete(n):
    return from_positions(range(1, n + 1))


def counting_complete(n):
    nodes = [CountingNode() for _ in range(n)]
    for i in range(1, n):
        parent = nodes[(i - 1) // 2]
        if i % 2:
            parent._left = nodes[i]
        else:
            parent._right = nodes[i]
    return nodes[0] if nodes else None


def brute_count(node):
    return 0 if node is None else 1 + brute_count(node.left) + brute_count(node.right)


def chain(length, side):
    root = None
    for _ in range(length):
        root = Node(0, **{side: root})
    return root


class TestCount(unittest.TestCase):
    def test_examples(self):
        for n in (0, 1, 2, 6, 7, 8):
            with self.subTest(n=n):
                self.assertEqual(count_nodes(complete(n)), n)

    def test_every_size_up_to_130(self):
        for n in range(131):
            with self.subTest(n=n):
                self.assertEqual(count_nodes(complete(n)), n)

    def test_values_do_not_matter(self):
        root = Node(5, Node(5), Node(-1))
        self.assertEqual(count_nodes(root), 3)

    def test_random_against_brute_force(self):
        rng = random.Random(107)
        for _ in range(150):
            root = complete(rng.randint(0, 700))
            self.assertEqual(count_nodes(root), brute_count(root))

    def test_reads_few_links(self):
        for n in (32767, 32768, 49151, 49152, 65535):
            with self.subTest(n=n):
                root = counting_complete(n)
                CountingNode.reads = 0
                self.assertEqual(count_nodes(root), n)
                self.assertLessEqual(CountingNode.reads, 2 * n.bit_length() ** 2)


class VirtualNode:
    """A node of a complete tree that is built only when a link is read."""

    reads = 0

    def __init__(self, position, size):
        self.val, self.position, self.size = 0, position, size

    def _child(self, position):
        VirtualNode.reads += 1
        return VirtualNode(position, self.size) if position <= self.size else None

    @property
    def left(self):
        return self._child(2 * self.position)

    @property
    def right(self):
        return self._child(2 * self.position + 1)


class TestHugeTrees(unittest.TestCase):
    def test_counts_around_every_power_of_two(self):
        for k in range(1, 61):
            for n in (2**k - 1, 2**k, 2**k + 1, 3 * 2 ** (k - 1)):
                with self.subTest(n=n):
                    VirtualNode.reads = 0
                    self.assertEqual(count_nodes(VirtualNode(1, n)), n)
                    self.assertLessEqual(VirtualNode.reads, 2 * n.bit_length() ** 2)

    def test_last_and_first_missing_position(self):
        n = 10**18
        self.assertTrue(node_exists(VirtualNode(1, n), n))
        self.assertFalse(node_exists(VirtualNode(1, n), n + 1))


class TestNodeExists(unittest.TestCase):
    def test_boundaries_for_every_small_size(self):
        for n in range(0, 40):
            root = complete(n)
            for position in range(1, 80):
                with self.subTest(n=n, position=position):
                    self.assertIs(node_exists(root, position), position <= n)

    def test_huge_position(self):
        self.assertFalse(node_exists(complete(5), 10**100))

    def test_bad_positions(self):
        for bad in (0, -1, -8, True, False, 1.0, "1", None):
            for root in (None, complete(3)):
                with self.subTest(bad=bad, empty=root is None):
                    with self.assertRaises(ValueError):
                        node_exists(root, bad)


class TestCountFromChecker(unittest.TestCase):
    def run_checker(self, n):
        calls = []

        def exists(k):
            self.assertIsInstance(k, int)
            self.assertGreaterEqual(k, 1)
            calls.append(k)
            return k <= n

        self.assertEqual(count_from_checker(exists), n)
        self.assertLessEqual(len(calls), 2 * n.bit_length() + 1)

    def test_small_and_large_sizes(self):
        for n in [*range(0, 260), 1023, 1024, 1025, 10**12]:
            with self.subTest(n=n):
                self.run_checker(n)

    def test_random_sizes(self):
        rng = random.Random(222)
        for _ in range(300):
            self.run_checker(rng.randint(0, 10**9))


class TestIsComplete(unittest.TestCase):
    def test_small_shapes(self):
        self.assertTrue(is_complete(None))
        self.assertTrue(is_complete(Node()))
        self.assertTrue(is_complete(complete(6)))
        self.assertFalse(is_complete(Node(right=Node())))
        self.assertFalse(is_complete(from_positions([1, 2, 3, 4, 5, 7])))
        self.assertFalse(is_complete(from_positions([1, 2, 3, 6])))
        self.assertFalse(is_complete(from_positions([1, 2, 4])))

    def test_random_against_brute_force(self):
        rng = random.Random(958)
        outcomes = set()
        for _ in range(600):
            positions = set(range(1, rng.randint(1, 20) + 1))
            for _ in range(rng.randint(0, 2)):
                leaves = [p for p in positions
                          if p > 1 and not {2 * p, 2 * p + 1} & positions]
                if leaves and rng.random() < 0.5:
                    positions.remove(rng.choice(sorted(leaves)))
                else:
                    parent = rng.choice(sorted(positions))
                    positions.add(2 * parent + rng.randint(0, 1))
            expected = positions == set(range(1, len(positions) + 1))
            outcomes.add(expected)
            self.assertEqual(is_complete(from_positions(sorted(positions))), expected)
        self.assertEqual(outcomes, {True, False})


class TestAnyTree(unittest.TestCase):
    def test_shapes(self):
        self.assertEqual(count_any_tree(None), 0)
        self.assertEqual(count_any_tree(from_positions([1, 3, 6, 13])), 4)
        self.assertEqual(count_any_tree(complete(100)), 100)

    def test_deep_chains(self):
        for side in ("left", "right"):
            with self.subTest(side=side):
                root = chain(5000, side)
                self.assertEqual(count_any_tree(root), 5000)
                self.assertEqual(is_complete(root), False)


if __name__ == "__main__":
    unittest.main()
