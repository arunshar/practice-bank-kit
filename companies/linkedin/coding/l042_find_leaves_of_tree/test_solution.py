"""Tests for l042: Collect the leaves of a binary tree layer by layer."""

import random
import unittest

from solution import TreeNode, find_leaves, peel_directed, peel_undirected


def build(values):
    """Build a tree from a level-by-level list, where None is a missing child."""
    if not values:
        return None
    root = TreeNode(values[0])
    parents, index = [root], 1
    for parent in parents:  # the list grows while we read it
        for side in ("left", "right"):
            if index < len(values):
                if values[index] is not None:
                    child = TreeNode(values[index])
                    setattr(parent, side, child)
                    parents.append(child)
                index += 1
    return root


def snapshot(node):
    """A nested tuple copy of the tree."""
    return node and (node.val, snapshot(node.left), snapshot(node.right))


def brute_leaves(tree):
    """Literally strip the leaves from a snapshot, one round at a time."""

    def strip(node, out):
        if node is None:
            return None
        val, left, right = node
        if left is None and right is None:
            out.append(val)
            return None
        return (val, strip(left, out), strip(right, out))

    rounds = []
    while tree is not None:
        out = []
        tree = strip(tree, out)
        rounds.append(out)
    return rounds


def brute_peel(node_count, edges, directed):
    """Recount every node from scratch in each round."""
    present, rounds = set(range(node_count)), []
    while True:
        gone = []
        for node in sorted(present):
            near = {v for u, v in edges if u == node}
            if not directed:
                near |= {u for u, v in edges if v == node}
            if len(near & present) <= (0 if directed else 1):
                gone.append(node)
        if not gone:
            return rounds, sorted(present)
        rounds.append(gone)
        present -= set(gone)


def random_tree(rng, size):
    if size == 0:
        return None
    left = rng.randint(0, size - 1)
    return TreeNode(
        rng.randint(-3, 3),
        random_tree(rng, left),
        random_tree(rng, size - 1 - left),
    )


