"""Tests for b070. Run with: practicebank test b070 --target solution"""
import random
import time
import unittest

from solution import (
    Node,
    check_multilevel,
    checked_values,
    flatten,
    flatten_drop_subtrees,
    flatten_keep_all,
    flatten_version_b,
    flatten_version_c,
    flatten_version_d,
    iter_values,
)

E = None  # an empty value

# A test list is a Python list. Each item is a value, or a tuple (value, child list).


def build(spec):
    """Build the linked list for a spec, and return its head. An empty spec gives None."""
    head = previous = None
    for item in spec:
        value, child = item if isinstance(item, tuple) else (item, [])
        node = Node(value)
        node.child = build(child)
        if previous is None:
            head = node
        else:
            previous.next = node
            node.prev = previous
        previous = node
    return head


def all_nodes(head):
    """Brute force order: recursive depth-first walk that collects every node in a list."""
    result = []
    while head is not None:
        result.append(head)
        result.extend(all_nodes(head.child))
        head = head.next
    return result


def nodes_outside_empty(head):
    """The same walk, but it does not enter the child list of an empty node."""
    result = []
    while head is not None:
        if head.val is not None:
            result.append(head)
            result.extend(nodes_outside_empty(head.child))
        head = head.next
    return result


def snapshot(head):
    """Record every node with its four fields, by identity."""
    return [(id(n), n.val, id(n.prev), id(n.next), id(n.child)) for n in all_nodes(head)]


def random_spec(rng, budget, depth=0):
    """Return a random spec with at most `budget` nodes."""
    spec = []
    while budget > 0 and rng.random() < 0.8:
        budget -= 1
        value = rng.choice([E, 0, rng.randint(-9, 9), rng.randint(-9, 9)])
        child = []
        if depth < 6 and rng.random() < 0.4:
            child = random_spec(rng, budget, depth + 1)
            budget -= count(child)
        spec.append((value, child))
    return spec


def count(spec):
    return sum(1 + count(child) for _, child in spec)


class FlattenCase(unittest.TestCase):
    def assert_flat(self, head, expected_nodes):
        """The result must hold exactly these node objects, with sound links and no child."""
        node, previous = head, None
        for expected in expected_nodes:
            self.assertIs(node, expected)
            self.assertIs(node.prev, previous)
            self.assertIsNone(node.child)
            previous, node = node, node.next
        self.assertIsNone(node)

    def check(self, function, spec, expected_values):
        head = build(spec)
        result = function(head)
        values = []
        previous = None
        while result is not None and len(values) <= len(expected_values):
            values.append(result.val)
            self.assertIs(result.prev, previous)
            self.assertIsNone(result.child)
            previous, result = result, result.next
        self.assertEqual(values, expected_values)


class TestExamples(FlattenCase):
    def test_child_list_goes_after_its_parent(self):
        self.check(flatten, [1, (2, [3, 4]), 5], [1, 2, 3, 4, 5])

    def test_empty_nodes_inside_a_child_list(self):
        self.check(flatten, [1, (2, [E, 3, E]), 4], [1, 2, 3, 4])

    def test_empty_parent_keeps_its_child_list(self):
        self.check(flatten, [1, (E, [2, 3]), 4], [1, 2, 3, 4])

    def test_empty_head(self):
        self.check(flatten, [(E, [(E, [1, 2]), 3]), 4], [1, 2, 3, 4])

    def test_all_empty(self):
        self.check(flatten, [E, (E, [E, (E, [E])]), E], [])

    def test_zero_is_a_value(self):
        self.check(flatten, [0, (E, [0]), 1], [0, 0, 1])

    def test_three_levels(self):
        self.check(
            flatten, [1, (E, [2, (3, [4]), E]), (E, [(5, [E, 6])]), 7], [1, 2, 3, 4, 5, 6, 7]
        )

    def test_no_list(self):
        self.assertIsNone(flatten(None))


