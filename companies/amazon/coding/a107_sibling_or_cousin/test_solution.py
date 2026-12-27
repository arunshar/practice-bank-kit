import random
import unittest

from solution import (
    TreeNode,
    classify_first_cousins,
    classify_from_parents,
    classify_many,
    classify_nodes,
    cousin_degree,
)

# The example tree from question.md. Index 0 is unused, and node 1 is the root.
EXAMPLE = {1: [2, 3, 4], 2: [5, 6], 3: [7], 5: [8], 6: [9], 7: [10]}
# (first, second, relation, first-cousin relation, degree)
EXAMPLE_ROWS = [
    (5, 6, "sibling", "sibling", 0),
    (6, 7, "cousin", "cousin", 1),
    (8, 9, "cousin", "cousin", 1),
    (8, 10, "cousin", "other", 2),
    (3, 5, "other", "other", None),
    (2, 5, "other", "other", None),
    (1, 10, "other", "other", None),
    (5, 5, "other", "other", None),
    (1, 1, "other", "other", None),
]


def link(children, count, value_of=lambda label: label):
    """Build nodes 0 to count - 1 from a map of labels to child labels."""
    nodes = [TreeNode(value_of(label)) for label in range(count)]
    for label, below in children.items():
        nodes[label].children = [nodes[child] for child in below]
    return nodes


def link_parents(parents, value_of=lambda label: label):
    children = {}
    for label, parent in enumerate(parents):
        if parent is not None:
            children.setdefault(parent, []).append(label)
    return link(children, len(parents), value_of)


def brute(parents, a, b):
    """Return (relation, degree) by comparing the full paths from the root."""
    def path(label):
        above = [] if parents[label] is None else path(parents[label])
        return above + [label]

    pa, pb = path(a), path(b)
    if a == b or len(pa) != len(pb):
        return "other", None
    shared = sum(x == y for x, y in zip(pa, pb))
    degree = len(pa) - shared - 1
    return ("sibling" if degree == 0 else "cousin"), degree


class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.nodes = link(EXAMPLE, 11)
        self.root = self.nodes[1]

    def test_classify_nodes(self):
        for a, b, expected, _, _ in EXAMPLE_ROWS:
            with self.subTest(a=a, b=b):
                n = self.nodes
                self.assertEqual(classify_nodes(self.root, n[a], n[b]), expected)
                self.assertEqual(classify_nodes(self.root, n[b], n[a]), expected)

    def test_first_cousins_and_degree(self):
        for a, b, _, strict, degree in EXAMPLE_ROWS:
            with self.subTest(a=a, b=b):
                n = self.nodes
                self.assertEqual(classify_first_cousins(self.root, n[a], n[b]), strict)
                self.assertEqual(cousin_degree(self.root, n[a], n[b]), degree)

    def test_from_parents(self):
        # The same tree with every label reduced by one.
        parents = [None, 0, 0, 0, 1, 1, 2, 4, 5, 6]
        for a, b, expected, _, _ in EXAMPLE_ROWS:
            with self.subTest(a=a, b=b):
                self.assertEqual(classify_from_parents(parents, a - 1, b - 1), expected)

    def test_many(self):
        pairs = [(self.nodes[a], self.nodes[b]) for a, b, *_ in EXAMPLE_ROWS]
        self.assertEqual(classify_many(self.root, pairs), [r[2] for r in EXAMPLE_ROWS])
        self.assertEqual(classify_many(self.root, []), [])


