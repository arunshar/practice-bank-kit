import itertools
import random
import unittest

from solution import (
    ListNode,
    iter_merge_unique,
    merge_k_linked_lists,
    merge_k_unique,
    merge_three_unique,
)


def brute_unique(arrays):
    """Repeatedly look for the smallest value not used yet, with no merging."""
    left = [value for array in arrays for value in array]
    result = []
    while left:
        smallest = min(left)
        result.append(smallest)
        left = [value for value in left if value != smallest]
    return result


def random_sorted(rng, max_length, low, high):
    return sorted(rng.randint(low, high) for _ in range(rng.randint(0, max_length)))


def build(values):
    """Return the nodes of a new linked list, in order."""
    nodes = [ListNode(value) for value in values]
    for left, right in zip(nodes, nodes[1:]):
        left.next = right
    return nodes


def head_of(nodes):
    return nodes[0] if nodes else None


def walk(head, limit):
    """Return the nodes from head, and fail if there are more than limit."""
    nodes = []
    while head is not None:
        nodes.append(head)
        if len(nodes) > limit:
            raise AssertionError("the list is too long or has a cycle")
        head = head.next
    return nodes


THREE_CASES = [
    ([1, 2, 2, 5], [1, 3, 5], [2, 4, 5], [1, 2, 3, 4, 5]),  # source example
    ([], [], [], []),
    ([7, 7, 7], [7], [7, 7], [7]),
    ([], [-3, 0], [-3, -3, 8], [-3, 0, 8]),
    ([1, 2], [3, 4], [5, 6], [1, 2, 3, 4, 5, 6]),
    ([5, 6], [3, 4], [1, 2], [1, 2, 3, 4, 5, 6]),
    ([0], [], [], [0]),
    ([], [0], [], [0]),
    ([], [], [0, 0], [0]),
    ([-1, -1], [-2], [], [-2, -1]),
    ([1, 1, 1, 9], [9, 9], [1, 9], [1, 9]),
]


class MergeThreeTests(unittest.TestCase):
    def test_table(self):
        for a, b, c, expected in THREE_CASES:
            with self.subTest(a=a, b=b, c=c):
                self.assertEqual(merge_three_unique(a, b, c), expected)

    def test_argument_order_does_not_matter(self):
        for order in itertools.permutations([[1, 2, 2, 5], [1, 3, 5], [2, 4, 5]]):
            self.assertEqual(merge_three_unique(*order), [1, 2, 3, 4, 5])

    def test_values_at_integer_limits(self):
        top = 2**63 - 1
        huge = 10**400
        self.assertEqual(
            merge_three_unique([-huge, top], [top, huge], [2**31 - 1]),
            [-huge, 2**31 - 1, top, huge],
        )

    def test_inputs_do_not_change(self):
        a, b, c = [1, 1], [1, 2], [3]
        result = merge_three_unique(a, b, c)
        result.append(99)
        self.assertEqual((a, b, c), ([1, 1], [1, 2], [3]))

    def test_accepts_tuples(self):
        self.assertEqual(merge_three_unique((1, 2), (2,), ()), [1, 2])

    def test_decreasing_input_is_rejected(self):
        for position in range(3):
            for bad in ([2, 1], [1, 2, 3, 2], [0, -1]):
                arrays = [[1], [1], [1]]
                arrays[position] = bad
                with self.subTest(arrays=arrays):
                    with self.assertRaises(ValueError):
                        merge_three_unique(*arrays)

    def test_random_against_brute_force(self):
        rng = random.Random(71)
        for _ in range(3000):
            arrays = [random_sorted(rng, 8, -5, 5) for _ in range(3)]
            self.assertEqual(merge_three_unique(*arrays), brute_unique(arrays), arrays)

    def test_large_input(self):
        n = 50_000
        result = merge_three_unique(
            list(range(0, 3 * n, 3)), list(range(1, 3 * n, 3)), list(range(2, 3 * n, 3))
        )
        self.assertEqual(result, list(range(3 * n)))


class MergeKTests(unittest.TestCase):
    def test_same_answers_as_three(self):
        for a, b, c, expected in THREE_CASES:
            with self.subTest(a=a, b=b, c=c):
                self.assertEqual(merge_k_unique([a, b, c]), expected)

    def test_small_k(self):
        self.assertEqual(merge_k_unique([]), [])
        self.assertEqual(merge_k_unique([[]]), [])
        self.assertEqual(merge_k_unique([[0, 0, 4]]), [0, 4])

    def test_decreasing_input_is_rejected(self):
        for arrays in ([[2, 1]], [[1], [5, 5, 4]], [[], [0, -1], [3]]):
            with self.subTest(arrays=arrays):
                with self.assertRaises(ValueError):
                    merge_k_unique(arrays)

    def test_inputs_do_not_change(self):
        arrays = [[1, 1], [1, 2]]
        merge_k_unique(arrays)
        self.assertEqual(arrays, [[1, 1], [1, 2]])

    def test_random_against_brute_force(self):
        rng = random.Random(710)
        for _ in range(2000):
            arrays = [random_sorted(rng, 6, -6, 6) for _ in range(rng.randint(0, 7))]
            self.assertEqual(merge_k_unique(arrays), brute_unique(arrays), arrays)

    def test_many_arrays(self):
        arrays = [list(range(start, 60_000, 2_000)) for start in range(2_000)]
        self.assertEqual(merge_k_unique(arrays), list(range(60_000)))


