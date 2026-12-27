import random
import unittest

from solution import (
    Node,
    copy_random_list,
    copy_random_list_low_memory,
    copy_reachable,
    from_pairs,
    to_pairs,
)

COPIERS = (copy_random_list, copy_random_list_low_memory, copy_reachable)

EXAMPLES = [
    [(5, 2), (8, 1), (5, 0), (2, None)],
    [(9, 0)],
    [],
]


def build(pairs):
    """Build a list from literals and return its nodes in order."""
    nodes = [Node(value) for value, _ in pairs]
    for left, right in zip(nodes, nodes[1:]):
        left.next = right
    for node, (_, target) in zip(nodes, pairs):
        if target is not None:
            node.random = nodes[target]
    return nodes


def first(nodes):
    return nodes[0] if nodes else None


def walk(head, limit):
    """Return the nodes of the next chain, and fail if it is too long."""
    nodes = []
    while head is not None:
        nodes.append(head)
        if len(nodes) > limit:
            raise AssertionError("the next chain is longer than expected")
        head = head.next
    return nodes


def snapshot(nodes):
    return [(n, n.val, n.next, n.random) for n in nodes]


def brute_force_copy(head):
    """Quadratic copy: find each random target by scanning from the head."""
    originals = []
    while head is not None:
        originals.append(head)
        head = head.next
    clones = [Node(n.val) for n in originals]
    for i, node in enumerate(originals):
        if i + 1 < len(clones):
            clones[i].next = clones[i + 1]
        for j, candidate in enumerate(originals):
            if node.random is candidate:
                clones[i].random = clones[j]
    return first(clones)


def reachable(start):
    """List the reachable nodes in a fixed order, using list scans only."""
    found = [] if start is None else [start]
    for node in found:  # the list grows during the loop
        for target in (node.next, node.random):
            if target is not None and not any(target is f for f in found):
                found.append(target)
    return found


def shape(nodes):
    """Describe values and pointers by position in the given node order."""

    def index(target):
        if target is None:
            return None
        return next(i for i, n in enumerate(nodes) if n is target)

    return [(n.val, index(n.next), index(n.random)) for n in nodes]


class CopyChecks(unittest.TestCase):
    def check_list_copy(self, copier, pairs):
        nodes = build(pairs)
        before = snapshot(nodes)
        result = copier(first(nodes))
        clones = walk(result, len(nodes))
        self.assertEqual(len(clones), len(pairs))
        old = {id(n) for n in nodes}
        where = {id(c): i for i, c in enumerate(clones)}
        for clone, (value, target) in zip(clones, pairs):
            self.assertNotIn(id(clone), old)
            self.assertEqual(clone.val, value)
            if target is None:
                self.assertIsNone(clone.random)
            else:
                self.assertEqual(where.get(id(clone.random)), target)
        for node, val, nxt, rnd in before:
            self.assertIs(node.val, val)
            self.assertIs(node.next, nxt)
            self.assertIs(node.random, rnd)

    def test_examples(self):
        for copier in COPIERS:
            for pairs in EXAMPLES:
                with self.subTest(copier=copier.__name__, pairs=pairs):
                    self.check_list_copy(copier, pairs)

    def test_edge_shapes(self):
        cases = [
            [(1, None)],
            [(1, None), (2, None)],
            [(1, 1), (2, 0)],
            [(0, 2), (0, 2), (0, 2)],
            [(None, 1), ("", 1), (0, 0)],
            [(1, 0), (1, 1), (1, 2), (1, 3)],
            [(4, 3), (3, 2), (2, 1), (1, 0)],
        ]
        for copier in COPIERS:
            for pairs in cases:
                with self.subTest(copier=copier.__name__, pairs=pairs):
                    self.check_list_copy(copier, pairs)

    def test_random_lists_match_brute_force(self):
        rng = random.Random(36)
        for _ in range(1500):
            n = rng.randrange(9)
            pairs = [
                (rng.randrange(3), rng.choice([None, *range(n)]))
                for _ in range(n)
            ]
            expected = shape(walk(brute_force_copy(first(build(pairs))), n))
            for copier in COPIERS:
                self.check_list_copy(copier, pairs)
                got = shape(walk(copier(first(build(pairs))), n))
                self.assertEqual(got, expected)

    def test_values_are_shared_not_copied(self):
        for copier in COPIERS:
            value = [1, 2]
            self.assertIs(copier(Node(value)).val, value)

    def test_changing_the_copy_leaves_the_input_alone(self):
        for copier in COPIERS:
            nodes = build([(1, 1), (2, 0)])
            clone = copier(nodes[0])
            clone.val = 99
            clone.next = None
            clone.random = None
            self.assertEqual(shape(nodes), [(1, 1, 1), (2, None, 0)])

    def test_long_list(self):
        n = 200_000
        pairs = [(i, n - 1 - i) for i in range(n)]
        for copier in COPIERS:
            with self.subTest(copier=copier.__name__):
                self.check_list_copy(copier, pairs)


