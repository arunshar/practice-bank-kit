"""Tests for f026. Lists are built and checked by helpers in this file."""

import random
import tracemalloc
import unittest

from solution import (
    Node,
    build_list,
    copy_array,
    copy_any_shape,
    copy_list,
    copy_list_read_only,
    copy_list_small_memory,
    describe_list,
)

COPIERS = (copy_list, copy_list_small_memory, copy_list_read_only, copy_any_shape)

SOURCE_EXAMPLES = [
    [[7, -1], [13, 0], [11, 4], [10, 2], [1, 0]],
    [[1, 1], [2, 1]],
]
EXAMPLES = SOURCE_EXAMPLES + [
    [[3, -1], [3, 0], [3, -1]],
    [[5, 0]],
    [[5, -1]],
    [],
]


def columns(pairs):
    return [val for val, _ in pairs], [index for _, index in pairs]


def make_nodes(values, indices):
    """Build the nodes with plain list indexing and return all of them."""
    nodes = [Node(value) for value in values]
    for i, node in enumerate(nodes):
        node.next = nodes[i + 1] if i + 1 < len(nodes) else None
        node.random = None if indices[i] == -1 else nodes[indices[i]]
    return nodes


def snapshot(nodes):
    return [(node.val, node.next, node.random) for node in nodes]


def walk(head, limit):
    """Return the nodes in next order, and fail if there are more than limit."""
    found = []
    while head is not None:
        found.append(head)
        if len(found) > limit:
            raise AssertionError("the list is longer than expected")
        head = head.next
    return found


def brute_position(nodes, target):
    """Find a node by identity with a linear scan."""
    if target is None:
        return -1
    for i, node in enumerate(nodes):
        if node is target:
            return i
    raise AssertionError("a link leads outside the copied list")


class FrozenNode(Node):
    """A node that refuses every write after it is frozen."""

    frozen = False

    def __setattr__(self, name, value):
        if self.frozen:
            raise AssertionError("an original node was written to")
        super().__setattr__(name, value)


