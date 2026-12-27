"""Tests for b051. Run with: practicebank test b051 --target solution"""
import random
import unittest

from solution import (
    TreeNode,
    max_weight_binary_tree,
    max_weight_binary_tree_recursive,
    max_weight_graph,
    max_weight_tree,
    max_weight_tree_vertices,
    solve_text,
)

EDGE_LIST_FUNCTIONS = (max_weight_tree, max_weight_graph)
BINARY_FUNCTIONS = (max_weight_binary_tree, max_weight_binary_tree_recursive)
PATH4 = [(0, 1), (1, 2), (2, 3)]
BIG = 10 ** 9


def brute(weights, edges):
    """Try every subset of vertices and keep the best legal total."""
    n = len(weights)
    best = 0
    for mask in range(1 << n):
        if all(not (mask >> u & 1 and mask >> v & 1) for u, v in edges):
            best = max(best, sum(weights[v] for v in range(n) if mask >> v & 1))
    return best


def tree(spec):
    """Build a binary tree from nested literals: None, a value, or (value, left, right)."""
    if spec is None:
        return None
    if isinstance(spec, tuple):
        value, left, right = spec
        return TreeNode(value, tree(left), tree(right))
    return TreeNode(spec)


def random_forest_edges(rng, n, link_chance):
    """Join each vertex to an earlier one with the given chance, then shuffle the labels."""
    labels = list(range(n))
    rng.shuffle(labels)
    edges = []
    for i in range(1, n):
        if rng.random() < link_chance:
            pair = [labels[i], labels[rng.randrange(i)]]
            rng.shuffle(pair)
            edges.append(tuple(pair))
    rng.shuffle(edges)
    return edges


def random_binary_tree(rng, size):
    """Return a random root plus the same tree as weights and edges."""
    weights = [rng.randint(-5, 9) for _ in range(size)]
    nodes = [TreeNode(w) for w in weights]
    free = [(0, "left"), (0, "right")]
    edges = []
    for i in range(1, size):
        above, side = free.pop(rng.randrange(len(free)))
        setattr(nodes[above], side, nodes[i])
        edges.append((above, i))
        free += [(i, "left"), (i, "right")]
    return nodes[0], weights, edges


class TreeAsEdges(unittest.TestCase):
    def check(self, weights, edges, expected):
        for function in EDGE_LIST_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(weights, edges), expected)

    def test_source_example(self):
        self.check([3, 2, 5, 4], PATH4, 8)
        self.assertEqual(max_weight_tree_vertices([3, 2, 5, 4], PATH4), (8, [0, 2]))

    def test_two_skipped_in_a_row(self):
        self.check([5, 1, 1, 5], PATH4, 10)

    def test_star_where_greedy_fails(self):
        self.check([10, 4, 4, 4], [(0, 1), (0, 2), (0, 3)], 12)

    def test_star_where_the_center_wins(self):
        self.check([13, 4, 4, 4], [(0, 1), (0, 2), (0, 3)], 13)

    def test_negative_node_between_good_ones(self):
        self.check([4, -7, 6], [(0, 1), (1, 2)], 10)

    def test_all_negative_gives_the_empty_choice(self):
        self.check([-3, -1], [(0, 1)], 0)
        self.assertEqual(max_weight_tree_vertices([-3, -1], [(0, 1)]), (0, []))

    def test_smallest_inputs(self):
        self.check([], [], 0)
        self.check([7], [], 7)
        self.check([-7], [], 0)
        self.check([0], [], 0)

    def test_separate_trees_add_up(self):
        self.check([2, 9, 5, 6, -4], [(0, 1), (2, 3)], 15)

    def test_no_edges_takes_every_positive_weight(self):
        self.check([1, -2, 3, 0], [], 4)

    def test_edge_direction_and_labels_do_not_matter(self):
        self.check([5, 3, 4, 2], [(3, 2), (0, 3), (1, 3)], 12)

    def test_large_weights(self):
        self.check([BIG, -BIG, BIG], [(0, 1), (1, 2)], 2 * BIG)

    def test_inputs_are_not_changed(self):
        weights, edges = [3, 2, 5, 4], list(PATH4)
        max_weight_tree(weights, edges)
        max_weight_graph(weights, edges)
        self.assertEqual((weights, edges), ([3, 2, 5, 4], PATH4))


class ChosenVertices(unittest.TestCase):
    def test_tie_leaves_the_upper_node_out(self):
        self.assertEqual(max_weight_tree_vertices([5, 5], [(0, 1)]), (5, [1]))
        self.assertEqual(max_weight_tree_vertices([8, 4, 4], [(0, 1), (0, 2)]), (8, [1, 2]))

    def test_zero_weight_is_never_picked(self):
        self.assertEqual(max_weight_tree_vertices([0, 3, 0], [(0, 1)]), (3, [1]))

    def test_random_choices_are_legal_and_reach_the_total(self):
        rng = random.Random(51)
        for _ in range(500):
            n = rng.randint(1, 10)
            weights = [rng.randint(-4, 8) for _ in range(n)]
            edges = random_forest_edges(rng, n, 0.85)
            total, chosen = max_weight_tree_vertices(weights, edges)
            self.assertEqual(total, brute(weights, edges))
            self.assertEqual(chosen, sorted(set(chosen)))
            self.assertEqual(sum(weights[v] for v in chosen), total)
            self.assertFalse(any(u in chosen and v in chosen for u, v in edges))
            self.assertTrue(all(weights[v] > 0 for v in chosen))