class TestEdges(FlattenCase):
    def test_single_nodes(self):
        self.check(flatten, [5], [5])
        self.check(flatten, [E], [])
        self.check(flatten, [(5, [6])], [5, 6])
        self.check(flatten, [(E, [6])], [6])

    def test_empty_nodes_at_each_place_of_a_flat_list(self):
        self.check(flatten, [E, 1, E, E, 2, E], [1, 2])

    def test_last_kept_node_has_no_next(self):
        self.check(flatten, [1, (E, [E])], [1])
        self.check(flatten, [(1, [E]), E], [1])

    def test_false_and_blank_string_are_values(self):
        self.check(flatten, [False, (E, [""]), "a"], [False, "", "a"])

    def test_custom_empty_rule(self):
        self.check(
            lambda head: flatten(head, lambda val: val == ""), ["a", ("", ["b", ""]), "c"],
            ["a", "b", "c"],
        )

    def test_empty_rule_can_make_none_a_value(self):
        self.check(lambda head: flatten(head, lambda val: val == 0), [E, 0, 1], [E, 1])

    def test_default_rule_uses_identity(self):
        class EqualToAll:
            def __eq__(self, other):
                return True

            __hash__ = object.__hash__

        value = EqualToAll()
        node = Node(value)
        self.assertIs(flatten(node), node)
        self.assertIs(node.val, value)

    def test_child_lists_that_end_on_every_level(self):
        self.check(flatten, [(1, [(2, [(E, [(3, [E])])])])], [1, 2, 3])
        self.check(flatten, [(E, [(E, [E, (E, [7])])]), (E, [E]), 8], [7, 8])
        self.check(flatten, [(5, [5, (5, [5])]), 5], [5, 5, 5, 5, 5])

    def test_dropped_nodes_hold_no_links(self):
        head = build([1, (E, [2, E]), E, 3])
        dropped = [n for n in all_nodes(head) if n.val is None]
        self.assertEqual(len(dropped), 3)
        flatten(head)
        for node in dropped:
            self.assertEqual((node.prev, node.next, node.child), (None, None, None))

    def test_flattening_twice_changes_nothing(self):
        once = flatten(build([1, (E, [2, (3, [E, 4])]), 5]))
        nodes = all_nodes(once)
        self.assert_flat(flatten(once), nodes)

    def test_head_must_be_the_first_node(self):
        for function in (flatten, flatten_keep_all, flatten_drop_subtrees):
            head = build([1, 2, 3])
            before = snapshot(head)
            with self.assertRaises(ValueError):
                function(head.next)
            self.assertEqual(snapshot(head), before)
        with self.assertRaises(ValueError):
            next(iter_values(build([1, 2]).next))


class TestVariants(FlattenCase):
    def test_keep_all(self):
        self.check(flatten_keep_all, [1, (E, [2, E]), 3], [1, E, 2, E, 3])
        self.check(flatten_keep_all, [E], [E])
        self.assertIsNone(flatten_keep_all(None))

    def test_drop_subtrees(self):
        self.check(flatten_drop_subtrees, [1, (E, [2, (3, [4])]), (5, [E, 6]), 7], [1, 5, 6, 7])
        self.check(flatten_drop_subtrees, [(E, [1, 2])], [])
        self.assertIsNone(flatten_drop_subtrees(None))

    def test_drop_subtrees_leaves_the_removed_list_whole(self):
        head = build([1, (E, [2, 3]), 4])
        removed = head.next
        flatten_drop_subtrees(head)
        self.assertIsNone(removed.prev)
        self.assertIsNone(removed.next)
        self.assertEqual([n.val for n in all_nodes(removed.child)], [2, 3])

    def test_iter_values(self):
        head = build([1, (E, [2, (3, [E, 4])]), E, 5])
        before = snapshot(head)
        self.assertEqual(list(iter_values(head)), [1, 2, 3, 4, 5])
        self.assertEqual(snapshot(head), before)
        self.assertEqual(list(iter_values(None)), [])
        self.assertEqual(list(iter_values(build([E, (E, [E])]))), [])
        self.assertEqual(list(iter_values(build([0, E, 1]), lambda val: val == 0)), [E, 1])


