"""Tests for b013. Inputs are built here, so a blank exercise can still import this file."""
import random
import tracemalloc
import unittest

from solution import (
    ListNode,
    from_list,
    reverse_group_order,
    reverse_k_group,
    reverse_k_group_with_tail,
    reverse_list,
    to_list,
)


def make_nodes(values):
    """Return the linked nodes for the values. The first item, if any, is the head."""
    nodes = [ListNode(v) for v in values]
    for left, right in zip(nodes, nodes[1:]):
        left.next = right
    return nodes


def head_of(nodes):
    return nodes[0] if nodes else None


def walk(head, limit):
    """Return the nodes from head. Fail when there are more than `limit`, which also catches a cycle."""
    found = []
    while head is not None:
        if len(found) == limit:
            raise AssertionError(f"more than {limit} nodes, so the list has a cycle or extra nodes")
        found.append(head)
        head = head.next
    return found


# ------------------------------------------------ brute force on plain Python lists


def chunks(items, k):
    return [items[i:i + k] for i in range(0, len(items), k)]


def brute_base(items, k):
    return [x for g in chunks(items, k) for x in (g[::-1] if len(g) == k else g)]


def brute_with_tail(items, k):
    return [x for g in chunks(items, k) for x in g[::-1]]


def brute_order(items, k):
    return [x for g in reversed(chunks(items, k)) for x in g]


def brute_order_tail_last(items, k):
    groups = chunks(items, k)
    short = groups.pop() if groups and len(groups[-1]) < k else []
    return [x for g in reversed(groups) for x in g] + short


def order_tail_last(head, k):
    return reverse_group_order(head, k, keep_short_tail_last=True)


GROUPED = [
    (reverse_k_group, brute_base),
    (reverse_k_group_with_tail, brute_with_tail),
    (reverse_group_order, brute_order),
    (order_tail_last, brute_order_tail_last),
]


class ListCase(unittest.TestCase):
    def check(self, function, values, k, expected):
        nodes = make_nodes(values)
        result = walk(function(head_of(nodes), k), len(nodes))
        self.assertEqual([n.val for n in result], expected, f"values={values} k={k}")


class TestBase(ListCase):
    def test_exact_groups(self):
        self.check(reverse_k_group, [1, 2, 3, 4, 5, 6], 3, [3, 2, 1, 6, 5, 4])
        self.check(reverse_k_group, [1, 2, 3, 4], 2, [2, 1, 4, 3])

    def test_short_tail_is_unchanged(self):
        self.check(reverse_k_group, [1, 2, 3, 4, 5], 2, [2, 1, 4, 3, 5])
        self.check(reverse_k_group, [1, 2, 3, 4, 5], 3, [3, 2, 1, 4, 5])
        self.check(reverse_k_group, [1, 2, 3, 4, 5, 6, 7], 4, [4, 3, 2, 1, 5, 6, 7])

    def test_k_one_changes_nothing(self):
        self.check(reverse_k_group, [1, 2, 3], 1, [1, 2, 3])

    def test_k_equal_to_length(self):
        self.check(reverse_k_group, [1, 2, 3, 4], 4, [4, 3, 2, 1])

    def test_k_larger_than_length(self):
        self.check(reverse_k_group, [1, 2, 3], 4, [1, 2, 3])
        self.check(reverse_k_group, [1, 2, 3], 10**9, [1, 2, 3])

    def test_empty_and_single(self):
        for k in (1, 2, 5):
            self.check(reverse_k_group, [], k, [])
            self.check(reverse_k_group, [7], k, [7])


class TestWarmUp(unittest.TestCase):
    def test_reverse_list(self):
        for n in range(6):
            nodes = make_nodes(range(n))
            result = walk(reverse_list(head_of(nodes)), n)
            self.assertEqual([id(x) for x in result], [id(x) for x in reversed(nodes)])


class TestWithTail(ListCase):
    def test_short_tail_is_reversed(self):
        self.check(reverse_k_group_with_tail, [1, 2, 3, 4, 5], 3, [3, 2, 1, 5, 4])
        self.check(reverse_k_group_with_tail, [1, 2, 3, 4, 5, 6, 7], 4, [4, 3, 2, 1, 7, 6, 5])

    def test_exact_groups_match_the_base_rule(self):
        self.check(reverse_k_group_with_tail, [1, 2, 3, 4, 5, 6], 3, [3, 2, 1, 6, 5, 4])

    def test_k_larger_than_length_reverses_all(self):
        self.check(reverse_k_group_with_tail, [1, 2, 3], 10**9, [3, 2, 1])

    def test_k_one_empty_and_single(self):
        self.check(reverse_k_group_with_tail, [1, 2, 3], 1, [1, 2, 3])
        self.check(reverse_k_group_with_tail, [], 2, [])
        self.check(reverse_k_group_with_tail, [7], 2, [7])


class TestGroupOrder(ListCase):
    def test_source_example(self):
        self.check(reverse_group_order, [1, 2, 3, 4, 5, 6], 3, [4, 5, 6, 1, 2, 3])

    def test_short_tail_moves_to_the_front(self):
        self.check(reverse_group_order, [1, 2, 3, 4, 5], 2, [5, 3, 4, 1, 2])
        self.check(reverse_group_order, [1, 2, 3, 4, 5], 3, [4, 5, 1, 2, 3])

    def test_short_tail_can_stay_last(self):
        self.check(order_tail_last, [1, 2, 3, 4, 5], 2, [3, 4, 1, 2, 5])
        self.check(order_tail_last, [1, 2, 3, 4, 5, 6, 7, 8], 3, [4, 5, 6, 1, 2, 3, 7, 8])
        self.check(order_tail_last, [1, 2, 3, 4, 5, 6], 3, [4, 5, 6, 1, 2, 3])

    def test_k_one_reverses_the_list(self):
        self.check(reverse_group_order, [1, 2, 3], 1, [3, 2, 1])
        self.check(order_tail_last, [1, 2, 3], 1, [3, 2, 1])

    def test_one_group_or_less_changes_nothing(self):
        for function in (reverse_group_order, order_tail_last):
            self.check(function, [1, 2, 3], 3, [1, 2, 3])
            self.check(function, [1, 2, 3], 4, [1, 2, 3])
            self.check(function, [], 2, [])


