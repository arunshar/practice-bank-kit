"""Tests for m043. Every list is built by helpers inside this file."""
import random
import unittest

from solution import (ListNode, nth_from_end, remove_all_with_value,
                      remove_nth_from_end)


def build(values, node_type=ListNode):
    """Return (head, nodes) for a list that holds the given values."""
    nodes = [node_type(v) for v in values]
    for left, right in zip(nodes, nodes[1:]):
        left.next = right
    return (nodes[0] if nodes else None), nodes


def walk(head, limit=200_000):
    """Return the node objects from head to the end, and fail on a cycle."""
    out = []
    while head is not None:
        out.append(head)
        if len(out) > limit:
            raise AssertionError("the list does not end")
        head = head.next
    return out


class LoggedNode(ListNode):
    """A node that records every read of its next link while a log is attached."""

    log = None

    @property
    def next(self):
        if LoggedNode.log is not None:
            LoggedNode.log.append(self._link)
        return self._link

    @next.setter
    def next(self, node):
        self._link = node


class Base(unittest.TestCase):
    def assert_same_nodes(self, head, expected):
        got = walk(head)
        self.assertEqual([x.val for x in got], [x.val for x in expected])
        self.assertTrue(all(a is b for a, b in zip(got, expected)),
                        "the result must reuse the original node objects")


class RemoveNthTests(Base):
    def check(self, values, n):
        head, nodes = build(values)
        gone = len(nodes) - n
        self.assert_same_nodes(remove_nth_from_end(head, n),
                               nodes[:gone] + nodes[gone + 1:])

    def test_examples(self):
        for values, n, expected in [([3, 8, 5, 1, 9], 2, [3, 8, 5, 9]),
                                    ([3, 8, 5], 1, [3, 8]),
                                    ([3, 8, 5], 3, [8, 5]),
                                    ([7], 1, []),
                                    ([4, 4, 6, 4], 3, [4, 6, 4])]:
            with self.subTest(values=values, n=n):
                got = remove_nth_from_end(build(values)[0], n)
                self.assertEqual([x.val for x in walk(got)], expected)
                self.check(values, n)

    def test_only_node_gives_none(self):
        self.assertIsNone(remove_nth_from_end(ListNode(7), 1))

    def test_every_position_of_short_lists(self):
        for size in range(1, 9):
            for n in range(1, size + 1):
                with self.subTest(size=size, n=n):
                    self.check(list(range(size)), n)

    def test_n_out_of_range_leaves_list_unchanged(self):
        for size, n in [(2, 3), (1, 2), (3, 10**12), (3, 0), (3, -1), (3, -3)]:
            with self.subTest(size=size, n=n):
                head, nodes = build(range(size))
                with self.assertRaises(ValueError):
                    remove_nth_from_end(head, n)
                self.assert_same_nodes(head, nodes)

    def test_empty_list(self):
        for n in (-1, 0, 1, 2):
            with self.subTest(n=n), self.assertRaises(ValueError):
                remove_nth_from_end(None, n)

    def test_long_list(self):
        for n in (1, 50_000, 100_000):
            with self.subTest(n=n):
                self.check(range(100_000), n)

    def test_does_not_walk_again_after_the_end(self):
        size = 200
        for n in (1, 2, 100, 199, 200):
            with self.subTest(n=n):
                head, nodes = build(range(size), LoggedNode)
                LoggedNode.log = log = []
                try:
                    result = remove_nth_from_end(head, n)
                finally:
                    LoggedNode.log = None
                gone = size - n
                self.assert_same_nodes(result, nodes[:gone] + nodes[gone + 1:])
                self.assertIn(None, log, "the end of the list was never reached")
                reads_after_end = len(log) - 1 - log.index(None)
                self.assertLessEqual(reads_after_end, 6)

    def test_random_against_array_deletion(self):
        rng = random.Random(43)
        for _ in range(2000):
            size = rng.randint(1, 25)
            self.check([rng.randint(-3, 3) for _ in range(size)],
                       rng.randint(1, size))


class AdversarialTests(Base):
    def test_values_are_never_compared(self):
        class NoCompare:
            def __eq__(self, other):
                raise AssertionError("the values must not be compared")

        head, nodes = build([NoCompare() for _ in range(3)])
        result = walk(remove_nth_from_end(head, 2))
        self.assertEqual(len(result), 2)
        self.assertIs(result[0], nodes[0])
        self.assertIs(result[1], nodes[2])

    def test_remove_until_empty(self):
        head, nodes = build(range(6))
        for size in range(6, 0, -1):
            # Alternate between the head and the tail.
            n = size if size % 2 == 0 else 1
            del nodes[len(nodes) - n]
            head = remove_nth_from_end(head, n)
            self.assert_same_nodes(head, nodes)
        self.assertIsNone(head)

    def test_long_run_of_matches(self):
        # A recursive version would fail here.
        self.assertIsNone(remove_all_with_value(build([5] * 100_000)[0], 5))

    def test_nan_never_matches(self):
        nan = float("nan")
        head, nodes = build([nan, 1.0])
        self.assert_same_nodes(remove_all_with_value(head, nan), nodes)


class NthFromEndTests(Base):
    def test_example(self):
        head, nodes = build([3, 8, 5, 1])
        self.assertIs(nth_from_end(head, 3), nodes[1])

    def test_every_position_and_list_unchanged(self):
        for size in range(1, 9):
            head, nodes = build([0] * size)
            for n in range(1, size + 1):
                with self.subTest(size=size, n=n):
                    self.assertIs(nth_from_end(head, n), nodes[size - n])
            self.assert_same_nodes(head, nodes)

    def test_out_of_range(self):
        for size, n in [(0, 1), (0, 0), (2, 3), (2, 0), (2, -1)]:
            with self.subTest(size=size, n=n), self.assertRaises(ValueError):
                nth_from_end(build(range(size))[0], n)


class RemoveAllWithValueTests(Base):
    def check(self, values, value):
        head, nodes = build(values)
        self.assert_same_nodes(remove_all_with_value(head, value),
                               [x for x in nodes if x.val != value])

    def test_examples_and_edges(self):
        for values, value in [([6, 6, 2, 6], 6), ([6, 6], 6), ([], 6), ([1], 6),
                              ([1, 6, 6, 6, 2], 6), ([1, 2, 6], 6), ([None, 1], None)]:
            with self.subTest(values=values, value=value):
                self.check(values, value)

    def test_all_removed_gives_none(self):
        self.assertIsNone(remove_all_with_value(build([6, 6])[0], 6))

    def test_long_list(self):
        self.check([i % 2 for i in range(100_000)], 1)

    def test_random_against_filter(self):
        rng = random.Random(431)
        for _ in range(2000):
            self.check([rng.randint(0, 2) for _ in range(rng.randint(0, 20))],
                       rng.randint(0, 3))


if __name__ == "__main__":
    unittest.main()