class EdgeTests(unittest.TestCase):
    def test_single_node(self):
        root = TreeNode("only")
        self.assertEqual(classify_nodes(root, root, root), "other")
        self.assertIsNone(cousin_degree(root, root, root))
        self.assertEqual(classify_from_parents([None], 0, 0), "other")

    def test_repeated_values_are_different_nodes(self):
        nodes = link({0: [1, 2], 1: [3], 2: [4]}, 5, value_of=lambda _: "x")
        self.assertEqual(classify_nodes(nodes[0], nodes[1], nodes[2]), "sibling")
        self.assertEqual(classify_nodes(nodes[0], nodes[3], nodes[4]), "cousin")
        self.assertEqual(cousin_degree(nodes[0], nodes[3], nodes[4]), 1)
        self.assertEqual(classify_many(nodes[0], [(nodes[3], nodes[4])]), ["cousin"])

    def test_siblings_that_are_not_adjacent(self):
        nodes = link({0: [1, 2, 3, 4]}, 5)
        self.assertEqual(classify_nodes(nodes[0], nodes[1], nodes[4]), "sibling")

    def test_missing_nodes(self):
        nodes = link({0: [1, 2]}, 3)
        twin = TreeNode(1)  # It has a value from the tree but is another object.
        for call in (classify_nodes, classify_first_cousins, cousin_degree):
            for pair in ((twin, nodes[2]), (nodes[2], twin), (twin, twin)):
                with self.subTest(call=call.__name__), self.assertRaises(ValueError):
                    call(nodes[0], *pair)
        for pair in ((twin, nodes[2]), (nodes[2], twin)):
            with self.assertRaises(ValueError):
                classify_many(nodes[0], [pair])

    def test_node_above_the_given_root_is_missing(self):
        nodes = link({0: [1, 2], 1: [3]}, 4)
        with self.assertRaises(ValueError):
            classify_nodes(nodes[1], nodes[3], nodes[2])

    def test_none_and_wrong_types(self):
        root = TreeNode(0)
        for call in (classify_nodes, classify_first_cousins, cousin_degree):
            for args in ((None, root, root), (root, None, root), (root, root, 0)):
                with self.subTest(call=call.__name__), self.assertRaises(ValueError):
                    call(*args)
        with self.assertRaises(ValueError):
            classify_many(None, [])
        with self.assertRaises(ValueError):
            classify_many(root, [(root, None)])

    def test_parent_list_labels(self):
        parents = [None, 0, 0]
        for bad in (-1, 3, True, 1.0, "1", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    classify_from_parents(parents, bad, 1)
                with self.assertRaises(ValueError):
                    classify_from_parents(parents, 1, bad)
        with self.assertRaises(ValueError):
            classify_from_parents([], 0, 0)

    def test_parent_list_shape(self):
        bad_lists = [
            [None, None],        # two roots
            [None, None, 0, 1],  # two trees
            [1, 0],              # a cycle
            [0, 0],              # a node that is its own parent
            [None, -1],          # -1 is not a root marker
            [None, 2],           # a parent outside the range
        ]
        for parents in bad_lists:
            with self.subTest(parents=parents), self.assertRaises(ValueError):
                classify_from_parents(parents, len(parents) - 2, len(parents) - 1)

    def test_full_length_chain_is_not_a_cycle(self):
        self.assertEqual(classify_from_parents([None, 0, 1, 2], 3, 2), "other")

    def test_deep_tree(self):
        # Two chains of 20,000 nodes hang from the root.
        size = 40_001
        parents = [None, 0, 0] + [label - 2 for label in range(3, size)]
        nodes = link_parents(parents)
        a, b = size - 1, size - 2
        self.assertEqual(classify_nodes(nodes[0], nodes[a], nodes[b]), "cousin")
        self.assertEqual(classify_nodes(nodes[0], nodes[a], nodes[b - 1]), "other")
        self.assertEqual(cousin_degree(nodes[0], nodes[a], nodes[b]), 19_999)
        self.assertEqual(classify_first_cousins(nodes[0], nodes[a], nodes[b]), "other")
        self.assertEqual(classify_from_parents(parents, a, b), "cousin")
        self.assertEqual(classify_many(nodes[0], [(nodes[a], nodes[b])]), ["cousin"])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(107)
        for _ in range(300):
            size = rng.randint(1, 14)
            reach = rng.randint(1, 14)
            parents = [None] + [rng.randint(max(0, i - reach), i - 1) for i in range(1, size)]
            nodes = link_parents(parents, value_of=lambda label: label % 3)
            pairs, expected = [], []
            for a in range(size):
                for b in range(size):
                    relation, degree = brute(parents, a, b)
                    pairs.append((nodes[a], nodes[b]))
                    expected.append(relation)
                    self.assertEqual(classify_nodes(nodes[0], nodes[a], nodes[b]), relation)
                    self.assertEqual(cousin_degree(nodes[0], nodes[a], nodes[b]), degree)
                    self.assertEqual(classify_from_parents(parents, a, b), relation)
                    strict = {0: "sibling", 1: "cousin"}.get(degree, "other")
                    self.assertEqual(
                        classify_first_cousins(nodes[0], nodes[a], nodes[b]), strict)
            self.assertEqual(classify_many(nodes[0], pairs), expected)


class AdversarialTests(unittest.TestCase):
    def test_uncle_and_nephew_are_other(self):
        nodes = link({0: [1, 2], 1: [3]}, 4)
        for a, b in ((2, 3), (3, 2)):
            self.assertEqual(classify_nodes(nodes[0], nodes[a], nodes[b]), "other")
            self.assertEqual(classify_from_parents([None, 0, 0, 1], a, b), "other")

    def test_falsy_values_and_root_that_is_not_label_zero(self):
        # The root is label 3, and every value is falsy.
        parents = [3, 0, 3, None, 2]
        nodes = link_parents(parents, value_of=lambda label: [None, 0, "", [], ()][label])
        for a, b, expected in ((0, 2, "sibling"), (1, 4, "cousin"), (3, 0, "other")):
            with self.subTest(a=a, b=b):
                self.assertEqual(classify_nodes(nodes[3], nodes[a], nodes[b]), expected)
                self.assertEqual(classify_from_parents(parents, a, b), expected)

    def test_cycle_that_does_not_contain_the_start(self):
        parents = [None, 2, 3, 2]  # 1 leads into the cycle 2, 3
        for pair in ((1, 0), (0, 1), (1, 1)):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                classify_from_parents(parents, *pair)
        # A cycle that is not above either node is not reported.
        self.assertEqual(classify_from_parents(parents, 0, 0), "other")

    def test_wide_tree(self):
        parents = [None] + [0] * 50_000 + [1, 50_000]
        nodes = link_parents(parents)
        self.assertEqual(classify_nodes(nodes[0], nodes[1], nodes[50_000]), "sibling")
        self.assertEqual(classify_nodes(nodes[0], nodes[-1], nodes[-2]), "cousin")


if __name__ == "__main__":
    unittest.main()
