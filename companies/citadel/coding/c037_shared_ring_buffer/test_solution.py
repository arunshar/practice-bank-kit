import gc
import random
import threading
import time
import unittest
import weakref
from collections import deque

from solution import (BroadcastRingBuffer, CircularDeque, OverwritingRingBuffer,
                      SharedRingBuffer)

BAD_SIZES = [0, -1, 1.5, "3", None, True]
BAD_LABELS = [-1, 3, 0.0, "0", None, True]
WAIT = 5.0  # a hung thread fails the test after this many seconds


class Worker:
    """Run a function in a thread, and give back its result or its error."""

    def __init__(self, function, *args):
        self.result = None
        self.error = None

        def run():
            try:
                self.result = function(*args)
            except BaseException as error:  # handed to the test thread in value()
                self.error = error

        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()

    def value(self):
        self.thread.join(WAIT)
        if self.thread.is_alive():
            raise AssertionError("the call never returned")
        if self.error is not None:
            raise self.error
        return self.result

    def is_waiting(self):
        self.thread.join(0.05)
        return self.thread.is_alive()


class Thing:
    pass


class SharedBasics(unittest.TestCase):
    def test_example_1(self):
        ring = SharedRingBuffer(2)
        self.assertTrue(ring.try_push("a"))
        self.assertTrue(ring.try_push("b"))
        self.assertFalse(ring.try_push("c"))
        self.assertEqual(ring.try_pop(), (True, "a"))
        self.assertTrue(ring.try_push("c"))
        self.assertEqual(ring.try_pop(), (True, "b"))
        self.assertEqual(ring.try_pop(), (True, "c"))
        self.assertEqual(ring.try_pop(), (False, None))

    def test_example_2_close(self):
        ring = SharedRingBuffer(2)
        self.assertTrue(ring.push("x"))
        self.assertFalse(ring.is_closed())
        ring.close()
        self.assertTrue(ring.is_closed())
        self.assertFalse(ring.push("y"))
        self.assertFalse(ring.try_push("y"))
        self.assertEqual(ring.pop(), (True, "x"))
        self.assertEqual(ring.pop(), (False, None))
        ring.close()
        self.assertEqual(ring.try_pop(), (False, None))

    def test_bad_capacity(self):
        for bad in BAD_SIZES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                SharedRingBuffer(bad)

    def test_bad_timeout(self):
        ring = SharedRingBuffer(1)
        for bad in [-1, -0.001, float("nan"), float("inf"), "1", True]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    ring.push(1, bad)
                with self.assertRaises(ValueError):
                    ring.pop(bad)
        self.assertEqual(len(ring), 0)

    def test_none_is_an_item(self):
        ring = SharedRingBuffer(1)
        self.assertTrue(ring.try_push(None))
        self.assertEqual(len(ring), 1)
        self.assertEqual(ring.try_pop(), (True, None))
        self.assertEqual(ring.try_pop(), (False, None))

    def test_popped_object_is_released(self):
        ring = SharedRingBuffer(3)
        thing = Thing()
        watcher = weakref.ref(thing)
        ring.try_push(thing)
        ring.try_pop()
        del thing
        gc.collect()
        self.assertIsNone(watcher())

    def test_pop_many(self):
        ring = SharedRingBuffer(4)
        for item in range(4):
            ring.try_push(item)
        self.assertEqual(ring.try_pop_many(3), [0, 1, 2])
        ring.try_push(4)
        self.assertEqual(ring.try_pop_many(10), [3, 4])
        self.assertEqual(ring.try_pop_many(1), [])
        for bad in BAD_SIZES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ring.try_pop_many(bad)

    def test_random_against_deque(self):
        rng = random.Random(37)
        for _ in range(60):
            capacity = rng.randint(1, 6)
            ring, model = SharedRingBuffer(capacity), deque()
            for step in range(300):
                action = rng.random()
                if action < 0.52:
                    fits = len(model) < capacity
                    self.assertEqual(ring.try_push(step), fits)
                    if fits:
                        model.append(step)
                elif action < 0.9:
                    expected = (True, model.popleft()) if model else (False, None)
                    self.assertEqual(ring.try_pop(), expected)
                else:
                    limit = rng.randint(1, 7)
                    expected = [model.popleft() for _ in range(min(limit, len(model)))]
                    self.assertEqual(ring.try_pop_many(limit), expected)
                self.assertEqual(len(ring), len(model))