class CopyTests(unittest.TestCase):
    def check(self, copier, values, indices):
        nodes = make_nodes(values, indices)
        before = snapshot(nodes)
        head = copier(nodes[0] if nodes else None)
        copies = walk(head, len(nodes))
        self.assertEqual([c.val for c in copies], values)
        self.assertEqual([brute_position(copies, c.random) for c in copies], indices)
        originals = set(map(id, nodes))
        self.assertTrue(all(id(c) not in originals for c in copies))
        # Node has no __eq__, so the snapshots compare links by identity.
        self.assertEqual(snapshot(nodes), before)

    def test_examples(self):
        for copier in COPIERS:
            for pairs in EXAMPLES:
                with self.subTest(copier=copier.__name__, pairs=pairs):
                    self.check(copier, *columns(pairs))

    def test_empty_list_returns_none(self):
        for copier in COPIERS:
            self.assertIsNone(copier(None))

    def test_last_node_links_after_copy(self):
        for copier in COPIERS:
            with self.subTest(copier=copier.__name__):
                nodes = make_nodes([1, 2, 3], [2, 2, 0])
                head = copier(nodes[0])
                self.assertIsNone(nodes[2].next)
                self.assertIsNone(head.next.next.next)
                self.assertIs(head.next.next.random, head)

    def test_all_small_lists(self):
        # Every random-link pattern for lists of up to four equal values.
        def patterns(size, length):
            if length == 0:
                yield []
                return
            for rest in patterns(size, length - 1):
                for index in range(-1, size):
                    yield rest + [index]

        for size in range(5):
            for indices in patterns(size, size):
                for copier in COPIERS:
                    self.check(copier, [0] * size, indices)

    def test_random_against_brute_force(self):
        rng = random.Random(30)
        for _ in range(400):
            size = rng.randint(0, 25)
            values = [rng.randint(-3, 3) for _ in range(size)]
            indices = [rng.randint(-1, size - 1) for _ in range(size)]
            for copier in COPIERS:
                self.check(copier, values, indices)

    def test_copy_is_independent(self):
        for copier in COPIERS:
            nodes = make_nodes([1, 2], [1, 0])
            before = snapshot(nodes)
            head = copier(nodes[0])
            head.val, head.random, head.next = 99, None, None
            self.assertEqual(snapshot(nodes), before)

    def test_copying_twice(self):
        for copier in COPIERS:
            nodes = make_nodes([1, 2, 3], [2, 0, 1])
            first, second = walk(copier(nodes[0]), 3), walk(copier(nodes[0]), 3)
            self.assertFalse(set(map(id, first)) & set(map(id, second)))
            self.assertEqual([c.val for c in second], [1, 2, 3])

    def test_long_list(self):
        size = 50_000
        nodes = make_nodes(list(range(size)), [size - 1 - i for i in range(size)])
        for copier in (copy_list, copy_list_small_memory, copy_any_shape):
            before = snapshot(nodes)
            copies = walk(copier(nodes[0]), size)
            self.assertEqual(len(copies), size)
            for i in range(size):
                self.assertIs(copies[i].random, copies[size - 1 - i])
            self.assertEqual(snapshot(nodes), before)

    def test_extra_memory_stays_small(self):
        for copier in (copy_list_small_memory, copy_list_read_only):
            with self.subTest(copier=copier.__name__):
                # Random links to the head keep the slowest version fast here.
                nodes = make_nodes([0] * 5000, [0] * 5000)
                tracemalloc.start()
                try:
                    head = copier(nodes[0])
                    kept, peak = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                self.assertIsNotNone(head)
                # One pointer per node would already need 40,000 bytes.
                self.assertLess(peak - kept, 8_000)

    def test_original_is_never_written(self):
        for copier in (copy_list, copy_list_read_only, copy_any_shape):
            nodes = [FrozenNode(v) for v in (4, 5, 6)]
            nodes[0].next, nodes[1].next = nodes[1], nodes[2]
            nodes[0].random, nodes[2].random = nodes[2], nodes[2]
            for node in nodes:
                node.frozen = True
            copies = walk(copier(nodes[0]), 3)
            self.assertEqual([c.val for c in copies], [4, 5, 6])
            self.assertIs(copies[0].random, copies[2])
            self.assertIsNone(copies[1].random)
            self.assertIs(copies[2].random, copies[2])

    def test_bad_shapes_raise(self):
        for reader in (copy_list, copy_list_read_only, describe_list):
            nodes = make_nodes([1, 2], [-1, -1])
            nodes[1].random = Node(9)
            before = snapshot(nodes)
            with self.assertRaises(ValueError):
                reader(nodes[0])
            self.assertEqual(snapshot(nodes), before)
        for reader in (copy_list, describe_list):
            nodes = make_nodes([1, 2, 3], [-1, -1, -1])
            nodes[2].next = nodes[1]
            with self.assertRaises(ValueError):
                reader(nodes[0])


class AnyShapeTests(unittest.TestCase):
    def check(self, nodes):
        """Walk original and copy together and require a one-to-one match."""
        before = snapshot(nodes)
        head = copy_any_shape(nodes[0])
        pairs, reverse = {id(nodes[0]): head}, {id(head): nodes[0]}
        queue = [(nodes[0], head)]
        while queue:
            original, copy = queue.pop()
            self.assertIsNot(original, copy)
            self.assertEqual(original.val, copy.val)
            for a, b in ((original.next, copy.next), (original.random, copy.random)):
                if a is None or b is None:
                    self.assertIs(a, b)
                    continue
                if id(a) not in pairs:
                    self.assertNotIn(id(b), reverse)
                    pairs[id(a)], reverse[id(b)] = b, a
                    queue.append((a, b))
                self.assertIs(pairs[id(a)], b)
                self.assertIs(reverse[id(b)], a)
        self.assertFalse(set(pairs) & set(reverse))
        self.assertEqual(snapshot(nodes), before)

    def test_ring_and_outside_node(self):
        nodes = [Node(1), Node(2), Node(3)]
        nodes[0].next, nodes[1].next = nodes[1], nodes[0]
        nodes[1].random = nodes[2]
        nodes[2].random = nodes[0]
        self.check(nodes)
        head = copy_any_shape(nodes[0])
        self.assertIs(head.next.next, head)
        self.assertEqual(head.next.random.val, 3)
        self.assertIs(head.next.random.random, head)

    def test_node_that_links_to_itself(self):
        node = Node(8)
        node.next = node.random = node
        head = copy_any_shape(node)
        self.assertIsNot(head, node)
        self.assertIs(head.next, head)
        self.assertIs(head.random, head)

    def test_random_shapes(self):
        rng = random.Random(31)
        for _ in range(400):
            nodes = [Node(rng.randint(0, 2)) for _ in range(rng.randint(1, 12))]
            for node in nodes:
                node.next = rng.choice(nodes + [None])
                node.random = rng.choice(nodes + [None])
            self.check(nodes)


