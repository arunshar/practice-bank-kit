import copy
import random
import unittest

from solution import (
    cheapest_roots,
    min_reorder,
    min_reversals,
    reversals_from_every_root,
    reversals_toward_every_root,
)


def reachable_count(n, edges, start):
    """Count the nodes that a directed walk from start can reach."""
    seen = {start}
    frontier = [start]
    while frontier:
        node = frontier.pop()
        for tail, head in edges:
            if tail == node and head not in seen:
                seen.add(head)
                frontier.append(head)
    return len(seen)


def brute_costs(n, edges):
    """Try every set of reversals and test reachability from every root."""
    best = [None] * n
    for mask in range(1 << len(edges)):
        flips = bin(mask).count("1")
        turned = [
            (b, a) if mask >> i & 1 else (a, b) for i, (a, b) in enumerate(edges)
        ]
        for root in range(n):
            if best[root] is not None and best[root] <= flips:
                continue
            if reachable_count(n, turned, root) == n:
                best[root] = flips
    return best


def brute_toward(n, edges):
    """All nodes reach r exactly when r reaches all nodes with edges turned."""
    return brute_costs(n, [(b, a) for a, b in edges])


def random_tree(rng, n):
    """Random tree with shuffled labels, edge order and directions."""
    labels = list(range(n))
    rng.shuffle(labels)
    edges = []
    for i in range(1, n):
        a, b = labels[i], labels[rng.randrange(i)]
        edges.append([a, b] if rng.random() < 0.5 else [b, a])
    rng.shuffle(edges)
    return edges


class SourceExamples(unittest.TestCase):
    def test_all_edges_enter_node_four(self):
        self.assertEqual(min_reversals(4, [1, 2, 3], [4, 4, 4]), 2)

    def test_already_rooted(self):
        self.assertEqual(min_reversals(4, [1, 1, 3], [2, 3, 4]), 0)

    def test_one_reversal(self):
        self.assertEqual(min_reversals(4, [2, 2, 4], [1, 3, 3]), 1)


class OwnExamples(unittest.TestCase):
    def test_single_node(self):
        self.assertEqual(min_reversals(1, [], []), 0)
        self.assertEqual(cheapest_roots(1, [], []), [1])
        self.assertEqual(reversals_from_every_root(1, []), [0])
        self.assertEqual(reversals_toward_every_root(1, []), [0])
        self.assertEqual(min_reorder(1, []), 0)

    def test_two_nodes(self):
        self.assertEqual(min_reversals(2, [2], [1]), 0)
        self.assertEqual(cheapest_roots(2, [2], [1]), [2])
        self.assertEqual(reversals_from_every_root(2, [[1, 0]]), [1, 0])
        self.assertEqual(min_reorder(2, [[1, 0]]), 0)
        self.assertEqual(min_reorder(2, [[0, 1]]), 1)

    def test_zigzag_path(self):
        self.assertEqual(min_reversals(5, [1, 3, 3, 5], [2, 2, 4, 4]), 2)

    def test_variant_table(self):
        star = [[0, 3], [1, 3], [2, 3]]
        self.assertEqual(reversals_from_every_root(4, star), [2, 2, 2, 3])
        self.assertEqual(min_reorder(4, star), 1)
        self.assertEqual(reversals_toward_every_root(4, star), [1, 1, 1, 0])
        path = [[1, 0], [1, 2], [3, 2]]
        self.assertEqual(reversals_from_every_root(4, path), [2, 1, 2, 1])
        self.assertEqual(min_reorder(4, path), 1)
        self.assertEqual(reversals_toward_every_root(4, path), [1, 2, 1, 2])

    def test_ties_are_all_listed_in_order(self):
        self.assertEqual(cheapest_roots(4, [1, 2, 3], [4, 4, 4]), [1, 2, 3])
        self.assertEqual(cheapest_roots(4, [2, 2, 4], [1, 3, 3]), [2, 4])

    def test_input_is_not_changed(self):
        g_from, g_to = [2, 2, 4], [1, 3, 3]
        min_reversals(4, g_from, g_to)
        self.assertEqual((g_from, g_to), ([2, 2, 4], [1, 3, 3]))
        edges = [[1, 0], [1, 2], [3, 2]]
        before = copy.deepcopy(edges)
        reversals_from_every_root(4, edges)
        min_reorder(4, edges)
        self.assertEqual(edges, before)