class BinaryTree(unittest.TestCase):
    def check(self, spec, expected):
        for function in BINARY_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(tree(spec)), expected)

    def test_examples(self):
        self.check((4, (1, 6, 5), (2, None, 3)), 18)
        self.check((9, 2, 3), 9)
        self.check((5, (1, (1, 5, None), None), None), 10)
        self.check((-2, -1, None), 0)

    def test_smallest_inputs(self):
        self.check(None, 0)
        self.check(7, 7)
        self.check(-7, 0)

    def test_random_trees_match_brute_force(self):
        rng = random.Random(337)
        for _ in range(500):
            root, weights, edges = random_binary_tree(rng, rng.randint(1, 10))
            expected = brute(weights, edges)
            for function in BINARY_FUNCTIONS:
                self.assertEqual(function(root), expected)


class GeneralGraph(unittest.TestCase):
    def test_triangle(self):
        self.assertEqual(max_weight_graph([2, 3, 4], [(0, 1), (1, 2), (0, 2)]), 4)

    def test_cycle_of_five(self):
        ring = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0)]
        self.assertEqual(max_weight_graph([4, 5, 1, 6, 2], ring), 11)
        self.assertEqual(max_weight_graph([5, 1, 1, 1, 5], ring), 6)

    def test_random_graphs_match_brute_force(self):
        rng = random.Random(25)
        for _ in range(400):
            n = rng.randint(1, 9)
            weights = [rng.randint(-4, 9) for _ in range(n)]
            chance = rng.random()
            edges = [(u, v) if rng.random() < 0.5 else (v, u)
                     for u in range(n) for v in range(u + 1, n) if rng.random() < chance]
            self.assertEqual(max_weight_graph(weights, edges), brute(weights, edges))

    def test_tree_plus_one_edge_needs_only_two_tree_runs(self):
        # Follow-up 3: a weight of 0 bans one end of an edge that lies on the cycle.
        rng = random.Random(3)
        for _ in range(200):
            n = rng.randint(3, 9)
            weights = [rng.randint(-4, 9) for _ in range(n)]
            edges = [(i, i - 1) for i in range(1, n)]
            totals = []
            for banned in (0, n - 1):
                changed = list(weights)
                changed[banned] = 0
                totals.append(max_weight_tree(changed, edges))
            self.assertEqual(max(totals), max_weight_graph(weights, edges + [(n - 1, 0)]))

    def test_practice_limit_with_many_states(self):
        # Vertex i is joined to vertex i + 12, so the first 12 decisions give 2^12 states.
        weights = [i + 1 for i in range(25)]
        edges = [(i, i + 12) for i in range(12)]
        self.assertEqual(max_weight_graph(weights, edges), sum(range(13, 26)))

    def test_long_edgeless_graph(self):
        self.assertEqual(max_weight_graph([1] * 3000, []), 3000)


class BadInput(unittest.TestCase):
    def test_bad_labels(self):
        for edge in ((-1, 0), (0, -1), (0, 2), (2, 0)):
            for function in EDGE_LIST_FUNCTIONS:
                with self.subTest(edge=edge, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([1, 2], [edge])

    def test_self_loop_and_repeated_edge(self):
        for edges in ([(1, 1)], [(0, 1), (0, 1)], [(0, 1), (1, 0)]):
            for function in EDGE_LIST_FUNCTIONS:
                with self.subTest(edges=edges, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([1, 2], edges)

    def test_tree_version_refuses_a_cycle(self):
        with self.assertRaises(ValueError):
            max_weight_tree([1, 2, 3], [(0, 1), (1, 2), (2, 0)])
        # Four vertices and three edges look like a tree, but one part is a cycle.
        with self.assertRaises(ValueError):
            max_weight_tree([1, 2, 3, 4], [(0, 1), (1, 2), (2, 0)])


class TextInput(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_text("4 3\n3 2 5 4\n0 1\n1 2\n2 3\n"), 8)

    def test_graph_with_a_cycle(self):
        self.assertEqual(solve_text("3 3\n2 3 4\n0 1\n1 2\n0 2\n"), 4)

    def test_cycle_with_fewer_edges_than_vertices(self):
        # Four vertices and three edges could be a tree, but three vertices form a triangle.
        self.assertEqual(solve_text("4 3\n2 3 4 5\n0 1\n1 2\n0 2\n"), 9)
        self.assertEqual(solve_text("6 4\n1 1 1 1 1 -1\n0 1\n1 2\n2 3\n3 0\n"), 3)

    def test_empty_graph(self):
        self.assertEqual(solve_text("0 0\n"), 0)

    def test_large_tree(self):
        # A path of 40,000 vertices with weights 1, 2, 1, 2, and so on.
        n = 40_000
        lines = [f"{n} {n - 1}", " ".join("12"[i % 2] for i in range(n))]
        lines += [f"{i} {i + 1}" for i in range(n - 1)]
        self.assertEqual(solve_text("\n".join(lines)), n)

    def test_bad_text(self):
        bad = ["", "3", "2 1\n1 2\n0", "2 0\n1", "1 0\n1 1", "-1 0", "1 -1\n5", "2 -1",
               "1 0\nx", "1 0\n\u0665", "1 0\n1_0", "1 0\n+5", "1 0\n1.5", "2 1\n1 2\n0 2"]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


class DeepInput(unittest.TestCase):
    def test_deep_path_as_edges(self):
        n = 50_001
        self.assertEqual(max_weight_tree([1] * n, [(i, i + 1) for i in range(n - 1)]), 25_001)

    def test_deep_binary_tree(self):
        root = node = TreeNode(1)
        for level in range(50_000):
            child = TreeNode(1)
            if level % 3:
                node.left = child
            else:
                node.right = child
            node = child
        self.assertEqual(max_weight_binary_tree(root), 25_001)


if __name__ == "__main__":
    unittest.main()