class SharedWaiting(unittest.TestCase):
    def test_timeout_on_empty_and_full(self):
        ring = SharedRingBuffer(1)
        start = time.monotonic()
        self.assertEqual(ring.pop(0.05), (False, None))
        ring.try_push(1)
        self.assertFalse(ring.push(2, 0.05))
        self.assertGreaterEqual(time.monotonic() - start, 0.09)
        self.assertEqual(ring.try_pop(), (True, 1))
        self.assertEqual(ring.try_pop(), (False, None))

    def test_push_wakes_a_waiting_consumer(self):
        ring = SharedRingBuffer(1)
        consumer = Worker(ring.pop)
        self.assertTrue(consumer.is_waiting())
        ring.push("late")
        self.assertEqual(consumer.value(), (True, "late"))

    def test_huge_timeout_is_accepted(self):
        ring = SharedRingBuffer(1)
        consumer = Worker(ring.pop, 1e300)
        self.assertTrue(consumer.is_waiting())
        ring.push(1)
        self.assertEqual(consumer.value(), (True, 1))

    def test_pop_wakes_the_waiting_producer(self):
        for take in (lambda r: r.pop()[1], lambda r: r.try_pop_many(1)[0]):
            ring = SharedRingBuffer(1)
            ring.push("first")
            producer = Worker(ring.push, "second")
            self.assertTrue(producer.is_waiting())
            self.assertEqual(take(ring), "first")
            self.assertTrue(producer.value())
            self.assertEqual(ring.try_pop(), (True, "second"))

    def test_pop_many_wakes_one_waiting_push_per_free_place(self):
        ring = SharedRingBuffer(2)
        ring.push("a")
        ring.push("b")
        pushes = [Worker(ring.push, item) for item in ("c", "d")]
        self.assertTrue(all(p.is_waiting() for p in pushes))
        self.assertEqual(ring.try_pop_many(2), ["a", "b"])
        self.assertEqual([p.value() for p in pushes], [True, True])
        self.assertEqual(sorted(ring.try_pop_many(9)), ["c", "d"])

    def test_two_pushes_wake_two_consumers(self):
        ring = SharedRingBuffer(2)
        consumers = [Worker(ring.pop) for _ in range(2)]
        self.assertTrue(all(c.is_waiting() for c in consumers))
        ring.push(1)
        ring.push(2)
        self.assertEqual(sorted(c.value() for c in consumers), [(True, 1), (True, 2)])

    def test_close_wakes_every_waiting_consumer(self):
        ring = SharedRingBuffer(1)
        consumers = [Worker(ring.pop) for _ in range(4)]
        self.assertTrue(all(c.is_waiting() for c in consumers))
        ring.close()
        self.assertEqual([c.value() for c in consumers], [(False, None)] * 4)

    def test_close_wakes_a_waiting_producer(self):
        ring = SharedRingBuffer(1)
        ring.push("kept")
        producer = Worker(ring.push, "refused")
        self.assertTrue(producer.is_waiting())
        ring.close()
        self.assertFalse(producer.value())
        self.assertEqual(ring.pop(), (True, "kept"))
        self.assertEqual(ring.pop(), (False, None))

    def test_each_item_goes_to_exactly_one_consumer(self):
        for capacity, count in [(1, 400), (7, 4000)]:
            ring = SharedRingBuffer(capacity)

            def produce():
                pushed = [ring.push(item) for item in range(count)]
                ring.close()
                return all(pushed)

            def consume():
                got = []
                while True:
                    found, item = ring.pop()
                    if not found:
                        return got
                    got.append(item)

            consumers = [Worker(consume) for _ in range(4)]
            self.assertTrue(Worker(produce).value())
            parts = [c.value() for c in consumers]
            for part in parts:  # one consumer sees its own items in push order
                self.assertEqual(part, sorted(part))
            self.assertEqual(sorted(x for part in parts for x in part), list(range(count)))


