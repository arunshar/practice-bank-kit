"""Tests for p132. Run with: practicebank test p132 --target solution"""
import itertools
import random
import signal
import unittest

from solution import (
    ListNode,
    iter_merged,
    merge_lists,
    merge_lists_copy,
    merge_lists_small_memory,
)

IN_PLACE = (merge_lists, merge_lists_small_memory)


class TimedTestCase(unittest.TestCase):
    """Fails a test that hangs, because a bad link update can make a list circular."""

    def setUp(self):
        if hasattr(signal, "SIGALRM"):  # not available on Windows
            def on_alarm(signum, frame):
                raise AssertionError("the test ran for more than 5 seconds")
            previous = signal.signal(signal.SIGALRM, on_alarm)
            self.addCleanup(signal.signal, signal.SIGALRM, previous)
            # The timer repeats, because subTest catches the first error and goes on.
            signal.setitimer(signal.ITIMER_REAL, 5, 5)
            # Cleanups run in reverse, so the timer stops before the handler goes back.
            self.addCleanup(signal.setitimer, signal.ITIMER_REAL, 0)


def build(values):
    """Return the nodes of a linked list that holds values, in order."""
    nodes = [ListNode(v) for v in values]
    for left, right in zip(nodes, nodes[1:]):
        left.next = right
    return nodes


def heads_of(lists):
    return [nodes[0] if nodes else None for nodes in lists]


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


def ids(nodes):
    return [id(node) for node in nodes]


def brute_nodes(lists):
    """Repeatedly take the earliest smallest node of all the lists joined in order."""
    pool = [node for nodes in lists for node in nodes]
    order = []
    while pool:
        best = 0
        for i in range(1, len(pool)):
            if pool[i].value < pool[best].value:
                best = i
        order.append(pool.pop(best))
    return order


def random_lists(rng):
    return [sorted(rng.randint(-4, 4) for _ in range(rng.randint(0, 5)))
            for _ in range(rng.randint(0, 9))]


EXAMPLES = [
    # The first three come from the source.
    ([[1, 4, 5], [1, 3, 4], [2, 6]], [1, 1, 2, 3, 4, 4, 5, 6]),
    ([], []),
    ([[]], []),
    ([[2, 5, 9], [1, 5], [], [3, 4, 10]], [1, 2, 3, 4, 5, 5, 9, 10]),
    ([[], []], []),
    ([[0], [-3, 0], [-3]], [-3, -3, 0, 0]),
]

EDGES = [
    [[7]],
    [[1, 1, 2]],
    [[], [1, 2], []],
    [[], [], [3]],
    [[5, 6], [3, 4], [1, 2]],
    [[1, 2], [3, 4], [5, 6]],
    [[4, 4], [4, 4], [4, 4], [4], [4]],
    [[0, 0, 0], [0], [-1, 0], [0, 1]],
    [[1], [1, 2, 3, 4, 5, 6, 7, 8, 9]],
]


