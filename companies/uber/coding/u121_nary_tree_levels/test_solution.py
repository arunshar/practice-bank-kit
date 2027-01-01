"""Tests for u121. They import only public names from the module `solution`."""
import random
import unittest

from solution import Node, build_tree, level_order, level_order_nodes, serialize_tree

SOURCE_LIST = [1, -1, 3, 2, 4, -1, 5, 6]
CASES = [  # (list, levels); the first one comes from the source
    (SOURCE_LIST, [[1], [3, 2, 4], [5, 6]]),
    ([1, -1, 3, 2, 4, -1, -1, -1, 5, 6], [[1], [3, 2, 4], [5, 6]]),
    ([7], [[7]]),
    ([], []),
    ([1, -1, 2, 3, -1, 4, -1, 5, -1, 6], [[1], [2, 3], [4, 5], [6]]),
    ([0, -1, 0, 0, -1, -1, 0], [[0], [0, 0], [0]]),
]
BAD_LISTS = [
    [-1], [-1, 1], [1, 2], [1, 2, -1, 3], [1, -1, -1], [1, -1, 2, -1, -1],
    [1, -1, 2, -1, -1, 3], [1, -1, -2], [-2], [1, -1, 2.0], ["1"], [None], [True],
    [1, -1, False], [1, -1.0, 2],
]


def brute_levels(values):
    """Split the list into groups and look up the owner of each group by its position.

    Return None when the list does not describe a tree."""
    if not values:
        return []
    if values[0] == -1 or (len(values) > 1 and values[1] != -1):
        return None
    text = " ".join("|" if v == -1 else str(v) for v in values[2:])
    groups = [[int(v) for v in part.split()] for part in text.split("|")] if len(values) > 1 else []
    nodes = [(values[0], 0)]  # (value, depth) in list order
    for k, group in enumerate(groups):
        if k >= len(nodes):
            return None
        nodes += [(v, nodes[k][1] + 1) for v in group]
    return [[v for v, d in nodes if d == depth] for depth in range(nodes[-1][1] + 1)]


def random_tree(rng, size):
    """Return (Node objects, parent of each node). Node 0 is the root and values repeat."""
    nodes = [Node(rng.randint(0, 3)) for _ in range(size)]
    parents = [None] + [rng.randrange(i) for i in range(1, size)]
    for i in range(1, size):
        nodes[parents[i]].children.append(nodes[i])
    return nodes, parents


def brute_node_levels(nodes, parents):
    """Walk up from every node to find its depth and its path of child positions."""
    rows = {}
    for i, node in enumerate(nodes):
        path, at = [], i
        while parents[at] is not None:
            siblings = nodes[parents[at]].children
            path.append([s is nodes[at] for s in siblings].index(True))
            at = parents[at]
        rows.setdefault(len(path), []).append((path[::-1], node.val))
    return [[v for _, v in sorted(rows[d], key=lambda row: row[0])] for d in sorted(rows)]


def as_tuple(node):
    return None if node is None else (node.val, tuple(as_tuple(c) for c in node.children))


class TestLevelOrder(unittest.TestCase):
    def test_examples(self):
        for values, want in CASES:
            with self.subTest(values=values):
                self.assertEqual(level_order(values), want)

    def test_empty_groups_at_the_end_are_optional(self):
        for extra in range(5):
            values = [1, -1, 2, 3, 4] + [-1] * extra
            if extra <= 3:
                self.assertEqual(level_order(values), [[1], [2, 3, 4]])
            else:
                with self.assertRaises(ValueError):
                    level_order(values)
        self.assertEqual(level_order([1, -1]), [[1]])

    def test_empty_groups_inside_a_level_keep_the_owners(self):
        # The group of 2 is empty, 4 is a child of 3, and 5 is a child of 4.
        values = [1, -1, 2, 3, -1, -1, 4, -1, 5]
        self.assertEqual(level_order(values), [[1], [2, 3], [4], [5]])
        self.assertEqual(level_order(tuple(values)), [[1], [2, 3], [4], [5]])

    def test_only_the_last_of_many_nodes_has_a_child(self):
        n = 1000
        values = [0, -1] + [0] * n + [-1] * n + [5]
        want = [[0], [0] * n, [5]]
        self.assertEqual(level_order(values), want)
        self.assertEqual(level_order(values + [-1]), want)
        self.assertEqual(level_order_nodes(build_tree(values)), want)
        with self.assertRaises(ValueError):
            level_order(values + [-1, -1])

    def test_bad_lists(self):
        for values in BAD_LISTS:
            with self.subTest(values=values), self.assertRaises(ValueError):
                level_order(values)

    def test_input_is_unchanged(self):
        values = list(SOURCE_LIST)
        level_order(values)[0].append(9)
        self.assertEqual(values, SOURCE_LIST)

    def test_long_chain_and_wide_root(self):
        n = 50_000
        chain = [0]
        for v in range(1, n):
            chain += [-1, v]
        self.assertEqual(level_order(chain), [[v] for v in range(n)])
        self.assertEqual(level_order([0, -1] + list(range(n))), [[0], list(range(n))])

    def test_random_lists_against_brute_force(self):
        rng = random.Random(121)
        good = 0
        for _ in range(4000):
            values = [1, -1][:rng.randint(0, 2)]
            if len(values) == 2:
                values += [rng.choice((-1, -1, 0, 1, 2)) for _ in range(rng.randint(0, 9))]
            want = brute_levels(values)
            with self.subTest(values=values):
                if want is None:
                    with self.assertRaises(ValueError):
                        level_order(values)
                else:
                    good += 1
                    self.assertEqual(level_order(values), want)
        self.assertGreater(good, 1000)


