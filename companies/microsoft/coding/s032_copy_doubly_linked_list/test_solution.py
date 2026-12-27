"""Tests for s032. Lists are built and checked by helpers in this file."""

import itertools
import random
import tracemalloc
import unittest
from unittest import mock

from solution import (
    LinkedList,
    Node,
    build_list,
    clone_list,
    clone_list_small_memory,
    describe_list,
    is_independent,
)

CLONERS = (clone_list, clone_list_small_memory)

EXAMPLES = [
    ([10, 20, 30, 40], [2, -1, 0, 3]),
    ([1, 2], [1, 1]),
    ([7, 7, 7], [-1, 0, 1]),
    ([5], [0]),
    ([5], [-1]),
    ([], []),
]


class GuardedNode(Node):
    """A node that can refuse writes, or fail when special is read."""

    frozen = False
    failing = False

    def __setattr__(self, name, value):
        if self.frozen and name != "frozen":
            raise AssertionError("an original node was written to")
        super().__setattr__(name, value)

    def __getattribute__(self, name):
        if name == "special" and object.__getattribute__(self, "failing"):
            raise RuntimeError("planned failure")
        return object.__getattribute__(self, name)


def make_list(values, indices, node_type=Node):
    """Wire a list by hand and return it with its nodes."""
    nodes = [node_type(value) for value in values]
    for i, node in enumerate(nodes):
        node.left = nodes[i - 1] if i > 0 else None
        node.right = nodes[i + 1] if i + 1 < len(nodes) else None
        node.special = None if indices[i] == -1 else nodes[indices[i]]
    linked = LinkedList()
    linked.head = nodes[0] if nodes else None
    linked.tail = nodes[-1] if nodes else None
    return linked, nodes


def snapshot(linked, nodes):
    links = [(n.value, n.left, n.right, n.special) for n in nodes]
    return linked.head, linked.tail, links


def brute_clone(nodes):
    """Copy by position, and find each special target with a linear scan."""
    copies = [Node(node.value) for node in nodes]
    for i, node in enumerate(nodes):
        if i > 0:
            copies[i].left = copies[i - 1]
            copies[i - 1].right = copies[i]
        for j, other in enumerate(nodes):
            if node.special is other:
                copies[i].special = copies[j]
    return copies


def same_shape(test, first, second):
    """Walk two structures in step, and require a one-to-one node match."""
    test.assertEqual(len(first), len(second))
    twin = {id(a): b for a, b in zip(first, second)}
    for a, b in zip(first, second):
        test.assertEqual(a.value, b.value)
        for name in ("left", "right", "special"):
            target = getattr(a, name)
            expected = None if target is None else twin[id(target)]
            test.assertIs(getattr(b, name), expected, name)


def walk(linked, limit):
    found, node = [], linked.head
    while node is not None:
        found.append(node)
        if len(found) > limit:
            raise AssertionError("the list is longer than expected")
        node = node.right
    return found


