"""Tests for p134. Run with: practicebank test p134 --target solution"""

import random
import unittest

from solution import (
    group_by_step,
    odd_then_even,
    odd_values_first,
    restore_positions,
)


class Node:
    """A node whose value cannot be changed after it is made."""

    def __init__(self, val):
        self._val = val
        self.next = None

    @property
    def val(self):
        return self._val


def build(values):
    """Return the list nodes that hold values, in order."""
    nodes = [Node(value) for value in values]
    for left, right in zip(nodes, nodes[1:]):
        left.next = right
    return nodes


def walk(head, limit):
    """Return the nodes from head. Fail if there are more than limit of them."""
    nodes = []
    while head is not None:
        nodes.append(head)
        if len(nodes) > limit:
            raise AssertionError("the list is longer than the input or has a cycle")
        head = head.next
    return nodes


class ListCase(unittest.TestCase):
    def check(self, function, values, expected_nodes, *args):
        """Run function on a fresh list and compare the nodes by identity."""
        nodes = build(values)
        result = walk(function(nodes[0] if nodes else None, *args), len(nodes))
        expected = expected_nodes(nodes)
        self.assertEqual([n.val for n in result], [n.val for n in expected])
        self.assertTrue(all(a is b for a, b in zip(result, expected)))
        return [n.val for n in result]


def odd_even_order(nodes):
    """The expected order, built with plain list slices."""
    return nodes[0::2] + nodes[1::2]


class OddThenEvenTest(ListCase):
    def test_examples(self):
        cases = [
            ([1, 2, 3, 4, 5], [1, 3, 5, 2, 4]),
            ([2, 1, 3, 5, 6, 4, 7], [2, 3, 6, 7, 1, 5, 4]),
            ([1, 2, 3, 4], [1, 3, 2, 4]),
            ([8, 9], [8, 9]),
            ([5], [5]),
            ([], []),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertEqual(
                    self.check(odd_then_even, values, odd_even_order), expected)

    def test_every_length_up_to_40(self):
        for size in range(41):
            with self.subTest(size=size):
                self.check(odd_then_even, range(size), odd_even_order)

    def test_equal_values_keep_their_own_nodes(self):
        self.check(odd_then_even, [7] * 9, odd_even_order)

    def test_largest_allowed_list(self):
        values = [(-1) ** i * (10**6 - i) for i in range(10_000)]
        self.check(odd_then_even, values, odd_even_order)

    def test_random_against_slices(self):
        rng = random.Random(134)
        for _ in range(300):
            values = [rng.randint(-5, 5) for _ in range(rng.randint(0, 30))]
            self.check(odd_then_even, values, odd_even_order)


class GroupByStepTest(ListCase):
    def test_example(self):
        result = self.check(group_by_step, [1, 2, 3, 4, 5, 6, 7],
                            lambda n: n[0::3] + n[1::3] + n[2::3], 3)
        self.assertEqual(result, [1, 4, 7, 2, 5, 3, 6])

    def test_every_small_length_and_step(self):
        for size in range(13):
            for step in range(1, 16):
                def expected(nodes):
                    return [n for first in range(step) for n in nodes[first::step]]
                with self.subTest(size=size, step=step):
                    self.check(group_by_step, range(size), expected, step)

    def test_huge_step_changes_nothing(self):
        self.check(group_by_step, [3, 1, 2], lambda nodes: nodes, 10**18)

    def test_bad_steps(self):
        for step in (0, -1, 1.0, "2", None, True):
            for head in (None, Node(1)):
                with self.subTest(step=step, empty=head is None):
                    with self.assertRaises(ValueError):
                        group_by_step(head, step)


def by_value(nodes):
    return ([n for n in nodes if n.val % 2 == 1]
            + [n for n in nodes if n.val % 2 == 0])


class OddValuesFirstTest(ListCase):
    def test_examples_and_edges(self):
        cases = [
            ([2, 1, 3, 5, 6, 4, 7], [1, 3, 5, 7, 2, 6, 4]),
            ([-3, 0, -2, -1], [-3, -1, 0, -2]),
            ([2, 4], [2, 4]),
            ([1, 3], [1, 3]),
            ([2, 1], [1, 2]),
            ([1, 2], [1, 2]),
            ([], []),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertEqual(self.check(odd_values_first, values, by_value), expected)

    def test_random_against_filters(self):
        rng = random.Random(328)
        for _ in range(400):
            values = [rng.randint(-6, 6) for _ in range(rng.randint(0, 12))]
            self.check(odd_values_first, values, by_value)


class RestoreTest(ListCase):
    def test_example(self):
        result = self.check(restore_positions, [1, 3, 5, 2, 4],
                            lambda n: [n[0], n[3], n[1], n[4], n[2]])
        self.assertEqual(result, [1, 2, 3, 4, 5])

    def test_restores_every_length(self):
        for size in range(41):
            nodes = build(range(size))
            grouped = odd_even_order(nodes)
            for left, right in zip(grouped, grouped[1:] + [None]):
                left.next = right
            head = restore_positions(nodes[0] if nodes else None)
            with self.subTest(size=size):
                result = walk(head, size)
                self.assertEqual([n.val for n in result], list(range(size)))
                self.assertTrue(all(a is b for a, b in zip(result, nodes)))

class AdversarialTest(ListCase):
    def test_equal_values_do_not_hide_a_swapped_node(self):
        rng = random.Random(1340)
        for _ in range(300):
            values = [rng.choice((-1, 0, 7)) for _ in range(rng.randint(0, 25))]
            self.check(odd_then_even, values, odd_even_order)
            half = (len(values) + 1) // 2  # the size of the odd group

            def first_order(nodes):
                return [nodes[i // 2 + (half if i % 2 else 0)] for i in range(len(nodes))]
            self.check(restore_positions, values, first_order)

    def test_old_links_never_close_a_cycle(self):
        # The original last node ends up in the middle, so its group must still end.
        values = [2 * i - 10**4 for i in range(9_999)] + [-(10**6 - 1)]
        self.check(odd_values_first, values, by_value)
        for step in (2, 3, 9_999, 10_000):
            def expected(nodes, step=step):
                return [n for first in range(step) for n in nodes[first::step]]
            self.check(group_by_step, values, expected, step)


if __name__ == "__main__":
    unittest.main()
