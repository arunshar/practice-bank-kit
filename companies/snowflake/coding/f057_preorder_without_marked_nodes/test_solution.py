import random
import unittest

from solution import (
    iter_preorder_without,
    preorder_from_links,
    preorder_smallest_first,
    preorder_without,
    preorder_without_undirected,
    promoted_tree,
)

EDGES = [(1, 2), (1, 3), (1, 4), (2, 5), (2, 6), (4, 7), (6, 8)]


def brute_tree(edges, invalid, root):
    """Remove one invalid node at a time by splicing its children in place."""
    fake = object()  # a parent above the root, so the root can be removed too
    kids = {fake: [root], root: []}
    for p, c in edges:
        kids.setdefault(p, []).append(c)
        kids.setdefault(c, [])
    for bad in invalid:
        for siblings in kids.values():
            if bad in siblings:
                i = siblings.index(bad)
                siblings[i:i + 1] = kids[bad]
                break
        del kids[bad]
    return kids.pop(fake), kids


def brute_order(tops, kids, sort=False):
    out = []
    for v in sorted(tops) if sort else tops:
        out.append(v)
        out.extend(brute_order(kids[v], kids, sort))
    return out


def random_tree(rng, n):
    """Return (edges, root) with shuffled labels and shuffled edges."""
    labels = rng.sample(range(-50, 50), n)
    edges = [(labels[rng.randrange(i)], labels[i]) for i in range(1, n)]
    rng.shuffle(edges)
    return edges, labels[0]


def to_links(edges, n):
    first, nxt, parent, last = [-1] * n, [-1] * n, [-1] * n, [-1] * n
    for p, c in edges:
        parent[c] = p
        if last[p] == -1:
            first[p] = c
        else:
            nxt[last[p]] = c
        last[p] = c
    return first, nxt, parent


class BaseExamples(unittest.TestCase):
    def test_no_invalid(self):
        self.assertEqual(preorder_without(EDGES, []), [1, 2, 5, 6, 8, 3, 4, 7])

    def test_one_invalid(self):
        self.assertEqual(preorder_without(EDGES, [2]), [1, 5, 6, 8, 3, 4, 7])

    def test_two_invalid_in_a_row(self):
        self.assertEqual(preorder_without(EDGES, [2, 6]), [1, 5, 8, 3, 4, 7])

    def test_invalid_root(self):
        self.assertEqual(preorder_without(EDGES, [1]), [2, 5, 6, 8, 3, 4, 7])

    def test_single_node(self):
        self.assertEqual(preorder_without([], [], root=9), [9])
        self.assertEqual(preorder_without([], [9], root=9), [])


