"""Tests for p140. The reference answers come from brute force in this file."""

import itertools
import random
import unittest

from solution import (
    LinkMonitor,
    find_extra_directed_edge,
    find_extra_edge,
    find_removable_edges,
)


def reaches_all(n, edges, start, directed):
    near = {v: [] for v in range(1, n + 1)}
    for a, b in edges:
        near[a].append(b)
        if not directed:
            near[b].append(a)
    seen = {start}
    stack = [start]
    while stack:
        for other in near[stack.pop()]:
            if other not in seen:
                seen.add(other)
                stack.append(other)
    return len(seen) == n


def brute_removable(edges):
    """Remove each edge in turn. n - 1 edges that connect n nodes form a tree."""
    n = len(edges)
    return [list(edges[i]) for i in range(n)
            if reaches_all(n, edges[:i] + edges[i + 1:], 1, False)]


def brute_directed(edges):
    n = len(edges)
    found = []
    for i in range(n):
        rest = edges[:i] + edges[i + 1:]
        # n - 1 edges that reach all n nodes from one root form a rooted tree.
        if any(reaches_all(n, rest, root, True) for root in range(1, n + 1)):
            found.append(list(edges[i]))
    return found


def random_tree(rng, n):
    """Return n - 1 pairs (parent, child) over shuffled labels."""
    labels = list(range(1, n + 1))
    rng.shuffle(labels)
    return [(labels[rng.randrange(i)], labels[i]) for i in range(1, n)]


def random_case(rng, n):
    tree = [tuple(sorted(edge)) for edge in random_tree(rng, n)]
    absent = [p for p in itertools.combinations(range(1, n + 1), 2) if p not in tree]
    edges = tree + [rng.choice(absent)]
    rng.shuffle(edges)
    return [list(edge) for edge in edges]