class Broadcast(unittest.TestCase):
    def test_example_3(self):
        ring = BroadcastRingBuffer(2, 2)
        self.assertTrue(ring.try_push("a"))
        self.assertTrue(ring.try_push("b"))
        self.assertEqual(ring.try_pop(0), (True, "a"))
        self.assertFalse(ring.try_push("c"))
        self.assertEqual(ring.try_pop(1), (True, "a"))
        self.assertTrue(ring.try_push("c"))
        self.assertEqual([ring.try_pop(0) for _ in range(3)],
                         [(True, "b"), (True, "c"), (False, None)])
        self.assertEqual(ring.unread(0), 0)
        self.assertEqual(ring.unread(1), 2)

    def test_bad_arguments(self):
        for bad in BAD_SIZES:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    BroadcastRingBuffer(bad, 1)
                with self.assertRaises(ValueError):
                    BroadcastRingBuffer(1, bad)
        ring = BroadcastRingBuffer(2, 3)
        ring.try_push("a")
        for bad in BAD_LABELS:
            for call in (ring.try_pop, ring.unread, ring.detach):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call(bad)
        self.assertEqual([ring.unread(c) for c in range(3)], [1, 1, 1])

    def test_detach_frees_the_producer(self):
        ring = BroadcastRingBuffer(1, 2)
        ring.try_push("a")
        ring.try_pop(0)
        self.assertFalse(ring.try_push("b"))
        ring.detach(1)
        self.assertTrue(ring.try_push("b"))
        self.assertFalse(ring.try_push("c"))
        for call in (ring.try_pop, ring.unread, ring.detach):
            with self.assertRaises(ValueError):
                call(1)
        ring.detach(0)
        self.assertTrue(all(ring.try_push(x) for x in range(5)))

    def test_random_against_one_queue_per_consumer(self):
        rng = random.Random(38)
        for _ in range(60):
            capacity, consumers = rng.randint(1, 5), rng.randint(1, 4)
            ring = BroadcastRingBuffer(capacity, consumers)
            model = {c: deque() for c in range(consumers)}
            for step in range(300):
                if rng.random() < 0.4:
                    fits = all(len(q) < capacity for q in model.values())
                    self.assertEqual(ring.try_push(step), fits)
                    if fits:
                        for queue in model.values():
                            queue.append(step)
                elif model:
                    who = rng.choice(list(model))
                    if rng.random() < 0.005:
                        ring.detach(who)
                        del model[who]
                        continue
                    queue = model[who]
                    expected = (True, queue.popleft()) if queue else (False, None)
                    self.assertEqual(ring.try_pop(who), expected)
                    self.assertEqual(ring.unread(who), len(queue))

    def test_threads_all_see_the_same_stream(self):
        ring, count = BroadcastRingBuffer(8, 3), 1000
        stop = time.monotonic() + WAIT

        def produce():
            for item in range(count):
                while not ring.try_push(item):
                    if time.monotonic() > stop:
                        raise AssertionError("the producer is stuck")
                    time.sleep(0)

        def consume(who):
            got = []
            while len(got) < count:
                found, item = ring.try_pop(who)
                if found:
                    got.append(item)
                elif time.monotonic() > stop:
                    raise AssertionError("a consumer is stuck")
                else:
                    time.sleep(0)
            return got

        workers = [Worker(consume, who) for who in range(3)]
        Worker(produce).value()
        for worker in workers:
            self.assertEqual(worker.value(), list(range(count)))