class TestOtherVersions(FlattenCase):
    """Variants 4 to 6 must give the same nodes and links as flatten."""

    VERSIONS = (flatten_version_b, flatten_version_c, flatten_version_d)

    CASES = (
        ([], []),
        ([E], []),
        ([1, (2, [3, 4]), 5], [1, 2, 3, 4, 5]),
        ([1, (2, [E, 3, E]), 4], [1, 2, 3, 4]),
        ([1, (E, [2, 3]), 4], [1, 2, 3, 4]),
        ([(E, [(E, [1, 2]), 3]), 4], [1, 2, 3, 4]),
        ([E, (E, [E, (E, [E])]), E], []),
        ([0, (E, [0]), 1], [0, 0, 1]),
        ([E, 1, 2], [1, 2]),
        ([1, 2, E], [1, 2]),
        ([1, E, (E, [E]), E, 2], [1, 2]),
        ([1, (E, [2, (3, [4]), E]), (E, [(5, [E, 6])]), 7], [1, 2, 3, 4, 5, 6, 7]),
    )

    def test_examples_and_edges(self):
        for function in (flatten,) + self.VERSIONS:
            for spec, expected in self.CASES:
                with self.subTest(function=function.__name__, spec=spec):
                    head = build(spec)
                    kept = [n for n in all_nodes(head) if n.val is not None]
                    self.assertEqual([n.val for n in kept], expected)
                    self.assert_flat(function(head), kept)

    def test_custom_rule_dropped_nodes_and_bad_head(self):
        for function in self.VERSIONS:
            with self.subTest(function=function.__name__):
                self.check(
                    lambda head: function(head, lambda val: val == ""),
                    ["a", ("", ["b", ""]), "c", E],
                    ["a", "b", "c", E],
                )
                head = build([1, (E, [2, E]), E, 3])
                dropped = [n for n in all_nodes(head) if n.val is None]
                function(head)
                for node in dropped:
                    self.assertEqual((node.prev, node.next, node.child), (None, None, None))
                head = build([1, (2, [3]), 4])
                before = snapshot(head)
                with self.assertRaises(ValueError):
                    function(head.next)
                self.assertEqual(snapshot(head), before)

    def test_random(self):
        rng = random.Random(71)
        for _ in range(2000):
            spec = random_spec(rng, rng.randint(0, 14))
            for function in self.VERSIONS:
                head = build(spec)
                kept = [n for n in all_nodes(head) if n.val is not None]
                self.assert_flat(function(head), kept)

    def test_moderate_depth(self):
        spec = [1]
        for level in range(300):
            spec = [(E if level % 2 else 2, spec), 3]
        for function in self.VERSIONS:
            head = build(spec)
            kept = [n for n in all_nodes(head) if n.val is not None]
            self.assert_flat(function(head), kept)

    def test_versions_b_and_d_take_deep_nesting(self):
        for function in (flatten_version_b, flatten_version_d):
            head = parent = Node(0)
            for level in range(1, 50_000):
                parent.child = Node(level)
                parent = parent.child
            node = function(head)
            for level in range(50_000):
                self.assertEqual(node.val, level)
                node = node.next
            self.assertIsNone(node)


class TestCheckedValues(unittest.TestCase):
    def test_flat_lists(self):
        self.assertEqual(checked_values(None), [])
        self.assertEqual(checked_values(build([1])), [1])
        self.assertEqual(checked_values(build([0, E, 0])), [0, E, 0])

    def test_bad_links(self):
        cases = []
        head = build([1, 2, 3])
        head.next.next.prev = head
        cases.append(head)
        head = build([1, 2, 3])
        head.next.prev = None
        cases.append(head)
        cases.append(build([1, 2]).next)
        cases.append(build([1, (2, [3])]))
        for target in range(3):
            head = build([1, 2, 3])
            nodes = [head, head.next, head.next.next]
            nodes[2].next = nodes[target]
            cases.append(head)
        head = build([1, 2, 3])
        head.next.next.next = head
        head.prev = head.next.next  # a full ring
        cases.append(head)
        for bad in cases:
            with self.assertRaises(ValueError):
                checked_values(bad)


