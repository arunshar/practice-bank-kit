import random
import tracemalloc
import unittest

from solution import (
    ListNode,
    is_palindrome,
    is_palindrome_read_only,
    is_palindrome_restoring,
)

ALL = (is_palindrome, is_palindrome_restoring, is_palindrome_read_only)
KEEPS_LINKS = (is_palindrome_restoring, is_palindrome_read_only)


def make_nodes(values, node_type=ListNode):
    """Return the nodes of a new list, in order. The head is nodes[0] if there is one."""
    nodes = [node_type(value) for value in values]
    for left, right in zip(nodes, nodes[1:]):
        left.next = right
    return nodes


def head_of(nodes):
    return nodes[0] if nodes else None


class Explosive:
    """A value that cannot be compared."""

    def __eq__(self, other):
        raise RuntimeError("cannot compare")

    __hash__ = None


class FrozenNode(ListNode):
    """A node that rejects every write once `frozen` is set on the class."""

    frozen = False

    def __setattr__(self, name, value):
        if FrozenNode.frozen:
            raise AssertionError("a node was written")
        super().__setattr__(name, value)


class PalindromeListTest(unittest.TestCase):
    def assert_links_intact(self, nodes, values):
        for i, node in enumerate(nodes):
            expected = nodes[i + 1] if i + 1 < len(nodes) else None
            self.assertIs(node.next, expected, f"link of node {i} in {values}")
            self.assertIs(node.val, values[i])

    def check(self, values, expected):
        for function in ALL:
            with self.subTest(function=function.__name__, values=values):
                nodes = make_nodes(values)
                self.assertIs(function(head_of(nodes)), expected)
                if function in KEEPS_LINKS:
                    self.assert_links_intact(nodes, values)

    def test_question_examples(self):
        self.check([1, 2, 2, 1], True)
        self.check([1, 2, 3, 2, 1], True)
        self.check([1, 2], False)
        self.check([1, 2, 3, 1], False)
        self.check([7], True)
        self.check([], True)

    def test_short_lists(self):
        self.check([5, 5], True)
        self.check([1, 2, 1], True)
        self.check([1, 1, 2], False)
        self.check([1, 2, 2], False)

    def test_only_the_innermost_pair_differs(self):
        self.check([1, 2, 3, 4, 2, 1], False)
        self.check([1, 2, 3, 9, 4, 2, 1], False)

    def test_only_the_outermost_pair_differs(self):
        self.check([1, 2, 3, 3, 2, 9], False)
        self.check([1, 2, 3, 2, 9], False)

    def test_other_value_types(self):
        self.check(["a", "bc", "a"], True)
        self.check(["ab", "ba"], False)
        self.check([None, 0, None], True)
        self.check([-1, 0, 1], False)

    def test_all_short_binary_lists(self):
        for length in range(9):
            for bits in range(2**length):
                values = [bits >> i & 1 for i in range(length)]
                self.check(values, values == values[::-1])

    def test_random_against_brute_force(self):
        rng = random.Random(46)
        seen = set()
        for _ in range(600):
            half = [rng.randrange(3) for _ in range(rng.randrange(15))]
            middle = [rng.randrange(3)] if rng.random() < 0.5 else []
            values = half + middle + half[::-1]
            if values and rng.random() < 0.6:
                values[rng.randrange(len(values))] = rng.randrange(3)
            expected = values == values[::-1]
            seen.add(expected)
            self.check(values, expected)
        self.assertEqual(seen, {True, False})

    def test_equality_edge_cases(self):
        self.check([1, True, 1.0], True)
        self.check([0, "", None, "", 0], True)
        self.check([0, None], False)
        nan = float("nan")
        self.check([nan], True)  # one value is never compared
        self.check([nan, nan], False)  # nan != nan is true, even for one object

    def test_start_in_the_middle_of_a_longer_list(self):
        # The nodes before the start and a second list that shares the tail must survive.
        values = [9, 8, 1, 2, 3, 3, 2, 1]
        for function in KEEPS_LINKS:
            with self.subTest(function=function.__name__):
                nodes = make_nodes(values)
                other = ListNode(0, nodes[5])
                self.assertIs(function(nodes[2]), True)
                self.assert_links_intact(nodes, values)
                self.assertIs(other.next, nodes[5])

    def test_repeated_calls_agree(self):
        for function in KEEPS_LINKS:
            nodes = make_nodes([1, 2, 3, 3, 2, 1])
            self.assertEqual([function(nodes[0]) for _ in range(3)], [True] * 3)

    def test_links_survive_a_failed_comparison(self):
        for function in KEEPS_LINKS:
            with self.subTest(function=function.__name__):
                values = [1, 2, Explosive(), 4, Explosive(), 2, 1]
                nodes = make_nodes(values)
                with self.assertRaises(RuntimeError):
                    function(nodes[0])
                self.assert_links_intact(nodes, values)

    def test_middle_value_is_not_compared(self):
        for function in ALL:
            with self.subTest(function=function.__name__):
                nodes = make_nodes([1, Explosive(), 1])
                self.assertIs(function(nodes[0]), True)

    def test_read_only_version_never_writes(self):
        for values in ([1, 2, 3, 2, 1], [1, 2, 2, 1], [1, 2, 3, 4]):
            nodes = make_nodes(values, FrozenNode)
            FrozenNode.frozen = True
            try:
                answer = is_palindrome_read_only(nodes[0])
            finally:
                FrozenNode.frozen = False
            self.assertIs(answer, values == values[::-1])

    def test_cycle_is_rejected_and_left_alone(self):
        for function in ALL:
            for length in range(1, 8):
                for target in range(length):
                    with self.subTest(function=function.__name__, length=length, target=target):
                        nodes = make_nodes([1] * length)
                        nodes[-1].next = nodes[target]
                        before = [node.next for node in nodes]
                        with self.assertRaises(ValueError):
                            function(nodes[0])
                        for node, link in zip(nodes, before):
                            self.assertIs(node.next, link)

    def test_long_list(self):
        for length in (100_000, 100_001):
            values = [min(i, length - 1 - i) for i in range(length)]
            for function in (is_palindrome, is_palindrome_restoring):
                with self.subTest(function=function.__name__, length=length):
                    self.assertIs(function(make_nodes(values)[0]), True)

    def test_extra_memory_does_not_grow(self):
        for function, length in (
            (is_palindrome, 20_000),
            (is_palindrome_restoring, 20_000),
            (is_palindrome_read_only, 2_000),
        ):
            with self.subTest(function=function.__name__):
                nodes = make_nodes([0] * length)
                tracemalloc.start()
                try:
                    function(nodes[0])
                    peak = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                # A copy of 2,000 references alone would need about 16,000 bytes.
                self.assertLess(peak, 8_000)


if __name__ == "__main__":
    unittest.main()
