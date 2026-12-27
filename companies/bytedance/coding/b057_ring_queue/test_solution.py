"""Tests for b057. The brute force is a plain list with append and pop(0)."""

import gc
import random
import tracemalloc
import unittest
import weakref

from solution import BlockQueue, CircularQueue, GrowableQueue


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


class UnboundedContract:
    """Behavior shared by both unbounded queues. Subclasses supply make()."""

    sizes = (1, 2, 3, 4, 7)

    def make(self, size):
        raise NotImplementedError

    def check_limits(self, queue, size, pushes, pops):
        raise NotImplementedError

    def test_empty_queue_raises(self):
        q = self.make(2)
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
        q = self.make(2)
        for value in (None, -1, None):
            q.push(value)
        self.assertEqual(len(q), 3)
        self.assertEqual([q.pop() for _ in range(3)], [None, -1, None])

    def test_bad_size(self):
        for bad in (0, -1, 1.5, "4", None, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.make(bad)

    def test_popped_objects_are_released(self):
        q = self.make(4)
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
        q = self.make(16)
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
        for size in self.sizes:
            for _ in range(40):
                q, model, pushes, pops = self.make(size), [], 0, 0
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


class GrowableQueueTest(UnboundedContract, unittest.TestCase):
    def make(self, size):
        return GrowableQueue(size)

    def check_limits(self, queue, size, pushes, pops):
        self.assertGreaterEqual(queue.capacity, max(size, len(queue)))
        if queue.capacity > size:
            self.assertGreater(4 * len(queue), queue.capacity)
        self.assertLessEqual(queue.cells_moved, 2 * pushes + pops)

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


class BlockQueueTest(UnboundedContract, unittest.TestCase):
    def make(self, size):
        return BlockQueue(size)

    def check_limits(self, queue, size, pushes, pops):
        n = len(queue)
        in_chain = 1 if n == 0 else (n + 2 * (size - 1)) // size
        self.assertLessEqual(queue.blocks_held, in_chain + 1)  # one spare
        self.assertGreaterEqual(queue.blocks_held * size, n)
        self.assertLessEqual(queue.blocks_allocated, 1 + max(0, pushes - 1) // size)

    def test_example_4_reuses_the_emptied_block(self):
        q = BlockQueue(2)
        for value in (1, 2, 3, 4, 5):
            q.push(value)
        self.assertEqual((q.blocks_held, q.blocks_allocated), (3, 3))
        self.assertEqual([q.pop(), q.pop()], [1, 2])
        self.assertEqual((q.blocks_held, q.blocks_allocated), (3, 3))
        q.push(6)
        q.push(7)
        self.assertEqual((q.blocks_held, q.blocks_allocated), (3, 3))
        self.assertEqual([q.pop() for _ in range(5)], [3, 4, 5, 6, 7])

    def test_exactly_full_block_allocates_nothing_until_the_next_push(self):
        q = BlockQueue(4)
        for value in range(4):
            q.push(value)
        self.assertEqual(q.blocks_allocated, 1)
        q.push(4)
        self.assertEqual(q.blocks_allocated, 2)

    def test_emptied_at_the_exact_block_end_reuses_the_same_block(self):
        for size in (1, 2, 3):
            q = BlockQueue(size)
            for _ in range(50):
                for value in range(size):
                    q.push(value)
                self.assertEqual([q.pop() for _ in range(size)], list(range(size)))
            self.assertEqual((q.blocks_held, q.blocks_allocated), (1, 1))

    def test_steady_queue_stops_allocating(self):
        q = BlockQueue(4)
        for value in range(10):
            q.push(value)
        for value in range(10, 30):  # warm up until a spare exists
            q.pop()
            q.push(value)
        allocated = q.blocks_allocated
        for value in range(30, 2000):
            self.assertEqual(q.pop(), value - 10)
            q.push(value)
        self.assertEqual(q.blocks_allocated, allocated)

    def test_drained_queue_keeps_at_most_one_block_and_one_spare(self):
        q = BlockQueue(4)
        for value in range(1000):
            q.push(value)
        self.assertEqual(q.blocks_held, 250)
        for value in range(1000):
            self.assertEqual(q.pop(), value)
        self.assertEqual(q.blocks_held, 2)


if __name__ == "__main__":
    unittest.main()
