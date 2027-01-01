"""Tests for p125: First shared node of two linked lists."""

import random
import unittest

from solution import (
    Node,
    build_lists,
    first_node_shared_by_all,
    first_shared_node,
    first_shared_node_maybe_cyclic,
    intersection_value,
)


def chain(values, tail=None):
    """Return the head of new nodes with these values that lead into tail."""
    for value in reversed(values):
        tail = Node(value, tail)
    return tail


def reachable(head):
    """Return the nodes from head in order, and stop at the first repeat."""
    nodes, seen = [], set()
    while head is not None and id(head) not in seen:
        seen.add(id(head))
        nodes.append(head)
        head = head.next
    return nodes


def brute(heads):
    """Return the first node of the first list that is in every other list."""
    others = [{id(node) for node in reachable(head)} for head in heads[1:]]
    for node in reachable(heads[0]):
        if all(id(node) in other for other in others):
            return node
    return None


def random_nodes(rng, size, acyclic):
    """Return nodes with random links. Values repeat often on purpose."""
    nodes = [Node(rng.randint(-1, 1)) for _ in range(size)]
    for i, node in enumerate(nodes):
        low = i + 1 if acyclic else 0
        if low < size and rng.random() < 0.9:
            high = min(size, low + 3) if acyclic else size
            node.next = nodes[rng.randrange(low, high)]
    return nodes


class BaseTests(unittest.TestCase):
    def check(self, only_a, only_b, shared):
        tail = chain(shared)
        head_a, head_b = chain(only_a, tail), chain(only_b, tail)
        self.assertIs(first_shared_node(head_a, head_b), tail)
        self.assertIs(first_shared_node(head_b, head_a), tail)

    def test_source_example(self):
        tail = chain([8, 4, 5])
        node = first_shared_node(chain([4, 1], tail), chain([5, 6, 1], tail))
        self.assertIs(node, tail)
        self.assertEqual(node.value, 8)

    def test_equal_values_are_not_shared(self):
        self.assertIsNone(first_shared_node(chain([1, 2, 3]), chain([1, 2, 3])))

    def test_same_head(self):
        head = chain([7, 9])
        self.assertIs(first_shared_node(head, head), head)

    def test_one_list_starts_inside_the_other(self):
        self.check([1, 2], [], [3])
        self.check([1], [], [2, 3])

    def test_empty_lists(self):
        self.assertIsNone(first_shared_node(None, None))
        self.assertIsNone(first_shared_node(None, chain([1, 2])))
        self.assertIsNone(first_shared_node(chain([1]), None))

    def test_disjoint_lists_of_different_length(self):
        self.check([1], [2, 3, 4], [])

    def test_all_small_shapes(self):
        for a in range(5):
            for b in range(5):
                for c in range(5):
                    with self.subTest(a=a, b=b, c=c):
                        self.check([0] * a, [0] * b, [0] * c)

    def test_largest_input(self):
        self.check([1] * 29_999, [2] * 29_999, [3])
        self.check([1] * 30_000, [2] * 30_000, [])
        self.check([1] * 30_000, [2], [])

    def test_lists_are_not_modified(self):
        tail = chain([8, 4, 5])
        head_a, head_b = chain([4, 1], tail), chain([5, 6, 1], tail)
        nodes = reachable(head_a) + reachable(head_b)
        before = [(node.value, node.next) for node in nodes]
        first_shared_node(head_a, head_b)
        for node, (value, following) in zip(nodes, before):
            self.assertEqual(node.value, value)
            self.assertIs(node.next, following)

    def test_equal_length_prefixes_with_equal_values(self):
        tail = chain([1])
        self.assertIs(first_shared_node(chain([1, 1], tail), chain([1, 1], tail)), tail)

    def test_every_pair_of_nodes_of_one_list(self):
        # Each list starts inside the other one, and all values are equal.
        nodes = reachable(chain([1] * 9))
        for i, head_a in enumerate(nodes):
            for j, head_b in enumerate(nodes):
                with self.subTest(i=i, j=j):
                    self.assertIs(first_shared_node(head_a, head_b), nodes[max(i, j)])

    def test_nodes_that_look_false_or_equal(self):
        class OddNode(Node):
            def __bool__(self):
                return False

            def __eq__(self, other):
                return True

            __hash__ = object.__hash__

        tail = OddNode(0)
        head_a, head_b = OddNode(0, OddNode(0, tail)), OddNode(0, tail)
        self.assertIs(first_shared_node(head_a, head_b), tail)
        self.assertIsNone(first_shared_node(OddNode(0), OddNode(0, OddNode(0))))
        self.assertIs(first_shared_node_maybe_cyclic(head_a, head_b), tail)
        self.assertIs(first_node_shared_by_all([head_a, head_b, tail]), tail)

    def test_bad_head(self):
        for bad in (5, [1, 2], "x"):
            with self.assertRaises(ValueError):
                first_shared_node(bad, None)
            with self.assertRaises(ValueError):
                first_shared_node(chain([1]), bad)

    def test_random_against_brute_force(self):
        rng = random.Random(39)
        for _ in range(3000):
            nodes = random_nodes(rng, rng.randint(1, 14), acyclic=True)
            pair = [rng.choice(nodes + [None]) for _ in range(2)]
            self.assertIs(first_shared_node(*pair), brute(pair))


