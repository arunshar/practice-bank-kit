"""Tests for f067. They import only from the module `solution`."""
import random
import time
import tracemalloc
import unittest

from solution import (
    LeanMinStack,
    MinQueue,
    MinStack,
    PopMinStack,
    SingleSlotMinStack,
    window_minimums,
)

ALL_STACKS = (MinStack, LeanMinStack, SingleSlotMinStack, PopMinStack)


def filled(cls, values):
    """Build a stack and push the values in order."""
    stack = cls()
    for value in values:
        stack.push(value)
    return stack


def brute_pop_min(values):
    """Remove the minimum nearest the end of the list."""
    smallest = min(values)
    index = max(i for i, value in enumerate(values) if value == smallest)
    return values.pop(index)


def brute_records(values):
    """Count the values that are strictly smaller than everything below them."""
    return sum(all(value < lower for lower in values[:i]) for i, value in enumerate(values))


class SharedStackTests(unittest.TestCase):
    """Every stack class must meet the contract of the base problem."""

    def test_first_two_example_traces(self):
        for cls in ALL_STACKS:
            with self.subTest(cls=cls.__name__):
                stack = filled(cls, (5, 3, 7, 3))
                self.assertEqual([stack.getMin(), stack.pop(), stack.top(), stack.getMin()], [3, 3, 7, 3])
                self.assertEqual([stack.pop(), stack.pop(), stack.top(), stack.getMin()], [7, 3, 5, 5])

    def test_equal_minimums_example(self):
        for cls in ALL_STACKS:
            with self.subTest(cls=cls.__name__):
                stack = filled(cls, (2, 1, 1))
                self.assertEqual([stack.pop(), stack.getMin(), stack.pop(), stack.getMin()], [1, 1, 1, 2])

    def test_empty_raises_and_stack_stays_usable(self):
        for cls in ALL_STACKS:
            with self.subTest(cls=cls.__name__):
                stack = cls()
                for value in (4, -9, 6):
                    for name in ("pop", "top", "getMin"):
                        self.assertRaises(IndexError, getattr(stack, name))
                    stack.push(value)
                    # An old minimum must not survive after the stack was emptied.
                    self.assertEqual((stack.top(), stack.getMin()), (value, value))
                    self.assertEqual(stack.pop(), value)

    def test_reads_change_nothing(self):
        for cls in ALL_STACKS:
            with self.subTest(cls=cls.__name__):
                stack = filled(cls, (1, 0, 2))
                self.assertEqual([stack.getMin(), stack.top()] * 2, [0, 2, 0, 2])
                self.assertEqual([stack.pop() for _ in range(3)], [2, 0, 1])

    def test_rejects_non_int_and_changes_nothing(self):
        for cls in ALL_STACKS:
            with self.subTest(cls=cls.__name__):
                stack = cls()
                for bad in (True, 1.5, "1", None):
                    self.assertRaises(TypeError, stack.push, bad)
                self.assertRaises(IndexError, stack.top)
                stack.push(3)
                self.assertRaises(TypeError, stack.push, False)
                self.assertEqual((stack.top(), stack.getMin()), (3, 3))

    def test_very_large_values(self):
        big = 2**63
        for cls in ALL_STACKS:
            with self.subTest(cls=cls.__name__):
                stack = filled(cls, (big, -big, big))
                self.assertEqual((stack.pop(), stack.getMin()), (big, -big))
                self.assertEqual((stack.pop(), stack.getMin()), (-big, big))

    def test_random_against_list(self):
        for cls in ALL_STACKS:
            for spread in (1, 4, 10**12):
                with self.subTest(cls=cls.__name__, spread=spread):
                    rng = random.Random(67)
                    stack, model = cls(), []
                    for _ in range(3000):
                        if model and rng.random() < 0.48:
                            self.assertEqual(stack.pop(), model.pop())
                        else:
                            value = rng.randint(-spread, spread)
                            stack.push(value)
                            model.append(value)
                        if model:
                            self.assertEqual((stack.top(), stack.getMin()), (model[-1], min(model)))

    def test_many_values_are_fast(self):
        # Reading the minimum by a scan would need about 2 * 10**10 steps here.
        count = 200_000
        for cls in ALL_STACKS:
            with self.subTest(cls=cls.__name__):
                stack = cls()
                start = time.perf_counter()
                for value in range(count, 0, -1):
                    stack.push(value)
                    if stack.getMin() != value:
                        self.fail("wrong minimum")
                for value in range(1, count + 1):
                    if stack.getMin() != value or stack.pop() != value:
                        self.fail("wrong minimum after a pop")
                self.assertLess(time.perf_counter() - start, 4)