class StreamTests(unittest.TestCase):
    def test_endless_streams(self):
        merged = iter_merge_unique([itertools.count(0, 2), itertools.count(0, 3)])
        self.assertEqual(list(itertools.islice(merged, 6)), [0, 2, 3, 4, 6, 8])

    def test_empty_streams(self):
        self.assertEqual(list(iter_merge_unique([])), [])
        self.assertEqual(list(iter_merge_unique([iter([]), iter([])])), [])

    def test_drop_raises_when_reached(self):
        merged = iter_merge_unique([iter([1, 5, 2]), iter([3])])
        seen = []
        with self.assertRaises(ValueError):
            for value in merged:
                seen.append(value)
        self.assertEqual(seen, [1, 3, 5])


class LinkedListTests(unittest.TestCase):
    def merge_values(self, arrays, unique):
        heads = [head_of(build(values)) for values in arrays]
        total = sum(map(len, arrays))
        nodes = walk(merge_k_linked_lists(heads, unique=unique), total)
        return [node.value for node in nodes]

    def test_keeps_repeats_by_default(self):
        heads = [head_of(build(v)) for v in ([1, 4, 5], [1, 3, 4], [2, 6])]
        nodes = walk(merge_k_linked_lists(heads), 8)
        self.assertEqual([n.value for n in nodes], [1, 1, 2, 3, 4, 4, 5, 6])

    def test_unique(self):
        self.assertEqual(
            self.merge_values([[1, 2, 2, 5], [1, 3, 5], [2, 4, 5]], True),
            [1, 2, 3, 4, 5],
        )
        self.assertEqual(self.merge_values([[0, 0], [0]], True), [0])

    def test_empty(self):
        self.assertIsNone(merge_k_linked_lists([]))
        self.assertIsNone(merge_k_linked_lists([None, None]))
        self.assertEqual(self.merge_values([[], [3], []], False), [3])

    def test_reuses_nodes_and_earlier_list_wins_ties(self):
        first, second = build([1, 1, 2]), build([1, 2])
        nodes = walk(merge_k_linked_lists([first[0], second[0]]), 5)
        wanted = [first[0], first[1], second[0], first[2], second[1]]
        self.assertEqual([id(n) for n in nodes], [id(n) for n in wanted])

    def test_unique_keeps_the_first_node(self):
        first, second = build([2, 2]), build([1, 2])
        nodes = walk(merge_k_linked_lists([first[0], second[0]], unique=True), 4)
        self.assertEqual([id(n) for n in nodes], [id(second[0]), id(first[0])])

    def test_decreasing_list_is_rejected_without_changes(self):
        good, bad = build([1, 2, 3]), build([1, 5, 4])
        with self.assertRaises(ValueError):
            merge_k_linked_lists([good[0], bad[0]])
        self.assertEqual([n.value for n in walk(good[0], 3)], [1, 2, 3])
        self.assertEqual([n.value for n in walk(bad[0], 3)], [1, 5, 4])

    def test_random_against_brute_force(self):
        rng = random.Random(7100)
        for _ in range(1000):
            arrays = [random_sorted(rng, 5, -4, 4) for _ in range(rng.randint(0, 6))]
            everything = sorted(value for array in arrays for value in array)
            self.assertEqual(self.merge_values(arrays, False), everything)
            self.assertEqual(self.merge_values(arrays, True), brute_unique(arrays))

    def test_long_list(self):
        values = list(range(20_000))
        self.assertEqual(self.merge_values([values, values], True), values)


class AdversarialTests(unittest.TestCase):
    def test_smallest_possible_drop_is_rejected(self):
        # The values fall by one at the last index, right after a repeat.
        with self.assertRaises(ValueError):
            merge_three_unique([], [-1, -1, -2], [])
        with self.assertRaises(ValueError):
            list(iter_merge_unique([iter([0, 0, -1])]))

    def test_generators_with_zeros_and_negatives(self):
        streams = ((v for v in values) for values in ([-2, 0, 0], [0], [-2, -1, 0]))
        self.assertEqual(list(iter_merge_unique(streams)), [-2, -1, 0])

    def test_long_run_of_one_value_ends_the_linked_list(self):
        lists = [build([0] * 3000), build([-1] + [0] * 3000), build([0])]
        head = merge_k_linked_lists([nodes[0] for nodes in lists], unique=True)
        self.assertEqual([n.value for n in walk(head, 2)], [-1, 0])


if __name__ == "__main__":
    unittest.main()