class CaseFormatTests(unittest.TestCase):
    SOURCE = [
        (([4, 1, 8, 4, 5], [5, 6, 1, 8, 4, 5], 2, 3), 8),
        (([1, 9, 1, 2, 4], [3, 2, 4], 3, 1), 2),
        (([2, 6, 4], [1, 5], -1, -1), None),
    ]

    def test_source_examples(self):
        for case, expected in self.SOURCE:
            with self.subTest(case=case):
                self.assertEqual(intersection_value(*case), expected)

    def test_heads_share_the_tail_and_nothing_else(self):
        head_a, head_b = build_lists(*self.SOURCE[0][0])
        nodes_a, nodes_b = reachable(head_a), reachable(head_b)
        self.assertEqual([node.value for node in nodes_a], [4, 1, 8, 4, 5])
        self.assertEqual([node.value for node in nodes_b], [5, 6, 1, 8, 4, 5])
        ids_a, ids_b = [id(node) for node in nodes_a], [id(node) for node in nodes_b]
        self.assertEqual(ids_a[2:], ids_b[3:])
        self.assertEqual(len(set(ids_a) | set(ids_b)), 8)

    def test_no_skip_means_one_list(self):
        head_a, head_b = build_lists([7, 9], [7, 9], 0, 0)
        self.assertIs(head_a, head_b)
        self.assertEqual(intersection_value([7, 9], [7, 9], 0, 0), 7)
        self.assertEqual(intersection_value([1, 2, 3], [3], 2, 0), 3)

    def test_skip_of_the_whole_list(self):
        self.assertIsNone(intersection_value([1, 2], [3], 2, 1))
        self.assertIsNone(intersection_value([], [3], 0, 1))
        self.assertIsNone(intersection_value([], [], 0, 0))

    def test_separate_lists(self):
        self.assertIsNone(intersection_value([1, 2], [1, 2], -1, -1))
        self.assertIsNone(intersection_value([], [], -1, -1))

    def test_bad_cases(self):
        for case in (([1], [1], -1, 0), ([1], [1], 0, -1), ([1], [1], -2, -2),
                     ([1], [1], 2, 1), ([1], [1], 1, 2), ([1, 2], [1, 3], 1, 1),
                     ([1, 2], [2], 2, 0), ([1], [1], True, 0), ([1], [1], 0, 0.0),
                     ([1], [1], "0", 0), ([1], [1], None, None)):
            with self.subTest(case=case):
                with self.assertRaises(ValueError):
                    build_lists(*case)
                with self.assertRaises(ValueError):
                    intersection_value(*case)

    def test_largest_lists(self):
        list_a = [1] * 29_999 + [100_000]
        list_b = [2] * 29_999 + [100_000]
        self.assertEqual(intersection_value(list_a, list_b, 29_999, 29_999), 100_000)
        self.assertIsNone(intersection_value(list_a, list_b, -1, -1))

    def test_random_cases(self):
        rng = random.Random(125)
        for _ in range(1000):
            only_a, only_b, shared = ([rng.randint(1, 3) for _ in range(rng.randint(0, 5))]
                                      for _ in range(3))
            expected = shared[0] if shared else None
            case = (only_a + shared, only_b + shared, len(only_a), len(only_b))
            self.assertEqual(intersection_value(*case), expected, case)
            self.assertIsNone(intersection_value(only_a, only_b, -1, -1))