class LeanMinStackTests(unittest.TestCase):
    def test_record_counts(self):
        self.assertEqual(LeanMinStack().extra_records(), 0)
        for values, expected in (([7] * 1000, 1), (range(1000), 1), ((5, 3, 7, 3, 2), 3), ((3, 2, 1), 3)):
            self.assertEqual(filled(LeanMinStack, values).extra_records(), expected)

    def test_random_record_counts(self):
        rng = random.Random(68)
        stack, model = LeanMinStack(), []
        for _ in range(3000):
            if model and rng.random() < 0.49:
                stack.pop()
                model.pop()
            else:
                value = rng.randint(-9, 9)
                stack.push(value)
                model.append(value)
            self.assertEqual(stack.extra_records(), brute_records(model))


class PopMinStackTests(unittest.TestCase):
    def test_tie_removes_copy_nearest_the_top(self):
        stack = filled(PopMinStack, (1, 9, 1, 8))
        self.assertEqual((stack.popMin(), len(stack)), (1, 3))
        # The remaining order from the top is 8, 9, 1.
        self.assertEqual([stack.pop() for _ in range(3)], [8, 9, 1])

    def test_removal_from_the_middle_then_reuse(self):
        stack = filled(PopMinStack, (6, 2, 5, 4))
        self.assertEqual([stack.popMin(), stack.getMin(), stack.top()], [2, 4, 4])
        self.assertEqual([stack.popMin(), stack.getMin(), stack.top()], [4, 5, 5])
        stack.push(7)
        self.assertEqual([stack.pop() for _ in range(3)], [7, 5, 6])

    def test_empty(self):
        stack = PopMinStack()
        self.assertRaises(IndexError, stack.popMin)
        stack.push(3)
        self.assertEqual(stack.popMin(), 3)
        for name in ("pop", "popMin", "top", "getMin"):
            self.assertRaises(IndexError, getattr(stack, name))
        self.assertEqual(len(stack), 0)

    def test_random_against_list(self):
        rng = random.Random(69)
        for push_share in (0.35, 0.5, 0.65):
            stack, model = PopMinStack(), []
            for _ in range(4000):
                roll = rng.random()
                if not model or roll < push_share:
                    value = rng.randint(-5, 5)
                    stack.push(value)
                    model.append(value)
                elif roll < (1 + push_share) / 2:
                    self.assertEqual(stack.pop(), model.pop())
                else:
                    self.assertEqual(stack.popMin(), brute_pop_min(model))
                self.assertEqual(len(stack), len(model))
                if model:
                    self.assertEqual((stack.top(), stack.getMin()), (model[-1], min(model)))

    def test_removed_values_leave_memory(self):
        def hidden_pushes():
            stack = filled(PopMinStack, (0,))
            for _ in range(20_000):
                stack.push(1)
                stack.pop()
            return stack

        def chained_removals():
            stack = filled(PopMinStack, (-(10**6), 10**9))
            stack.pop()
            for step in range(1, 20_001):
                stack.push(step - 10**6)
                stack.popMin()
            return stack

        for churn in (hidden_pushes, chained_removals):
            with self.subTest(churn=churn.__name__):
                tracemalloc.start()
                try:
                    stack = churn()
                    self.assertLess(tracemalloc.get_traced_memory()[0], 200_000)
                finally:
                    tracemalloc.stop()
                self.assertEqual(len(stack), 1)


