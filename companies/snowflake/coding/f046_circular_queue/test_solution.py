"""Tests for f046. The brute force is a plain list with append and pop(0)."""

import gc
import itertools
import random
import tracemalloc
import unittest
import weakref

from solution import CircularQueue, GrowableQueue


class Token:
    """A plain object that supports weak references."""


class CircularQueueTest(unittest.TestCase):
    def test_example_1_reuses_the_freed_cell(self):
        q = CircularQueue(3)
        self.assertEqual([q.enQueue(v) for v in (10, 20, 30, 40)], [True, True, True, False])
        self.assertEqual((q.Front(), q.Rear()), (10, 30))
        self.assertIs(q.deQueue(), True)
        self.assertIs(q.enQueue(40), True)
        self.assertEqual((q.Front(), q.Rear()), (20, 40))
        self.assertIs(q.isFull(), True)

    def test_example_2_capacity_one(self):
        q = CircularQueue(1)
        self.assertIs(q.isEmpty(), True)
        self.assertEqual((q.Front(), q.Rear()), (-1, -1))
        self.assertIs(q.deQueue(), False)
        self.assertIs(q.enQueue(7), True)
        self.assertIs(q.enQueue(8), False)
        self.assertEqual((q.Front(), q.Rear()), (7, 7))
        self.assertIs(q.deQueue(), True)
        self.assertIs(q.isEmpty(), True)
        self.assertIs(q.isFull(), False)

    def test_stored_minus_one_is_told_apart_by_is_empty(self):
        q = CircularQueue(2)
        q.enQueue(-1)
        self.assertEqual(q.Front(), -1)
        self.assertIs(q.isEmpty(), False)

    def test_bad_capacity(self):
        for bad in (0, -1, -5, 2.0, "3", None, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                CircularQueue(bad)

    def test_failed_calls_change_nothing(self):
        q = CircularQueue(2)
        for _ in range(3):  # an empty removal must not move the front
            self.assertIs(q.deQueue(), False)
        self.assertEqual([q.enQueue(v) for v in (1, 2, 3, 4)], [True, True, False, False])
        self.assertEqual((q.Front(), q.Rear()), (1, 2))
        self.assertEqual([q.deQueue() for _ in range(3)], [True, True, False])
        self.assertEqual((q.Front(), q.Rear()), (-1, -1))

    def test_two_queues_do_not_share_state(self):
        first, second = CircularQueue(2), CircularQueue(2)
        first.enQueue(5)
        self.assertIs(second.isEmpty(), True)
        self.assertEqual(second.Front(), -1)

    def test_popped_object_is_released(self):
        q = CircularQueue(2)
        token = Token()
        ref = weakref.ref(token)
        q.enQueue(token)
        del token
        q.deQueue()
        gc.collect()
        self.assertIsNone(ref())

    def test_many_laps_around_a_full_ring(self):
        for k in (1, 2, 3, 5):
            q = CircularQueue(k)
            for value in range(k):
                q.enQueue(value)
            for value in range(k, 20 * k + 3):
                self.assertIs(q.enQueue(value), False)
                self.assertIs(q.deQueue(), True)
                self.assertIs(q.enQueue(value), True)
                self.assertEqual((q.Front(), q.Rear()), (value - k + 1, value))
                self.assertIs(q.isFull(), True)

    def test_random_against_list(self):
        rng = random.Random(57)
        for _ in range(300):
            k = rng.randint(1, 6)
            q, model = CircularQueue(k), []
            push_bias = rng.choice((0.3, 0.5, 0.7))
            for _ in range(60):
                if rng.random() < push_bias:
                    value = rng.randint(-3, 9)
                    self.assertIs(q.enQueue(value), len(model) < k)
                    if len(model) < k:
                        model.append(value)
                else:
                    self.assertIs(q.deQueue(), bool(model))
                    if model:
                        model.pop(0)
                self.assertEqual(q.Front(), model[0] if model else -1)
                self.assertEqual(q.Rear(), model[-1] if model else -1)
                self.assertIs(q.isEmpty(), not model)
                self.assertIs(q.isFull(), len(model) == k)


class GrowableQueueTest(unittest.TestCase):
    def check_limits(self, queue, size, pushes, pops):
        self.assertGreaterEqual(queue.capacity, max(size, len(queue)))
        if queue.capacity > size:
            self.assertGreater(4 * len(queue), queue.capacity)
        self.assertLessEqual(queue.cells_moved, 2 * pushes + pops)

    def test_empty_queue_raises(self):
        q = GrowableQueue(2)
        for _ in range(2):  # once when new, once after use
            self.assertTrue(q.is_empty())
            self.assertEqual(len(q), 0)
            for call in (q.pop, q.front, q.rear):
                with self.assertRaises(IndexError):
                    call()
            q.push(1)
            self.assertFalse(q.is_empty())
            self.assertEqual(q.pop(), 1)

    def test_none_and_minus_one_are_ordinary_values(self):
        q = GrowableQueue(2)
        for value in (None, -1, None):
            q.push(value)
        self.assertEqual(len(q), 3)
        self.assertEqual([q.pop() for _ in range(3)], [None, -1, None])

    def test_bad_size(self):
        for bad in (0, -1, 1.5, "4", None, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                GrowableQueue(bad)

    def test_popped_objects_are_released(self):
        q = GrowableQueue(4)
        tokens = [Token() for _ in range(3)]
        refs = [weakref.ref(token) for token in tokens]
        for token in tokens:
            q.push(token)
        del token, tokens
        q.pop()
        gc.collect()
        self.assertIsNone(refs[0]())
        self.assertIsNotNone(refs[1]())
        self.assertIs(q.front(), refs[1]())

    def test_draining_gives_the_memory_back(self):
        q = GrowableQueue(16)
        tracemalloc.start()
        try:
            for _ in range(20000):
                q.push(None)
            full = tracemalloc.get_traced_memory()[0]
            for _ in range(20000):
                q.pop()
            gc.collect()
            drained = tracemalloc.get_traced_memory()[0]
        finally:
            tracemalloc.stop()
        self.assertGreater(full, 100_000)
        self.assertLess(drained, full // 20)

    def test_random_against_list(self):
        rng = random.Random(5757)
        for size in (1, 2, 3, 4, 7):
            for _ in range(40):
                q, model, pushes, pops = GrowableQueue(size), [], 0, 0
                for _phase in range(4):  # phases that grow and phases that drain
                    push_bias = rng.choice((0.15, 0.5, 0.85))
                    for _ in range(50):
                        if rng.random() < push_bias:
                            q.push(pushes)
                            model.append(pushes)
                            pushes += 1
                        elif model:
                            self.assertEqual(q.pop(), model.pop(0))
                            pops += 1
                        else:
                            with self.assertRaises(IndexError):
                                q.pop()
                        self.assertEqual(len(q), len(model))
                        self.assertEqual(q.is_empty(), not model)
                        if model:
                            self.assertEqual((q.front(), q.rear()), (model[0], model[-1]))
                        self.check_limits(q, size, pushes, pops)
                self.assertEqual([q.pop() for _ in range(len(q))], model)

    def test_example_3_wrap_grow_and_shrink(self):
        q = GrowableQueue(4)
        for value in (1, 2, 3, 4):
            q.push(value)
        self.assertEqual([q.pop(), q.pop()], [1, 2])
        q.push(5)
        q.push(6)
        self.assertEqual((q.capacity, q.cells_moved), (4, 0))
        q.push(7)
        self.assertEqual((q.capacity, q.cells_moved), (8, 4))
        self.assertEqual([q.pop(), q.pop()], [3, 4])
        self.assertEqual((q.capacity, q.cells_moved), (8, 4))
        self.assertEqual(q.pop(), 5)
        self.assertEqual((q.capacity, q.cells_moved), (4, 6))
        self.assertEqual([q.pop(), q.pop()], [6, 7])

    def test_exact_capacities_with_an_odd_minimum(self):
        q = GrowableQueue(3)
        seen = []
        for value in range(13):
            q.push(value)
            seen.append(q.capacity)
        self.assertEqual(seen, [3] * 3 + [6] * 3 + [12] * 6 + [24])
        seen = []
        for value in range(13):
            self.assertEqual(q.pop(), value)
            seen.append(q.capacity)
        # 24 shrinks at size 6, 12 shrinks at size 3, and 6 shrinks at size 1.
        self.assertEqual(seen, [24] * 6 + [12] * 3 + [6] * 2 + [3] * 2)

    def test_no_thrashing_at_the_growth_boundary(self):
        q = GrowableQueue(4)
        for value in range(65):
            q.push(value)
        moved = q.cells_moved
        for value in range(1000):
            q.pop()
            q.push(value)
        self.assertEqual(q.cells_moved, moved)

    def test_steady_queue_at_full_capacity_never_moves(self):
        q = GrowableQueue(4)
        for value in range(4):
            q.push(value)
        for value in range(4, 500):
            self.assertEqual(q.pop(), value - 4)
            q.push(value)
        self.assertEqual((q.capacity, q.cells_moved), (4, 0))


class ExhaustiveTest(unittest.TestCase):
    def test_every_short_call_sequence_on_the_fixed_queue(self):
        for k in (1, 2, 3):
            for calls in itertools.product((True, False), repeat=9):
                q, model = CircularQueue(k), []
                for step, adding in enumerate(calls):
                    if adding:
                        self.assertIs(q.enQueue(step), len(model) < k)
                        model = (model + [step])[:k]
                    else:
                        self.assertIs(q.deQueue(), bool(model))
                        model = model[1:]
                    self.assertEqual(q.Front(), model[0] if model else -1)
                    self.assertEqual(q.Rear(), model[-1] if model else -1)
                    self.assertIs(q.isEmpty(), not model)
                    self.assertIs(q.isFull(), len(model) == k)

    def test_every_short_call_sequence_with_minimum_one(self):
        # The array holds one cell at first, so almost every call may resize.
        for calls in itertools.product((True, False), repeat=11):
            q, model, capacity = GrowableQueue(1), [], 1
            for step, adding in enumerate(calls):
                if adding:
                    if len(model) == capacity:
                        capacity *= 2
                    q.push(step)
                    model.append(step)
                elif model:
                    self.assertEqual(q.pop(), model.pop(0))
                    if capacity > 1 and 4 * len(model) <= capacity:
                        capacity //= 2
                self.assertEqual((len(q), q.capacity), (len(model), capacity))
                if model:
                    self.assertEqual((q.front(), q.rear()), (model[0], model[-1]))

    def test_values_removed_before_a_resize_are_released(self):
        q = GrowableQueue(2)
        tokens = [Token() for _ in range(5)]
        refs = [weakref.ref(token) for token in tokens]
        q.push(tokens[0])
        q.push(tokens[1])
        q.pop()
        for token in tokens[2:]:  # the values wrap around, and the array grows
            q.push(token)
        del token, tokens
        gc.collect()
        self.assertEqual([ref() is None for ref in refs], [True] + [False] * 4)


if __name__ == "__main__":
    unittest.main()