class TestFindLeaves(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([1, 2, 3, 4, 5], [[4, 5, 3], [2], [1]]),
            ([1], [[1]]),
            ([], []),
            ([1, 2, None, 3], [[3], [2], [1]]),
            ([1, 2, 3, None, 4], [[4, 3], [2], [1]]),
            ([7, 7, 7], [[7, 7], [7]]),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertEqual(find_leaves(build(values)), expected)

    def test_deeper_right_side(self):
        root = build([1, 2, 3, None, None, 4, 5, None, None, 6])
        self.assertEqual(find_leaves(root), [[2, 4, 6], [5], [3], [1]])

    def test_order_inside_a_later_round(self):
        root = build([1, 2, 3, 4, None, None, 5])
        self.assertEqual(find_leaves(root), [[4, 5], [2, 3], [1]])

    def test_zero_and_negative_values(self):
        self.assertEqual(find_leaves(build([0, -1, 0])), [[-1, 0], [0]])

    def test_long_chains(self):
        size = 100_000
        for side in ("left", "right"):
            root = node = TreeNode(0)
            for val in range(1, size):
                child = TreeNode(val)
                setattr(node, side, child)
                node = child
            answer = find_leaves(root)
            self.assertTrue(answer == [[v] for v in range(size - 1, -1, -1)])
            # Unlink by hand, so that freeing the chain does not recurse.
            while root is not None:
                following = getattr(root, side)
                setattr(root, side, None)
                root = following

    def test_long_zigzag_chain(self):
        size = 100_000
        nodes = [TreeNode(val) for val in range(size)]
        for val in range(size - 1):
            setattr(nodes[val], ("left", "right")[val % 2], nodes[val + 1])
        answer = find_leaves(nodes[0])
        for node in nodes:  # freeing the chain must not recurse
            node.left = node.right = None
        self.assertTrue(answer == [[v] for v in range(size - 1, -1, -1)])

    def test_tree_is_unchanged(self):
        root = build([1, 2, 3, 4, 5, None, 6])
        before = snapshot(root)
        first = find_leaves(root)
        self.assertEqual(snapshot(root), before)
        self.assertEqual(find_leaves(root), first)

    def test_shared_node_and_loop(self):
        shared = TreeNode(9)
        with self.assertRaises(ValueError):
            find_leaves(TreeNode(1, shared, shared))
        with self.assertRaises(ValueError):
            find_leaves(TreeNode(1, TreeNode(2, shared), TreeNode(3, None, shared)))
        root = TreeNode(1, TreeNode(2))
        root.left.right = root
        with self.assertRaises(ValueError):
            find_leaves(root)
        root.left.right = None

    def test_random(self):
        rng = random.Random(42)
        for _ in range(1500):
            root = random_tree(rng, rng.randint(0, 14))
            self.assertEqual(find_leaves(root), brute_leaves(snapshot(root)))


class TestDirected(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            peel_directed(4, [(0, 1), (0, 2), (1, 3), (2, 3)]),
            ([[3], [1, 2], [0]], []),
        )
        self.assertEqual(
            peel_directed(4, [(0, 1), (1, 2), (2, 1), (2, 3)]),
            ([[3]], [0, 1, 2]),
        )

    def test_longest_path_decides(self):
        # Node 0 points straight at a sink and also starts a longer path.
        self.assertEqual(
            peel_directed(4, [(0, 3), (0, 1), (1, 2), (2, 3)]),
            ([[3], [2], [1], [0]], []),
        )

    def test_no_nodes_and_no_edges(self):
        self.assertEqual(peel_directed(0, []), ([], []))
        self.assertEqual(peel_directed(3, []), ([[0, 1, 2]], []))

    def test_repeated_edge_and_self_edge(self):
        self.assertEqual(peel_directed(2, [(0, 1), (0, 1)]), ([[1], [0]], []))
        self.assertEqual(peel_directed(2, [(0, 0)]), ([[1]], [0]))

    def test_node_after_a_cycle_is_removed(self):
        # 2 hangs below the cycle, so it goes. 3 points into the cycle, so it stays.
        self.assertEqual(
            peel_directed(4, [(0, 1), (1, 0), (1, 2), (3, 0)]),
            ([[2]], [0, 1, 3]),
        )

    def test_long_path(self):
        size = 100_000
        rounds, stuck = peel_directed(size, [(v, v + 1) for v in range(size - 1)])
        self.assertTrue(rounds == [[v] for v in range(size - 1, -1, -1)])
        self.assertEqual(stuck, [])

    def test_matches_tree_version(self):
        rng = random.Random(7)
        for _ in range(200):
            root = random_tree(rng, rng.randint(1, 14))
            nodes, edges = [root], []
            for node in nodes:
                for child in (node.left, node.right):
                    if child is not None:
                        nodes.append(child)
            for label, node in enumerate(nodes):
                node.val = label
            for node in nodes:
                for child in (node.left, node.right):
                    if child is not None:
                        edges.append((node.val, child.val))
            expected = [sorted(group) for group in find_leaves(root)]
            self.assertEqual(peel_directed(len(nodes), edges), (expected, []))


class TestUndirected(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(peel_undirected(3, [(0, 1), (1, 2)]), ([[0, 2], [1]], []))
        self.assertEqual(
            peel_undirected(4, [(0, 1), (1, 2), (2, 0), (2, 3)]),
            ([[3]], [0, 1, 2]),
        )

    def test_last_two_go_together(self):
        self.assertEqual(peel_undirected(2, [(0, 1)]), ([[0, 1]], []))
        self.assertEqual(
            peel_undirected(4, [(0, 1), (1, 2), (2, 3)]), ([[0, 3], [1, 2]], [])
        )

    def test_star_and_separate_nodes(self):
        self.assertEqual(
            peel_undirected(5, [(2, 0), (2, 1), (2, 3)]), ([[0, 1, 3, 4], [2]], [])
        )
        self.assertEqual(peel_undirected(0, []), ([], []))

    def test_repeated_edge_in_both_directions(self):
        self.assertEqual(
            peel_undirected(2, [(0, 1), (1, 0), (0, 1)]), ([[0, 1]], [])
        )

    def test_node_between_two_cycles_is_stuck(self):
        edges = [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 6), (6, 4)]
        self.assertEqual(peel_undirected(7, edges), ([], list(range(7))))

    def test_middle_node_loses_all_neighbors_at_once(self):
        # Node 1 has three neighbors, and all of them leave in round 1.
        self.assertEqual(
            peel_undirected(4, [(0, 1), (1, 2), (3, 1)]), ([[0, 2, 3], [1]], [])
        )

    def test_long_path(self):
        size = 100_001
        rounds, stuck = peel_undirected(size, [(v + 1, v) for v in range(size - 1)])
        middle = size // 2
        expected = [[v, size - 1 - v] for v in range(middle)] + [[middle]]
        self.assertTrue(rounds == expected)
        self.assertEqual(stuck, [])

    def test_repeated_edges_on_a_cycle_with_a_tail(self):
        edges = [(0, 1), (1, 2), (2, 0), (2, 3), (3, 2), (3, 4), (4, 3)]
        self.assertEqual(peel_undirected(5, edges), ([[4], [3]], [0, 1, 2]))

    def test_self_edge(self):
        with self.assertRaises(ValueError):
            peel_undirected(2, [(1, 1)])


class TestGraphInput(unittest.TestCase):
    def test_bad_input(self):
        bad = [
            (-1, []),
            (True, []),
            (2.0, []),
            (2, [(0, -1)]),
            (2, [(-1, 0)]),
            (2, [(0, 2)]),
            (2, [(2, 0)]),
            (0, [(0, 0)]),
            (2, [(0, True)]),
            (2, [(0, 1.0)]),
            (2, [(0, "1")]),
            (2, [(0,)]),
            (2, [(0, 1, 1)]),
            (2, ["01"]),
        ]
        for peel in (peel_directed, peel_undirected):
            for node_count, edges in bad:
                with self.subTest(peel=peel.__name__, case=(node_count, edges)):
                    with self.assertRaises(ValueError):
                        peel(node_count, edges)

    def test_input_is_unchanged(self):
        for peel in (peel_directed, peel_undirected):
            edges = [[1, 0], [1, 2], [1, 0]]
            peel(3, edges)
            self.assertEqual(edges, [[1, 0], [1, 2], [1, 0]])

    def test_random(self):
        rng = random.Random(366)
        for _ in range(1500):
            size = rng.randint(1, 8)
            edges = [
                (rng.randrange(size), rng.randrange(size))
                for _ in range(rng.randint(0, 10))
            ]
            self.assertEqual(
                peel_directed(size, edges), brute_peel(size, edges, True)
            )
            # Pointing every edge to a larger label gives a graph without cycles.
            upward = [(min(e), max(e)) for e in edges if e[0] != e[1]]
            rounds, stuck = peel_directed(size, upward)
            self.assertEqual((rounds, stuck), brute_peel(size, upward, True))
            self.assertEqual(stuck, [])
            plain = [e for e in edges if e[0] != e[1]]
            self.assertEqual(
                peel_undirected(size, plain), brute_peel(size, plain, False)
            )


if __name__ == "__main__":
    unittest.main()
