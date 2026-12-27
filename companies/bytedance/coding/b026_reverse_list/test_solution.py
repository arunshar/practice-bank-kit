"""Tests for b026. Inputs are built here, so a blank exercise can still import this file."""
import random
import sys
import tracemalloc
import unittest

from solution import (
    DoublyNode,
    ListNode,
    from_list,
    reverse_between,
    reverse_doubly,
    reverse_list,
    reverse_list_recursive,
    to_list,
)


def make_nodes(values):
    """Return the linked nodes for the values. The first item, if any, is the head."""
    nodes = [ListNode(v) for v in values]
    for a, b in zip(nodes, nodes[1:]):
        a.next = b
    return nodes


def make_doubly(values):
    nodes = [DoublyNode(v) for v in values]
    for a, b in zip(nodes, nodes[1:]):
        a.next = b
        b.prev = a
    return nodes


def head_of(nodes):
    return nodes[0] if nodes else None


def walk(head, limit):
    """Return the nodes from head. More than `limit` nodes means a cycle or extra nodes."""
    found = []
    while head is not None:
        if len(found) == limit:
            raise AssertionError(f"more than {limit} nodes, so there is a cycle or an extra node")
        found.append(head)
        head = head.next
    return found


def brute_between(items, left, right):
    return items[:left - 1] + items[left - 1:right][::-1] + items[right:]


class ListCase(unittest.TestCase):
    def assert_same_nodes(self, head, expected):
        """Compare node objects, so a solution that copies nodes or swaps values fails."""
        found = walk(head, len(expected))
        self.assertEqual([id(n) for n in found], [id(n) for n in expected])

    def check(self, function, values):
        nodes = make_nodes(values)
        self.assert_same_nodes(function(head_of(nodes)), nodes[::-1])
        self.assertEqual([n.val for n in nodes], list(values), "a node value was changed")


class BaseTests(ListCase):
    def test_examples(self):
        for values, expected in [
            ([1, 2, 3, 4, 5], [5, 4, 3, 2, 1]),
            ([1, 2], [2, 1]),
            ([7], [7]),
            ([], []),
            ([4, 4, 9], [9, 4, 4]),
        ]:
            with self.subTest(values=values):
                head = reverse_list(head_of(make_nodes(values)))
                self.assertEqual([n.val for n in walk(head, len(values))], expected)

    def test_same_node_objects(self):
        for values in ([], [7], [1, 2], [1, 2, 3], [4, 4, 9], [None, 0, "", False]):
            with self.subTest(values=values):
                self.check(reverse_list, values)

    def test_old_head_is_new_tail(self):
        nodes = make_nodes([1, 2, 3])
        reverse_list(nodes[0])
        self.assertIsNone(nodes[0].next)
        self.assertIs(nodes[1].next, nodes[0])

    def test_reverse_twice_restores(self):
        nodes = make_nodes(range(6))
        self.assert_same_nodes(reverse_list(reverse_list(nodes[0])), nodes)

    def test_random(self):
        rng = random.Random(26)
        for _ in range(500):
            values = [rng.randint(-3, 3) for _ in range(rng.randint(0, 12))]
            self.check(reverse_list, values)

    def test_long_list_has_no_depth_limit(self):
        self.check(reverse_list, range(100_000))

    def test_constant_extra_space(self):
        nodes = make_nodes([0] * 20_000)
        tracemalloc.start()
        try:
            reverse_list(nodes[0])
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 20_000, "the extra memory grows with the list")

    def test_cycle_returns_the_same_head(self):
        """The follow-up on cycles: the loop ends at the old head, and only the ring turns around."""
        for stem in range(4):
            for ring in range(1, 5):
                with self.subTest(stem=stem, ring=ring):
                    nodes = make_nodes(range(stem + ring))
                    nodes[-1].next = nodes[stem]
                    head = nodes[0]
                    self.assertIs(reverse_list(head), head)
                    order = nodes[:stem + 1] + nodes[stem + 1:][::-1] + [nodes[stem]]
                    for a, b in zip(order, order[1:]):
                        self.assertIs(a.next, b)


class RecursiveTests(ListCase):
    def test_small_and_random(self):
        for size in range(6):
            self.check(reverse_list_recursive, range(size))
        rng = random.Random(62)
        for _ in range(200):
            values = [rng.randint(-3, 3) for _ in range(rng.randint(0, 40))]
            self.check(reverse_list_recursive, values)

    def test_depth_limit_leaves_the_list_unchanged(self):
        nodes = make_nodes(range(sys.getrecursionlimit() + 100))
        with self.assertRaises(RecursionError):
            reverse_list_recursive(nodes[0])
        self.assert_same_nodes(nodes[0], nodes)