class TestNodes(unittest.TestCase):
    def test_source_tree(self):
        root = Node(1, [Node(3, [Node(5), Node(6)]), Node(2), Node(4)])
        self.assertEqual(level_order_nodes(root), [[1], [3, 2, 4], [5, 6]])
        self.assertEqual(serialize_tree(root), SOURCE_LIST)

    def test_one_node_and_no_node(self):
        self.assertEqual(level_order_nodes(Node(7)), [[7]])
        self.assertEqual(serialize_tree(Node(7)), [7])
        self.assertEqual(level_order_nodes(None), [])
        self.assertEqual(serialize_tree(None), [])

    def test_children_in_the_middle_only(self):
        root = Node(1, [Node(3), Node(2, [Node(5)]), Node(4)])
        self.assertEqual(level_order_nodes(root), [[1], [3, 2, 4], [5]])
        self.assertEqual(serialize_tree(root), [1, -1, 3, 2, 4, -1, -1, 5])

    def test_serialize_rejects_bad_values(self):
        for bad in (-1, -5, 1.0, "1", None, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    serialize_tree(Node(bad))
                with self.assertRaises(ValueError):
                    serialize_tree(Node(1, [Node(bad)]))

    def test_random_trees(self):
        rng = random.Random(1210)
        for _ in range(300):
            nodes, parents = random_tree(rng, rng.randint(1, 12))
            want = brute_node_levels(nodes, parents)
            self.assertEqual(level_order_nodes(nodes[0]), want)
            values = serialize_tree(nodes[0])
            self.assertEqual(brute_levels(values), want)
            self.assertNotEqual(values[-1], -1)
            self.assertEqual(sum(v != -1 for v in values), len(nodes))

    def test_deep_chain(self):
        n = 50_000
        nodes = [Node(v) for v in range(n)]
        for above, below in zip(nodes, nodes[1:]):
            above.children.append(below)
        self.assertEqual(level_order_nodes(nodes[0]), [[v] for v in range(n)])
        self.assertEqual(len(serialize_tree(nodes[0])), 2 * n - 1)
        for node in nodes:
            node.children.clear()


class TestBuildTree(unittest.TestCase):
    def test_examples(self):
        leaf = lambda v: (v, ())
        self.assertIsNone(build_tree([]))
        self.assertEqual(as_tuple(build_tree([7])), leaf(7))
        self.assertEqual(as_tuple(build_tree(SOURCE_LIST)),
                         (1, ((3, (leaf(5), leaf(6))), leaf(2), leaf(4))))
        self.assertEqual(as_tuple(build_tree([1, -1, 3, 2, 4, -1, -1, 5])),
                         (1, (leaf(3), (2, (leaf(5),)), leaf(4))))

    def test_bad_lists(self):
        for values in BAD_LISTS:
            with self.subTest(values=values), self.assertRaises(ValueError):
                build_tree(values)

    def test_random_trees(self):
        rng = random.Random(1211)
        for _ in range(300):
            nodes, _ = random_tree(rng, rng.randint(1, 12))
            values, order = [nodes[0].val], [nodes[0]]
            for node in order:
                values += [-1] + [child.val for child in node.children]
                order += node.children
            # Here every node has its group, so the list ends with all its empty groups.
            self.assertEqual(as_tuple(build_tree(values)), as_tuple(nodes[0]))


if __name__ == "__main__":
    unittest.main()
