"""Tests for p012: count the nodes in a chain from any node."""

import random
import tracemalloc
import unittest
from itertools import permutations, product

from solution import (
    NULL_ID,
    Node,
    count_chain_or_ring,
    count_nodes,
    count_nodes_from_arrays,
)


def make_chain(size):
    """Return the nodes of a chain in left-to-right order."""
    nodes = [Node() for _ in range(size)]
    for a, b in zip(nodes, nodes[1:]):
        a.right = b
        b.left = a
    return nodes


def make_ring(size):
    """Return the nodes of a ring in left-to-right order."""
    nodes = make_chain(size)
    nodes[-1].right = nodes[0]
    nodes[0].left = nodes[-1]
    return nodes


def make_arrays(order):
    """Return (left, right) for a chain that visits the IDs in this order."""
    left, right = [-1] * len(order), [-1] * len(order)
    for a, b in zip(order, order[1:]):
        right[a] = b
        left[b] = a
    return left, right


def brute_force(start):
    """Collect every reachable node in a set and return its size."""
    seen, todo = set(), [start]
    while todo:
        node = todo.pop()
        if node is not None and node not in seen:
            seen.add(node)
            todo += [node.left, node.right]
    return len(seen)


def valid_size(left, right, start, ring):
    """Try every ordering of IDs. Return the size of the valid one, or None."""
    for size in range(1, len(left) + 1):
        for order in permutations(range(len(left)), size):
            if start not in order:
                continue
            before = (order[-1] if ring else -1,) + order[:-1]
            after = order[1:] + (order[0] if ring else -1,)
            if all(
                left[x] == b and right[x] == a
                for x, b, a in zip(order, before, after)
            ):
                return size
    return None


def link_pairs(nodes):
    return [(n.left, n.right) for n in nodes]


class CountNodesTest(unittest.TestCase):
    def test_empty_chain(self):
        self.assertEqual(count_nodes(None), 0)

    def test_single_node(self):
        self.assertEqual(count_nodes(Node()), 1)

    def test_every_start_in_short_chains(self):
        for size in range(1, 8):
            for i, node in enumerate(make_chain(size)):
                with self.subTest(size=size, start=i):
                    self.assertEqual(count_nodes(node), size)

    def test_chain_is_not_changed(self):
        nodes = make_chain(5)
        before = link_pairs(nodes)
        count_nodes(nodes[2])
        self.assertEqual(link_pairs(nodes), before)

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(300):
            node = rng.choice(make_chain(rng.randint(1, 40)))
            self.assertEqual(count_nodes(node), brute_force(node))

    def test_largest_size_and_extra_space(self):
        nodes = make_chain(200_000)
        for i in (0, 100_000, 199_999):
            for count in (count_nodes, count_chain_or_ring):
                with self.subTest(start=i, function=count.__name__):
                    self.assertEqual(count(nodes[i]), 200_000)
        # A set or list of the nodes would need megabytes.
        tracemalloc.start()
        try:
            count_nodes(nodes[100_000])
            count_chain_or_ring(nodes[100_000])
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 50_000)


class CountChainOrRingTest(unittest.TestCase):
    def test_empty_and_single(self):
        self.assertEqual(count_chain_or_ring(None), 0)
        self.assertEqual(count_chain_or_ring(Node()), 1)

    def test_every_start_in_chains_and_rings(self):
        # Ring sizes 1 and 2 are the self-link and the double link.
        for make in (make_chain, make_ring):
            for size in range(1, 8):
                for i, node in enumerate(make(size)):
                    with self.subTest(make=make.__name__, size=size, start=i):
                        self.assertEqual(count_chain_or_ring(node), size)

    def test_ring_is_not_changed(self):
        nodes = make_ring(4)
        before = link_pairs(nodes)
        count_chain_or_ring(nodes[1])
        self.assertEqual(link_pairs(nodes), before)

    def test_right_walk_into_a_loop_that_misses_start(self):
        nodes = make_chain(4)
        nodes[3].right = nodes[1]  # 0 -> 1 -> 2 -> 3 -> 1 never returns to 0.
        with self.assertRaises(ValueError):
            count_chain_or_ring(nodes[0])

    def test_left_walk_into_a_loop_that_misses_start(self):
        nodes = make_chain(4)
        nodes[0].left = nodes[2]
        with self.assertRaises(ValueError):
            count_chain_or_ring(nodes[3])

    def test_ring_with_one_broken_closing_link(self):
        nodes = make_chain(3)
        nodes[2].right = nodes[0]  # nodes[0].left is still None.
        with self.assertRaises(ValueError):
            count_chain_or_ring(nodes[0])

    def test_all_small_inputs_against_brute_force(self):
        for size in range(1, 4):
            ids = range(-1, size)
            for links in product(ids, repeat=2 * size):
                left, right = links[:size], links[size:]
                nodes = [Node() for _ in range(size)]
                for i, node in enumerate(nodes):
                    node.left = nodes[left[i]] if left[i] >= 0 else None
                    node.right = nodes[right[i]] if right[i] >= 0 else None
                for start in range(size):
                    expected = valid_size(left, right, start, ring=False)
                    if expected is None:
                        expected = valid_size(left, right, start, ring=True)
                    try:
                        actual = count_chain_or_ring(nodes[start])
                    except ValueError:
                        actual = None
                    self.assertEqual(actual, expected, (left, right, start))