class BaseEdges(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(preorder_without([], []), [])

    def test_all_invalid(self):
        self.assertEqual(preorder_without(EDGES, range(1, 9)), [])

    def test_invalid_leaf_and_repeats(self):
        self.assertEqual(preorder_without(EDGES, [8, 8, 3]), [1, 2, 5, 6, 4, 7])

    def test_child_edge_before_parent_edge(self):
        self.assertEqual(preorder_without([(2, 3), (1, 2)], []), [1, 2, 3])

    def test_falsy_negative_and_string_labels(self):
        self.assertEqual(preorder_without([(0, -1), (-1, "")], [-1], root=0), [0, ""])
        self.assertEqual(preorder_without([(5, 0)], [5]), [0])

    def test_labels_that_cannot_be_compared(self):
        edges = [(0, "x"), (0, (1, 2)), ("x", -7), ((1, 2), "y")]
        self.assertEqual(preorder_without(edges, ["x", (1, 2)]), [0, -7, "y"])
        self.assertEqual(promoted_tree(edges, ["x"]),
                         ([0], {0: [-7, (1, 2)], -7: [], (1, 2): ["y"], "y": []}))
        self.assertEqual(preorder_without_undirected(edges, 0, [0]), ["x", -7, (1, 2), "y"])

    def test_wide_star_with_many_invalid_leaves(self):
        n = 100_000
        edges = [(0, i) for i in range(1, n)]
        self.assertEqual(preorder_without(edges, range(1, n - 1)), [0, n - 1])

    def test_given_root(self):
        self.assertEqual(preorder_without([(1, 2)], [], root=1), [1, 2])

    def test_arguments_unchanged_and_one_shot_inputs(self):
        edges, invalid = list(EDGES), [2]
        preorder_without(edges, invalid)
        self.assertEqual((edges, invalid), (EDGES, [2]))
        self.assertEqual(preorder_without(iter(EDGES), iter([2])), [1, 5, 6, 8, 3, 4, 7])

    def test_long_chain(self):
        n = 100_000
        edges = [(i, i + 1) for i in range(n - 1)]
        self.assertEqual(preorder_without(edges, range(0, n, 2)), list(range(1, n, 2)))
        tops, children = promoted_tree(edges, range(1, n - 1))
        self.assertEqual((tops, children), ([0], {0: [n - 1], n - 1: []}))
        self.assertEqual(preorder_smallest_first(edges, [0]), list(range(1, n)))
        self.assertEqual(preorder_without_undirected(edges, n - 1, []), list(range(n - 1, -1, -1)))


class BadInput(unittest.TestCase):
    CASES = {
        "repeated edge": ([(1, 2), (1, 2)], [], None),
        "two parents": ([(1, 2), (1, 3), (2, 4), (3, 4)], [], None),
        "self-loop": ([(1, 2), (2, 2)], [], None),
        "pure cycle": ([(1, 2), (2, 1)], [], None),
        "separate cycle": ([(1, 2), (3, 4), (4, 3)], [], None),
        "two roots": ([(1, 2), (3, 4)], [], None),
        "wrong root": ([(1, 2)], [], 2),
        "unknown root": ([(1, 2)], [], 7),
        "wrong root that is falsy": ([(1, 0)], [], 0),
        "unknown invalid": ([(1, 2)], [7], None),
        "negative invalid": ([(0, 1), (1, 2)], [-1], None),
        "invalid in empty tree": ([], [1], None),
        "short pair": ([(1,)], [], None),
        "long pair": ([(1, 2, 3)], [], None),
        "not a pair": ([5], [], None),
        "None label": ([(None, 1)], [], None),
    }

    def test_directed_functions(self):
        for name, args in self.CASES.items():
            for f in (preorder_without, promoted_tree, preorder_smallest_first,
                      iter_preorder_without):  # the iterator must fail at the call
                with self.subTest(name=name, f=f.__name__), self.assertRaises(ValueError):
                    f(*args)

    def test_undirected(self):
        for edges, root, invalid in [
            ([(1, 2), (2, 1)], 1, []),
            ([(1, 2), (2, 3), (3, 1)], 1, []),
            ([(1, 2), (3, 4)], 1, []),
            ([(1, 2), (3, 4), (4, 5), (5, 3)], 1, []),  # n - 1 edges, not connected
            ([(1, 2)], 9, []),
            ([(1, 2)], 1, [3]),
            ([(1, 1)], 1, []),
            ([], None, []),
        ]:
            with self.subTest(edges=edges), self.assertRaises(ValueError):
                preorder_without_undirected(edges, root, invalid)


class Variants(unittest.TestCase):
    def test_undirected(self):
        edges = [(2, 1), (3, 1), (2, 5), (6, 2)]
        self.assertEqual(preorder_without_undirected(edges, 1, [2]), [1, 5, 6, 3])
        self.assertEqual(preorder_without_undirected(edges, 2, []), [2, 1, 3, 5, 6])
        self.assertEqual(preorder_without_undirected([], 4, []), [4])

    def test_promoted_tree(self):
        self.assertEqual(promoted_tree(EDGES, [2, 6]),
                         ([1], {1: [5, 8, 3, 4], 5: [], 8: [], 3: [], 4: [7], 7: []}))
        self.assertEqual(promoted_tree(EDGES, [1, 2])[0], [5, 6, 3, 4])
        self.assertEqual(promoted_tree([], []), ([], {}))

    def test_smallest_first_sorts_after_the_move(self):
        edges = [(1, 2), (1, 3), (2, 5)]
        self.assertEqual(preorder_smallest_first(edges, [2]), [1, 3, 5])
        self.assertEqual(preorder_without(edges, [2]), [1, 5, 3])
        self.assertEqual(preorder_smallest_first([(1, 9), (1, 4)], [1]), [4, 9])

    def test_iterator(self):
        it = iter_preorder_without(EDGES, [1])
        self.assertEqual([next(it), next(it)], [2, 5])
        self.assertEqual(list(it), [6, 8, 3, 4, 7])


class Links(unittest.TestCase):
    def test_small(self):
        first, nxt, parent = to_links([(0, 1), (0, 2), (1, 3)], 4)
        self.assertEqual(preorder_from_links(first, nxt, parent, [False] * 4, 0), [0, 1, 3, 2])
        self.assertEqual(
            preorder_from_links(first, nxt, parent, [True, True, False, False], 0), [3, 2])
        self.assertEqual(preorder_from_links([], [], [], [], -1), [])
        self.assertEqual(preorder_from_links([-1], [-1], [-1], [False], 0), [0])

    def test_bad(self):
        for args in [
            ([-1], [-1], [-1], [], 0),
            ([-1], [-1], [-1], [False], 1),
            ([-1], [-1], [-1], [False], -1),
            ([], [], [], [], 0),
            ([-2], [-1], [-1], [False], 0),
            ([1], [-1], [-1], [False], 0),
            ([1, -1], [-1, -1], [-1, -1], [False] * 2, 0),       # child disagrees
            ([1, -1, -1], [-1, 2, -1], [-1, 0, 1], [False] * 3, 0),  # sibling disagrees
            ([1, -1, -1], [-1, 2, 1], [-1, 0, 0], [False] * 3, 0),   # sibling cycle
            ([-1, -1], [-1, -1], [-1, -1], [False] * 2, 0),      # node 1 not reached
            ([1, -1], [-1, -1], [-1, 0], [False] * 2, 1),        # root has a parent
            ([-1, -1], [1, -1], [-1, -1], [False] * 2, 0),       # root has a sibling
            ([2, -1, -1], [-1, 2, -1], [-1, 0, 0], [False] * 3, 0),  # first child is the second sibling
            ([-1, 2, 1], [-1, -1, -1], [-1, 2, 1], [False] * 3, 0),  # cycle away from the root
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                preorder_from_links(*args)


class Randomized(unittest.TestCase):
    def test_against_splicing(self):
        rng = random.Random(57)
        for _ in range(1500):
            edges, root = random_tree(rng, rng.randint(1, 12))
            nodes = [root] + [c for _, c in edges]
            invalid = [v for v in nodes if rng.random() < rng.choice((0.2, 0.7))]
            rng.shuffle(invalid)
            tops, kids = brute_tree(edges, invalid, root)
            want = brute_order(tops, kids)
            self.assertEqual(preorder_without(edges, invalid, root), want)
            self.assertEqual(list(iter_preorder_without(edges, invalid, root)), want)
            self.assertEqual(promoted_tree(edges, invalid, root), (tops, kids))
            self.assertEqual(preorder_smallest_first(edges, invalid, root),
                             brute_order(tops, kids, sort=True))
            flipped = [e if rng.random() < 0.5 else e[::-1] for e in edges]
            self.assertEqual(preorder_without_undirected(flipped, root, invalid), want)
            ids = {v: i for i, v in enumerate(nodes)}
            links = to_links([(ids[p], ids[c]) for p, c in edges], len(nodes))
            got = preorder_from_links(*links, [v in invalid for v in nodes], 0)
            self.assertEqual([nodes[i] for i in got], want)


if __name__ == "__main__":
    unittest.main()