class CyclicTests(unittest.TestCase):
    def ring(self, size):
        """Return the nodes of one cycle in order."""
        nodes = [Node(i) for i in range(size)]
        for i, node in enumerate(nodes):
            node.next = nodes[(i + 1) % size]
        return nodes

    def test_acyclic_input_still_works(self):
        tail = chain([8, 4, 5])
        head_a, head_b = chain([4, 1], tail), chain([5, 6, 1], tail)
        self.assertIs(first_shared_node_maybe_cyclic(head_a, head_b), tail)
        self.assertIsNone(first_shared_node_maybe_cyclic(chain([1]), chain([1])))
        self.assertIsNone(first_shared_node_maybe_cyclic(None, None))

    def test_lists_merge_before_the_cycle(self):
        ring = self.ring(3)
        merge = chain([5, 6], ring[0])
        head_a, head_b = chain([1], merge), chain([2, 3, 4], merge)
        self.assertIs(first_shared_node_maybe_cyclic(head_a, head_b), merge)

    def test_lists_merge_at_the_cycle_entry(self):
        ring = self.ring(4)
        head_a, head_b = chain([1], ring[2]), chain([2, 3, 4], ring[2])
        self.assertIs(first_shared_node_maybe_cyclic(head_a, head_b), ring[2])

    def test_different_entries_follow_the_order_of_a(self):
        ring = self.ring(5)
        head_a, head_b = chain([1], ring[1]), chain([2, 3], ring[4])
        self.assertIs(first_shared_node_maybe_cyclic(head_a, head_b), ring[1])
        self.assertIs(first_shared_node_maybe_cyclic(head_b, head_a), ring[4])

    def test_separate_cycles(self):
        head_a, head_b = chain([1], self.ring(3)[0]), chain([1], self.ring(3)[0])
        self.assertIsNone(first_shared_node_maybe_cyclic(head_a, head_b))

    def test_only_one_list_has_a_cycle(self):
        looped, plain = chain([1], self.ring(2)[0]), chain([1, 2])
        self.assertIsNone(first_shared_node_maybe_cyclic(looped, plain))
        self.assertIsNone(first_shared_node_maybe_cyclic(plain, looped))
        self.assertIsNone(first_shared_node_maybe_cyclic(looped, None))

    def test_head_on_the_cycle_of_the_other_list(self):
        ring = self.ring(4)
        head_a = chain([1, 2], ring[0])
        self.assertIs(first_shared_node_maybe_cyclic(head_a, ring[3]), ring[0])
        self.assertIs(first_shared_node_maybe_cyclic(ring[3], head_a), ring[3])

    def test_both_heads_on_one_cycle(self):
        # No list has a part before the cycle, so the head of A is always the answer.
        for size in range(1, 7):
            ring = self.ring(size)
            for head_a in ring:
                for head_b in ring:
                    with self.subTest(size=size, a=head_a.value, b=head_b.value):
                        self.assertIs(first_shared_node_maybe_cyclic(head_a, head_b), head_a)

    def test_node_that_points_to_itself(self):
        loop = self.ring(1)[0]
        self.assertIs(first_shared_node_maybe_cyclic(loop, loop), loop)
        self.assertIs(first_shared_node_maybe_cyclic(chain([1], loop), loop), loop)

    def test_bad_head(self):
        with self.assertRaises(ValueError):
            first_shared_node_maybe_cyclic(3, None)
        with self.assertRaises(ValueError):
            first_shared_node_maybe_cyclic(None, 3)

    def test_random_against_brute_force(self):
        rng = random.Random(1039)
        for _ in range(6000):
            nodes = random_nodes(rng, rng.randint(1, 10), acyclic=False)
            links = [node.next for node in nodes]
            pair = [rng.choice(nodes + [None]) for _ in range(2)]
            self.assertIs(first_shared_node_maybe_cyclic(*pair), brute(pair))
            for node, following in zip(nodes, links):
                self.assertIs(node.next, following)


class ManyListsTests(unittest.TestCase):
    def test_shared_part_shrinks(self):
        last = chain([9])
        middle = chain([7, 8], last)
        heads = [chain([1], middle), chain([2, 3], middle), chain([4], last)]
        self.assertIs(first_node_shared_by_all(heads), last)
        self.assertIs(first_node_shared_by_all(heads[:2]), middle)
        self.assertIs(first_node_shared_by_all(iter(heads)), last)

    def test_pairs_overlap_but_one_list_is_separate(self):
        tail = chain([1, 2])
        heads = [chain([3], tail), tail, chain([1, 2])]
        self.assertIsNone(first_node_shared_by_all(heads))
        self.assertIsNone(first_node_shared_by_all([tail, None, tail]))

    def test_one_list(self):
        head = chain([1, 2])
        self.assertIs(first_node_shared_by_all([head]), head)
        self.assertIsNone(first_node_shared_by_all([None]))

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            first_node_shared_by_all([])
        with self.assertRaises(ValueError):
            first_node_shared_by_all([None, chain([1]), 4])

    def test_random_against_brute_force(self):
        rng = random.Random(2039)
        for _ in range(2000):
            nodes = random_nodes(rng, rng.randint(1, 14), acyclic=True)
            heads = [rng.choice(nodes) for _ in range(rng.randint(1, 5))]
            self.assertIs(first_node_shared_by_all(heads), brute(heads))


if __name__ == "__main__":
    unittest.main()