class InPlaceTest(TimedTestCase):
    def check(self, lists_of_values):
        for merge in IN_PLACE:
            with self.subTest(merge=merge.__name__, lists=lists_of_values):
                lists = [build(values) for values in lists_of_values]
                expected = brute_nodes(lists)
                result = walk(merge(heads_of(lists)), len(expected) + 1)
                self.assertEqual([n.value for n in result], [n.value for n in expected])
                # The same node objects must appear, in the order that the tie rule fixes.
                self.assertEqual(ids(result), ids(expected))

    def test_examples(self):
        for lists, expected in EXAMPLES:
            for merge in IN_PLACE:
                with self.subTest(merge=merge.__name__, lists=lists):
                    head = merge(heads_of([build(v) for v in lists]))
                    self.assertEqual(values_of(head), expected)
            self.check(lists)

    def test_no_nodes_returns_none(self):
        for merge in IN_PLACE:
            for heads in ([], [None], [None, None, None]):
                self.assertIsNone(merge(heads))

    def test_edges(self):
        for lists in EDGES:
            self.check(lists)

    def test_ties_for_every_number_of_lists(self):
        for k in range(1, 18):
            self.check([[1, 1, 2]] * k)

    def test_merge_lists_keeps_the_array(self):
        lists = [build([3, 4]), [], build([1, 9])]
        heads = heads_of(lists)
        before = list(heads)
        merge_lists(heads)
        self.assertEqual(len(heads), 3)
        self.assertTrue(all(x is y for x, y in zip(heads, before)))

    def test_merge_lists_accepts_a_tuple(self):
        self.assertEqual(values_of(merge_lists((ListNode(2), None, ListNode(1)))), [1, 2])

    def test_unsorted_raises_and_changes_nothing(self):
        for merge in IN_PLACE:
            for lists_of_values in ([[2, 1]], [[0, 5], [1, 2, 1]], [[3], [], [1, 0], [2]]):
                with self.subTest(merge=merge.__name__, lists=lists_of_values):
                    lists = [build(v) for v in lists_of_values]
                    heads = heads_of(lists)
                    before = list(heads)
                    with self.assertRaises(ValueError):
                        merge(heads)
                    self.assertTrue(all(x is y for x, y in zip(heads, before)))
                    for nodes, head in zip(lists, before):
                        self.assertEqual(ids(walk(head, 10)), ids(nodes))

    def test_shared_nodes_raise_and_change_nothing(self):
        for merge in IN_PLACE:
            with self.subTest(merge=merge.__name__):
                same = build([1, 2])
                with self.assertRaises(ValueError):
                    merge([same[0], ListNode(0), same[0]])
                self.assertEqual(values_of(same[0], 10), [1, 2])

                end = ListNode(9)  # only the last node is shared, by lists that are far apart
                a, b, c = ListNode(1, ListNode(2, end)), ListNode(5), end
                with self.assertRaises(ValueError):
                    merge([a, None, b, c])
                self.assertEqual(values_of(a, 10), [1, 2, 9])
                self.assertEqual(values_of(b, 10), [5])

    def test_neighboring_large_integers(self):
        # These values become equal if they are turned into floats.
        big = 2**53
        self.check([[big, big + 1], [-big - 1, big + 1], [-big, big]])

    def test_first_example_keeps_the_tie_order(self):
        for merge in IN_PLACE:
            with self.subTest(merge=merge.__name__):
                a, b, c = build([1, 4, 5]), build([1, 3, 4]), build([2, 6])
                result = walk(merge([a[0], b[0], c[0]]), 9)
                self.assertEqual(ids(result), ids([a[0], b[0], c[0], b[1], a[1], b[2], a[2], c[1]]))

    def test_largest_stated_sizes(self):
        long_lists = [[40 * j - 10_000 + i for j in range(500)] for i in range(20)]
        short_lists = [[7 * i % 20_001 - 10_000] for i in range(10_000)]
        for lists_of_values in (long_lists, short_lists):
            expected = sorted(v for values in lists_of_values for v in values)
            self.assertEqual(len(expected), 10_000)
            for merge in IN_PLACE:
                with self.subTest(merge=merge.__name__, k=len(lists_of_values)):
                    head = merge(heads_of([build(values) for values in lists_of_values]))
                    self.assertEqual(values_of(head), expected)

    def test_every_small_array_of_lists(self):
        shapes = [[], [0], [1], [0, 0], [0, 1], [1, 1]]
        for k in range(4):
            for lists in itertools.product(shapes, repeat=k):
                self.check(list(lists))

    def test_results_can_be_merged_again(self):
        for merge in IN_PLACE:
            with self.subTest(merge=merge.__name__):
                lists = [build(v) for v in ([1, 5], [1, 4], [1, 1, 6], [], [4, 5])]
                heads = heads_of(lists)
                left, right = merge(heads[:2]), merge(heads[2:])
                result = walk(merge([left, right]), 10)
                self.assertEqual(ids(result), ids(brute_nodes(lists)))

    def test_many_short_lists(self):
        k = 10_000
        for merge in IN_PLACE:
            with self.subTest(merge=merge.__name__):
                lists = [build([k - i, 2 * k - i]) for i in range(k)]
                self.assertEqual(values_of(merge(heads_of(lists))), list(range(1, 2 * k + 1)))

    def test_long_lists(self):
        n = 100_000  # deep enough to break a method that recurses once per node
        for merge in IN_PLACE:
            with self.subTest(merge=merge.__name__):
                lists = [build(range(r, 2 * n, 2)) for r in range(2)]
                self.assertEqual(values_of(merge(heads_of(lists))), list(range(2 * n)))

    def test_random_against_brute_force(self):
        rng = random.Random(51)
        for _ in range(1000):
            self.check(random_lists(rng))


