"""Tests for p043. The reference model is a plain Python list."""

import functools
import random
import unittest

from solution import (
    FifoQueue,
    FrontReadyQueue,
    MaxQueue,
    QueueStack,
    Stack,
    StackQueue,
    run_operations,
)

QUEUE_CLASSES = (StackQueue, FrontReadyQueue, MaxQueue)


def for_each_queue_class(test):
    """Run the test once per queue class, each in its own subtest."""

    @functools.wraps(test)
    def run_all(self):
        for cls in QUEUE_CLASSES:
            with self.subTest(cls=cls.__name__):
                test(self, cls)

    return run_all


class StackLab:
    """Hands out strict stacks and counts every call made on them."""

    def __init__(self, call_limit=10_000_000):
        self.call_limit = call_limit  # stops a slow answer early
        self.created = 0
        self.changes = 0  # push and pop calls
        self.calls = 0  # all calls

    def count_call(self):
        self.calls += 1
        if self.calls > self.call_limit:
            raise AssertionError("too many stack calls")

    def make(self):
        self.created += 1
        lab = self

        class CountingStack:
            __slots__ = ("_CountingStack__data",)

            def __init__(self):
                self.__data = []

            def push(self, value):
                lab.changes += 1
                lab.count_call()
                self.__data.append(value)

            def pop(self):
                lab.changes += 1
                lab.count_call()
                return self.__data.pop()

            def peek(self):
                lab.count_call()
                return self.__data[-1]

            def is_empty(self):
                lab.count_call()
                return not self.__data

        return CountingStack()


class TestHelpers(unittest.TestCase):
    def test_stack(self):
        stack = Stack()
        self.assertTrue(stack.is_empty())
        stack.push(1)
        stack.push(2)
        self.assertEqual((stack.peek(), stack.pop(), stack.pop()), (2, 2, 1))
        self.assertRaises(IndexError, stack.pop)
        self.assertRaises(IndexError, stack.peek)

    def test_fifo_queue(self):
        queue = FifoQueue()
        queue.enqueue(1)
        queue.enqueue(2)
        self.assertEqual((queue.size(), queue.front(), queue.dequeue()), (2, 1, 1))
        self.assertEqual((queue.dequeue(), queue.size()), (2, 0))
        self.assertRaises(IndexError, queue.dequeue)
        self.assertRaises(IndexError, queue.front)


