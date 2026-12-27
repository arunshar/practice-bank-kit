"""Tests for h018: Intersection of two linked lists that may have cycles."""

import itertools
import random
import unittest

from solution import (
    ListNode,
    first_shared_node,
    lists_intersect,
    streams_share_item,
)


def chain(values, tail=None):
    """Return the head of new nodes with these values that lead into tail."""
    for value in reversed(values):
        tail = ListNode(value, tail)
    return tail


def ring(size):
    """Return the nodes of one new cycle in order."""
    nodes = [ListNode(i) for i in range(size)]
    for i, node in enumerate(nodes):
        node.next = nodes[(i + 1) % size]
    return nodes


def reachable(head):
    """Return the nodes from head in order, and stop at the first repeat."""
    nodes, seen = [], set()
    while head is not None and id(head) not in seen:
        seen.add(id(head))
        nodes.append(head)
        head = head.next
    return nodes


def brute(head_a, head_b):
    """Return the first node of A that is also in B, or None."""
    in_b = {id(node) for node in reachable(head_b)}
    for node in reachable(head_a):
        if id(node) in in_b:
            return node
    return None


class ListCase(unittest.TestCase):
    def check(self, head_a, head_b, from_a, from_b):
        """Check both functions in both argument orders."""
        self.assertIs(first_shared_node(head_a, head_b), from_a)
        self.assertIs(first_shared_node(head_b, head_a), from_b)
        expected = from_a is not None
        self.assertIs(lists_intersect(head_a, head_b), expected)
        self.assertIs(lists_intersect(head_b, head_a), expected)


class ExampleTests(ListCase):
    def test_1_two_tails_join_one_chain(self):
        tail = chain([7, 8])
        self.check(chain([1, 2], tail), chain([3], tail), tail, tail)

    def test_2_tail_into_the_middle_of_a_cycle(self):
        two, three, four = ListNode(2), ListNode(3), ListNode(4)
        two.next, three.next, four.next = three, four, two
        self.check(chain([1], two), chain([9], three), two, three)

    def test_3_equal_values_in_separate_nodes(self):
        self.check(chain([1, 2, 3]), chain([1, 2, 3]), None, None)

    def test_4_two_separate_cycles(self):
        self.check(ring(2)[0], ring(2)[0], None, None)

    def test_5_only_one_cycle(self):
        self.check(ring(2)[0], chain([5, 6]), None, None)

    def test_6_one_empty_list(self):
        self.check(None, chain([1]), None, None)