class MinQueueTests(unittest.TestCase):
    def test_order_and_minimum(self):
        queue = MinQueue()
        for value in (2, 5, 1):
            queue.enqueue(value)
        self.assertEqual((queue.front(), queue.getMin()), (2, 1))
        self.assertEqual((queue.dequeue(), queue.dequeue(), queue.getMin()), (2, 5, 1))
        queue.enqueue(4)
        self.assertEqual((queue.getMin(), queue.dequeue(), queue.getMin()), (1, 1, 4))

    def test_empty_and_bad_values(self):
        queue = MinQueue()
        for value in (-3, 8):
            for name in ("dequeue", "front", "getMin"):
                self.assertRaises(IndexError, getattr(queue, name))
            queue.enqueue(value)
            self.assertEqual((queue.getMin(), queue.front(), queue.dequeue()), (value,) * 3)
        self.assertRaises(TypeError, queue.enqueue, True)
        self.assertRaises(IndexError, queue.front)

    def test_random_against_list(self):
        rng = random.Random(70)
        for add_share in (0.45, 0.6):
            queue, model = MinQueue(), []
            for _ in range(4000):
                if not model or rng.random() < add_share:
                    value = rng.randint(-6, 6)
                    queue.enqueue(value)
                    model.append(value)
                else:
                    self.assertEqual(queue.dequeue(), model.pop(0))
                if model:
                    self.assertEqual(queue.getMin(), min(model))
                    if rng.random() < 0.5:  # front may reorganize storage, so skip it sometimes
                        self.assertEqual(queue.front(), model[0])


class WindowMinimumsTests(unittest.TestCase):
    def test_small_cases(self):
        values = [4, 2, 12, 3, 8, 9]
        self.assertEqual(window_minimums(values, 3), [2, 2, 3, 3])
        self.assertEqual(window_minimums(values, 1), values)
        self.assertEqual(window_minimums(values, 6), [2])
        self.assertEqual(window_minimums(values, 7), [])
        self.assertEqual(window_minimums([], 1), [])

    def test_bad_window(self):
        for bad in (0, -1):
            self.assertRaises(ValueError, window_minimums, [1, 2], bad)
        self.assertRaises(TypeError, window_minimums, [1, 2], 1.0)

    def test_random_against_slices(self):
        rng = random.Random(71)
        for _ in range(500):
            values = [rng.randint(-9, 9) for _ in range(rng.randint(0, 20))]
            k = rng.randint(1, 22)
            expected = [min(values[i : i + k]) for i in range(len(values) - k + 1)]
            self.assertEqual(window_minimums(values, k), expected)


class AdversarialTests(unittest.TestCase):
    def test_zero_around_negative_values(self):
        for cls in ALL_STACKS:
            with self.subTest(cls=cls.__name__):
                stack = filled(cls, (0, 0, -1, 0, -1, -2))
                seen = []
                for _ in range(6):
                    seen.append((stack.getMin(), stack.pop()))
                self.assertEqual(seen, [(-2, -2), (-1, -1), (-1, 0), (-1, -1), (0, 0), (0, 0)])

    def test_pop_min_when_the_minimum_is_the_bottom_then_push_a_tie(self):
        stack = filled(PopMinStack, (-1, 0, 0))
        self.assertEqual((stack.popMin(), stack.getMin(), stack.top()), (-1, 0, 0))
        stack.push(0)
        self.assertEqual([stack.popMin() for _ in range(3)], [0, 0, 0])
        self.assertRaises(IndexError, stack.getMin)

    def test_pop_min_correct_across_a_heap_rebuild(self):
        stack = filled(PopMinStack, range(100))
        self.assertEqual([stack.pop() for _ in range(95)], list(range(99, 4, -1)))
        stack.push(2)
        self.assertEqual([stack.popMin() for _ in range(6)], [0, 1, 2, 2, 3, 4])

    def test_queue_rejected_value_keeps_the_minimum(self):
        queue = MinQueue()
        queue.enqueue(4)
        for bad in (False, -1.5, None):
            self.assertRaises(TypeError, queue.enqueue, bad)
        self.assertEqual((queue.getMin(), queue.dequeue()), (4, 4))

    def test_window_rejects_bool_size_and_bad_values(self):
        self.assertRaises(TypeError, window_minimums, [1, 2], True)
        self.assertRaises(TypeError, window_minimums, [1, None], 1)


if __name__ == "__main__":
    unittest.main()