class RandomAgainstBruteForce(unittest.TestCase):
    def test_small_trees(self):
        rng = random.Random(19)
        for _ in range(250):
            n = rng.randint(1, 7)
            edges = random_tree(rng, n)
            with self.subTest(n=n, edges=edges):
                away = brute_costs(n, edges)
                toward = brute_toward(n, edges)
                g_from = [a + 1 for a, _ in edges]
                g_to = [b + 1 for _, b in edges]
                best = min(away)
                self.assertEqual(reversals_from_every_root(n, edges), away)
                self.assertEqual(reversals_toward_every_root(n, edges), toward)
                self.assertEqual(min_reorder(n, edges), toward[0])
                self.assertEqual(min_reversals(n, g_from, g_to), best)
                self.assertEqual(
                    cheapest_roots(n, g_from, g_to),
                    [r + 1 for r in range(n) if away[r] == best],
                )


def cost_by_walk(n, edges, root):
    """Count the wrong edges with a separate walk from this one root."""
    distance = {root: 0}
    frontier = [root]
    while frontier:
        node = frontier.pop()
        for a, b in edges:
            for here, there in ((a, b), (b, a)):
                if here == node and there not in distance:
                    distance[there] = distance[node] + 1
                    frontier.append(there)
    return sum(distance[a] > distance[b] for a, b in edges)


class MediumTrees(unittest.TestCase):
    def test_deeper_trees_against_one_walk_per_root(self):
        rng = random.Random(1909)
        for n in (30, 45, 60):
            chain = [[i, i + 1] if rng.random() < 0.5 else [i + 1, i] for i in range(n - 1)]
            for edges in (chain, random_tree(rng, n)):
                want = [cost_by_walk(n, edges, r) for r in range(n)]
                self.assertEqual(reversals_from_every_root(n, edges), want)
                self.assertEqual(
                    reversals_toward_every_root(n, edges), [n - 1 - c for c in want]
                )


class LargeInputs(unittest.TestCase):
    N = 100_000

    def test_long_path(self):
        n = self.N
        # Every edge points to the larger label, so root r costs r - 1.
        g_from, g_to = list(range(1, n)), list(range(2, n + 1))
        self.assertEqual(min_reversals(n, g_from, g_to), 0)
        self.assertEqual(cheapest_roots(n, g_from, g_to), [1])
        edges = [[i, i + 1] for i in range(n - 1)]
        self.assertEqual(reversals_from_every_root(n, edges), list(range(n)))
        self.assertEqual(min_reorder(n, edges), n - 1)

    def test_star_into_center(self):
        n = self.N
        # A leaf root fixes its own edge and leaves the other n - 2 wrong.
        self.assertEqual(
            min_reversals(n, list(range(1, n)), [n] * (n - 1)), n - 2
        )


class BadInput(unittest.TestCase):
    def check_labels(self, g_nodes, g_from, g_to):
        for function in (min_reversals, cheapest_roots):
            with self.assertRaises(ValueError):
                function(g_nodes, g_from, g_to)

    def check_edges(self, n, edges):
        for function in (
            reversals_from_every_root,
            reversals_toward_every_root,
            min_reorder,
        ):
            with self.assertRaises(ValueError):
                function(n, edges)

    def test_node_count(self):
        self.check_labels(0, [], [])
        for count in ("2", None, 2.0, True):
            self.check_labels(count, [1], [2])
            self.check_edges(count, [[0, 1]])
        self.check_edges(0, [])
        self.check_edges(-1, [])

    def test_list_lengths(self):
        self.check_labels(3, [1, 2], [2])
        self.check_labels(3, [1], [2])
        self.check_edges(3, [[0, 1]])
        self.check_edges(2, [[0, 1], [1, 0]])
        self.check_edges(2, [[0, 1, 1]])

    def test_labels_out_of_range(self):
        self.check_labels(3, [0, 1], [1, 2])
        self.check_labels(3, [1, 2], [2, 4])
        self.check_labels(3, [1, 2], [2, -1])
        self.check_edges(3, [[0, 1], [1, 3]])
        self.check_edges(3, [[0, 1], [1, -1]])

    def test_label_zero_is_rejected_when_numbering_starts_at_one(self):
        # The message must name the caller's label, not a shifted index.
        with self.assertRaisesRegex(ValueError, "label 0 "):
            min_reversals(3, [0, 1], [1, 2])
        with self.assertRaisesRegex(ValueError, "label 4 "):
            min_reversals(3, [1, 2], [2, 4])

    def test_labels_of_wrong_type(self):
        self.check_labels(2, [1], ["2"])
        self.check_labels(2, [1], [2.0])
        self.check_edges(2, [[0, True]])

    def test_not_a_tree(self):
        self.check_labels(3, [1, 2], [2, 2])  # self-loop
        self.check_labels(4, [1, 2, 3], [2, 3, 1])  # cycle, node 4 is alone
        self.check_labels(3, [1, 2], [2, 1])  # one pair joined twice
        self.check_edges(4, [[1, 2], [2, 3], [3, 1]])


if __name__ == "__main__":
    unittest.main()