class EdgeTests(ListCase):
    def test_both_empty(self):
        self.check(None, None, None, None)

    def test_empty_list_and_cycle(self):
        self.check(None, ring(3)[0], None, None)

    def test_single_nodes(self):
        node = ListNode(1)
        self.check(node, node, node, node)
        self.check(node, ListNode(1), None, None)

    def test_same_head(self):
        plain, looped = chain([7, 9]), chain([7, 9], ring(3)[0])
        self.check(plain, plain, plain, plain)
        self.check(looped, looped, looped, looped)

    def test_one_list_starts_inside_the_other(self):
        tail = chain([3])
        self.check(chain([1, 2], tail), tail, tail, tail)
        lead = chain([4, 5], ring(3)[0])
        self.check(chain([1], lead), lead, lead, lead)

    def test_only_the_last_node_is_shared(self):
        last = ListNode(0)
        self.check(chain([1, 1, 1], last), chain([1], last), last, last)

    def test_lists_merge_before_the_cycle(self):
        merge = chain([5, 6], ring(3)[0])
        self.check(chain([1], merge), chain([2, 3, 4], merge), merge, merge)

    def test_lists_merge_at_the_cycle_entry(self):
        nodes = ring(4)
        self.check(chain([1], nodes[2]), chain([2, 3, 4], nodes[2]),
                   nodes[2], nodes[2])

    def test_different_entries_follow_the_first_argument(self):
        nodes = ring(5)
        self.check(chain([1], nodes[1]), chain([2, 3], nodes[4]),
                   nodes[1], nodes[4])

    def test_both_heads_on_one_cycle(self):
        nodes = ring(4)
        self.check(nodes[0], nodes[3], nodes[0], nodes[3])

    def test_separate_cycles_with_tails(self):
        self.check(chain([1], ring(3)[0]), chain([1, 2], ring(4)[0]), None, None)

    def test_node_that_points_to_itself(self):
        loop = ring(1)[0]
        self.check(loop, loop, loop, loop)
        self.check(chain([1], loop), loop, loop, loop)
        self.check(loop, ring(1)[0], None, None)
        self.check(loop, ListNode(0), None, None)

    def test_all_small_shapes_with_one_ending(self):
        # a and b own nodes, c shared nodes, then a cycle of size r (0 is none).
        for a, b, c, r in itertools.product(range(4), range(4), range(4), range(4)):
            with self.subTest(a=a, b=b, c=c, r=r):
                shared = chain([0] * c, ring(r)[0] if r else None)
                self.check(chain([0] * a, shared), chain([0] * b, shared),
                           shared, shared)

    def test_every_pair_of_entries_with_uneven_tails(self):
        # Tails shorter and longer than the cycle move the meeting nodes around.
        for size in range(1, 7):
            nodes, other = ring(size), ring(size)
            for i, j in itertools.product(range(size), repeat=2):
                for a, b in ((0, 1), (1, 9), (7, 13)):
                    with self.subTest(size=size, i=i, j=j, a=a, b=b):
                        head_a = chain([0] * a, nodes[i])
                        self.check(head_a, chain([0] * b, nodes[j]), nodes[i], nodes[j])
                        self.check(head_a, chain([0] * b, other[j]), None, None)

    def test_nodes_that_look_false_or_equal(self):
        class OddNode(ListNode):
            def __bool__(self):
                return False

            def __eq__(self, other):
                return True

            __hash__ = object.__hash__

        tail = OddNode(0)
        self.check(OddNode(0, OddNode(0, tail)), OddNode(0, tail), tail, tail)
        self.check(OddNode(0), OddNode(0, OddNode(0)), None, None)

    def test_long_lists(self):
        size = 100_000
        plain = chain([1])
        self.check(chain([0] * (size - 1), plain), chain([0], plain), plain, plain)
        nodes = ring(size // 2)
        self.check(chain([0] * (size // 2), nodes[0]), chain([0], nodes[-1]),
                   nodes[0], nodes[-1])

    def test_bad_head(self):
        for function in (lists_intersect, first_shared_node):
            for bad in (0, 5, "x", [1, 2]):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad, None)
                    with self.assertRaises(ValueError):
                        function(None, bad)
                    with self.assertRaises(ValueError):
                        function(chain([1]), bad)


class BruteForceTests(ListCase):
    def test_every_graph_with_up_to_four_nodes(self):
        for size in range(1, 5):
            nodes = [ListNode(0) for _ in range(size)]
            choices = nodes + [None]
            for links in itertools.product(choices, repeat=size):
                for node, following in zip(nodes, links):
                    node.next = following
                for a, b in itertools.product(choices, repeat=2):
                    self.check(a, b, brute(a, b), brute(b, a))

    def test_random_graphs_and_lists_stay_unchanged(self):
        rng = random.Random(18)
        for _ in range(4000):
            nodes = [ListNode(rng.randint(-1, 1)) for _ in range(rng.randint(1, 14))]
            # Mostly forward links give long tails. Back links give cycles.
            for i, node in enumerate(nodes):
                if rng.random() < 0.8:
                    node.next = nodes[min(i + rng.randint(1, 2), len(nodes) - 1)]
                elif rng.random() < 0.8:
                    node.next = rng.choice(nodes)
            before = [(node.value, node.next) for node in nodes]
            a, b = (rng.choice(nodes + [None]) for _ in range(2))
            self.check(a, b, brute(a, b), brute(b, a))
            for node, (value, following) in zip(nodes, before):
                self.assertEqual(node.value, value)
                self.assertIs(node.next, following)


class StreamTests(unittest.TestCase):
    def test_infinite_streams(self):
        count = itertools.count
        self.assertIs(streams_share_item(count(0), count(5), 100), True)
        self.assertIs(streams_share_item(count(0, 2), count(1, 2), 1000), False)

    def test_limit_is_exact(self):
        count = itertools.count
        # The value 5 is item number 6 of the first stream.
        self.assertIs(streams_share_item(count(0), count(5), 5), False)
        self.assertIs(streams_share_item(count(0), count(5), 6), True)
        self.assertIs(streams_share_item(count(5), count(0), 5), False)
        self.assertIs(streams_share_item(count(5), count(0), 6), True)

    def test_limit_zero_and_one(self):
        self.assertIs(streams_share_item(iter([1]), iter([1]), 0), False)
        self.assertIs(streams_share_item(iter([1]), iter([1]), 1), True)

    def test_never_takes_more_than_limit(self):
        for limit in (0, 1, 7):
            a, b = itertools.count(0, 2), itertools.count(1, 2)
            self.assertIs(streams_share_item(a, b, limit), False)
            self.assertLessEqual(next(a), 2 * limit)
            self.assertLessEqual(next(b), 2 * limit + 1)

    def test_streams_that_end_early(self):
        self.assertIs(streams_share_item(iter([]), iter([]), 10), False)
        self.assertIs(streams_share_item(iter([3]), itertools.count(), 4), True)
        self.assertIs(streams_share_item(itertools.count(), iter([3]), 4), True)
        self.assertIs(streams_share_item(iter([]), itertools.count(), 50), False)

    def test_repeats_inside_one_stream_do_not_count(self):
        self.assertIs(streams_share_item(iter("aaa"), iter("bbb"), 3), False)

    def test_negative_zero_and_text_items(self):
        self.assertIs(streams_share_item(iter([-1, 0]), iter([1, 0]), 2), True)
        self.assertIs(streams_share_item(iter([-1, 0]), iter([1, 0]), 1), False)
        # Item 1 is not the text "1", and the text "" is an ordinary item.
        self.assertIs(streams_share_item(iter([1]), iter(["1"]), 5), False)
        self.assertIs(streams_share_item(iter(["", "a"]), iter(["b", ""]), 2), True)

    def test_bad_limit(self):
        for bad in (-1, True, 2.0, "3", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                streams_share_item(iter([1]), iter([1]), bad)

    def test_random_against_brute_force(self):
        rng = random.Random(1018)
        for _ in range(3000):
            a = [rng.randint(0, 20) for _ in range(rng.randint(0, 8))]
            b = [rng.randint(0, 20) for _ in range(rng.randint(0, 8))]
            limit = rng.randint(0, 9)
            expected = any(x == y for x in a[:limit] for y in b[:limit])
            self.assertIs(streams_share_item(iter(a), iter(b), limit), expected)


if __name__ == "__main__":
    unittest.main()
