import random
import tracemalloc
import unittest

from solution import (
    TreeNode,
    distance_k,
    distance_k_from_array,
    distance_k_low_memory,
    within_distance_k,
)

EXACT = (distance_k, distance_k_low_memory)
ALL = (distance_k, distance_k_low_memory, within_distance_k)
SAMPLE = [5, 3, 8, 3, 6, None, 8]


def link(vals, edges):
    """Make nodes from vals and join them with (parent, side, child) edges."""
    nodes = [TreeNode(v) for v in vals]
    for parent, side, child in edges:
        setattr(nodes[parent], side, nodes[child])
    return nodes


def sample():
    return link(
        [5, 3, 8, 3, 6, 8],
        [(0, "left", 1), (0, "right", 2), (1, "left", 3), (1, "right", 4), (2, "right", 5)],
    )


def chain(size, sides):
    """A chain 0, 1, 2, ... where node i hangs on sides[i % len(sides)]."""
    return link(range(size), [(i - 1, sides[i % len(sides)], i) for i in range(1, size)])


def random_tree(rng, size, low, high):
    """Return the nodes and the parent index of each one."""
    free = [(0, "left"), (0, "right")]
    parents, edges = [-1], []
    for child in range(1, size):
        parent, side = free.pop(rng.randrange(len(free)))
        parents.append(parent)
        edges.append((parent, side, child))
        free += [(child, "left"), (child, "right")]
    return link([rng.randint(low, high) for _ in range(size)], edges), parents


def brute_distance(parents, a, b):
    """Climb from both nodes to the root and meet at the nearest shared ancestor."""
    up_a, up_b = [a], [b]
    while parents[up_a[-1]] != -1:
        up_a.append(parents[up_a[-1]])
    while parents[up_b[-1]] != -1:
        up_b.append(parents[up_b[-1]])
    return min(i + up_b.index(x) for i, x in enumerate(up_a) if x in up_b)


def encode(root):
    """Return the compact array and the nodes in the same positions."""
    row, position = [root], 0
    while position < len(row):
        if row[position] is not None:
            row += [row[position].left, row[position].right]
        position += 1
    while row[-1] is None:
        row.pop()
    return [None if x is None else x.val for x in row], row


class Examples(unittest.TestCase):
    CASES = [(1, 1, [3, 5, 6]), (1, 2, [8]), (1, 0, [3]), (1, 4, []), (3, 4, [8])]

    def test_array_form(self):
        for index, k, want in self.CASES:
            with self.subTest(index=index, k=k):
                self.assertEqual(distance_k_from_array(SAMPLE, index, k), want)

    def test_tree_form(self):
        for index, k, want in self.CASES:
            for solve in EXACT:
                with self.subTest(index=index, k=k, solve=solve.__name__):
                    nodes = sample()
                    self.assertEqual(sorted(solve(nodes[0], nodes[index], k)), want)


class ExactDistance(unittest.TestCase):
    def test_single_node(self):
        for solve in EXACT:
            node = TreeNode(-7)
            self.assertEqual(solve(node, node, 0), [-7])
            self.assertEqual(solve(node, node, 1), [])
            self.assertEqual(solve(node, node, 2000), [])

    def test_target_at_root(self):
        for solve in EXACT:
            nodes = sample()
            got = [sorted(solve(nodes[0], nodes[0], k)) for k in range(4)]
            self.assertEqual(got, [[5], [3, 8], [3, 6, 8], []])

    def test_target_at_leaf(self):
        for solve in EXACT:
            nodes = sample()
            got = [sorted(solve(nodes[0], nodes[5], k)) for k in range(6)]
            self.assertEqual(got, [[8], [8], [5], [3], [3, 6], []])

    def test_all_values_equal(self):
        for solve in EXACT:
            nodes = sample()
            for node in nodes:
                node.val = 1
            got = [len(solve(nodes[0], nodes[1], k)) for k in range(5)]
            self.assertEqual(got, [1, 3, 1, 1, 0])

    def test_target_is_matched_by_reference(self):
        # Nodes 1 and 3 both hold 3, and nodes 2 and 5 both hold 8.
        for solve in EXACT:
            nodes = sample()
            self.assertEqual(sorted(solve(nodes[0], nodes[1], 1)), [3, 5, 6])
            self.assertEqual(sorted(solve(nodes[0], nodes[3], 1)), [3])

    def test_deep_chains(self):
        size = 5000
        for sides in (["left"], ["right"], ["left", "right"]):
            nodes = chain(size, sides)
            for solve in EXACT:
                with self.subTest(sides=sides, solve=solve.__name__):
                    self.assertEqual(sorted(solve(nodes[0], nodes[3000], 1500)), [1500, 4500])
                    self.assertEqual(solve(nodes[0], nodes[-1], size - 1), [0])
                    self.assertEqual(solve(nodes[0], nodes[-1], size), [])