class TestQueueBehavior(unittest.TestCase):
    """Every queue class must pass the same behavior tests."""

    @for_each_queue_class
    def test_example_1(self, cls):
        ops = [["push", 1], ["push", 2], ["peek"], ["pop"], ["empty"]]
        self.assertEqual(run_operations(ops, cls), [None, None, 1, 1, False])

    @for_each_queue_class
    def test_example_2_interleaved(self, cls):
        ops = [["push", 1], ["push", 2], ["pop"], ["push", 3], ["pop"],
               ["push", 4], ["pop"], ["pop"], ["empty"]]
        want = [None, None, 1, None, 2, None, 3, 4, True]
        self.assertEqual(run_operations(ops, cls), want)

    @for_each_queue_class
    def test_example_3_new_queue(self, cls):
        self.assertIs(run_operations([["empty"]], cls)[0], True)

    @for_each_queue_class
    def test_peek_does_not_remove(self, cls):
        queue = cls()
        queue.push(7)
        queue.push(8)
        self.assertEqual([queue.peek(), queue.peek(), queue.pop()], [7, 7, 7])
        self.assertEqual(queue.peek(), 8)
        self.assertIs(queue.empty(), False)

    @for_each_queue_class
    def test_not_empty_after_partial_drain(self, cls):
        queue = cls()
        queue.push(1)
        queue.push(2)
        queue.pop()
        self.assertIs(queue.empty(), False)
        queue.pop()
        self.assertIs(queue.empty(), True)

    @for_each_queue_class
    def test_empty_queue_raises_and_stays_usable(self, cls):
        queue = cls()
        for _ in range(2):  # a new queue, then a drained queue
            self.assertRaises(IndexError, queue.pop)
            self.assertRaises(IndexError, queue.peek)
            self.assertIs(queue.empty(), True)
            queue.push(5)
            self.assertEqual(queue.pop(), 5)

    @for_each_queue_class
    def test_equal_values_are_separate_entries(self, cls):
        queue = cls()
        for value in (3, 3, 1, 3):
            queue.push(value)
        self.assertEqual([queue.pop() for _ in range(4)], [3, 3, 1, 3])
        self.assertTrue(queue.empty())

    def test_none_and_falsy_values(self):
        for cls in (StackQueue, FrontReadyQueue):
            with self.subTest(cls=cls.__name__):
                queue = cls()
                for value in (None, 0, "", False):
                    queue.push(value)
                self.assertIs(queue.empty(), False)
                self.assertIsNone(queue.peek())
                self.assertEqual([queue.pop() for _ in range(4)], [None, 0, "", False])

    @for_each_queue_class
    def test_push_right_after_a_peek(self, cls):
        queue = cls()
        for value in (1, 2):
            queue.push(value)
        self.assertEqual(queue.peek(), 1)
        queue.push(3)
        self.assertEqual([queue.pop() for _ in range(3)], [1, 2, 3])

    @for_each_queue_class
    def test_two_queues_do_not_share_state(self, cls):
        first, second = cls(), cls()
        first.push(1)
        self.assertIs(second.empty(), True)

    @for_each_queue_class
    def test_random_against_list(self, cls):
        rng = random.Random(43)
        for _ in range(200):
            queue, model = cls(), []
            push_share = rng.choice((0.3, 0.5, 0.7))
            for _ in range(60):
                if rng.random() < push_share:
                    value = rng.randint(-5, 5)
                    queue.push(value)
                    model.append(value)
                elif model:
                    self.assertEqual(queue.peek(), model[0])
                    if rng.random() < 0.7:
                        self.assertEqual(queue.pop(), model.pop(0))
                else:
                    self.assertRaises(IndexError, queue.pop)
                self.assertIs(queue.empty(), not model)


class TestCostRules(unittest.TestCase):
    def test_at_most_two_stacks(self):
        for cls in QUEUE_CLASSES:
            with self.subTest(cls=cls.__name__):
                lab = StackLab()
                queue = cls(lab.make)
                for value in range(20):
                    queue.push(value)
                self.assertEqual([queue.pop() for _ in range(20)], list(range(20)))
                self.assertGreaterEqual(lab.created, 1)
                self.assertLessEqual(lab.created, 2)

    def test_total_work_grows_with_calls_only(self):
        # A large backlog with alternating calls exposes needless moving.
        for cls in (StackQueue, MaxQueue):
            with self.subTest(cls=cls.__name__):
                lab = StackLab()
                queue = cls(lab.make)
                n = 1_000
                for value in range(n):
                    queue.push(value)
                for value in range(n):
                    self.assertEqual(queue.peek(), value)
                    self.assertEqual(queue.pop(), value)
                    queue.push(n + value)
                for value in range(n, 2 * n):
                    self.assertEqual(queue.pop(), value)
                self.assertTrue(queue.empty())
                # Each value goes on a stack and comes off at least once.
                self.assertGreaterEqual(lab.changes, 2 * 2 * n)
                self.assertLessEqual(lab.changes, 4 * 2 * n)
                self.assertLessEqual(lab.calls, 12 * 5 * n)

    def test_front_ready_reads_are_flat(self):
        lab = StackLab()
        queue = FrontReadyQueue(lab.make)
        for value in range(300):
            queue.push(value)
        for value in range(300):
            for method, want in (("peek", value), ("empty", False), ("pop", value)):
                before = lab.calls
                self.assertEqual(getattr(queue, method)(), want)
                self.assertLessEqual(lab.calls - before, 4)
        self.assertTrue(queue.empty())

    def test_hundred_thousand_calls(self):
        lab = StackLab(call_limit=12 * 100_000)
        queue = StackQueue(lab.make)
        for value in range(50_000):
            queue.push(value)
        self.assertEqual([queue.pop() for _ in range(50_000)], list(range(50_000)))