class CloneTests(unittest.TestCase):
    def check(self, cloner, values, indices):
        source, nodes = make_list(values, indices)
        before = snapshot(source, nodes)
        copy = cloner(source)
        self.assertIsInstance(copy, LinkedList)
        self.assertIsNot(copy, source)
        copies = walk(copy, len(nodes))
        same_shape(self, brute_clone(nodes), copies)
        self.assertIs(copy.tail, copies[-1] if copies else None)
        self.assertFalse(set(map(id, nodes)) & set(map(id, copies)))
        # Node has no __eq__, so this compares every link by identity.
        self.assertEqual(snapshot(source, nodes), before)

    def test_examples(self):
        for cloner in CLONERS:
            for values, indices in EXAMPLES:
                with self.subTest(cloner=cloner.__name__, values=values):
                    self.check(cloner, values, indices)

    def test_empty_list_gives_new_empty_list(self):
        for cloner in CLONERS:
            source = LinkedList()
            copy = cloner(source)
            self.assertIsNot(copy, source)
            self.assertIsNone(copy.head)
            self.assertIsNone(copy.tail)

    def test_every_small_list(self):
        for size in range(5):
            for indices in itertools.product(range(-1, size), repeat=size):
                for cloner in CLONERS:
                    self.check(cloner, [0] * size, list(indices))

    def test_random_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(400):
            size = rng.randint(0, 25)
            values = [rng.randint(-3, 3) for _ in range(size)]
            indices = [rng.randint(-1, size - 1) for _ in range(size)]
            for cloner in CLONERS:
                self.check(cloner, values, indices)

    def test_changing_the_copy_leaves_the_source_alone(self):
        for cloner in CLONERS:
            source, nodes = make_list([1, 2], [1, 0])
            before = snapshot(source, nodes)
            copy = cloner(source)
            copy.append(3)
            copy.head.value = 99
            copy.head.special = None
            self.assertEqual(snapshot(source, nodes), before)

    def test_value_object_is_kept(self):
        payload = ["shared"]
        for cloner in CLONERS:
            source, _ = make_list([payload], [0])
            self.assertIs(cloner(source).head.value, payload)

    def test_long_list(self):
        size = 50_000
        indices = [size - 1 - i for i in range(size)]
        for cloner in CLONERS:
            source, _ = make_list(list(range(size)), indices)
            self.assertEqual(
                describe_list(cloner(source)), (list(range(size)), indices)
            )

    def test_broken_links_raise_and_change_nothing(self):
        def wrong_left(linked, nodes):
            nodes[2].left = nodes[0]

        def first_left_set(linked, nodes):
            nodes[0].left = nodes[1]

        def cycle_to_head(linked, nodes):
            nodes[2].right = nodes[0]

        def closed_ring(linked, nodes):
            nodes[2].right, nodes[0].left = nodes[0], nodes[2]

        def cycle_to_middle(linked, nodes):
            nodes[2].right = nodes[1]

        def self_loop(linked, nodes):
            nodes[2].right = nodes[2]

        def wrong_tail(linked, nodes):
            linked.tail = nodes[1]

        def missing_head(linked, nodes):
            linked.head = None

        breakers = (
            wrong_left, first_left_set, cycle_to_head, closed_ring,
            cycle_to_middle, self_loop, wrong_tail, missing_head,
        )
        for breaker in breakers:
            for function in CLONERS + (describe_list,):
                with self.subTest(breaker.__name__, function=function.__name__):
                    source, nodes = make_list([1, 2, 3], [2, 1, -1])
                    breaker(source, nodes)
                    before = snapshot(source, nodes)
                    with self.assertRaises(ValueError):
                        function(source)
                    self.assertEqual(snapshot(source, nodes), before)

    def test_special_outside_the_list_raises(self):
        for function in (clone_list, describe_list):
            source, nodes = make_list([1, 2], [-1, -1])
            nodes[1].special = Node(1)
            with self.assertRaises(ValueError):
                function(source)

    def test_clone_list_never_writes_to_the_source(self):
        source, nodes = make_list([1, 2, 3], [2, 2, 0], GuardedNode)
        for node in nodes:
            node.frozen = True
        self.assertEqual(describe_list(clone_list(source)), ([1, 2, 3], [2, 2, 0]))


class SmallMemoryTests(unittest.TestCase):
    def test_extra_memory_does_not_grow(self):
        size = 20_000
        source, _ = make_list([0] * size, [size - 1 - i for i in range(size)])
        tracemalloc.start()
        try:
            copy = clone_list_small_memory(source)
            kept, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertIsNotNone(copy.head)
        self.assertLess(peak - kept, 20_000)  # under one byte per node

    def test_source_is_restored_after_an_error(self):
        source, nodes = make_list([1, 2, 3], [2, 0, 1], GuardedNode)
        before = snapshot(source, nodes)
        nodes[1].failing = True
        with self.assertRaises(RuntimeError):
            clone_list_small_memory(source)
        nodes[1].failing = False
        self.assertEqual(snapshot(source, nodes), before)