class BaseProblem(unittest.TestCase):
    def test_question_examples(self):
        for edges, expected in [
            ([[1, 2], [1, 3], [2, 3]], [2, 3]),
            ([[1, 2], [2, 3], [3, 4], [1, 4], [1, 5]], [1, 4]),
            ([[2, 3], [1, 2], [1, 3], [3, 4], [4, 5]], [1, 3]),
            ([[1, 2], [3, 4], [1, 3], [2, 4]], [2, 4]),
        ]:
            with self.subTest(edges=edges):
                self.assertEqual(find_extra_edge(edges), expected)

    def test_cycle_edge_first_and_last(self):
        self.assertEqual(find_extra_edge([[1, 2], [2, 3], [1, 3], [3, 4]]), [1, 3])
        self.assertEqual(find_extra_edge([[3, 4], [1, 2], [2, 3], [1, 3]]), [1, 3])

    def test_label_order_inside_an_edge_is_kept(self):
        self.assertEqual(find_extra_edge([[2, 1], [3, 1], [3, 2]]), [3, 2])
        self.assertEqual(find_extra_edge([(1, 2), (1, 3), (2, 3)]), [2, 3])

    def test_input_is_unchanged_and_result_is_new(self):
        edges = [[1, 2], [1, 3], [2, 3]]
        result = find_extra_edge(edges)
        result.append(9)
        self.assertEqual(edges, [[1, 2], [1, 3], [2, 3]])

    def test_long_cycle(self):
        n = 20_000
        edges = [[i, i + 1] for i in range(1, n)]
        self.assertEqual(find_extra_edge(edges + [[1, n]]), [1, n])
        self.assertEqual(find_extra_edge([[1, n]] + edges), [n - 1, n])

    def test_bad_input(self):
        for bad in (
            [],                                  # no edge at all
            [[1, 1]],                            # both ends are the same node
            [[1, 2], [1, 2]],                    # repeated pair
            [[1, 2], [2, 1], [2, 3]],            # repeated pair, reversed
            [[1, 2], [2, 3], [1, 4]],            # label above n
            [[0, 1], [1, 2], [0, 2]],            # label below 1
            [[1, 2], [1, 3], [2, 3.0]],
            [[True, 2], [1, 3], [2, 3]],
            [[1, 2], [1, 3], [2, 3, 1]],
            [[1, 2], [1, 3], "23"],
            # Two separate triangles: six nodes, six edges, not connected.
            [[1, 2], [2, 3], [1, 3], [4, 5], [5, 6], [4, 6]],
            # Node 5 is missing and the other four nodes hold two cycles.
            [[1, 2], [2, 3], [3, 4], [1, 4], [1, 3]],
        ):
            for call in (find_extra_edge, find_removable_edges):
                with self.subTest(call=call.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        call(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(140)
        for _ in range(1500):
            edges = random_case(rng, rng.randint(3, 9))
            expected = brute_removable(edges)
            self.assertEqual(find_extra_edge(edges), expected[-1], edges)
            self.assertEqual(find_removable_edges(edges), expected, edges)


class EveryAnswer(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_removable_edges([[1, 2], [1, 3], [2, 3]]),
                         [[1, 2], [1, 3], [2, 3]])
        self.assertEqual(find_removable_edges([[1, 2], [2, 3], [3, 4], [1, 4], [1, 5]]),
                         [[1, 2], [2, 3], [3, 4], [1, 4]])

    def test_long_tail_is_left_out(self):
        n = 5_000
        edges = [[1, 2], [2, 3], [1, 3]] + [[i, i + 1] for i in range(3, n)]
        self.assertEqual(find_removable_edges(edges), [[1, 2], [2, 3], [1, 3]])


class Monitor(unittest.TestCase):
    def test_question_example(self):
        monitor = LinkMonitor()
        links = [("a", "b"), ("c", "d"), ("b", "a"), ("b", "c"), ("d", "a"), ("e", "e")]
        self.assertEqual([monitor.add(x, y) for x, y in links],
                         [True, True, False, True, False, False])
        self.assertEqual(monitor.extra_links(), [("b", "a"), ("d", "a"), ("e", "e")])

    def test_returned_list_is_a_copy(self):
        monitor = LinkMonitor()
        monitor.add(1, 1)
        monitor.extra_links().clear()
        self.assertEqual(monitor.extra_links(), [(1, 1)])

    def test_random_against_search(self):
        rng = random.Random(141)
        for _ in range(200):
            monitor, links, extra = LinkMonitor(), [], []
            for _ in range(14):
                a, b = rng.randint(1, 7), rng.randint(1, 7)
                joined = {a}
                changed = True
                while changed:
                    changed = False
                    for x, y in links:
                        if (x in joined) != (y in joined):
                            joined |= {x, y}
                            changed = True
                self.assertEqual(monitor.add(a, b), b not in joined)
                if b in joined:
                    extra.append((a, b))
                links.append((a, b))
            self.assertEqual(monitor.extra_links(), extra)


class Directed(unittest.TestCase):
    def test_examples(self):
        for edges, expected in [
            ([[1, 2], [1, 3], [2, 3]], [2, 3]),                  # two parents, no cycle
            ([[1, 2], [2, 3], [3, 4], [4, 1], [1, 5]], [4, 1]),  # cycle through the root
            ([[2, 1], [3, 1], [4, 2], [1, 4]], [2, 1]),          # two parents and a cycle
            ([[1, 2], [2, 1]], [2, 1]),
        ]:
            with self.subTest(edges=edges):
                self.assertEqual(find_extra_directed_edge(edges), expected)
                self.assertEqual(brute_directed(edges)[-1], expected)

    def test_bad_input(self):
        for bad in (
            [],
            [[1, 1]],
            [[1, 2], [1, 2], [2, 3]],
            [[1, 2], [2, 1], [3, 4], [4, 3]],            # two separate cycles
            [[1, 2], [3, 2], [4, 2], [1, 3]],            # three parents for node 2
            [[1, 2], [2, 3], [1, 9]],
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                find_extra_directed_edge(bad)

    def test_every_small_graph(self):
        for n in (2, 3, 4):
            pairs = list(itertools.permutations(range(1, n + 1), 2))
            # All orders for n <= 3. For n = 4, each set of edges in two orders.
            groups = (itertools.permutations(pairs, n) if n < 4 else
                      (order for chosen in itertools.combinations(pairs, n)
                       for order in (chosen, chosen[::-1])))
            for edges in groups:
                edges = list(edges)
                expected = brute_directed(edges)
                if expected:
                    self.assertEqual(find_extra_directed_edge(edges), expected[-1], edges)
                else:
                    with self.assertRaises(ValueError):
                        find_extra_directed_edge(edges)

    def test_random_against_brute_force(self):
        rng = random.Random(142)
        for _ in range(1200):
            n = rng.randint(2, 8)
            tree = random_tree(rng, n)
            absent = [p for p in itertools.permutations(range(1, n + 1), 2) if p not in tree]
            edges = tree + [rng.choice(absent)]
            rng.shuffle(edges)
            self.assertEqual(find_extra_directed_edge(edges), brute_directed(edges)[-1], edges)

class Adversarial(unittest.TestCase):
    def test_cycle_edge_far_before_the_end(self):
        # A hub with many leaves. The cycle closes early, and every later edge is a bridge.
        n = 20_000
        edges = [[n - 1, n], [1, n], [1, n - 1]] + [[1, leaf] for leaf in range(2, n - 1)]
        self.assertEqual(find_extra_edge(edges), [1, n - 1])
        self.assertEqual(find_removable_edges(edges), edges[:3])
        # The answer moves to the end when the same list is reversed.
        self.assertEqual(find_extra_edge(edges[::-1]), [n - 1, n])

    def test_directed_answer_is_the_earlier_of_two_parents(self):
        # Node 2 has the parents n and 1, and a directed cycle 2, 3, ..., n, 2 exists.
        # Only the edge that closes the cycle can go, wherever it stands in the list.
        n = 5_000
        chain = [[i, i + 1] for i in range(2, n)]
        for edges in ([[n, 2]] + chain + [[1, 2]], [[1, 2]] + chain[::-1] + [[n, 2]]):
            self.assertEqual(find_extra_directed_edge(edges), [n, 2])


if __name__ == "__main__":
    unittest.main()
