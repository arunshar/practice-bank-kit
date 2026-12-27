import random
import unittest

from solution import (
    ListNode,
    break_cycle,
    break_cycle_in_links,
    cycle_entry,
    cycle_length,
    has_cycle,
)


def build(values, entry=None):
    """Return the nodes in order. The last one points to nodes[entry], or to None."""
    nodes = [ListNode(v) for v in values]
    for a, b in zip(nodes, nodes[1:]):
        a.next = b
    if entry is not None:
        nodes[-1].next = nodes[entry]
    return nodes


def next_ids(nodes):
    """Return the identity of each next pointer, to detect any change."""
    return [None if n.next is None else id(n.next) for n in nodes]


def brute_walk(links, head):
    """Remember every visited slot. Return (visit order, entry slot or None)."""
    order, seen, at = [], set(), head
    while at is not None and at not in seen:
        seen.add(at)
        order.append(at)
        at = links[at]
    return order, at


class NoEqualityNode(ListNode):
    """A node that fails when code compares nodes by value or by truth."""

    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compare nodes by identity")

    def __ne__(self, other):
        raise AssertionError("compare nodes by identity")

    def __bool__(self):
        raise AssertionError("compare nodes with None by identity")


class ListCase(unittest.TestCase):
    def check(self, values, entry):
        """Check every node function on one list."""
        nodes = build(values, entry)
        head = nodes[0] if nodes else None
        before = next_ids(nodes)
        cyclic = entry is not None

        self.assertIs(has_cycle(head), cyclic)
        self.assertIs(cycle_entry(head), nodes[entry] if cyclic else None)
        self.assertEqual(cycle_length(head), len(nodes) - entry if cyclic else 0)
        self.assertEqual(next_ids(nodes), before, "a read-only function changed the list")

        self.assertIs(break_cycle(head), cyclic)
        after = before[:-1] + [None] if nodes else []
        self.assertEqual(next_ids(nodes), after)
        self.assertEqual([n.value for n in nodes], list(values))
        # A second call finds nothing to do.
        self.assertIs(has_cycle(head), False)
        self.assertIs(break_cycle(head), False)
        self.assertEqual(next_ids(nodes), after)


class Examples(ListCase):
    def test_example_1_tail_then_cycle(self):
        self.check([3, 7, 1, 9, 4], 2)

    def test_example_2_whole_list_is_the_cycle(self):
        self.check([5, 6, 8], 0)

    def test_example_3_node_points_to_itself(self):
        self.check([2, 4], 1)

    def test_example_4_no_cycle(self):
        self.check([1, 2, 3], None)

    def test_example_5_links(self):
        links = [3, None, 0, 4, 0]
        self.assertIs(break_cycle_in_links(links, 2), True)
        self.assertEqual(links, [3, None, 0, 4, None])


