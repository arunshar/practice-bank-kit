"""Tests for a054. Every queue is compared with a plain Python list."""

import itertools
import random
import unittest

from solution import ContainerAssistedQueue, ManualQueue

QUEUE_CLASSES = (ManualQueue, ContainerAssistedQueue)


def build(queue_class, values):
    queue = queue_class()
    for value in values:
        queue.enqueue(value)
    return queue


def drain(queue):
    out = []
    while not queue.is_empty():
        out.append(queue.dequeue())
    return out


# Brute-force models. Each one returns (values that stay, reported result).


def model_delete(values, x):
    for i, value in enumerate(values):
        if value == x:
            return values[:i] + values[i + 1:], True
    return values[:], False


def model_delete_all(values, x):
    kept = [value for value in values if value != x]
    return kept, len(values) - len(kept)


def model_keep_first(values):
    kept = [v for i, v in enumerate(values) if v not in values[:i]]
    return kept, len(values) - len(kept)


def model_keep_none(values):
    kept = [v for v in values if values.count(v) == 1]
    return kept, len(values) - len(kept)


class CountingValue:
    """A value that counts how many times any two of its kind are compared."""

    comparisons = 0

    def __init__(self, number):
        self.number = number

    def __eq__(self, other):
        CountingValue.comparisons += 1
        return self.number == other.number

    def __hash__(self):
        return hash(self.number)


class QueueCase(unittest.TestCase):
    def assert_state(self, queue, expected):
        """Check every view of the queue, then check that the back works."""
        self.assertEqual(list(queue), expected)
        self.assertEqual(len(queue), len(expected))
        self.assertEqual(queue.is_empty(), not expected)
        if expected:
            self.assertEqual(queue.peek(), expected[0])
        else:
            with self.assertRaises(IndexError):
                queue.peek()

    def assert_state_and_drain(self, queue, expected):
        self.assert_state(queue, expected)
        queue.enqueue("last")
        self.assert_state(queue, expected + ["last"])
        self.assertEqual(drain(queue), expected + ["last"])
        self.assert_state(queue, [])


class TestBaseQueue(QueueCase):
    def test_example_sequence(self):
        queue = ManualQueue()
        self.assertIsNone(queue.enqueue(1))
        queue.enqueue(2)
        self.assert_state(queue, [1, 2])
        self.assertEqual(queue.dequeue(), 1)
        self.assert_state(queue, [2])
        self.assertEqual(queue.dequeue(), 2)
        self.assert_state(queue, [])
        queue.enqueue(3)
        self.assert_state_and_drain(queue, [3])

    def test_new_queue_is_empty(self):
        self.assert_state(ManualQueue(), [])

    def test_empty_dequeue_raises_and_queue_still_works(self):
        queue = ManualQueue()
        for _ in range(2):
            with self.assertRaises(IndexError):
                queue.dequeue()
        self.assert_state_and_drain(queue, [])

    def test_none_and_falsy_values_are_ordinary(self):
        values = [None, 0, "", False, None]
        self.assert_state_and_drain(build(ManualQueue, values), values)

    def test_iteration_does_not_consume(self):
        queue = build(ManualQueue, [1, 2, 3])
        self.assertEqual(list(queue), [1, 2, 3])
        self.assert_state(queue, [1, 2, 3])

    def test_two_queues_are_independent(self):
        first, second = build(ManualQueue, [1]), build(ManualQueue, [2])
        first.enqueue(3)
        self.assert_state(first, [1, 3])
        self.assert_state(second, [2])

    def test_large_queue(self):
        n = 200_000
        queue = build(ManualQueue, range(n))
        self.assertEqual(len(queue), n)
        for expected in range(n):
            if queue.dequeue() != expected:
                self.fail("wrong order")
        self.assert_state(queue, [])

    def test_large_queue_can_be_dropped_without_draining(self):
        queue = build(ManualQueue, range(200_000))
        del queue