class CopyTest(TimedTestCase):
    def test_result_is_new_and_inputs_are_intact(self):
        for lists_of_values in [lists for lists, _ in EXAMPLES] + EDGES:
            with self.subTest(lists=lists_of_values):
                lists = [build(v) for v in lists_of_values]
                heads = heads_of(lists)
                before = list(heads)
                result = walk(merge_lists_copy(heads))
                self.assertEqual([n.value for n in result], sorted(sum(lists_of_values, [])))
                self.assertTrue(all(x is y for x, y in zip(heads, before)))
                for nodes, head in zip(lists, before):
                    self.assertEqual(ids(walk(head)), ids(nodes))
                self.assertFalse(set(ids(result)) & {i for nodes in lists for i in ids(nodes)})

    def test_shared_nodes_are_allowed(self):
        nodes = build([1, 2])
        self.assertEqual(values_of(merge_lists_copy([nodes[0], nodes[0], nodes[1]])),
                         [1, 1, 2, 2, 2])
        self.assertEqual(values_of(nodes[0]), [1, 2])

    def test_unsorted_raises(self):
        for lists in ([[2, 1]], [[], [0, 3, 2]]):
            with self.assertRaises(ValueError):
                merge_lists_copy(heads_of([build(v) for v in lists]))

    def test_random(self):
        rng = random.Random(52)
        for _ in range(500):
            lists = random_lists(rng)
            head = merge_lists_copy(heads_of([build(v) for v in lists]))
            self.assertEqual(values_of(head), sorted(sum(lists, [])))


class IterMergedTest(TimedTestCase):
    def test_examples(self):
        self.assertEqual(list(iter_merged([[1, 4], [], [2, 4, 6]])), [1, 2, 4, 4, 6])
        for lists, expected in EXAMPLES:
            self.assertEqual(list(iter_merged(lists)), expected)

    def test_endless_sources(self):
        merged = iter_merged([itertools.count(0, 2), itertools.count(1, 2)])
        self.assertEqual(list(itertools.islice(merged, 7)), [0, 1, 2, 3, 4, 5, 6])

    def test_holds_at_most_one_value_per_source(self):
        outstanding = [0, 0, 0]
        worst = [0, 0, 0]

        def source(index, values):
            for value in values:
                outstanding[index] += 1
                worst[index] = max(worst[index], outstanding[index])
                yield value

        # The last digit of each value names its source.
        merged = iter_merged([source(0, [0, 10, 20, 90]), source(1, [1, 31]), source(2, [52])])
        for value in merged:
            outstanding[value % 10] -= 1
        self.assertEqual(outstanding, [0, 0, 0])
        self.assertEqual(worst, [1, 1, 1])

    def test_ties_prefer_the_smaller_index(self):
        # True == 1, so the types show which source a value came from.
        merged = list(iter_merged([[1], [True, True], [1]]))
        self.assertEqual([type(v) for v in merged], [int, bool, bool, int])
        merged = list(iter_merged([[True, True], [1]]))
        self.assertEqual([type(v) for v in merged], [bool, bool, int])

    def test_reads_nothing_beyond_what_the_caller_asks_for(self):
        reads = []

        def source(name, values):
            for value in values:
                reads.append(name)
                yield value

        merged = iter_merged([source("a", itertools.count(-5)), source("b", [100, 0])])
        self.assertEqual(reads, [])
        self.assertEqual(list(itertools.islice(merged, 3)), [-5, -4, -3])
        # The bad order inside source b is never reached.
        self.assertEqual(sorted(reads), ["a", "a", "a", "b"])

    def test_step_down_raises_after_earlier_output(self):
        merged = iter_merged([[1, 5, 4], [2]])
        self.assertEqual([next(merged), next(merged), next(merged)], [1, 2, 5])
        with self.assertRaises(ValueError):
            next(merged)

    def test_same_iterator_twice_raises_but_same_array_is_fine(self):
        shared = iter([1, 2])
        with self.assertRaises(ValueError):
            list(iter_merged([shared, shared]))
        array = [1, 2]
        self.assertEqual(list(iter_merged([array, array])), [1, 1, 2, 2])

    def test_random(self):
        rng = random.Random(53)
        for _ in range(500):
            lists = random_lists(rng)
            self.assertEqual(list(iter_merged(lists)), sorted(sum(lists, [])))


if __name__ == "__main__":
    unittest.main()
