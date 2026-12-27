"""Tests for l054: Merge two sorted linked lists."""
import random
import unittest

from solution import (
    ListNode,
    merge_as_copy,
    merge_descending,
    merge_many,
    merge_two_sorted,
    merge_unique,
)

REUSING = (merge_two_sorted, merge_unique, merge_descending)
PAIR_FUNCTIONS = REUSING + (merge_as_copy,)

EXAMPLES = [
    ([1, 4, 6], [2, 3, 7, 9], [1, 2, 3, 4, 6, 7, 9]),
    ([2, 5], [2, 2, 5], [2, 2, 2, 5, 5]),
    ([1, 2], [8, 9], [1, 2, 8, 9]),
    ([], [-3, 0], [-3, 0]),
    ([], [], []),
]


def build(values):
    """Return the nodes of a new linked list as a Python list."""
    nodes = [ListNode(v) for v in values]
    for left, right in zip(nodes, nodes[1:]):
        left.next = right
    return nodes


def first(nodes):
    return nodes[0] if nodes else None


def walk(head, limit=300_000):
    """Return the nodes from head to the end, and fail if the list looks endless."""
    out = []
    while head is not None:
        out.append(head)
        if len(out) > limit:
            raise AssertionError("the list seems to contain a cycle")
        head = head.next
    return out


def values(head):
    return [node.value for node in walk(head)]


def brute_order(*lists):
    """All nodes, ordered by value, then by list, then by position."""
    keyed = [
        (node.value, which, position, node)
        for which, nodes in enumerate(lists)
        for position, node in enumerate(nodes)
    ]
    keyed.sort(key=lambda item: item[:3])
    return [item[3] for item in keyed]


def random_sorted(rng, longest=8):
    return sorted(rng.randint(-4, 4) for _ in range(rng.randint(0, longest)))


class NodeAssertions(unittest.TestCase):
    def assert_same_nodes(self, head, expected):
        self.assertEqual([id(n) for n in walk(head)], [id(n) for n in expected])


class BaseTests(NodeAssertions):
    def test_examples(self):
        for a, b, want in EXAMPLES:
            with self.subTest(a=a, b=b):
                self.assertEqual(values(merge_two_sorted(first(build(a)), first(build(b)))), want)

    def test_second_list_empty(self):
        a = build([1, 2])
        self.assert_same_nodes(merge_two_sorted(a[0], None), a)

    def test_ties_take_a_first_and_reuse_nodes(self):
        a, b = build([2, 5]), build([2, 2, 5])
        self.assert_same_nodes(merge_two_sorted(a[0], b[0]), [a[0], b[0], b[1], a[1], b[2]])

    def test_b_entirely_before_a(self):
        a, b = build([8, 9]), build([1, 2])
        self.assert_same_nodes(merge_two_sorted(a[0], b[0]), b + a)

    def test_touching_ends(self):
        a, b = build([1, 3]), build([3, 4])
        self.assert_same_nodes(merge_two_sorted(a[0], b[0]), a + b)
        a, b = build([3, 4]), build([1, 3])
        self.assert_same_nodes(merge_two_sorted(a[0], b[0]), [b[0], a[0], b[1], a[1]])

    def test_random_against_brute_force(self):
        rng = random.Random(54)
        for _ in range(3000):
            a, b = build(random_sorted(rng)), build(random_sorted(rng))
            want = brute_order(a, b)
            self.assert_same_nodes(merge_two_sorted(first(a), first(b)), want)


class ValidationTests(NodeAssertions):
    def test_bad_head(self):
        for function in PAIR_FUNCTIONS:
            for bad in (0, [1, 2], "x"):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad, None)
                    with self.assertRaises(ValueError):
                        function(None, bad)
        with self.assertRaises(ValueError):
            merge_many([None, 3])

    def test_unsorted_raises_and_changes_nothing(self):
        for function in PAIR_FUNCTIONS:
            with self.subTest(function=function.__name__):
                good, bad = build([1, 5]), build([2, 4, 3])
                with self.assertRaises(ValueError):
                    function(good[0], bad[0])
                with self.assertRaises(ValueError):
                    function(bad[0], good[0])
                self.assert_same_nodes(good[0], good)
                self.assert_same_nodes(bad[0], bad)

    def test_shared_nodes_raise_and_change_nothing(self):
        for function in REUSING:
            with self.subTest(function=function.__name__):
                a = build([1, 4, 6])
                other = ListNode(2, a[2])
                with self.assertRaises(ValueError):
                    function(a[0], a[0])
                with self.assertRaises(ValueError):
                    function(a[0], other)
                self.assert_same_nodes(a[0], a)
                self.assert_same_nodes(other, [other, a[2]])

    def test_many_rejects_unsorted_and_shared(self):
        a, b = build([1, 4]), build([2, 3])
        with self.assertRaises(ValueError):
            merge_many([a[0], b[0], a[1]])
        with self.assertRaises(ValueError):
            merge_many([a[0], b[0], ListNode(9, ListNode(8))])
        self.assert_same_nodes(a[0], a)
        self.assert_same_nodes(b[0], b)