class TestQueueStack(unittest.TestCase):
    def test_order_and_peek(self):
        ops = [["push", 1], ["push", 2], ["peek"], ["pop"], ["push", 3],
               ["pop"], ["pop"], ["empty"]]
        self.assertEqual(run_operations(ops, QueueStack),
                         [None, None, 2, 2, None, 3, 1, True])

    def test_empty_raises(self):
        stack = QueueStack()
        self.assertRaises(IndexError, stack.pop)
        self.assertRaises(IndexError, stack.peek)
        self.assertIs(stack.empty(), True)

    def test_uses_one_queue(self):
        made = []

        def make():
            made.append(FifoQueue())
            return made[-1]

        stack = QueueStack(make)
        for value in range(10):
            stack.push(value)
        self.assertEqual(len(made), 1)
        self.assertEqual(made[0].size(), 10)

    def test_random_against_list(self):
        rng = random.Random(225)
        for _ in range(200):
            stack, model = QueueStack(), []
            for _ in range(40):
                if rng.random() < 0.55:
                    value = rng.randint(-5, 5)
                    stack.push(value)
                    model.append(value)
                elif model:
                    self.assertEqual(stack.peek(), model[-1])
                    self.assertEqual(stack.pop(), model.pop())
                self.assertIs(stack.empty(), not model)


class TestMaxQueue(unittest.TestCase):
    def test_max_leaves_with_its_value(self):
        ops = [["push", 5], ["push", 1], ["push", 3], ["max"], ["pop"], ["max"],
               ["push", 2], ["max"], ["pop"], ["pop"], ["max"]]
        self.assertEqual(run_operations(ops, MaxQueue),
                         [None, None, None, 5, 5, 3, None, 3, 1, 3, 2])

    def test_tied_maximum_survives_one_removal(self):
        queue = MaxQueue()
        for value in (4, 4, 1):
            queue.push(value)
        queue.pop()
        self.assertEqual(queue.max(), 4)
        queue.pop()
        self.assertEqual(queue.max(), 1)

    def test_all_negative(self):
        queue = MaxQueue()
        queue.push(-3)
        queue.push(-7)
        self.assertEqual(queue.max(), -3)
        queue.pop()
        self.assertEqual(queue.max(), -7)

    def test_empty_raises(self):
        queue = MaxQueue()
        self.assertRaises(IndexError, queue.max)
        queue.push(1)
        queue.pop()
        self.assertRaises(IndexError, queue.max)

    def test_new_maximum_behind_a_half_drained_queue(self):
        queue = MaxQueue()
        for value in (9, 2, 5, 1):
            queue.push(value)
        self.assertEqual((queue.pop(), queue.max()), (9, 5))
        queue.push(7)  # arrives while older values wait to leave
        self.assertEqual(queue.max(), 7)
        self.assertEqual([queue.pop() for _ in range(3)], [2, 5, 1])
        self.assertEqual((queue.max(), queue.pop(), queue.empty()), (7, 7, True))

    def test_max_never_changes_the_order(self):
        queue = MaxQueue()
        for value in (1, 3, 2):
            queue.push(value)
            queue.max()
        self.assertEqual([(queue.max(), queue.pop()) for _ in range(3)],
                         [(3, 1), (3, 3), (2, 2)])

    def test_random_against_list(self):
        rng = random.Random(7)
        for _ in range(300):
            queue, model = MaxQueue(), []
            for _ in range(50):
                if rng.random() < 0.55:
                    value = rng.randint(-9, 9)
                    queue.push(value)
                    model.append(value)
                elif model:
                    self.assertEqual(queue.pop(), model.pop(0))
                if model:
                    self.assertEqual(queue.max(), max(model))


class TestRunner(unittest.TestCase):
    def test_no_operations(self):
        self.assertEqual(run_operations([]), [])

    def test_tuples_are_accepted(self):
        self.assertEqual(run_operations([("push", 1), ("pop",)]), [None, 1])

    def test_bad_operations(self):
        for bad in ([], ["size"], ["push"], ["push", 1, 2], ["pop", 1],
                    ["empty", 0], ["__init__"], [1], [["push"], 1], "pop", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    run_operations([["push", 1], bad])

    def test_max_needs_a_class_that_supports_it(self):
        with self.assertRaises(ValueError):
            run_operations([["push", 1], ["max"]], StackQueue)


if __name__ == "__main__":
    unittest.main()