class CountNodesFromArraysTest(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([-1, 0, 1], [1, 2, -1], 1, 3),  # From the source.
            ([], [], -1, 0),
            ([-1], [-1], 0, 1),
            ([2, -1, 1], [-1, 2, 0], 0, 3),
            ([-1, 0], [1, -1], 0, 2),
        ]
        for left, right, start, expected in cases:
            with self.subTest(left=left, right=right, start=start):
                self.assertEqual(
                    count_nodes_from_arrays(left, right, start), expected
                )

    def test_null_id(self):
        self.assertEqual(NULL_ID, -1)
        self.assertEqual(count_nodes_from_arrays([-1], [-1], NULL_ID), 0)

    def test_unreachable_ids_are_not_counted(self):
        # The chain is 0, 2. IDs 1 and 3 are separate, and 3 is malformed.
        left, right = [-1, -1, 0, 9], [2, -1, -1, 9]
        self.assertEqual(count_nodes_from_arrays(left, right, 2), 2)
        self.assertEqual(count_nodes_from_arrays(left, right, 1), 1)

    def test_bad_start(self):
        for start in (-2, 3, True, False, 1.0, "1", None):
            with self.subTest(start=start), self.assertRaises(ValueError):
                count_nodes_from_arrays([-1, 0, 1], [1, 2, -1], start)
        with self.assertRaises(ValueError):
            count_nodes_from_arrays([], [], 0)
        # Both links of ID 0 are null, so reading index -2 would return 1.
        with self.assertRaises(ValueError):
            count_nodes_from_arrays([-1, -1], [-1, -1], -2)

    def test_bad_link(self):
        for bad in (-2, 2, True, 1.0, None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    count_nodes_from_arrays([-1, 0], [bad, -1], 0)
                with self.assertRaises(ValueError):
                    count_nodes_from_arrays([1, bad], [-1, 0], 0)

    def test_bad_type_in_a_returned_link(self):
        # True and 1.0 are equal to the ID 1, so a plain comparison accepts them.
        for bad in (True, 1.0):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    count_nodes_from_arrays([-1, 0, bad], [1, 2, -1], 1)
                with self.assertRaises(ValueError):
                    count_nodes_from_arrays([1, 2, -1], [-1, 0, bad], 1)

    def test_loop_that_misses_start(self):
        # The right walk is 0, 1, 2, 3, 1, and it never returns to 0.
        with self.assertRaises(ValueError):
            count_nodes_from_arrays([-1, 0, 1, 2], [1, 2, 3, 1], 0)

    def test_arrays_of_different_lengths(self):
        for left, right in (([-1], []), ([], [-1])):
            for start in (-1, 0):
                with self.subTest(left=left, start=start):
                    with self.assertRaises(ValueError):
                        count_nodes_from_arrays(left, right, start)

    def test_ring_is_rejected(self):
        for left, right in (([0], [0]), ([1, 0], [1, 0]), ([2, 0, 1], [1, 2, 0])):
            with self.subTest(left=left), self.assertRaises(ValueError):
                count_nodes_from_arrays(left, right, 0)

    def test_input_is_not_changed(self):
        left, right = [-1, 0, 1], [1, 2, -1]
        count_nodes_from_arrays(left, right, 1)
        self.assertEqual((left, right), ([-1, 0, 1], [1, 2, -1]))

    def test_all_small_inputs_against_brute_force(self):
        for size in range(1, 4):
            for links in product(range(-1, size), repeat=2 * size):
                left, right = links[:size], links[size:]
                for start in range(size):
                    try:
                        actual = count_nodes_from_arrays(left, right, start)
                    except ValueError:
                        actual = None
                    self.assertEqual(
                        actual,
                        valid_size(left, right, start, ring=False),
                        (left, right, start),
                    )

    def test_random_shuffled_ids(self):
        rng = random.Random(2026)
        for _ in range(300):
            order = list(range(rng.randint(1, 40)))
            rng.shuffle(order)
            left, right = make_arrays(order)
            start = rng.choice(order)
            self.assertEqual(
                count_nodes_from_arrays(left, right, start), len(order)
            )

    def test_largest_size(self):
        order = list(range(200_000))
        random.Random(7).shuffle(order)
        left, right = make_arrays(order)
        for start in (order[0], order[100_000], order[-1]):
            self.assertEqual(count_nodes_from_arrays(left, right, start), 200_000)


if __name__ == "__main__":
    unittest.main()