class EdgeCases(ListCase):
    def test_empty_list(self):
        self.check([], None)

    def test_single_node(self):
        self.check([1], None)
        self.check([1], 0)

    def test_two_nodes(self):
        self.check([1, 2], None)
        self.check([1, 2], 0)
        self.check([1, 2], 1)

    def test_equal_values_are_not_a_cycle(self):
        self.check([7, 7, 7, 7], None)
        self.check([7, 7, 7, 7], 1)
        self.check([None, None, None], 1)

    def test_every_small_shape(self):
        for n in range(1, 13):
            for entry in [None, *range(n)]:
                with self.subTest(n=n, entry=entry):
                    self.check(range(n), entry)

    def test_nodes_are_compared_by_identity(self):
        for entry in (None, 0, 2, 4):
            with self.subTest(entry=entry):
                nodes = [NoEqualityNode(1) for _ in range(5)]
                for a, b in zip(nodes, nodes[1:]):
                    a.next = b
                if entry is not None:
                    nodes[-1].next = nodes[entry]
                self.assertIs(has_cycle(nodes[0]), entry is not None)
                self.assertIs(cycle_entry(nodes[0]), None if entry is None else nodes[entry])
                self.assertEqual(cycle_length(nodes[0]), 0 if entry is None else 5 - entry)
                self.assertIs(break_cycle(nodes[0]), entry is not None)
                self.assertIs(nodes[-1].next, None)

    def test_start_inside_the_cycle(self):
        # From nodes[3], the walk is 3, 4, 2, 3. The entry is nodes[3], so nodes[2] is cut.
        nodes = build([0, 1, 2, 3, 4], 2)
        self.assertIs(cycle_entry(nodes[3]), nodes[3])
        self.assertIs(break_cycle(nodes[3]), True)
        self.assertIs(nodes[2].next, None)
        self.assertIs(nodes[4].next, nodes[2])

    def test_long_lists(self):
        n = 100_000
        for entry in (None, 0, 1, n // 2, n - 1):
            with self.subTest(entry=entry):
                self.check(range(n), entry)


class Links(unittest.TestCase):
    def test_empty(self):
        self.assertIs(break_cycle_in_links([], None), False)
        links = [0]
        self.assertIs(break_cycle_in_links(links, None), False)
        self.assertEqual(links, [0])

    def test_slot_zero_is_a_real_slot(self):
        links = [0]
        self.assertIs(break_cycle_in_links(links, 0), True)
        self.assertEqual(links, [None])
        links = [1, 0]
        self.assertIs(break_cycle_in_links(links, 0), True)
        self.assertEqual(links, [1, None])

    def test_unreachable_cycle_is_left_alone(self):
        links = [1, None, 3, 2]
        self.assertIs(break_cycle_in_links(links, 0), False)
        self.assertEqual(links, [1, None, 3, 2])

    def test_bad_slots_raise_and_change_nothing(self):
        for bad in (-1, 3, True, False, 1.0, "1"):
            with self.subTest(bad=bad, where="head"):
                links = [1, 0, None]
                with self.assertRaises(ValueError):
                    break_cycle_in_links(links, bad)
                self.assertEqual(links, [1, 0, None])
            with self.subTest(bad=bad, where="links"):
                # The bad entry cannot be reached from the head, and it still counts.
                links = [1, 0, bad]
                with self.assertRaises(ValueError):
                    break_cycle_in_links(links, 0)
                self.assertEqual(links, [1, 0, bad])
        with self.assertRaises(ValueError):
            break_cycle_in_links([], 0)

    def test_random_against_brute_force(self):
        rng = random.Random(101)
        broken = 0
        for _ in range(5000):
            n = rng.randint(1, 12)
            links = [rng.choice([None, *range(n)]) if rng.random() < 0.3 else rng.randrange(n)
                     for _ in range(n)]
            head = rng.randrange(n)
            order, entry = brute_walk(links, head)
            want = list(links)
            if entry is not None:
                want[order[-1]] = None
                broken += 1
            got = list(links)
            self.assertIs(break_cycle_in_links(got, head), entry is not None, (links, head))
            self.assertEqual(got, want, (links, head))

            # The same shape built from nodes must agree.
            nodes = [ListNode(rng.randint(0, 2)) for _ in range(n)]
            for node, target in zip(nodes, links):
                node.next = None if target is None else nodes[target]
            size = 0 if entry is None else len(order) - order.index(entry)
            self.assertIs(has_cycle(nodes[head]), entry is not None)
            self.assertIs(cycle_entry(nodes[head]), None if entry is None else nodes[entry])
            self.assertEqual(cycle_length(nodes[head]), size)
            self.assertIs(break_cycle(nodes[head]), entry is not None)
            self.assertEqual(
                next_ids(nodes), [None if t is None else id(nodes[t]) for t in want])
        self.assertGreater(broken, 1000)
        self.assertLess(broken, 5000)


class Adversarial(ListCase):
    def test_long_links_in_shuffled_slots(self):
        # Equal slot numbers are different objects here, so comparing them with `is` fails.
        rng = random.Random(7)
        n = 20_000
        slots = list(range(n))
        rng.shuffle(slots)
        for entry in (None, 0, 1, n // 3, n - 2, n - 1):
            with self.subTest(entry=entry):
                links = [None] * n
                for a, b in zip(slots, slots[1:]):
                    links[a] = int(str(b))  # a new object with an equal value
                want = list(links)
                if entry is not None:
                    links[slots[-1]] = int(str(slots[entry]))
                self.assertIs(break_cycle_in_links(links, slots[0]), entry is not None)
                self.assertEqual(links, want)

    def test_second_tail_into_the_cycle_is_kept(self):
        # nodes 0, 1, 2, 3 end in the cycle 2, 3. The other list enters the cycle at node 3.
        nodes = build([0, 1, 2, 3], 2)
        other = ListNode(9, nodes[3])
        self.assertIs(break_cycle(nodes[0]), True)
        self.assertEqual(next_ids(nodes), [id(nodes[1]), id(nodes[2]), id(nodes[3]), None])
        self.assertIs(other.next, nodes[3])
        self.assertIs(has_cycle(other), False)

    def test_entry_depends_on_the_head(self):
        # From the other list, the walk is 9, 3, 2, 3, so the entry is node 3 and node 2 is cut.
        nodes = build([0, 1, 2, 3], 2)
        other = ListNode(9, nodes[3])
        self.assertIs(cycle_entry(other), nodes[3])
        self.assertEqual(cycle_length(other), 2)
        self.assertIs(break_cycle(other), True)
        self.assertEqual(next_ids(nodes), [id(nodes[1]), id(nodes[2]), None, id(nodes[2])])


if __name__ == "__main__":
    unittest.main()
