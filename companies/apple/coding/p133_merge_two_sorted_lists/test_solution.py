"""Tests for p133. Run with: practicebank test p133 --target solution"""
import itertools
import random
import signal
import unittest

from solution import (
    ListNode,
    merge_arrays,
    merge_into,
    merge_lists,
    merge_lists_copy,
    merge_lists_distinct,
)


class TimedTestCase(unittest.TestCase):
    """Fails a test that hangs, because a bad link update can make a list circular."""

    def setUp(self):
        if hasattr(signal, "SIGALRM"):  # not available on Windows
            def on_alarm(signum, frame):
                raise AssertionError("the test ran for more than 5 seconds")
            previous = signal.signal(signal.SIGALRM, on_alarm)
            self.addCleanup(signal.signal, signal.SIGALRM, previous)
            signal.alarm(5)
            self.addCleanup(signal.alarm, 0)  # cleanups run in reverse, so this one is first


def build(values):
    """Return the nodes of a linked list that holds values, in order."""
    nodes = [ListNode(v) for v in values]
    for left, right in zip(nodes, nodes[1:]):
        left.next = right
    return nodes


def head_of(nodes):
    return nodes[0] if nodes else None


def walk(head, limit=1_000_000):
    """Return the nodes from head on, and fail instead of looping forever."""
    nodes = []
    while head is not None:
        nodes.append(head)
        if len(nodes) > limit:
            raise AssertionError("the list does not end")
        head = head.next
    return nodes


def values_of(head, limit=1_000_000):
    return [node.value for node in walk(head, limit)]


def brute_nodes(a, b):
    """Stable selection: repeatedly take the earliest smallest node of a + b."""
    pool = a + b
    order = []
    while pool:
        best = 0
        for i in range(1, len(pool)):
            if pool[i].value < pool[best].value:
                best = i
        order.append(pool.pop(best))
    return order


EXAMPLES = [
    # The first three come from the source.
    ([1, 2, 4], [1, 3, 4], [1, 1, 2, 3, 4, 4]),
    ([], [], []),
    ([], [0], [0]),
    ([1, 3, 5], [2, 3, 8, 9], [1, 2, 3, 3, 5, 8, 9]),
    ([7, 8], [-2, -2, 4], [-2, -2, 4, 7, 8]),
]


