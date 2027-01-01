"""Tests for p006. They import only from the module solution."""

import itertools
import json
import random
import unittest
from collections.abc import Sequence

from solution import (
    any_topological_order,
    can_finish,
    find_cycle,
    has_unique_order,
    is_valid_order,
    parallel_rounds,
    smallest_labels_earliest,
    topological_order,
    topological_order_json,
)

GRAPH_FUNCTIONS = (
    topological_order,
    any_topological_order,
    find_cycle,
    parallel_rounds,
    has_unique_order,
    smallest_labels_earliest,
    can_finish,
    lambda n, edges: is_valid_order(n, edges, list(range(n)) if isinstance(n, int) else []),
)


def brute_orders(n, edges):
    """Every valid ordering, in lexicographic order, by trying all of them."""
    found = []
    for candidate in itertools.permutations(range(n)):
        place = {v: i for i, v in enumerate(candidate)}
        if all(place[u] < place[v] for u, v in edges):
            found.append(list(candidate))
    return found


def brute_can_finish(num_courses, prerequisites):
    """Take any course whose earlier courses are all done, until nothing changes."""
    done = set()
    changed = True
    while changed:
        changed = False
        for course in range(num_courses):
            if course not in done and all(b in done for a, b in prerequisites if a == course):
                done.add(course)
                changed = True
    return len(done) == num_courses


class CountedReads(Sequence):
    """A read-only sequence that counts how many items were read from it."""

    def __init__(self, items):
        self.items = list(items)
        self.reads = 0

    def __len__(self):
        return len(self.items)

    def __getitem__(self, index):
        self.reads += 1
        return self.items[index]


def brute_rounds(n, edges):
    """Rounds of an acyclic graph, by relaxing the round numbers n times."""
    level = [0] * n
    for _ in range(n):
        for u, v in edges:
            level[v] = max(level[v], level[u] + 1)
    return [[v for v in range(n) if level[v] == k] for k in range(max(level, default=-1) + 1)]


