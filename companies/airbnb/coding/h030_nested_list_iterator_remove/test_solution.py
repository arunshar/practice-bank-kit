"""Tests for h030. Run with: practicebank test h030 --target solution"""

import copy
import random
import unittest

from solution import DeepNestedIterator, NestedListIterator

SOURCE_DATA = [[], [1, 2, 3], [4, 5], [], [], [6], [7, 8], [], [9], [10], []]


def drain(iterator):
    """Collect everything through hasNext() and next()."""
    values = []
    while iterator.hasNext():
        values.append(iterator.next())
    return values


class Reference:
    """Brute force: keep a flat list of leaves and rebuild the data on demand."""

    def __init__(self, data):
        self.shape = copy.deepcopy(data)
        self.leaves = []
        self._collect(self.shape)
        self.removed = set()
        self.position = 0
        self.can_remove = False

    def _collect(self, node):
        for i, item in enumerate(node):
            if isinstance(item, list):
                self._collect(item)
            else:
                node[i] = (len(self.leaves), item)
                self.leaves.append(item)

    def has_next(self):
        return self.position < len(self.leaves)

    def next(self):
        self.position += 1
        self.can_remove = True
        return self.leaves[self.position - 1]

    def remove(self):
        self.removed.add(self.position - 1)
        self.can_remove = False

    def data(self, node=None):
        node = self.shape if node is None else node
        return [
            self.data(item) if isinstance(item, list) else item[1]
            for item in node
            if isinstance(item, list) or item[0] not in self.removed
        ]