class MalformedLists(unittest.TestCase):
    def test_loop_is_rejected_and_input_unchanged(self):
        for size in range(1, 7):
            for back_to in range(size):
                for copier in (copy_random_list, copy_random_list_low_memory):
                    nodes = build([(i, 0) for i in range(size)])
                    nodes[-1].next = nodes[back_to]
                    before = snapshot(nodes)
                    with self.assertRaises(ValueError):
                        copier(nodes[0])
                    self.assertEqual(snapshot(nodes), before)

    def test_random_outside_the_list_is_rejected(self):
        nodes = build([(1, None), (2, None)])
        nodes[1].random = Node(3)
        before = snapshot(nodes)
        with self.assertRaises(ValueError):
            copy_random_list(nodes[0])
        self.assertEqual(snapshot(nodes), before)

    def test_random_to_a_node_before_the_head_is_rejected(self):
        nodes = build([(1, None), (2, 0)])
        with self.assertRaises(ValueError):
            copy_random_list(nodes[1])


class ReachableCopies(unittest.TestCase):
    def check(self, start):
        originals = reachable(start)
        before = snapshot(originals)
        clones = reachable(copy_reachable(start))
        self.assertEqual(shape(clones), shape(originals))
        self.assertFalse({id(n) for n in originals} & {id(c) for c in clones})
        self.assertEqual(snapshot(originals), before)

    def test_loops_and_outside_nodes(self):
        alone = Node(1)
        alone.next = alone.random = alone
        self.check(alone)

        ring = build([(1, 2), (2, None), (3, 0)])
        ring[-1].next = ring[0]
        self.check(ring[0])

        main = build([(1, None), (2, None)])
        side = build([(7, None), (8, 0)])
        main[0].random = side[0]
        side[1].next = main[1]
        self.check(main[0])

    def test_random_graphs(self):
        rng = random.Random(138)
        for _ in range(1500):
            nodes = [Node(rng.randrange(3)) for _ in range(rng.randint(1, 8))]
            for node in nodes:
                node.next = rng.choice([None, *nodes])
                node.random = rng.choice([None, *nodes])
            self.check(nodes[0])

    def test_long_chain_through_random_only(self):
        nodes = [Node(i) for i in range(50_000)]
        for left, right in zip(nodes, nodes[1:]):
            left.random = right
        clone, count = copy_reachable(nodes[0]), 0
        while clone is not None:
            self.assertEqual(clone.val, count)
            self.assertIsNot(clone, nodes[count])
            count += 1
            clone = clone.random
        self.assertEqual(count, len(nodes))


class Pairs(unittest.TestCase):
    def test_to_pairs(self):
        for pairs in EXAMPLES:
            self.assertEqual(to_pairs(first(build(pairs))), pairs)

    def test_from_pairs(self):
        for pairs in EXAMPLES:
            got = shape(walk(from_pairs(pairs), len(pairs)))
            self.assertEqual(got, shape(build(pairs)))

    def test_bad_positions(self):
        for bad in (-1, -2, 2, 3, 1.0, "0", True, False):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    from_pairs([(1, None), (2, bad)])
        with self.assertRaises(ValueError):
            from_pairs([(1, 1)])

    def test_to_pairs_rejects_malformed_lists(self):
        loop = build([(1, None), (2, None)])
        loop[1].next = loop[0]
        with self.assertRaises(ValueError):
            to_pairs(loop[0])
        with self.assertRaises(ValueError):
            to_pairs(Node(1, None, Node(2)))


class NoEquality:
    """A value that must never be compared or hashed."""

    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("a copier compared two values")


class AdversarialCopies(unittest.TestCase):
    def test_values_are_never_compared_or_hashed(self):
        for copier in COPIERS:
            values = [NoEquality(), NoEquality(), [1]]
            nodes = build([(values[0], 2), (values[1], 1), (values[2], 0)])
            clones = walk(copier(nodes[0]), 3)
            for clone, value in zip(clones, values):
                self.assertIs(clone.val, value)
            self.assertIs(clones[0].random, clones[2])
            self.assertIs(clones[1].random, clones[1])
            self.assertIs(clones[2].random, clones[0])

    def test_copy_of_a_copy_shares_no_node(self):
        pairs = [(-1, 3), (0, 3), (-1, 0), (0, 3)]
        for copier in COPIERS:
            nodes = build(pairs)
            first_copy = walk(copier(nodes[0]), 4)
            second_copy = walk(copier(first_copy[0]), 4)
            everything = nodes + first_copy + second_copy
            self.assertEqual(len({id(n) for n in everything}), 12)
            self.assertEqual(shape(second_copy), shape(nodes))

    def test_loop_far_from_the_head(self):
        for copier in (copy_random_list, copy_random_list_low_memory, to_pairs):
            nodes = build([(0, None)] * 5000)
            nodes[-1].next = nodes[-1]
            with self.assertRaises(ValueError):
                copier(nodes[0])
            self.assertIs(nodes[0].next, nodes[1])


if __name__ == "__main__":
    unittest.main()