class Base(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(topological_order(4, [[0, 2], [1, 2], [2, 3]]), [0, 1, 2, 3])
        self.assertEqual(topological_order(2, [[0, 1], [1, 0]]), [])

    def test_source_examples_as_json(self):
        self.assertEqual(
            topological_order_json('{"n":4,"edges":[[0,2],[1,2],[2,3]]}'), "[0,1,2,3]"
        )
        self.assertEqual(topological_order_json('{"n":2,"edges":[[0,1],[1,0]]}'), "[]")

    def test_own_examples(self):
        self.assertEqual(topological_order(4, [[3, 0], [2, 1]]), [2, 1, 3, 0])
        self.assertEqual(topological_order(3, [[2, 0], [2, 0]]), [1, 2, 0])
        self.assertEqual(topological_order(2, [[1, 1]]), [])
        self.assertEqual(topological_order(3, []), [0, 1, 2])

    def test_empty_and_single(self):
        self.assertEqual(topological_order(0, []), [])
        self.assertEqual(topological_order(1, []), [0])
        self.assertEqual(topological_order(1, [[0, 0]]), [])

    def test_new_vertex_beats_waiting_vertex(self):
        # Vertex 0 opens up after 1 and must go ahead of the waiting 2.
        self.assertEqual(topological_order(3, [[1, 0]]), [1, 0, 2])

    def test_uneven_repeats_from_two_predecessors(self):
        # Vertex 0 has three copies of one edge and one copy of another, so it
        # must wait for both 2 and 3 and then go ahead of the waiting 4.
        edges = [[2, 0], [2, 0], [3, 0], [2, 0]]
        self.assertEqual(topological_order(5, edges), [1, 2, 3, 0, 4])

    def test_cycle_in_one_piece_only(self):
        self.assertEqual(topological_order(5, [[0, 1], [2, 3], [3, 4], [4, 2]]), [])

    def test_input_is_not_changed(self):
        edges = [[2, 0], [2, 0], [1, 0]]
        topological_order(3, edges)
        smallest_labels_earliest(3, edges)
        self.assertEqual(edges, [[2, 0], [2, 0], [1, 0]])


class CourseForm(unittest.TestCase):
    def test_source_examples(self):
        self.assertIs(can_finish(2, [[0, 1]]), True)
        self.assertIs(can_finish(2, [[0, 1], [1, 0]]), False)

    def test_own_examples(self):
        self.assertIs(can_finish(4, [[1, 0], [2, 0], [3, 1], [3, 2]]), True)
        self.assertIs(can_finish(4, [[1, 2], [2, 3], [3, 1]]), False)
        self.assertIs(can_finish(3, []), True)
        self.assertIs(can_finish(1, [[0, 0]]), False)

    def test_no_courses_and_one_course(self):
        self.assertIs(can_finish(0, []), True)
        self.assertIs(can_finish(1, []), True)

    def test_repeated_pair_counts_once(self):
        self.assertIs(can_finish(2, [[0, 1], [0, 1]]), True)
        self.assertIs(can_finish(3, [[0, 1], [0, 1], [0, 2]]), True)

    def test_limits_of_the_source(self):
        # 1000 courses in one chain, given in both directions, then closed.
        chain = [[c, c + 1] for c in range(999)]
        self.assertIs(can_finish(1000, chain), True)
        self.assertIs(can_finish(1000, [[b, a] for a, b in chain]), True)
        self.assertIs(can_finish(1000, chain + [[999, 0]]), False)

    def test_small_cycle_hidden_among_free_courses(self):
        # Only the last one or two of 1000 courses are blocked.
        self.assertIs(can_finish(1000, [[999, 999]]), False)
        self.assertIs(can_finish(1000, [[998, 999], [999, 998]]), False)
        # A long chain ends in a course that also waits for itself.
        chain = [[c + 1, c] for c in range(999)]
        self.assertIs(can_finish(1000, chain + [[999, 999]]), False)

    def test_one_closing_pair_changes_the_answer_at_the_limits(self):
        rng = random.Random(1000)
        order = rng.sample(range(1000), 1000)  # a hidden order that obeys every pair
        pairs = {(order[i + 1], order[i]) for i in range(300, 700)}
        while len(pairs) < 999:
            first, second = sorted(rng.sample(range(1000), 2))
            pairs.add((order[second], order[first]))
        pairs = [list(pair) for pair in sorted(pairs)]
        self.assertIs(can_finish(1000, pairs), True)
        # The chain from place 300 to place 700 is now closed into a cycle.
        self.assertIs(can_finish(1000, pairs + [[order[300], order[700]]]), False)

    def test_input_is_not_changed(self):
        pairs = [[0, 1], [2, 1]]
        can_finish(3, pairs)
        self.assertEqual(pairs, [[0, 1], [2, 1]])

    def test_pairs_reversed_give_an_order(self):
        # The pair [a, b] is the edge [b, a] of the ordering task.
        pairs = [[1, 0], [2, 0], [3, 1], [3, 2]]
        self.assertEqual(topological_order(4, [[b, a] for a, b in pairs]), [0, 1, 2, 3])
        self.assertEqual(topological_order(4, pairs), [3, 1, 2, 0])

    def test_random_against_brute_force(self):
        rng = random.Random(207)
        answers = set()
        for _ in range(800):
            n = rng.randint(1, 7)
            every = [[a, b] for a in range(n) for b in range(n)]
            pairs = rng.sample(every, rng.randint(0, min(len(every), 8)))
            with self.subTest(n=n, pairs=pairs):
                expected = brute_can_finish(n, pairs)
                answers.add(expected)
                self.assertIs(can_finish(n, pairs), expected)
        self.assertEqual(answers, {True, False})


class BadInput(unittest.TestCase):
    def test_bad_graphs(self):
        cases = [
            (-1, []),
            (True, []),
            (2.0, []),
            ("2", []),
            (2, [[-1, 0]]),
            (2, [[0, -1]]),
            (2, [[2, 0]]),
            (2, [[0, 2]]),
            (0, [[0, 0]]),
            (2, [[0, True]]),
            (2, [[0, 1.0]]),
            (2, [[0]]),
            (2, [[0, 1, 1]]),
            (2, ["01"]),
            (2, [5]),
        ]
        for n, edges in cases:
            for index, function in enumerate(GRAPH_FUNCTIONS):
                with self.subTest(n=n, edges=edges, function=index):
                    with self.assertRaises(ValueError):
                        function(n, edges)

    def test_bad_json(self):
        for text in (
            "", "[", "[]", "3", '{"n":2}', '{"edges":[]}',
            '{"n":2,"edges":null}', '{"n":2,"edges":{}}', '{"n":null,"edges":[]}',
            '{"n":2,"edges":[[0,2]]}',
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                topological_order_json(text)

    def test_deeply_nested_json(self):
        for text in ("[" * 200_000, '{"n":1,"edges":' + "[" * 200_000 + "]" * 200_000 + "}"):
            with self.subTest(size=len(text)), self.assertRaises(ValueError):
                topological_order_json(text)


class Variants(unittest.TestCase):
    def check_cycle(self, edges, cycle):
        self.assertTrue(cycle)
        self.assertEqual(len(cycle), len(set(cycle)))
        known = {tuple(edge) for edge in edges}
        for u, v in zip(cycle, cycle[1:] + cycle[:1]):
            self.assertIn((u, v), known)

    def test_is_valid_order(self):
        edges = [[0, 2], [1, 2], [2, 3]]
        self.assertTrue(is_valid_order(4, edges, [1, 0, 2, 3]))
        for order in ([0, 2, 1, 3], [0, 1, 2], [0, 1, 2, 2], [0, 1, 2, 4],
                      [0, 1, 2, -1], [0, 1, 2, 3, 3], [], [False, 1, 2, 3]):
            with self.subTest(order=order):
                self.assertFalse(is_valid_order(4, edges, order))
        # With no edges, only the length check can reject a short order.
        self.assertFalse(is_valid_order(2, [], [0]))
        self.assertFalse(is_valid_order(1, [], []))
        self.assertTrue(is_valid_order(0, [], []))
        self.assertFalse(is_valid_order(1, [[0, 0]], [0]))

    def test_order_checker_reads_each_label_a_few_times(self):
        n = 400
        edges = [[v, v + 1] for v in range(n - 1)]
        order = CountedReads(range(n))
        self.assertTrue(is_valid_order(n, edges, order))
        self.assertLess(order.reads, 10 * n)

    def test_find_cycle(self):
        self.assertEqual(find_cycle(0, []), [])
        self.assertEqual(find_cycle(3, [[0, 1], [0, 2], [1, 2]]), [])
        self.assertEqual(find_cycle(2, [[1, 1]]), [1])
        self.assertEqual(find_cycle(2, [[0, 1], [0, 1]]), [])  # a repeat is no cycle
        # A tail leads into the cycle, and another tail leads out of it.
        edges = [[0, 1], [1, 2], [2, 3], [3, 1], [3, 4], [4, 5]]
        cycle = find_cycle(6, edges)
        self.check_cycle(edges, cycle)
        self.assertEqual(set(cycle), {1, 2, 3})

    def test_parallel_rounds(self):
        self.assertEqual(parallel_rounds(4, [[0, 2], [1, 2], [2, 3]]), [[0, 1], [2], [3]])
        self.assertEqual(parallel_rounds(4, [[0, 3], [1, 2]]), [[0, 1], [2, 3]])
        self.assertEqual(parallel_rounds(3, [[0, 1], [1, 2], [0, 2]]), [[0], [1], [2]])
        self.assertEqual(parallel_rounds(0, []), [])
        self.assertEqual(parallel_rounds(3, [[1, 2], [2, 1]]), [])

    def test_has_unique_order(self):
        self.assertTrue(has_unique_order(0, []))
        self.assertTrue(has_unique_order(1, []))
        self.assertTrue(has_unique_order(3, [[2, 0], [0, 1]]))
        self.assertFalse(has_unique_order(2, []))
        self.assertFalse(has_unique_order(3, [[0, 1], [0, 2]]))
        self.assertFalse(has_unique_order(2, [[0, 1], [1, 0]]))
        self.assertFalse(has_unique_order(1, [[0, 0]]))

    def test_smallest_labels_earliest(self):
        self.assertEqual(smallest_labels_earliest(4, [[3, 0], [2, 1]]), [3, 0, 2, 1])
        self.assertEqual(smallest_labels_earliest(3, []), [0, 1, 2])
        self.assertEqual(smallest_labels_earliest(2, [[0, 1], [1, 0]]), [])


class AgainstBruteForce(unittest.TestCase):
    def compare(self, n, edges):
        orders = brute_orders(n, edges)
        smallest = orders[0] if orders else []
        self.assertEqual(topological_order(n, edges), smallest)
        text = json.dumps({"n": n, "edges": edges})
        self.assertEqual(json.loads(topological_order_json(text)), smallest)
        self.assertEqual(can_finish(n, [[v, u] for u, v in edges]), bool(orders))
        self.assertEqual(has_unique_order(n, edges), len(orders) == 1)
        cycle = find_cycle(n, edges)
        if orders:
            self.assertIn(any_topological_order(n, edges), orders)
            self.assertEqual(cycle, [])
            self.assertEqual(parallel_rounds(n, edges), brute_rounds(n, edges))
            earliest = min(orders, key=lambda order: [order.index(v) for v in range(n)])
            self.assertEqual(smallest_labels_earliest(n, edges), earliest)
        else:
            self.assertEqual(any_topological_order(n, edges), [])
            self.assertEqual(parallel_rounds(n, edges), [])
            self.assertEqual(smallest_labels_earliest(n, edges), [])
            self.assertEqual(len(cycle), len(set(cycle)))
            self.assertTrue(cycle)
            for u, v in zip(cycle, cycle[1:] + cycle[:1]):
                self.assertIn([u, v], edges)

    def test_every_graph_on_three_vertices(self):
        pairs = [[u, v] for u in range(3) for v in range(3)]
        for mask in range(1 << len(pairs)):
            edges = [pair for i, pair in enumerate(pairs) if mask >> i & 1]
            with self.subTest(edges=edges):
                self.compare(3, edges)

    def test_random_graphs(self):
        rng = random.Random(6)
        for trial in range(600):
            n = rng.randint(1, 5)
            edges = [[rng.randrange(n), rng.randrange(n)] for _ in range(rng.randint(0, 7))]
            if trial % 3:  # keep most graphs acyclic, under hidden labels
                rank = rng.sample(range(n), n)
                edges = [[u, v] if rank[u] < rank[v] else [v, u] for u, v in edges if u != v]
            edges += rng.choices(edges, k=2) if edges else []  # repeats
            rng.shuffle(edges)
            with self.subTest(n=n, edges=edges):
                self.compare(n, edges)

    def test_larger_graphs_against_a_repeated_scan(self):
        rng = random.Random(61)
        for _ in range(40):
            n = rng.randint(20, 60)
            rank = rng.sample(range(n), n)
            pairs = {tuple(sorted(rng.sample(range(n), 2), key=rank.__getitem__))
                     for _ in range(rng.randint(0, 3 * n))}
            edges = [list(pair) for pair in sorted(pairs)]
            # Scan for the smallest vertex that waits for nothing, n times.
            expected = []
            while len(expected) < n:
                blocked = {v for u, v in edges if u not in expected}
                expected.append(min(set(range(n)) - blocked - set(expected)))
            with self.subTest(n=n, edges=edges):
                self.assertEqual(topological_order(n, edges), expected)

    def test_random_orders_for_the_checker(self):
        rng = random.Random(60)
        for _ in range(300):
            n = rng.randint(1, 4)
            edges = [[rng.randrange(n), rng.randrange(n)] for _ in range(rng.randint(0, 3))]
            order = [rng.randrange(n) for _ in range(n)]
            if rng.random() < 0.8:
                order = rng.sample(range(n), n)
            with self.subTest(n=n, edges=edges, order=order):
                self.assertEqual(is_valid_order(n, edges, order), order in brute_orders(n, edges))


class Large(unittest.TestCase):
    N = 100_000

    def test_deep_chain_at_the_limits(self):
        n = self.N
        # A chain n-1, n-2, ..., 0 with every edge given twice.
        edges = [[v, v - 1] for v in range(1, n)] * 2
        expected = list(range(n - 1, -1, -1))
        self.assertEqual(topological_order(n, edges), expected)
        self.assertEqual(any_topological_order(n, edges), expected)
        self.assertEqual(smallest_labels_earliest(n, edges), expected)
        self.assertTrue(has_unique_order(n, edges))
        self.assertTrue(can_finish(n, edges))

    def test_long_cycle(self):
        n = self.N
        edges = [[v, (v + 1) % n] for v in range(n)]
        self.assertEqual(topological_order(n, edges), [])
        self.assertEqual(len(find_cycle(n, edges)), n)
        self.assertFalse(can_finish(n, edges))

    def test_wide_star(self):
        n = self.N
        edges = [[n - 1, v] for v in range(n - 1)]
        self.assertEqual(topological_order(n, edges), [n - 1] + list(range(n - 1)))


if __name__ == "__main__":
    unittest.main()