class MergeListsTest(TimedTestCase):
    def check(self, a_values, b_values):
        a, b = build(a_values), build(b_values)
        expected = brute_nodes(a, b)
        result = walk(merge_lists(head_of(a), head_of(b)), len(expected) + 1)
        self.assertEqual([n.value for n in result], [n.value for n in expected])
        # The same node objects must appear, in the stable order.
        self.assertEqual([id(n) for n in result], [id(n) for n in expected])

    def test_examples(self):
        for a, b, expected in EXAMPLES:
            with self.subTest(a=a, b=b):
                head = merge_lists(head_of(build(a)), head_of(build(b)))
                self.assertEqual(values_of(head), expected)
                self.check(a, b)

    def test_both_empty_returns_none(self):
        self.assertIsNone(merge_lists(None, None))

    def test_one_empty_returns_other_head(self):
        nodes = build([1, 2])
        self.assertIs(merge_lists(nodes[0], None), nodes[0])
        self.assertIs(merge_lists(None, nodes[0]), nodes[0])
        self.assertEqual(values_of(nodes[0]), [1, 2])

    def test_first_example_keeps_the_tie_order(self):
        a, b = build([1, 2, 4]), build([1, 3, 4])
        result = walk(merge_lists(a[0], b[0]))
        expected = [a[0], b[0], a[1], b[1], a[2], b[2]]
        self.assertEqual([id(n) for n in result], [id(n) for n in expected])

    def test_largest_stated_size(self):
        self.check([-100] * 25 + [100] * 25, list(range(-100, 100, 4)))
        self.check([100] * 50, [-100] * 50)

    def test_ties_prefer_list1(self):
        a, b = build([3, 3]), build([3, 3])
        result = walk(merge_lists(a[0], b[0]))
        self.assertEqual([id(n) for n in result], [id(n) for n in a + b])

    def test_disjoint_ranges_and_single_nodes(self):
        for a, b in [([1, 2], [3, 4]), ([3, 4], [1, 2]), ([1], [1]), ([2], [1]),
                     ([1, 2], [2, 3]), ([0], [-1, 0, 1])]:
            with self.subTest(a=a, b=b):
                self.check(a, b)

    def test_unsorted_raises_and_changes_nothing(self):
        for a_values, b_values in [([2, 1], [0]), ([0], [2, 1]), ([1, 5, 4], [2]),
                                   ([2, 1], []), ([], [2, 1])]:
            with self.subTest(a=a_values, b=b_values):
                a, b = build(a_values), build(b_values)
                with self.assertRaises(ValueError):
                    merge_lists(head_of(a), head_of(b))
                self.assertEqual(values_of(head_of(a), 10), a_values)
                self.assertEqual(values_of(head_of(b), 10), b_values)

    def test_shared_nodes_raise_and_change_nothing(self):
        same = build([1, 2])
        with self.assertRaises(ValueError):
            merge_lists(same[0], same[0])
        self.assertEqual(values_of(same[0], 10), [1, 2])

        shared = build([5, 6])
        a, b = ListNode(1, shared[0]), ListNode(2, shared[0])
        with self.assertRaises(ValueError):
            merge_lists(a, b)
        self.assertEqual(values_of(a, 10), [1, 5, 6])
        self.assertEqual(values_of(b, 10), [2, 5, 6])

    def test_zero_and_negative_ties_across_runs(self):
        # Runs of equal values meet at the ends of both lists.
        for a, b in [([-1, 0, 0], [0, 0, 0]), ([0, 0], [-3, 0]), ([-5, -5], [-5, -4]),
                     ([-1, -1, 7], [-1, 7, 7])]:
            with self.subTest(a=a, b=b):
                self.check(a, b)
                self.check(b, a)

    def test_unsorted_only_at_the_last_node(self):
        a, b = build([1, 2, 3, 2]), build([9])
        with self.assertRaises(ValueError):
            merge_lists(a[0], b[0])
        self.assertEqual(values_of(a[0], 10), [1, 2, 3, 2])
        self.assertEqual(values_of(b[0], 10), [9])

    def test_shared_last_node_only(self):
        end = ListNode(9)
        a, b = ListNode(1, ListNode(2, end)), end
        with self.assertRaises(ValueError):
            merge_lists(a, b)
        self.assertEqual(values_of(a, 10), [1, 2, 9])

    def test_every_pair_of_short_lists(self):
        shapes = [list(values) for size in range(4)
                  for values in itertools.combinations_with_replacement(range(3), size)]
        for a in shapes:
            for b in shapes:
                self.check(a, b)

    def test_results_can_be_merged_again(self):
        lists = [build(v) for v in ([1, 5], [1, 4], [1, 1, 6], [4, 5])]
        a, b, c, d = (nodes[0] for nodes in lists)
        result = walk(merge_lists(merge_lists(a, b), merge_lists(c, d)), 10)
        expected = brute_nodes(lists[0] + lists[1], lists[2] + lists[3])
        self.assertEqual([id(n) for n in result], [id(n) for n in expected])

    def test_long_lists(self):
        n = 100_000
        a, b = build(range(0, 2 * n, 2)), build(range(1, 2 * n, 2))
        self.assertEqual(values_of(merge_lists(a[0], b[0])), list(range(2 * n)))

    def test_random_against_brute_force(self):
        rng = random.Random(47)
        for _ in range(1500):
            a = sorted(rng.randint(-5, 5) for _ in range(rng.randint(0, 9)))
            b = sorted(rng.randint(-5, 5) for _ in range(rng.randint(0, 9)))
            self.check(a, b)


class MergeListsCopyTest(TimedTestCase):
    def test_examples_and_inputs_intact(self):
        for a_values, b_values, expected in EXAMPLES:
            with self.subTest(a=a_values, b=b_values):
                a, b = build(a_values), build(b_values)
                result = walk(merge_lists_copy(head_of(a), head_of(b)))
                self.assertEqual([n.value for n in result], expected)
                self.assertEqual([id(n) for n in walk(head_of(a))], [id(n) for n in a])
                self.assertEqual([id(n) for n in walk(head_of(b))], [id(n) for n in b])
                self.assertFalse({id(n) for n in result} & {id(n) for n in a + b})

    def test_shared_nodes_are_allowed(self):
        nodes = build([1, 2])
        self.assertEqual(values_of(merge_lists_copy(nodes[0], nodes[0])), [1, 1, 2, 2])
        self.assertEqual(values_of(nodes[0]), [1, 2])

    def test_unsorted_raises(self):
        for a, b in [([2, 1], []), ([], [2, 1])]:
            with self.assertRaises(ValueError):
                merge_lists_copy(head_of(build(a)), head_of(build(b)))

    def test_random(self):
        rng = random.Random(48)
        for _ in range(500):
            a = sorted(rng.randint(-5, 5) for _ in range(rng.randint(0, 9)))
            b = sorted(rng.randint(-5, 5) for _ in range(rng.randint(0, 9)))
            head = merge_lists_copy(head_of(build(a)), head_of(build(b)))
            self.assertEqual(values_of(head), sorted(a + b))