class WithinDistance(unittest.TestCase):
    def test_layers_add_up(self):
        nodes = sample()
        got = [sorted(within_distance_k(nodes[0], nodes[1], k)) for k in range(5)]
        full = [3, 3, 5, 6, 8, 8]
        self.assertEqual(got, [[3], [3, 3, 5, 6], [3, 3, 5, 6, 8], full, full])

    def test_huge_k_returns_the_whole_tree(self):
        nodes = sample()
        self.assertEqual(sorted(within_distance_k(nodes[0], nodes[5], 2000)), [3, 3, 5, 6, 8, 8])

    def test_deep_chain(self):
        nodes = chain(5000, ["left"])
        self.assertEqual(sorted(within_distance_k(nodes[0], nodes[10], 20)), list(range(31)))


class LowMemory(unittest.TestCase):
    def test_extra_memory_stays_small_on_a_balanced_tree(self):
        size = 2 ** 14 - 1
        edges = [((i - 1) // 2, "left" if i % 2 else "right", i) for i in range(1, size)]
        nodes = link([0] * size, edges)
        tracemalloc.start()
        try:
            self.assertEqual(distance_k_low_memory(nodes[0], nodes[-1], 100), [])
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        # One stored link per node would need several hundred kilobytes here.
        self.assertLess(peak, 60_000)


class Validation(unittest.TestCase):
    def test_negative_k(self):
        for solve in ALL:
            nodes = sample()
            with self.subTest(solve=solve.__name__), self.assertRaises(ValueError):
                solve(nodes[0], nodes[1], -1)
        with self.assertRaises(ValueError):
            distance_k_from_array(SAMPLE, 1, -1)

    def test_target_outside_the_tree(self):
        for solve in ALL:
            nodes = sample()
            with self.subTest(solve=solve.__name__):
                with self.assertRaises(ValueError):
                    solve(nodes[0], TreeNode(3), 1)
                with self.assertRaises(ValueError):
                    solve(nodes[1], nodes[0], 0)

    def test_empty_tree(self):
        for solve in ALL:
            with self.subTest(solve=solve.__name__), self.assertRaises(ValueError):
                solve(None, TreeNode(1), 0)

    def test_bad_index(self):
        for index in (-1, -7, 7, 5):  # Index 5 is a null entry.
            with self.subTest(index=index), self.assertRaises(ValueError):
                distance_k_from_array(SAMPLE, index, 1)

    def test_bad_array(self):
        for values in ([], [None], [None, 1], [1, None, None, 2], [1, 2, None, None, None, 3]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                distance_k_from_array(values, 0, 0)


class ArrayFormat(unittest.TestCase):
    def test_entries_line_up_with_the_array(self):
        values = [50, 30, 80, 31, 60, None, 81]
        neighbors = {0: [30, 80], 1: [31, 50, 60], 2: [50, 81], 3: [30], 4: [30], 6: [80]}
        for index, want in neighbors.items():
            with self.subTest(index=index):
                self.assertEqual(distance_k_from_array(values, index, 0), [values[index]])
                self.assertEqual(distance_k_from_array(values, index, 1), want)

    def test_compact_form(self):
        # The null reserves no places, so 3 is a child of 2.
        self.assertEqual(distance_k_from_array([1, None, 2, 3], 3, 1), [2])
        self.assertEqual(distance_k_from_array([1, None, 2, 3], 3, 2), [1])

    def test_zero_is_a_real_value_and_extra_nulls_are_ignored(self):
        self.assertEqual(distance_k_from_array([0, 0, None, None, None, None, None], 1, 1), [0])

    def test_longest_chain_in_the_source_limits(self):
        # A left chain is the longest, because its last null can be left out.
        values = [0]
        for i in range(1, 1001):
            values += [i, None]
        values.pop()
        self.assertEqual(len(values), 2000)
        self.assertEqual(distance_k_from_array(values, 1999, 1000), [0])
        self.assertEqual(distance_k_from_array(values, 1999, 1001), [])
        self.assertEqual(distance_k_from_array(values, 0, 1000), [1000])


class RandomizedAgainstBruteForce(unittest.TestCase):
    def test_random_trees(self):
        rng = random.Random(27)
        for _ in range(400):
            size = rng.randint(1, 16)
            nodes, parents = random_tree(rng, size, -3, 3)
            links = [(n.val, n.left, n.right) for n in nodes]
            target = rng.randrange(size)
            distances = [brute_distance(parents, target, i) for i in range(size)]
            array, placed = encode(nodes[0])
            index = next(i for i, n in enumerate(placed) if n is nodes[target])
            for k in range(size + 1):
                exact = sorted(n.val for n, d in zip(nodes, distances) if d == k)
                within = sorted(n.val for n, d in zip(nodes, distances) if d <= k)
                for solve in EXACT:
                    self.assertEqual(sorted(solve(nodes[0], nodes[target], k)), exact)
                self.assertEqual(sorted(within_distance_k(nodes[0], nodes[target], k)), within)
                self.assertEqual(distance_k_from_array(array, index, k), exact)
            # The calls must leave the tree as it was.
            self.assertEqual([(n.val, n.left, n.right) for n in nodes], links)


class Adversarial(unittest.TestCase):
    def test_leaf_of_a_perfect_tree(self):
        # From a leaf, climbing u edges and going down u edges reaches 2^(u-1)
        # new leaves. The farthest nodes are 2h edges away.
        height = 8
        size = 2 ** (height + 1) - 1
        edges = [((i - 1) // 2, "left" if i % 2 else "right", i) for i in range(1, size)]
        nodes = link([0] * size, edges)
        for leaf in (nodes[2 ** height - 1], nodes[-1]):
            for solve in EXACT:
                with self.subTest(solve=solve.__name__):
                    self.assertEqual(len(solve(nodes[0], leaf, 2 * height)), 2 ** (height - 1))
                    self.assertEqual(solve(nodes[0], leaf, 2 * height + 1), [])
            self.assertEqual(len(within_distance_k(nodes[0], leaf, 2 * height)), size)
            self.assertEqual(len(within_distance_k(nodes[0], leaf, 2 * height - 1)), size - 2 ** (height - 1))

    def test_ancestor_boundary_on_both_sides(self):
        # The root is 2 edges up, and its other child is 3 edges away.
        for near, far in (("left", "right"), ("right", "left")):
            nodes = link([0, 0, 0, -9], [(0, near, 1), (1, near, 2), (0, far, 3)])
            nodes[0].val = 10
            for solve in EXACT:
                with self.subTest(near=near, solve=solve.__name__):
                    self.assertEqual([solve(nodes[0], nodes[2], k) for k in (2, 3, 4)], [[10], [-9], []])

    def test_missing_target_is_rejected(self):
        for solve in ALL:
            nodes = sample()
            with self.subTest(solve=solve.__name__), self.assertRaises(ValueError):
                solve(nodes[0], None, 0)


if __name__ == "__main__":
    unittest.main()