class TestSharedRules(unittest.TestCase):
    def test_k_below_one_raises_even_for_an_empty_list(self):
        for function, _ in GROUPED:
            for k in (0, -1, -3):
                for values in ([], [1], [1, 2, 3]):
                    nodes = make_nodes(values)
                    with self.assertRaises(ValueError):
                        function(head_of(nodes), k)
                    # A rejected call leaves the list as it was.
                    self.assertEqual([n.val for n in walk(head_of(nodes), len(values))], values)

    def test_every_small_size_relinks_the_same_nodes(self):
        for function, brute in GROUPED:
            for n in range(10):
                for k in range(1, 12):
                    nodes = make_nodes([0] * n)  # equal values, so only the node identity can tell them apart
                    result = walk(function(head_of(nodes), k), n)
                    self.assertEqual([id(x) for x in result], [id(x) for x in brute(nodes, k)],
                                     f"{function.__name__} n={n} k={k}")
                    self.assertEqual([x.val for x in nodes], [0] * n)

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(1500):
            n = rng.randint(0, 60)
            k = rng.randint(1, 65) if rng.random() < 0.3 else rng.randint(1, 6)
            values = [rng.randint(-5, 5) for _ in range(n)]
            for function, brute in GROUPED:
                nodes = make_nodes(values)
                result = walk(function(head_of(nodes), k), n)
                self.assertEqual([x.val for x in result], brute(values, k),
                                 f"{function.__name__} values={values} k={k}")
                self.assertEqual([id(x) for x in result], [id(x) for x in brute(nodes, k)])

    def test_full_reversal_links_two_variants(self):
        # Reversing every group and then the whole list gives the reversed group order.
        for n in range(9):
            for k in range(1, 10):
                nodes = make_nodes(range(n))
                head = head_of(nodes)
                for step in (lambda h: reverse_k_group_with_tail(h, k), reverse_list):
                    head = step(head)
                result = walk(head, n)
                self.assertEqual([x.val for x in result], brute_order(list(range(n)), k))

    def test_long_list_and_no_extra_list(self):
        n = 20_001
        for function, brute in GROUPED:
            for k in (2, 3, n - 1):
                nodes = make_nodes(range(n))
                head = nodes[0]
                tracemalloc.start()
                try:
                    new_head = function(head, k)
                    peak = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                # assertTrue skips the list diff, which is very slow on a list this long.
                same = [x.val for x in walk(new_head, n)] == brute(list(range(n)), k)
                self.assertTrue(same, f"{function.__name__} gives a wrong order for n={n} k={k}")
                # A list with one entry per group of two would need about 80,000 bytes.
                self.assertLess(peak, 10_000, f"{function.__name__} k={k} used {peak} extra bytes")


class TestScaffolding(unittest.TestCase):
    def test_from_list(self):
        self.assertIsNone(from_list([]))
        self.assertEqual([n.val for n in walk(from_list([4, 4, -1]), 3)], [4, 4, -1])

    def test_to_list(self):
        self.assertEqual(to_list(None), [])
        self.assertEqual(to_list(make_nodes([4, 4, -1])[0]), [4, 4, -1])

    def test_to_list_reports_a_cycle(self):
        for n in (1, 2, 3):
            nodes = make_nodes(range(n))
            for target in nodes:
                nodes[-1].next = target
                with self.assertRaises(ValueError):
                    to_list(nodes[0])


class NoCompare:
    """A value that fails the test when any code compares it or tests its truth."""

    def __eq__(self, other):
        raise AssertionError("a node value was compared")

    __hash__ = None

    def __bool__(self):
        raise AssertionError("a node value was tested for truth")


class TestAdversarial(unittest.TestCase):
    def test_values_are_never_compared(self):
        for function, brute in GROUPED:
            for n in range(1, 8):
                for k in range(1, 9):
                    nodes = make_nodes([NoCompare() for _ in range(n)])
                    result = walk(function(head_of(nodes), k), n)
                    self.assertEqual([id(x) for x in result], [id(x) for x in brute(nodes, k)])
        self.assertEqual(len(to_list(from_list([NoCompare(), NoCompare()]))), 2)

    def test_a_second_call_restores_the_list(self):
        # The group borders do not move in these two versions, so each one undoes itself.
        for function in (reverse_k_group, reverse_k_group_with_tail):
            for n in range(12):
                for k in range(1, 14):
                    nodes = make_nodes(range(n))
                    result = walk(function(function(head_of(nodes), k), k), n)
                    self.assertEqual([id(x) for x in result], [id(x) for x in nodes])

    def test_sizes_next_to_a_multiple_of_k(self):
        for function, brute in GROUPED:
            for k in (2, 3, 7, 50):
                for n in (k - 1, k, k + 1, 2 * k - 1, 2 * k, 2 * k + 1):
                    nodes = make_nodes(range(n))
                    result = walk(function(head_of(nodes), k), n)
                    self.assertEqual([x.val for x in result], brute(list(range(n)), k),
                                     f"{function.__name__} n={n} k={k}")


if __name__ == "__main__":
    unittest.main()