class TestCheck(unittest.TestCase):
    def test_sound_lists(self):
        self.assertEqual(check_multilevel(None), 0)
        self.assertEqual(check_multilevel(build([1, (E, [2, (3, [4])]), 5])), 6)

    def test_cycle_on_one_level(self):
        head = build([1, 2, 3])
        head.next.next.next = head
        with self.assertRaises(ValueError):
            check_multilevel(head)

    def test_child_that_points_to_an_ancestor(self):
        head = build([1, (2, [3])])
        head.next.child.child = head
        with self.assertRaises(ValueError):
            check_multilevel(head)

    def test_child_list_with_two_parents(self):
        head = build([(1, [3]), 2])
        head.next.child = head.child
        with self.assertRaises(ValueError):
            check_multilevel(head)

    def test_wrong_prev_links(self):
        head = build([1, 2, 3])
        head.next.next.prev = head
        with self.assertRaises(ValueError):
            check_multilevel(head)
        with self.assertRaises(ValueError):
            check_multilevel(build([1, 2]).next)
        parent = build([(1, [2])])
        parent.child.prev = parent
        with self.assertRaises(ValueError):
            check_multilevel(parent)


class TestRandom(FlattenCase):
    def test_against_brute_force(self):
        rng = random.Random(70)
        saw_empty_parent = saw_all_empty = 0
        for _ in range(4000):
            spec = random_spec(rng, rng.randint(0, 14))

            head = build(spec)
            nodes = all_nodes(head)
            kept = [n for n in nodes if n.val is not None]
            saw_empty_parent += any(n.val is None and n.child for n in nodes)
            saw_all_empty += bool(nodes) and not kept
            self.assertEqual(check_multilevel(head), len(nodes))
            self.assertEqual(list(iter_values(head)), [n.val for n in kept])
            self.assert_flat(flatten(head), kept)

            head = build(spec)
            nodes = all_nodes(head)
            self.assert_flat(flatten_keep_all(head), nodes)

            head = build(spec)
            kept = nodes_outside_empty(head)
            self.assert_flat(flatten_drop_subtrees(head), kept)
        self.assertGreater(saw_empty_parent, 100)
        self.assertGreater(saw_all_empty, 100)


class TestLarge(FlattenCase):
    def deep(self, levels):
        """One node per level plus a right neighbor. Every second level has an empty parent."""
        head = Node(0)
        parent = head
        for level in range(1, levels):
            child = Node(level if level % 2 == 0 else None)
            after = Node(-level)
            child.next, after.prev = after, child
            parent.child = child
            parent = child
        return head

    def test_deep_nesting(self):
        levels = 50_000
        expected = [v for v in range(0, levels, 2)] + [-v for v in range(levels - 1, 0, -1)]
        self.assertEqual(check_multilevel(self.deep(levels)), 2 * levels - 1)
        # assertTrue, because assertEqual is very slow when two long lists differ.
        self.assertTrue(list(iter_values(self.deep(levels))) == expected)
        node = flatten(self.deep(levels))
        values = []
        while node is not None:
            values.append(node.val)
            node = node.next
        self.assertTrue(values == expected)

    def test_wide_list_is_linear(self):
        # Each of 50,000 parents has a child. Walking to the end of the whole rest for each
        # parent would take more than a billion steps.
        head = previous = None
        for value in range(50_000):
            node = Node(value)
            node.child = Node(None)
            if previous is None:
                head = node
            else:
                previous.next, node.prev = node, previous
            previous = node
        start = time.perf_counter()
        node = flatten(head)
        self.assertLess(time.perf_counter() - start, 3)
        for value in range(50_000):
            self.assertEqual(node.val, value)
            node = node.next
        self.assertIsNone(node)


class TestNestedTails(FlattenCase):
    FUNCTIONS = (flatten, flatten_version_b, flatten_version_c, flatten_version_d)

    def test_child_at_the_tail_of_a_child_list(self):
        for function in self.FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.check(function, [(1, [2, (3, [4, (E, [5])])]), 6], [1, 2, 3, 4, 5, 6])

    def test_empty_head_leaves_no_prev_link_on_the_new_head(self):
        for function in self.FUNCTIONS:
            with self.subTest(function=function.__name__):
                head = build([E, (E, [E]), (E, [0, E]), 0])
                kept = [n for n in all_nodes(head) if n.val is not None]
                self.assert_flat(function(head), kept)


if __name__ == "__main__":
    unittest.main()