class ClassTests(unittest.TestCase):
    def test_node_has_only_the_four_fields(self):
        node = Node(1)
        self.assertEqual(
            (node.value, node.left, node.right, node.special), (1, None, None, None)
        )
        with self.assertRaises(AttributeError):
            node.index = 0

    def test_append_and_iteration(self):
        linked = LinkedList()
        self.assertEqual(list(linked), [])
        nodes = [linked.append(value) for value in (4, 5, 6)]
        self.assertEqual(list(linked), nodes)
        self.assertIs(linked.head, nodes[0])
        self.assertIs(linked.tail, nodes[2])
        self.assertEqual([n.left for n in nodes], [None, nodes[0], nodes[1]])
        self.assertEqual([n.right for n in nodes], [nodes[1], nodes[2], None])
        self.assertEqual([n.special for n in nodes], [None] * 3)

    def test_build_and_describe(self):
        for values, indices in EXAMPLES:
            linked = build_list(values, indices)
            _, expected = make_list(values, indices)
            same_shape(self, expected, walk(linked, len(values)))
            self.assertEqual(describe_list(linked), (values, indices))

    def test_build_rejects_bad_arrays(self):
        bad = [
            ([1], []), ([], [-1]), ([1, 2], [-2, 0]), ([1, 2], [0, 2]),
            ([1, 2], [True, 0]), ([1], [0.0]), ([1], [None]), ([1], ["0"]),
        ]
        for values, indices in bad:
            with self.subTest(values=values, indices=indices):
                with self.assertRaises(ValueError):
                    build_list(values, indices)


class IndependenceTests(unittest.TestCase):
    def test_clean_copies(self):
        self.assertTrue(is_independent(LinkedList(), LinkedList()))
        for values, indices in EXAMPLES:
            source, _ = make_list(values, indices)
            other, _ = make_list(values, indices)
            self.assertTrue(is_independent(source, other))

    def test_list_is_not_independent_of_itself(self):
        source, _ = make_list([1], [-1])
        self.assertFalse(is_independent(source, source))

    def test_one_leaked_link_is_found(self):
        for name in ("left", "right", "special"):
            for position in range(3):
                with self.subTest(name=name, position=position):
                    source, nodes = make_list([1, 2, 3], [-1, -1, -1])
                    other, copies = make_list([1, 2, 3], [-1, -1, -1])
                    setattr(copies[position], name, nodes[1])
                    self.assertFalse(is_independent(source, other))

    def test_leaked_head_or_tail_is_found(self):
        for name in ("head", "tail"):
            source, nodes = make_list([1, 2], [-1, -1])
            other, _ = make_list([1, 2], [-1, -1])
            setattr(other, name, nodes[0])
            self.assertFalse(is_independent(source, other))


class AdversarialTests(unittest.TestCase):
    def test_falsy_and_odd_values(self):
        # Values must never decide whether a node exists or which node it is.
        nan = float("nan")
        values = [None, 0, "", nan, nan, {}, -1]
        indices = [6, 0, 2, 4, 3, -1, 5]
        for cloner in CLONERS:
            source, nodes = make_list(values, indices)
            copies = walk(cloner(source), len(nodes))
            self.assertEqual(len(copies), len(nodes))
            position = {id(copy): i for i, copy in enumerate(copies)}
            for value, index, copy in zip(values, indices, copies):
                self.assertIs(copy.value, value)
                found = -1 if copy.special is None else position[id(copy.special)]
                self.assertEqual(found, index)

    def test_source_is_restored_when_the_first_pass_fails(self):
        for bad in range(3):
            source, nodes = make_list([1, 2, 3], [2, 0, 1])
            before = snapshot(source, nodes)
            real_append = LinkedList.append
            calls = []

            def failing_append(linked, value):
                calls.append(value)
                if len(calls) == bad + 1:
                    raise MemoryError("planned failure")
                return real_append(linked, value)

            with mock.patch.object(LinkedList, "append", failing_append):
                with self.assertRaises(MemoryError):
                    clone_list_small_memory(source)
            self.assertEqual(snapshot(source, nodes), before)

    def test_clone_of_a_clone(self):
        for cloner in CLONERS:
            source, _ = make_list([1, 1, 1], [2, 1, 0])
            first = cloner(source)
            second = cloner(first)
            self.assertEqual(describe_list(second), ([1, 1, 1], [2, 1, 0]))
            self.assertTrue(is_independent(source, second))
            self.assertTrue(is_independent(first, second))


if __name__ == "__main__":
    unittest.main()