class SharedRules:
    """Rules that hold for both classes on a list of rows."""

    make = None

    def test_source_full_visit(self):
        data = copy.deepcopy(SOURCE_DATA)
        iterator = self.make(data)
        self.assertEqual(drain(iterator), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        self.assertIs(iterator.hasNext(), False)
        self.assertEqual(data, SOURCE_DATA)

    def test_source_removal(self):
        data = [[], [1, 2, 3], [4, 5]]
        iterator = self.make(data)
        self.assertEqual(iterator.next(), 1)
        self.assertEqual(iterator.next(), 2)
        self.assertIsNone(iterator.remove())
        self.assertEqual(data, [[], [1, 3], [4, 5]])
        self.assertEqual(iterator.next(), 3)
        self.assertEqual(drain(iterator), [4, 5])

    def test_has_next_between_next_and_remove(self):
        data = [[1], [], [2]]
        iterator = self.make(data)
        self.assertEqual(iterator.next(), 1)
        self.assertIs(iterator.hasNext(), True)
        iterator.remove()
        self.assertEqual(data, [[], [], [2]])
        self.assertEqual(iterator.next(), 2)

    def test_has_next_then_remove_inside_a_row(self):
        data = [[1, 2, 3]]
        iterator = self.make(data)
        iterator.next()
        self.assertTrue(iterator.hasNext())
        iterator.remove()
        self.assertEqual(drain(iterator), [2, 3])
        self.assertEqual(data, [[2, 3]])

    def test_later_row_keeps_its_first_value(self):
        data = [[1, 2], [3, 4]]
        iterator = self.make(data)
        iterator.next()
        iterator.next()
        self.assertTrue(iterator.hasNext())
        iterator.remove()
        self.assertEqual(drain(iterator), [3, 4])
        self.assertEqual(data, [[1], [3, 4]])

    def test_equal_values_remove_the_exact_position(self):
        data = [[5, 5, 7, 5]]
        rows = data[0]
        iterator = self.make(data)
        for _ in range(3):
            iterator.next()
        iterator.next()
        iterator.remove()
        self.assertEqual(rows, [5, 5, 7])
        self.assertFalse(iterator.hasNext())

        data = [[5, 5, 7]]
        iterator = self.make(data)
        iterator.next()
        iterator.next()
        iterator.remove()
        self.assertEqual(data, [[5, 7]])
        self.assertEqual(iterator.next(), 7)

    def test_repeated_has_next_consumes_nothing(self):
        iterator = self.make([[], [1], [], [2]])
        for _ in range(5):
            self.assertIs(iterator.hasNext(), True)
        self.assertEqual(iterator.next(), 1)
        for _ in range(5):
            self.assertIs(iterator.hasNext(), True)
        self.assertEqual(iterator.next(), 2)
        for _ in range(5):
            self.assertIs(iterator.hasNext(), False)

    def test_next_without_has_next(self):
        iterator = self.make([[], [], [1], [], [2, 3], []])
        self.assertEqual([iterator.next() for _ in range(3)], [1, 2, 3])
        with self.assertRaises(StopIteration):
            iterator.next()

    def test_remove_before_next(self):
        data = [[1]]
        iterator = self.make(data)
        with self.assertRaises(RuntimeError):
            iterator.remove()
        self.assertTrue(iterator.hasNext())
        with self.assertRaises(RuntimeError):
            iterator.remove()
        self.assertEqual(data, [[1]])
        self.assertEqual(iterator.next(), 1)

    def test_double_remove(self):
        data = [[1, 2, 3]]
        iterator = self.make(data)
        iterator.next()
        iterator.next()
        iterator.remove()
        with self.assertRaises(RuntimeError):
            iterator.remove()
        self.assertTrue(iterator.hasNext())
        with self.assertRaises(RuntimeError):
            iterator.remove()
        self.assertEqual(data, [[1, 3]])
        self.assertEqual(iterator.next(), 3)
        iterator.remove()
        self.assertEqual(data, [[1]])

    def test_failed_next_keeps_the_right_to_remove(self):
        data = [[1, 2]]
        iterator = self.make(data)
        drain(iterator)
        for _ in range(2):
            with self.assertRaises(StopIteration):
                iterator.next()
        iterator.remove()
        self.assertEqual(data, [[1]])
        with self.assertRaises(RuntimeError):
            iterator.remove()
        with self.assertRaises(StopIteration):
            iterator.next()

    def test_empty_inputs(self):
        for data in ([], [[]], [[], [], []]):
            iterator = self.make(data)
            self.assertIs(iterator.hasNext(), False)
            with self.assertRaises(StopIteration):
                iterator.next()
            with self.assertRaises(RuntimeError):
                iterator.remove()

    def test_remove_everything_keeps_the_same_row_objects(self):
        data = copy.deepcopy(SOURCE_DATA)
        rows = list(data)
        iterator = self.make(data)
        count = 0
        while iterator.hasNext():
            iterator.next()
            iterator.remove()
            count += 1
        self.assertEqual(count, 10)
        self.assertEqual(data, [[] for _ in SOURCE_DATA])
        self.assertTrue(all(a is b for a, b in zip(data, rows)))

    def test_for_loop_with_remove(self):
        data = [[1, 2, 4], [], [6, 7], [8]]
        iterator = self.make(data)
        seen = []
        for value in iterator:
            seen.append(value)
            if value % 2 == 0:
                iterator.remove()
        self.assertEqual(seen, [1, 2, 4, 6, 7, 8])
        self.assertEqual(data, [[1], [], [7], []])

    def test_one_row_object_used_twice(self):
        row = [1, 2]
        data = [row, row]
        iterator = self.make(data)
        self.assertEqual(iterator.next(), 1)
        self.assertEqual(iterator.next(), 2)
        self.assertTrue(iterator.hasNext())
        iterator.remove()
        self.assertEqual(drain(iterator), [1])
        self.assertEqual(data, [[1], [1]])

    def test_remove_the_first_value_and_then_the_new_first_value(self):
        data = [[1, 2, 3], [4]]
        iterator = self.make(data)
        for expected, left in ((1, [2, 3]), (2, [3]), (3, [])):
            self.assertEqual(iterator.next(), expected)
            iterator.remove()
            self.assertEqual(data[0], left)
        self.assertEqual(iterator.next(), 4)

    def test_remove_the_very_last_value_after_the_end(self):
        data = [[1], [2], [], []]
        iterator = self.make(data)
        drain(iterator)
        self.assertFalse(iterator.hasNext())
        iterator.remove()
        self.assertEqual(data, [[1], [], [], []])
        self.assertFalse(iterator.hasNext())
        with self.assertRaises(StopIteration):
            iterator.next()

    def test_shared_row_changed_before_its_second_visit(self):
        row = [1, 2]
        data = [row, [9], row]
        iterator = self.make(data)
        iterator.next()
        iterator.remove()
        self.assertEqual(drain(iterator), [2, 9, 2])
        iterator.remove()
        self.assertEqual(data, [[], [9], []])

    def test_zero_and_negative_values(self):
        iterator = self.make([[0], [-1, 0]])
        self.assertEqual(drain(iterator), [0, -1, 0])

    def test_long_run_of_empty_rows(self):
        data = [[] for _ in range(100_000)] + [[1]]
        iterator = self.make(data)
        self.assertEqual(iterator.next(), 1)
        iterator.remove()
        self.assertEqual(data[-1], [])
        self.assertFalse(iterator.hasNext())

    def test_bad_values(self):
        for data in (None, 3, "12", ([1],), [(1, 2)], [[1], None], [[True]],
                     [[1.0]], [["1"]], [[1, None]]):
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.make(data)

    def run_random_operations(self, data, rng):
        reference = Reference(data)
        iterator = self.make(data)
        for _ in range(3 * len(reference.leaves) + 6):
            operation = rng.choice(["has", "next", "next", "remove"])
            if operation == "has":
                self.assertIs(iterator.hasNext(), reference.has_next())
            elif operation == "next":
                if reference.has_next():
                    self.assertEqual(iterator.next(), reference.next())
                else:
                    with self.assertRaises(StopIteration):
                        iterator.next()
            elif reference.can_remove:
                iterator.remove()
                reference.remove()
            else:
                with self.assertRaises(RuntimeError):
                    iterator.remove()
            self.assertEqual(data, reference.data())

    def test_random_rows_against_reference(self):
        rng = random.Random(30)
        for _ in range(1500):
            data = [
                [rng.randint(0, 3) for _ in range(rng.choice([0, 0, 1, 2, 4]))]
                for _ in range(rng.randint(0, 6))
            ]
            self.run_random_operations(data, rng)


class NestedListIteratorTest(SharedRules, unittest.TestCase):
    make = NestedListIterator

    def test_flat_or_deeper_input_is_rejected(self):
        for data in ([1, 2], [[1], 2], [[1, [2]]]):
            with self.subTest(data=data), self.assertRaises(ValueError):
                NestedListIterator(data)


class DeepNestedIteratorTest(SharedRules, unittest.TestCase):
    make = DeepNestedIterator

    def test_mixed_depth(self):
        self.assertEqual(drain(DeepNestedIterator([1, [2, [], [3]], 4])), [1, 2, 3, 4])

    def test_remove_after_has_next_opened_a_child(self):
        data = [1, [[2]], 3]
        iterator = DeepNestedIterator(data)
        self.assertEqual(iterator.next(), 1)
        self.assertTrue(iterator.hasNext())
        iterator.remove()
        self.assertEqual(data, [[[2]], 3])
        self.assertEqual(drain(iterator), [2, 3])

    def test_remove_after_has_next_closed_the_list(self):
        data = [[[1]], 2]
        iterator = DeepNestedIterator(data)
        iterator.next()
        self.assertTrue(iterator.hasNext())
        iterator.remove()
        self.assertEqual(data, [[[]], 2])
        self.assertEqual(iterator.next(), 2)

    def test_very_deep_input(self):
        inner = [7, 8]
        data = inner
        for _ in range(50_000):
            data = [data]
        iterator = DeepNestedIterator(data)
        self.assertEqual(iterator.next(), 7)
        iterator.remove()
        self.assertEqual(iterator.next(), 8)
        self.assertFalse(iterator.hasNext())
        self.assertEqual(inner, [8])

    def test_list_that_contains_itself(self):
        direct = [1]
        direct.append(direct)
        outer, inner = [], []
        outer.append(inner)
        inner.append(outer)
        for data in (direct, outer):
            with self.assertRaises(ValueError):
                DeepNestedIterator(data)

    def test_bad_value_deep_inside(self):
        for data in ([1, [2, [True]]], [[["x"]]], [1, (2, 3)]):
            with self.subTest(data=data), self.assertRaises(ValueError):
                DeepNestedIterator(data)

    def test_random_trees_against_reference(self):
        rng = random.Random(31)

        def tree(depth):
            return [
                tree(depth - 1) if depth and rng.random() < 0.5 else rng.randint(0, 3)
                for _ in range(rng.choice([0, 1, 2, 3]))
            ]

        for _ in range(1500):
            self.run_random_operations(tree(3), rng)


if __name__ == "__main__":
    unittest.main()