class CopyTests(NodeAssertions):
    def test_examples(self):
        for a, b, want in EXAMPLES:
            with self.subTest(a=a, b=b):
                self.assertEqual(values(merge_as_copy(first(build(a)), first(build(b)))), want)

    def test_same_list_twice(self):
        a = build([1, 2])
        self.assertEqual(values(merge_as_copy(a[0], a[0])), [1, 1, 2, 2])
        self.assert_same_nodes(a[0], a)

    def test_random_inputs_unchanged_and_nodes_new(self):
        rng = random.Random(1)
        for _ in range(1000):
            a, b = build(random_sorted(rng)), build(random_sorted(rng))
            result = walk(merge_as_copy(first(a), first(b)))
            self.assertEqual([n.value for n in result], sorted(n.value for n in a + b))
            self.assert_same_nodes(first(a), a)
            self.assert_same_nodes(first(b), b)
            self.assertFalse({id(n) for n in result} & {id(n) for n in a + b})


class UniqueTests(NodeAssertions):
    def test_literals(self):
        cases = [
            ([2, 5], [2, 2, 5], [2, 5]),
            ([1, 1, 1], [], [1]),
            ([0], [0], [0]),
            ([1, 3], [2, 3, 3], [1, 2, 3]),
            ([], [], []),
        ]
        for a, b, want in cases:
            with self.subTest(a=a, b=b):
                self.assertEqual(values(merge_unique(first(build(a)), first(build(b)))), want)

    def test_random_kept_and_dropped_nodes(self):
        rng = random.Random(2)
        for _ in range(1500):
            a, b = build(random_sorted(rng)), build(random_sorted(rng))
            kept, dropped = [], []
            for node in brute_order(a, b):
                repeat = kept and kept[-1].value == node.value
                (dropped if repeat else kept).append(node)
            self.assert_same_nodes(merge_unique(first(a), first(b)), kept)
            self.assertTrue(all(node.next is None for node in dropped))


class DescendingTests(NodeAssertions):
    def test_literals(self):
        for a, b, want in EXAMPLES:
            with self.subTest(a=a, b=b):
                got = values(merge_descending(first(build(a)), first(build(b))))
                self.assertEqual(got, want[::-1])

    def test_tie_puts_b_first(self):
        a, b = build([3]), build([3])
        self.assert_same_nodes(merge_descending(a[0], b[0]), [b[0], a[0]])

    def test_random_is_exact_reverse(self):
        rng = random.Random(3)
        for _ in range(1500):
            a, b = build(random_sorted(rng)), build(random_sorted(rng))
            want = brute_order(a, b)[::-1]
            self.assert_same_nodes(merge_descending(first(a), first(b)), want)


class ManyTests(NodeAssertions):
    def test_no_nodes(self):
        self.assertIsNone(merge_many([]))
        self.assertIsNone(merge_many([None, None]))

    def test_one_list(self):
        a = build([1, 1, 2])
        self.assert_same_nodes(merge_many([a[0]]), a)

    def test_ties_follow_list_order_and_any_iterable_works(self):
        a, b, c = build([5]), build([5, 5]), build([1, 5])
        got = merge_many(head for head in (a[0], None, b[0], c[0]))
        self.assert_same_nodes(got, [c[0], a[0], b[0], b[1], c[1]])

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(1500):
            lists = [build(random_sorted(rng, 5)) for _ in range(rng.randint(0, 6))]
            want = brute_order(*lists)
            self.assert_same_nodes(merge_many([first(nodes) for nodes in lists]), want)


class LongListTests(NodeAssertions):
    def test_long_lists(self):
        size = 100_000
        evens, odds = range(0, 2 * size, 2), range(1, 2 * size, 2)
        want = list(range(2 * size))
        for function in PAIR_FUNCTIONS:
            with self.subTest(function=function.__name__):
                got = values(function(build(evens)[0], build(odds)[0]))
                self.assertEqual(got, want[::-1] if function is merge_descending else want)
        self.assertEqual(values(merge_many([build(evens)[0], build(odds)[0]])), want)


class AdversarialTests(NodeAssertions):
    def test_all_values_equal(self):
        a, b = build([0] * 5), build([0] * 4)
        self.assert_same_nodes(merge_two_sorted(a[0], b[0]), a + b)
        a, b = build([0] * 5), build([0] * 4)
        self.assert_same_nodes(merge_unique(a[0], b[0]), [a[0]])
        self.assertTrue(all(node.next is None for node in a + b))

    def test_values_beyond_float_precision(self):
        big = 2 ** 53
        a, b = build([big + 1]), build([big, big + 2])
        self.assert_same_nodes(merge_two_sorted(a[0], b[0]), [b[0], a[0], b[1]])

    def test_many_single_nodes_with_one_value(self):
        # Index 10 must come after index 9, and nodes must never be compared.
        lists = [build([7]) for _ in range(2_000)]
        want = [nodes[0] for nodes in lists]
        self.assert_same_nodes(merge_many([nodes[0] for nodes in lists]), want)

    def test_share_only_the_last_node_through_many_lists(self):
        end = ListNode(9)
        heads = [ListNode(1, end), None, ListNode(2), ListNode(3, end)]
        with self.assertRaises(ValueError):
            merge_many(heads)
        self.assertIs(heads[0].next, end)
        self.assertIs(heads[3].next, end)
        self.assertIsNone(end.next)


if __name__ == "__main__":
    unittest.main()