class FormatTests(unittest.TestCase):
    def test_build_and_describe(self):
        for pairs in EXAMPLES:
            values, indices = columns(pairs)
            nodes = walk(build_list(pairs), len(pairs))
            self.assertEqual([node.val for node in nodes], values)
            self.assertEqual([brute_position(nodes, n.random) for n in nodes], indices)
            made = make_nodes(values, indices)
            self.assertEqual(describe_list(made[0] if made else None), pairs)

    def test_build_rejects_bad_arrays(self):
        bad = [
            [[1]],
            [[]],
            [[1, 0, 0]],
            [[1, -2], [2, 0]],
            [[1, 2], [2, 0]],
            [[1, 1]],
            [[1, True], [2, 0]],
            [[1, None], [2, 0]],
            [[1, 0.0]],
            [[1.5, 0]],
            [[True, 0]],
            [["1", 0]],
        ]
        for pairs in bad:
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                build_list(pairs)
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                copy_array(pairs)

    def test_copy_array(self):
        for pairs in EXAMPLES:
            given = [list(entry) for entry in pairs]
            self.assertEqual(copy_array(given), pairs)
            self.assertEqual(given, pairs)
            for copier in COPIERS:
                self.assertEqual(copy_array(pairs, copier), pairs)

    def test_copy_array_uses_the_given_copier(self):
        self.assertEqual(copy_array([[1, 0]], lambda head: None), [])


class AdversarialTests(unittest.TestCase):
    def test_largest_source_size(self):
        # Every random link leads to the last node, the read-only worst case.
        size = 1000
        pairs = [[-10_000 + 20 * i, size - 1] for i in range(size - 1)]
        pairs.append([10_000, size - 1])
        for copier in COPIERS:
            with self.subTest(copier=copier.__name__):
                self.assertEqual(copy_array(pairs, copier), pairs)

    def test_random_link_to_a_node_before_the_head(self):
        # Node 0 links into the list, but no next link leads back to it.
        for reader in (copy_list, copy_list_read_only, describe_list):
            nodes = make_nodes([1, 2, 3], [-1, -1, 0])
            before = snapshot(nodes)
            with self.subTest(reader=reader.__name__), self.assertRaises(ValueError):
                reader(nodes[1])
            self.assertEqual(snapshot(nodes), before)

    def test_copy_of_a_copy(self):
        pairs = [[0, 2], [0, 1], [-1, 0]]
        for copier in COPIERS:
            nodes = make_nodes(*columns(pairs))
            first = copier(nodes[0])
            second = copier(first)
            self.assertEqual(describe_list(first), pairs)
            self.assertEqual(describe_list(second), pairs)
            self.assertFalse(set(map(id, walk(first, 3))) & set(map(id, walk(second, 3))))

    def test_tail_repair_when_every_link_is_null(self):
        # No random link exists, so only the next links can go wrong.
        for copier in COPIERS:
            nodes = make_nodes([0, 0], [-1, -1])
            before = snapshot(nodes)
            copies = walk(copier(nodes[0]), 2)
            self.assertEqual(snapshot(nodes), before)
            self.assertEqual([c.random for c in copies], [None, None])
            self.assertIsNone(copies[-1].next)

    def test_changing_the_original_does_not_change_the_copy(self):
        pairs = [[-1, 1], [0, 0], [-1, 2]]
        for copier in COPIERS:
            nodes = make_nodes(*columns(pairs))
            head = copier(nodes[0])
            for node in nodes:
                node.val, node.next, node.random = 77, None, None
            self.assertEqual(describe_list(head), pairs)


if __name__ == "__main__":
    unittest.main()
