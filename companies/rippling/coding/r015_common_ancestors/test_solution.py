"""Tests for r015: common ancestors of two nodes in a directed acyclic graph."""

import random
import unittest

from solution import (
    common_ancestors,
    common_ancestors_for_queries,
    common_ancestors_of_group,
    common_ancestors_text,
    lowest_common_ancestors,
    nearest_common_ancestor_in_forest,
)

SOURCE_EDGES = [[0, 2], [1, 2], [0, 3], [1, 3], [2, 4], [3, 5]]
MY_EDGES = [[0, 1], [1, 2], [1, 3], [2, 4], [3, 4], [2, 5]]
MY_ANSWERS = {
    (4, 5): [0, 1, 2],
    (2, 4): [0, 1],
    (3, 5): [0, 1],
    (4, 4): [0, 1, 2, 3],
    (0, 4): [],
    (4, 6): [],
}
FOREST = [None, 0, 0, 1, 1, 3, None, 6]


def reach_table(n, edges):
    """Brute force: reach[x][y] is True when a path of one or more edges joins x to y."""
    reach = [[False] * n for _ in range(n)]
    for parent, child in edges:
        reach[parent][child] = True
    for middle in range(n):
        for x in range(n):
            for y in range(n):
                if reach[x][middle] and reach[middle][y]:
                    reach[x][y] = True
    return reach


def random_dag(rng):
    n = rng.randint(1, 9)
    labels = list(range(n))
    rng.shuffle(labels)
    chance = rng.choice([0.1, 0.25, 0.5, 0.9])
    edges = [
        [labels[i], labels[j]]
        for i in range(n)
        for j in range(i + 1, n)
        if rng.random() < chance
    ]
    if edges and rng.random() < 0.3:
        edges.append(list(rng.choice(edges)))  # a repeated edge
    rng.shuffle(edges)
    return n, edges


class CommonAncestorsTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(common_ancestors(6, SOURCE_EDGES, 4, 5), [0, 1])

    def test_my_example_in_both_orders(self):
        for (a, b), expected in MY_ANSWERS.items():
            with self.subTest(a=a, b=b):
                self.assertEqual(common_ancestors(7, MY_EDGES, a, b), expected)
                self.assertEqual(common_ancestors(7, MY_EDGES, b, a), expected)

    def test_query_node_above_the_other_is_left_out(self):
        self.assertEqual(common_ancestors(3, [[0, 1], [1, 2]], 1, 2), [0])
        self.assertEqual(common_ancestors(2, [[0, 1]], 0, 1), [])

    def test_shared_child_is_not_an_ancestor(self):
        self.assertEqual(common_ancestors(3, [[0, 2], [1, 2]], 0, 1), [])

    def test_no_edges_and_one_node(self):
        self.assertEqual(common_ancestors(2, [], 0, 1), [])
        self.assertEqual(common_ancestors(1, [], 0, 0), [])

    def test_labels_need_not_follow_the_edges(self):
        self.assertEqual(common_ancestors(5, [[4, 3], [3, 0], [3, 1], [2, 0], [2, 1]], 0, 1), [2, 3, 4])

    def test_repeated_edge(self):
        self.assertEqual(common_ancestors(3, [[0, 1], [0, 1], [0, 2]], 1, 2), [0])

    def test_query_node_above_the_other_by_two_routes(self):
        # Node 1 is a direct parent of 3 and also lies above it through 2.
        edges = [[0, 1], [1, 2], [2, 3], [1, 3], [4, 3]]
        self.assertEqual(common_ancestors(5, edges, 1, 3), [0])
        self.assertEqual(common_ancestors(5, edges, 2, 3), [0, 1])
        self.assertEqual(lowest_common_ancestors(5, edges, 3, 3), [2, 4])
        self.assertEqual(common_ancestors_of_group(5, edges, [3, 2, 1, 3]), [0])

    def test_input_is_not_changed(self):
        edges = [[0, 1], [0, 2]]
        common_ancestors(3, edges, 1, 2)
        self.assertEqual(edges, [[0, 1], [0, 2]])

    def test_invalid_labels(self):
        for bad in (-1, 3, True, 1.0, "1", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    common_ancestors(3, [[0, 1]], bad, 1)
                with self.assertRaises(ValueError):
                    common_ancestors(3, [[0, 1]], 1, bad)
                with self.assertRaises(ValueError):
                    common_ancestors(3, [[bad, 1]], 0, 1)
                with self.assertRaises(ValueError):
                    common_ancestors(3, [[0, bad]], 0, 1)

    def test_invalid_n_and_edges(self):
        for n in (0, -2, True, 2.0, "2"):
            with self.subTest(n=n), self.assertRaises(ValueError):
                common_ancestors(n, [], 0, 0)
        for edge in ([0], [0, 1, 2], "01", 5, None):
            with self.subTest(edge=edge), self.assertRaises(ValueError):
                common_ancestors(3, [edge], 0, 1)

        with self.assertRaises(ValueError):
            common_ancestors_for_queries(0, [], [])  # no label is used, so n itself must fail

    def test_cycles(self):
        for edges in ([[1, 1]], [[0, 1], [1, 0]], [[2, 3], [3, 4], [4, 2]]):
            with self.subTest(edges=edges), self.assertRaises(ValueError):
                common_ancestors(5, edges, 0, 1)

    def test_long_chain_at_the_size_limit(self):
        n = 200_000
        edges = [[i, i + 1] for i in range(n - 1)]
        self.assertEqual(common_ancestors(n, edges, n - 1, n - 2), list(range(n - 2)))

    def test_many_paths_to_one_node(self):
        # Each layer has two nodes, and each node points at both nodes of the next layer.
        layers = 60
        edges = [
            [2 * layer + i, 2 * layer + 2 + j]
            for layer in range(layers - 1)
            for i in range(2)
            for j in range(2)
        ]
        n = 2 * layers
        self.assertEqual(common_ancestors(n, edges, n - 2, n - 1), list(range(n - 2)))

    def test_random_against_brute_force(self):
        rng = random.Random(15)
        for _ in range(400):
            n, edges = random_dag(rng)
            reach = reach_table(n, edges)
            queries = [[a, b] for a in range(n) for b in range(n)]
            expected = [[x for x in range(n) if reach[x][a] and reach[x][b]] for a, b in queries]
            self.assertEqual(common_ancestors_for_queries(n, edges, queries), expected)
            for (a, b), common in zip(queries, expected):
                self.assertEqual(common_ancestors(n, edges, a, b), common)
                lowest = [x for x in common if not any(reach[x][y] for y in common)]
                self.assertEqual(lowest_common_ancestors(n, edges, a, b), lowest)
            group = [rng.randrange(n) for _ in range(rng.randint(1, 4))]
            self.assertEqual(
                common_ancestors_of_group(n, edges, group),
                [x for x in range(n) if all(reach[x][y] for y in group)],
            )


class TextTest(unittest.TestCase):
    def test_source_example(self):
        text = "6 6\n0 2\n1 2\n0 3\n1 3\n2 4\n3 5\n4 5\n"
        self.assertEqual(common_ancestors_text(text), "0 1")

    def test_empty_answer_and_no_edges(self):
        self.assertEqual(common_ancestors_text("2 0\n0 1\n"), "")

    def test_last_pair_is_not_an_edge(self):
        # Reading "1 2" as an edge would make node 0 a common ancestor.
        self.assertEqual(common_ancestors_text("3 1\n0 1\n1 2"), "")

    def test_spacing_leading_zeros_and_equal_query_nodes(self):
        self.assertEqual(common_ancestors_text(" 3\t2 0 1\r\n01 002\n\n2 2 "), "0 1")

    def test_two_digit_labels_sort_as_numbers(self):
        self.assertEqual(common_ancestors_text("12 4\n10 0\n10 1\n9 0\n9 1\n0 1"), "9 10")

    def test_bad_text(self):
        bad_texts = (
            "", "3", "3 1", "3 1\n0 1", "3 1\n0 1\n1", "3 1\n0 1\n1 2\n0", "3 1\n0 1\n0 2\n1 2",
            "3 1\n0 1\n-1 2", "3 1\n0 x\n1 2", "3 1\n0 1\n1 3", "3 1\n0 1\n1 \u0662", "3 1\n0 1\n1 \u00b2",
            "0 0\n0 0", "2 1\n1 1\n0 1", "3 1.0\n0 1\n1 2", "3 +1\n0 1\n1 2",
        )
        for text in bad_texts:
            with self.subTest(text=text), self.assertRaises(ValueError):
                common_ancestors_text(text)


class LowestTest(unittest.TestCase):
    def test_source_graph_has_two(self):
        self.assertEqual(lowest_common_ancestors(6, SOURCE_EDGES, 4, 5), [0, 1])

    def test_my_example(self):
        expected = {(4, 5): [2], (2, 4): [1], (3, 5): [1], (4, 4): [2, 3], (0, 4): [], (4, 6): []}
        for (a, b), answer in expected.items():
            with self.subTest(a=a, b=b):
                self.assertEqual(lowest_common_ancestors(7, MY_EDGES, a, b), answer)

    def test_short_edge_does_not_make_a_node_lowest(self):
        # Node 0 is a direct parent of both, but it also lies above node 1.
        edges = [[0, 1], [1, 2], [1, 3], [0, 2], [0, 3]]
        self.assertEqual(lowest_common_ancestors(4, edges, 2, 3), [1])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            lowest_common_ancestors(3, [], -1, 0)
        with self.assertRaises(ValueError):
            lowest_common_ancestors(3, [], 0, 3)


class ForestTest(unittest.TestCase):
    def test_examples(self):
        expected = {
            (5, 4): 1, (3, 4): 1, (5, 2): 0, (3, 5): 1, (4, 4): 1,
            (1, 5): 0, (0, 5): None, (0, 0): None, (7, 5): None, (0, 6): None,
        }
        for (a, b), answer in expected.items():
            with self.subTest(a=a, b=b):
                self.assertEqual(nearest_common_ancestor_in_forest(FOREST, a, b), answer)
                self.assertEqual(nearest_common_ancestor_in_forest(FOREST, b, a), answer)

    def test_invalid(self):
        for parents, a, b in (
            ([], 0, 0), ([None, 0], -1, 0), ([None, 0], 0, 2), ([None, 0], True, 0),
            ([None, -1], 0, 0), ([None, 2], 0, 0), ([None, True], 0, 0),
            ([0], 0, 0), ([1, 0, None], 2, 0), ([1, 0, None], 0, 1),
        ):
            with self.subTest(parents=parents, a=a, b=b), self.assertRaises(ValueError):
                nearest_common_ancestor_in_forest(parents, a, b)

    def test_cycle_elsewhere_and_neighbors_of_the_root(self):
        parents = [None, 0, 1, 4, 3]  # nodes 3 and 4 form a cycle that 0, 1 and 2 never meet
        self.assertEqual(nearest_common_ancestor_in_forest(parents, 2, 2), 1)
        self.assertEqual(nearest_common_ancestor_in_forest(parents, 1, 2), 0)
        self.assertIsNone(nearest_common_ancestor_in_forest(parents, 0, 2))
        with self.assertRaises(ValueError):
            nearest_common_ancestor_in_forest(parents, 2, 3)

    def test_long_chain(self):
        n = 200_000
        parents = [None] + list(range(n - 1))
        self.assertEqual(nearest_common_ancestor_in_forest(parents, n - 1, n - 2), n - 3)
        self.assertIsNone(nearest_common_ancestor_in_forest(parents, n - 1, 0))

    def test_random_against_brute_force(self):
        rng = random.Random(1015)
        for _ in range(300):
            n = rng.randint(1, 9)
            labels = list(range(n))
            rng.shuffle(labels)
            parents = [None] * n
            for i in range(1, n):
                if rng.random() < 0.85:
                    parents[labels[i]] = labels[rng.randrange(i)]
            lines = []
            for node in range(n):
                line = []
                while parents[node] is not None:
                    node = parents[node]
                    line.append(node)
                lines.append(line)
            for a in range(n):
                for b in range(n):
                    expected = next((x for x in lines[a] if x in lines[b]), None)
                    self.assertEqual(nearest_common_ancestor_in_forest(parents, a, b), expected)


class GroupTest(unittest.TestCase):
    def test_my_example(self):
        self.assertEqual(common_ancestors_of_group(7, MY_EDGES, [3, 4, 5]), [0, 1])
        self.assertEqual(common_ancestors_of_group(7, MY_EDGES, [4]), [0, 1, 2, 3])
        self.assertEqual(common_ancestors_of_group(7, MY_EDGES, [5, 5]), [0, 1, 2])
        self.assertEqual(common_ancestors_of_group(7, MY_EDGES, [4, 5, 6]), [])

    def test_invalid(self):
        # Node 2 is isolated, so the answer is already empty before the bad label is used.
        for nodes in ([], [-1], [0, 3], [2, 1, 3], [True]):
            with self.subTest(nodes=nodes), self.assertRaises(ValueError):
                common_ancestors_of_group(3, [[0, 1]], nodes)


class ManyQueriesTest(unittest.TestCase):
    def test_my_example(self):
        queries = [list(pair) for pair in MY_ANSWERS]
        self.assertEqual(common_ancestors_for_queries(7, MY_EDGES, queries), list(MY_ANSWERS.values()))

    def test_no_queries(self):
        self.assertEqual(common_ancestors_for_queries(3, [[0, 1]], []), [])

    def test_invalid(self):
        for query in ([0], [0, 1, 2], [0, -1], [3, 0], 7):
            with self.subTest(query=query), self.assertRaises(ValueError):
                common_ancestors_for_queries(3, [[0, 1]], [query])
        with self.assertRaises(ValueError):
            common_ancestors_for_queries(2, [[0, 1], [1, 0]], [])

    def test_several_thousand_queries(self):
        n = 1_000
        edges = [[i, i + 1] for i in range(n - 1)]
        queries = [[i % n, (7 * i) % n] for i in range(3_000)]
        answers = common_ancestors_for_queries(n, edges, queries)
        self.assertEqual(answers, [list(range(min(a, b))) for a, b in queries])


if __name__ == "__main__":
    unittest.main()