class TestDelete(QueueCase):
    def test_examples(self):
        queue = build(ManualQueue, [5, 7, 5, 9])
        self.assertIs(queue.delete(4), False)
        self.assert_state(queue, [5, 7, 5, 9])
        self.assertIs(queue.delete(5), True)
        self.assert_state_and_drain(queue, [7, 5, 9])
        queue = build(ManualQueue, [5, 7, 5, 9])
        self.assertEqual(queue.delete_all(5), 2)
        self.assert_state_and_drain(queue, [7, 9])

    def test_head_middle_tail(self):
        for x, expected in ((1, [2, 3]), (2, [1, 3]), (3, [1, 2])):
            with self.subTest(x=x):
                queue = build(ManualQueue, [1, 2, 3])
                self.assertIs(queue.delete(x), True)
                self.assert_state_and_drain(queue, expected)
                queue = build(ManualQueue, [1, 2, 3])
                self.assertEqual(queue.delete_all(x), 1)
                self.assert_state_and_drain(queue, expected)

    def test_empty_and_single(self):
        queue = ManualQueue()
        self.assertIs(queue.delete(1), False)
        self.assertEqual(queue.delete_all(1), 0)
        self.assert_state(queue, [])
        queue = build(ManualQueue, [1])
        self.assertIs(queue.delete(1), True)
        self.assert_state_and_drain(queue, [])
        queue = build(ManualQueue, [1])
        self.assertEqual(queue.delete_all(1), 1)
        self.assert_state_and_drain(queue, [])

    def test_delete_all_runs_of_matches(self):
        for values in ([4, 4, 4], [4, 4, 1], [1, 4, 4], [4, 1, 4, 4, 2, 4]):
            with self.subTest(values=values):
                expected, count = model_delete_all(values, 4)
                queue = build(ManualQueue, values)
                self.assertEqual(queue.delete_all(4), count)
                self.assert_state_and_drain(queue, expected)

    def test_none_and_unhashable_values(self):
        queue = build(ManualQueue, [None, [1], None, [1]])
        self.assertIs(queue.delete([1]), True)
        self.assertEqual(queue.delete_all(None), 2)
        self.assert_state_and_drain(queue, [[1]])

    def test_equality_rule(self):
        queue = build(ManualQueue, [1.0, True, 2])
        self.assertEqual(queue.delete_all(1), 2)
        self.assert_state(queue, [2])
        nan = float("nan")
        queue = build(ManualQueue, [nan, 1])
        self.assertIs(queue.delete(nan), False)
        self.assertEqual(queue.delete_all(nan), 0)
        self.assertEqual(len(queue), 2)