class Overwriting(unittest.TestCase):
    def test_example_4(self):
        ring = OverwritingRingBuffer(2, 2)
        ring.push("a")
        self.assertEqual(ring.try_pop(0), (True, "a", 0))
        ring.push("b")
        ring.push("c")
        ring.push("d")
        self.assertEqual(ring.try_pop(0), (True, "c", 1))
        self.assertEqual(ring.try_pop(0), (True, "d", 0))
        self.assertEqual(ring.try_pop(0), (False, None, 0))
        self.assertEqual(ring.try_pop(1), (True, "c", 2))

    def test_exactly_full_loses_nothing(self):
        ring = OverwritingRingBuffer(3, 1)
        for item in range(3):
            ring.push(item)
        self.assertEqual([ring.try_pop(0) for _ in range(3)],
                         [(True, 0, 0), (True, 1, 0), (True, 2, 0)])

    def test_bad_arguments(self):
        for bad in BAD_SIZES:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    OverwritingRingBuffer(bad, 1)
                with self.assertRaises(ValueError):
                    OverwritingRingBuffer(1, bad)
        ring = OverwritingRingBuffer(2, 3)
        ring.push("a")
        for bad in BAD_LABELS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ring.try_pop(bad)

    def test_random_against_full_history(self):
        rng = random.Random(39)
        for _ in range(60):
            capacity, consumers = rng.randint(1, 5), rng.randint(1, 3)
            ring = OverwritingRingBuffer(capacity, consumers)
            history, position = [], [0] * consumers
            for step in range(200):
                if rng.random() < 0.6:
                    ring.push(step)
                    history.append(step)
                    continue
                who = rng.randrange(consumers)
                alive = [i for i in range(len(history))[-capacity:] if i >= position[who]]
                if alive:
                    expected = (True, history[alive[0]], alive[0] - position[who])
                    position[who] = alive[0] + 1
                else:
                    expected = (False, None, 0)
                self.assertEqual(ring.try_pop(who), expected)


class DequeInterface(unittest.TestCase):
    def test_example_5(self):
        items = CircularDeque(3)
        self.assertTrue(items.push_back(1))
        self.assertTrue(items.push_back(2))
        self.assertTrue(items.push_front(3))
        self.assertFalse(items.push_front(4))
        self.assertFalse(items.push_back(4))
        self.assertEqual(items.peek_back(), (True, 2))
        self.assertEqual(items.pop_back(), (True, 2))
        self.assertTrue(items.push_front(4))
        self.assertEqual(items.peek_front(), (True, 4))

    def test_none_is_an_item_and_popped_objects_are_released(self):
        items = CircularDeque(1)
        self.assertTrue(items.push_front(None))
        self.assertEqual(items.peek_back(), (True, None))
        self.assertEqual(items.pop_back(), (True, None))
        self.assertEqual(items.pop_back(), (False, None))
        for pop in (items.pop_front, items.pop_back):
            thing = Thing()
            watcher = weakref.ref(thing)
            items.push_back(thing)
            pop()
            del thing
            gc.collect()
            self.assertIsNone(watcher())

    def test_bad_capacity(self):
        for bad in BAD_SIZES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                CircularDeque(bad)

    def test_random_against_deque(self):
        rng = random.Random(40)
        for _ in range(60):
            capacity = rng.randint(1, 5)
            items, model = CircularDeque(capacity), deque()
            for step in range(300):
                action = rng.randrange(4)
                if action < 2:
                    fits = len(model) < capacity
                    push = items.push_front if action == 0 else items.push_back
                    self.assertEqual(push(step), fits)
                    if fits:
                        model.appendleft(step) if action == 0 else model.append(step)
                else:
                    pop = items.pop_front if action == 2 else items.pop_back
                    expected = (False, None)
                    if model:
                        expected = (True, model.popleft() if action == 2 else model.pop())
                    self.assertEqual(pop(), expected)
                self.assertEqual(len(items), len(model))
                self.assertEqual(items.peek_front(), (True, model[0]) if model else (False, None))
                self.assertEqual(items.peek_back(), (True, model[-1]) if model else (False, None))


if __name__ == "__main__":
    unittest.main()