class BetweenTests(ListCase):
    def test_examples(self):
        for values, left, right, expected in [
            ([1, 2, 3, 4, 5], 2, 4, [1, 4, 3, 2, 5]),
            ([1, 2, 3, 4, 5], 1, 3, [3, 2, 1, 4, 5]),
            ([1, 2, 3, 4, 5], 4, 5, [1, 2, 3, 5, 4]),
            ([1, 2, 3], 2, 2, [1, 2, 3]),
        ]:
            with self.subTest(values=values, left=left, right=right):
                head = reverse_between(head_of(make_nodes(values)), left, right)
                self.assertEqual([n.val for n in walk(head, len(values))], expected)

    def test_every_range_against_brute_force(self):
        for size in range(1, 9):
            for left in range(1, size + 1):
                for right in range(left, size + 1):
                    with self.subTest(size=size, left=left, right=right):
                        nodes = make_nodes(range(size))
                        head = reverse_between(nodes[0], left, right)
                        self.assert_same_nodes(head, brute_between(nodes, left, right))

    def test_random(self):
        rng = random.Random(2026)
        for _ in range(300):
            size = rng.randint(1, 40)
            left = rng.randint(1, size)
            right = rng.randint(left, size)
            nodes = make_nodes([rng.randint(0, 3) for _ in range(size)])
            head = reverse_between(nodes[0], left, right)
            self.assert_same_nodes(head, brute_between(nodes, left, right))

    def test_bad_positions_raise_and_change_nothing(self):
        for size, left, right in [
            (3, 0, 2), (3, -1, 2), (3, -2, -1), (3, 0, 0), (3, 3, 2),
            (3, 1, 4), (3, 4, 4), (3, 2, 9), (0, 1, 1), (0, 0, 0),
        ]:
            with self.subTest(size=size, left=left, right=right):
                nodes = make_nodes(range(size))
                with self.assertRaises(ValueError):
                    reverse_between(head_of(nodes), left, right)
                self.assert_same_nodes(head_of(nodes), nodes)


class DoublyTests(ListCase):
    def test_both_directions(self):
        for size in range(8):
            with self.subTest(size=size):
                nodes = make_doubly(range(size))
                expected = nodes[::-1]
                self.assert_same_nodes(reverse_doubly(head_of(nodes)), expected)
                for before, node in zip([None] + expected, expected):
                    self.assertIs(node.prev, before)
                self.assertEqual([n.val for n in nodes], list(range(size)))


class FalsyNode(ListNode):
    """A node that counts as false, so `while node:` would stop too early."""

    def __bool__(self):
        return False


class NoCompare:
    """A value that refuses every equality test."""

    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("a node value was compared")


class AdversarialTests(ListCase):
    def test_nodes_that_count_as_false(self):
        for function in (
            reverse_list,
            reverse_list_recursive,
            lambda head: reverse_between(head, 1, 4),
        ):
            nodes = [FalsyNode(v) for v in range(4)]
            for a, b in zip(nodes, nodes[1:]):
                a.next = b
            self.assert_same_nodes(function(nodes[0]), nodes[::-1])

    def test_values_are_never_compared(self):
        for function in (
            reverse_list,
            reverse_list_recursive,
            lambda head: reverse_between(head, 1, 3),
        ):
            nodes = make_nodes([NoCompare() for _ in range(3)])
            self.assert_same_nodes(function(nodes[0]), nodes[::-1])

    def test_between_on_a_long_list(self):
        """The range version must also use a loop and constant space."""
        size = 20_000
        nodes = make_nodes([0] * size)
        tracemalloc.start()
        try:
            head = reverse_between(nodes[0], 2, size - 1)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 20_000, "the extra memory grows with the list")
        self.assert_same_nodes(head, brute_between(nodes, 2, size - 1))
        self.assert_same_nodes(reverse_between(head, 2, size - 1), nodes)


class HelperTests(unittest.TestCase):
    def test_from_list(self):
        for values in ([], [7], [1, 2, 3]):
            self.assertEqual([n.val for n in walk(from_list(values), len(values))], values)

    def test_to_list(self):
        for values in ([], [7], [1, 2, 3], [2, 2, 2]):
            self.assertEqual(to_list(head_of(make_nodes(values))), values)

    def test_to_list_rejects_a_cycle(self):
        nodes = make_nodes([1, 2, 3])
        nodes[2].next = nodes[1]
        with self.assertRaises(ValueError):
            to_list(nodes[0])


if __name__ == "__main__":
    unittest.main()