class TestDuplicates(QueueCase):
    def test_all_shapes(self):
        cases = (
            [], [1], [1, 1], [1, 1, 1], [1, 2, 3], [1, 2, 1, 3, 2],
            [1, 1, 2], [2, 1, 1], [1, 2, 2, 3], [1, 2, 2, 1], [None, 0, None],
        )
        for queue_class in QUEUE_CLASSES:
            for values in cases:
                with self.subTest(queue_class=queue_class, values=values):
                    queue = build(queue_class, values)
                    expected, count = model_keep_first(values)
                    self.assertEqual(queue.remove_all_duplicates(), count)
                    self.assert_state_and_drain(queue, expected)
                    queue = build(queue_class, values)
                    expected, count = model_keep_none(values)
                    self.assertEqual(queue.remove_repeated_values(), count)
                    self.assert_state_and_drain(queue, expected)

    def test_examples_with_literal_answers(self):
        for queue_class in QUEUE_CLASSES:
            with self.subTest(queue_class=queue_class):
                queue = build(queue_class, [1, 2, 1, 3, 2])
                self.assertEqual(queue.remove_all_duplicates(), 2)
                self.assert_state(queue, [1, 2, 3])
                queue = build(queue_class, [1, 2, 1, 3, 2])
                self.assertEqual(queue.remove_repeated_values(), 4)
                self.assert_state(queue, [3])

    def test_first_copy_is_the_one_that_stays(self):
        # 1, 1.0 and True are equal, so only the type shows which copy stayed.
        for queue_class in QUEUE_CLASSES:
            with self.subTest(queue_class=queue_class):
                queue = build(queue_class, [1.0, 1, True])
                self.assertEqual(queue.remove_all_duplicates(), 2)
                self.assertIs(type(queue.dequeue()), float)

    def test_nan_is_never_a_duplicate(self):
        nan = float("nan")
        for queue_class in QUEUE_CLASSES:
            with self.subTest(queue_class=queue_class):
                queue = build(queue_class, [nan, 1, nan, 1])
                self.assertEqual(queue.remove_all_duplicates(), 1)
                self.assertEqual(len(queue), 3)
                queue = build(queue_class, [nan, 1, nan, 1])
                self.assertEqual(queue.remove_repeated_values(), 2)
                self.assertEqual(len(queue), 2)

    def test_unhashable_values(self):
        values = [[1], [2], [1]]
        queue = build(ManualQueue, values)
        self.assertEqual(queue.remove_all_duplicates(), 1)
        self.assert_state_and_drain(queue, [[1], [2]])
        queue = build(ManualQueue, values)
        self.assertEqual(queue.remove_repeated_values(), 2)
        self.assert_state_and_drain(queue, [[2]])

    def test_unhashable_value_changes_nothing_with_helpers(self):
        values = [1, 1, [2]]
        queue = build(ContainerAssistedQueue, values)
        with self.assertRaises(TypeError):
            queue.remove_all_duplicates()
        self.assert_state(queue, values)
        with self.assertRaises(TypeError):
            queue.remove_repeated_values()
        self.assert_state_and_drain(queue, values)

    def test_number_of_comparisons(self):
        n = 200
        limits = ((ManualQueue, n * (n - 1) // 2), (ContainerAssistedQueue, 5 * n))
        for queue_class, limit in limits:
            for name in ("remove_all_duplicates", "remove_repeated_values"):
                with self.subTest(queue_class=queue_class, name=name):
                    queue = build(queue_class, [CountingValue(i) for i in range(n)])
                    CountingValue.comparisons = 0
                    self.assertEqual(getattr(queue, name)(), 0)
                    self.assertLessEqual(CountingValue.comparisons, limit)


class TestEverySmallQueue(QueueCase):
    def test_all_deletions(self):
        for queue_class in QUEUE_CLASSES:
            for size in range(6):
                for values in map(list, itertools.product(range(3), repeat=size)):
                    calls = (
                        ("delete", (0,), model_delete(values, 0)),
                        ("delete_all", (0,), model_delete_all(values, 0)),
                        ("remove_all_duplicates", (), model_keep_first(values)),
                        ("remove_repeated_values", (), model_keep_none(values)),
                    )
                    for name, arguments, (expected, result) in calls:
                        queue = build(queue_class, values)
                        self.assertEqual(
                            getattr(queue, name)(*arguments), result, (name, values)
                        )
                        self.assert_state_and_drain(queue, expected)

    def test_long_queues_need_no_recursion(self):
        n = 50_000
        for queue_class in QUEUE_CLASSES:
            for name, kept in (
                ("remove_all_duplicates", ["a", "b"]),
                ("remove_repeated_values", []),
            ):
                with self.subTest(queue_class=queue_class, name=name):
                    queue = build(queue_class, ["a", "b"] * n)
                    self.assertEqual(getattr(queue, name)(), 2 * n - len(kept))
                    self.assert_state_and_drain(queue, kept)


class TestRandomized(QueueCase):
    def test_random_operations_against_a_list(self):
        rng = random.Random(54)
        operations = ["enqueue"] * 8 + ["dequeue"] * 2 + [
            "delete", "delete_all", "remove_all_duplicates", "remove_repeated_values",
        ]
        for trial in range(400):
            queue = QUEUE_CLASSES[trial % 2]()
            model = []
            for _ in range(60):
                name = rng.choice(operations)
                x = rng.randrange(6)
                if name == "enqueue":
                    queue.enqueue(x)
                    model.append(x)
                elif name == "dequeue":
                    if model:
                        self.assertEqual(queue.dequeue(), model.pop(0))
                    else:
                        with self.assertRaises(IndexError):
                            queue.dequeue()
                elif name == "delete":
                    model, result = model_delete(model, x)
                    self.assertIs(queue.delete(x), result)
                elif name == "delete_all":
                    model, result = model_delete_all(model, x)
                    self.assertEqual(queue.delete_all(x), result)
                elif name == "remove_all_duplicates":
                    model, result = model_keep_first(model)
                    self.assertEqual(queue.remove_all_duplicates(), result)
                else:
                    model, result = model_keep_none(model)
                    self.assertEqual(queue.remove_repeated_values(), result)
                self.assert_state(queue, model)
            self.assertEqual(drain(queue), model)


if __name__ == "__main__":
    unittest.main()