class MergeListsDistinctTest(TimedTestCase):
    def check(self, a_values, b_values):
        a, b = build(a_values), build(b_values)
        expected, seen = [], set()
        for node in brute_nodes(a, b):
            if node.value not in seen:
                seen.add(node.value)
                expected.append(node)
        result = walk(merge_lists_distinct(head_of(a), head_of(b)), len(a) + len(b) + 1)
        self.assertEqual([n.value for n in result], [n.value for n in expected])
        self.assertEqual([id(n) for n in result], [id(n) for n in expected])

    def test_question_example(self):
        a, b = build([1, 1, 2]), build([2, 3])
        self.assertEqual(values_of(merge_lists_distinct(a[0], b[0])), [1, 2, 3])

    def test_edges(self):
        self.assertIsNone(merge_lists_distinct(None, None))
        for a, b in [([4, 4, 4], [4, 4]), ([], [1, 1]), ([1, 1], []), ([1], [2])]:
            with self.subTest(a=a, b=b):
                self.check(a, b)

    def test_bad_inputs_raise(self):
        with self.assertRaises(ValueError):
            merge_lists_distinct(build([2, 1])[0], None)
        nodes = build([1, 2])
        with self.assertRaises(ValueError):
            merge_lists_distinct(nodes[0], nodes[0])

    def test_random(self):
        rng = random.Random(49)
        for _ in range(500):
            self.check(sorted(rng.randint(-3, 3) for _ in range(rng.randint(0, 8))),
                       sorted(rng.randint(-3, 3) for _ in range(rng.randint(0, 8))))


class ArrayTest(TimedTestCase):
    def test_merge_arrays_examples(self):
        self.assertEqual(merge_arrays([1, 4], [2, 4, 6]), [1, 2, 4, 4, 6])
        for a, b, expected in EXAMPLES:
            with self.subTest(a=a, b=b):
                self.assertEqual(merge_arrays(a, b), expected)

    def test_merge_arrays_returns_new_list(self):
        a = [1, 2]
        result = merge_arrays(a, [])
        self.assertEqual(result, [1, 2])
        self.assertIsNot(result, a)

    def test_merge_arrays_unsorted_raises(self):
        for a, b in [([2, 1], []), ([], [2, 1]), ([1, 3, 2], [0])]:
            with self.assertRaises(ValueError):
                merge_arrays(a, b)

    def test_merge_into_examples(self):
        for target, count, extra, expected in [
            ([2, 5, 0, 0], 2, [1, 5], [1, 2, 5, 5]),
            ([9, 9], 0, [1, 2], [1, 2]),
            ([1, 2], 2, [], [1, 2]),
            ([], 0, [], []),
            ([4, 5, 0], 2, [1], [1, 4, 5]),
            ([-2, 0, None, None], 2, [-2, 0], [-2, -2, 0, 0]),  # free space is never read
        ]:
            with self.subTest(target=list(target), extra=extra):
                self.assertIsNone(merge_into(target, count, extra))
                self.assertEqual(target, expected)

    def test_merge_into_bad_inputs_change_nothing(self):
        for target, count, extra in [
            ([1], -1, [1, 2]),        # negative count, although the lengths add up
            ([1, 0], 1, []),          # too much room
            ([1, 0], 1, [2, 3]),      # too little room
            ([2, 1, 0], 2, [3]),      # unsorted target
            ([1, 0, 0], 1, [3, 2]),   # unsorted extra
        ]:
            with self.subTest(target=target, count=count, extra=extra):
                before = list(target)
                with self.assertRaises(ValueError):
                    merge_into(target, count, extra)
                self.assertEqual(target, before)

    def test_random(self):
        rng = random.Random(50)
        for _ in range(1000):
            a = sorted(rng.randint(-5, 5) for _ in range(rng.randint(0, 9)))
            b = sorted(rng.randint(-5, 5) for _ in range(rng.randint(0, 9)))
            a_before, b_before = list(a), list(b)
            expected = sorted(a + b)
            self.assertEqual(merge_arrays(a, b), expected)
            target = a + [rng.randint(-9, 9) for _ in b]
            merge_into(target, len(a), b)
            self.assertEqual(target, expected)
            self.assertEqual((a, b), (a_before, b_before))


if __name__ == "__main__":
    unittest.main()
