import random
import threading
import time
import unittest
import weakref
from collections import deque
from fractions import Fraction

from solution import (BoundedQueue, LatestPerKeyQueue, SharedQueue, minimum_capacity,
                      peak_backlog, provisioned_capacity, safe_run_time_us)

BAD_COUNTS = [-1, 1.5, "3", None, True]


def simulated_peak(burst, lam, mu, pause_us, window_us):
    """Brute force: try every start of the pause and step through the window by microseconds."""
    unit = 1_000_000
    paused = min(pause_us, window_us)
    best = burst * unit
    for start in range(window_us - paused + 1):
        backlog = burst * unit
        for t in range(window_us):
            served = 0 if start <= t < start + paused else mu
            backlog = max(0, backlog + lam - served)
            best = max(best, backlog)
    return Fraction(best, unit)


def ceiling(value):
    return -(-value.numerator // value.denominator)


class BoundedQueueTest(unittest.TestCase):
    def test_example_4(self):
        q = BoundedQueue(2)
        self.assertIs(q.try_push("a"), True)
        self.assertIs(q.try_push("b"), True)
        self.assertIs(q.try_push("c"), False)
        self.assertEqual(q.try_pop(), (True, "a"))
        self.assertIs(q.try_push("c"), True)
        self.assertEqual(q.try_pop(), (True, "b"))
        self.assertEqual(q.try_pop(), (True, "c"))
        self.assertEqual(q.try_pop(), (False, None))

    def test_new_queue_is_empty(self):
        q = BoundedQueue(3)
        self.assertEqual(len(q), 0)
        self.assertEqual(q.try_pop(), (False, None))
        self.assertEqual(len(q), 0)

    def test_exact_capacity_for_every_small_size(self):
        for capacity in range(1, 20):
            q = BoundedQueue(capacity)
            for lap in range(3):
                for i in range(capacity):
                    self.assertTrue(q.try_push((lap, i)))
                self.assertFalse(q.try_push("extra"))
                self.assertEqual(len(q), capacity)
                for i in range(capacity):
                    self.assertEqual(q.try_pop(), (True, (lap, i)))
                self.assertEqual(q.try_pop(), (False, None))

    def test_none_is_a_normal_item(self):
        q = BoundedQueue(1)
        self.assertTrue(q.try_push(None))
        self.assertEqual(len(q), 1)
        self.assertEqual(q.try_pop(), (True, None))
        self.assertEqual(q.try_pop(), (False, None))

    def test_bad_capacity(self):
        for bad in BAD_COUNTS + [0]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                BoundedQueue(bad)

    def test_failed_push_at_every_offset_overwrites_nothing(self):
        # Capacity 3 is not a power of two, so a push that ignores the limit would still find a slot.
        for offset in range(9):
            q = BoundedQueue(3)
            for i in range(offset):
                q.try_push(i)
                q.try_pop()
            self.assertEqual([q.try_push(x) for x in "abcd"], [True, True, True, False])
            self.assertEqual([q.try_pop() for _ in range(4)],
                             [(True, "a"), (True, "b"), (True, "c"), (False, None)])

    def test_popped_item_is_released(self):
        class Message:
            pass

        q = BoundedQueue(4)
        message = Message()
        watcher = weakref.ref(message)
        self.assertTrue(q.try_push(message))
        self.assertIs(q.try_pop()[1], message)
        del message
        self.assertIsNone(watcher())

    def test_random_against_deque(self):
        rng = random.Random(24)
        for _ in range(200):
            capacity = rng.randint(1, 9)
            q, model = BoundedQueue(capacity), deque()
            for step in range(150):
                if rng.random() < 0.55:
                    fits = len(model) < capacity
                    self.assertIs(q.try_push(step), fits)
                    if fits:
                        model.append(step)
                else:
                    want = (True, model.popleft()) if model else (False, None)
                    self.assertEqual(q.try_pop(), want)
                self.assertEqual(len(q), len(model))

    def test_one_writer_thread_and_one_reader_thread(self):
        q, total, got = BoundedQueue(500), 20_000, []
        deadline = time.monotonic() + 5

        def write():
            for i in range(total):
                while not q.try_push(i):
                    if time.monotonic() > deadline:
                        return
                    time.sleep(0)

        def read():
            while len(got) < total and time.monotonic() < deadline:
                found, item = q.try_pop()
                if found:
                    got.append(item)
                else:
                    time.sleep(0)

        # A failing push must stay visible, so check the calls once before the threads start.
        self.assertTrue(q.try_push("probe"))
        self.assertEqual(q.try_pop(), (True, "probe"))
        threads = [threading.Thread(target=write, daemon=True), threading.Thread(target=read, daemon=True)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(got, list(range(total)))

    def test_speed(self):
        q = BoundedQueue(1000)
        for i in range(999):
            q.try_push(i)
        start = time.perf_counter()
        for i in range(200_000):
            q.try_push(i)
            q.try_pop()
        self.assertLess(time.perf_counter() - start, 4)


class SizingTest(unittest.TestCase):
    def test_source_example(self):
        for window in (0, 1, 10**9):
            self.assertEqual(minimum_capacity(10_000, 800_000, 1_000_000, 5_000, window), 14_000)

    def test_example_2(self):
        self.assertEqual(minimum_capacity(10_000, 1_200_000, 1_000_000, 5_000, 100_000), 36_000)

    def test_example_3(self):
        self.assertEqual(provisioned_capacity(14_000, 0), 16_384)
        self.assertEqual(provisioned_capacity(14_000, 25), 32_768)

    def test_equal_rates_ignore_the_window(self):
        self.assertEqual(minimum_capacity(5, 1_000_000, 1_000_000, 7, 10**9), 12)

    def test_partial_message_rounds_up(self):
        self.assertEqual(minimum_capacity(0, 1, 1, 1, 0), 1)
        self.assertEqual(minimum_capacity(0, 1_000_000, 1_000_000, 3, 0), 3)
        # two halves make one message, so the sum is rounded only once
        self.assertEqual(minimum_capacity(0, 500_000, 0, 1, 1), 1)

    def test_large_inputs_stay_exact(self):
        # Floats lose the last units at this size.
        big = 10**18
        self.assertEqual(minimum_capacity(1, big + 1, big, 1_000_000, 1_000_000), big + 3)
        self.assertEqual(provisioned_capacity(2**60, 0), 2**60)
        self.assertEqual(provisioned_capacity(2**60 + 1, 0), 2**61)

    def test_all_zero(self):
        self.assertEqual(minimum_capacity(0, 0, 0, 0, 0), 0)
        self.assertEqual(peak_backlog(0, 0, 0, 0, 0), 0)

    def test_provisioned_boundaries(self):
        for required, percent, want in [(0, 0, 1), (0, 50, 1), (1, 0, 1), (2, 0, 2), (3, 0, 4), (4, 0, 4),
                                        (5, 0, 8), (16_384, 0, 16_384), (16_384, 1, 32_768),
                                        (3, 33, 4), (3, 34, 8), (8, 100, 16)]:
            with self.subTest(required=required, percent=percent):
                self.assertEqual(provisioned_capacity(required, percent), want)

    def test_peak_backlog_counts_the_pause_inside_the_window(self):
        self.assertEqual(peak_backlog(10_000, 1_200_000, 1_000_000, 5_000, 100_000), 35_000)
        self.assertEqual(peak_backlog(10_000, 800_000, 1_000_000, 5_000, 100_000), 14_000)
        self.assertEqual(peak_backlog(10_000, 800_000, 1_000_000, 5_000, 1_000), 10_800)

    def test_random_peak_against_simulation(self):
        rng = random.Random(7)
        for _ in range(250):
            args = (rng.randint(0, 4), rng.randint(0, 3_000_000), rng.randint(0, 3_000_000),
                    rng.randint(0, 12), rng.randint(0, 18))
            with self.subTest(args=args):
                peak = ceiling(simulated_peak(*args))
                self.assertEqual(peak_backlog(*args), peak)
                self.assertGreaterEqual(minimum_capacity(*args), peak)
                # The base formula is exact when the window is extended by the pause.
                burst, lam, mu, pause, window = args
                longer = ceiling(simulated_peak(burst, lam, mu, pause, window + pause))
                self.assertEqual(minimum_capacity(*args), longer)

    def test_safe_run_time_cases(self):
        self.assertEqual(safe_run_time_us(16_384, 10_000, 1_200_000, 1_000_000, 5_000), 6_920)
        self.assertIsNone(safe_run_time_us(14_000, 10_000, 800_000, 1_000_000, 5_000))
        self.assertEqual(safe_run_time_us(13_999, 10_000, 800_000, 1_000_000, 5_000), 4_998)
        self.assertEqual(safe_run_time_us(5, 5, 1, 0, 0), 0)
        self.assertIsNone(safe_run_time_us(5, 5, 0, 0, 100))
        self.assertIsNone(safe_run_time_us(5, 5, 9, 9, 0))

    def test_random_safe_run_time_is_the_last_safe_moment(self):
        rng = random.Random(11)
        finite = 0
        for _ in range(400):
            capacity = rng.randint(1, 12)
            burst = rng.randint(0, capacity)
            lam, mu, pause = rng.randint(0, 3_000_000), rng.randint(0, 3_000_000), rng.randint(0, 8)
            got = safe_run_time_us(capacity, burst, lam, mu, pause)
            with self.subTest(args=(capacity, burst, lam, mu, pause)):
                if got is None:
                    self.assertLessEqual(simulated_peak(burst, lam, mu, pause, pause + 20), capacity)
                    self.assertTrue(lam <= mu)
                elif got < 40:
                    finite += 1
                    self.assertLessEqual(simulated_peak(burst, lam, mu, pause, got), capacity)
                    self.assertGreater(simulated_peak(burst, lam, mu, pause, got + 1), capacity)
        self.assertGreater(finite, 100)

    def test_bad_inputs(self):
        for function in (minimum_capacity, peak_backlog):
            for position in range(5):
                for bad in BAD_COUNTS:
                    args = [1, 1, 1, 1, 1]
                    args[position] = bad
                    with self.subTest(f=function.__name__, args=args), self.assertRaises(ValueError):
                        function(*args)
        for position in range(5):
            for bad in BAD_COUNTS:
                args = [9, 1, 1, 1, 1]
                args[position] = bad
                with self.subTest(args=args), self.assertRaises(ValueError):
                    safe_run_time_us(*args)
        for args in [(0, 0, 1, 1, 1), (4, 5, 1, 1, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                safe_run_time_us(*args)
        for bad in BAD_COUNTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                provisioned_capacity(bad, 0)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                provisioned_capacity(1, bad)


class SharedQueueTest(unittest.TestCase):
    def test_two_writers_get_different_places(self):
        q = SharedQueue(4)
        first, second = q.begin_push(), q.begin_push()
        self.assertEqual((first, second), (0, 1))
        q.finish_push(second, "B")
        self.assertIsNone(q.begin_pop())  # the item at the front is not stored yet
        q.finish_push(first, "A")
        self.assertEqual([q.finish_pop(q.begin_pop()) for _ in range(2)], ["A", "B"])
        self.assertIsNone(q.begin_pop())

    def test_place_is_free_only_after_finish_pop(self):
        q = SharedQueue(1)
        q.finish_push(q.begin_push(), None)
        self.assertIsNone(q.begin_push())
        ticket = q.begin_pop()
        self.assertEqual(ticket, 0)
        self.assertIsNone(q.begin_push())
        self.assertIsNone(q.finish_pop(ticket))
        self.assertEqual(q.begin_push(), 1)
        self.assertIsNone(q.begin_push())

    def test_tickets_must_be_open(self):
        q = SharedQueue(2)
        for bad in BAD_COUNTS + [0, 1, 2]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    q.finish_push(bad, "x")
                with self.assertRaises(ValueError):
                    q.finish_pop(bad)
        t = q.begin_push()
        with self.assertRaises(ValueError):
            q.finish_pop(t)
        q.finish_push(t, "x")
        with self.assertRaises(ValueError):
            q.finish_push(t, "again")
        with self.assertRaises(ValueError):
            q.finish_pop(t)  # nobody claimed it yet
        self.assertEqual(q.begin_pop(), t)
        self.assertEqual(q.finish_pop(t), "x")
        with self.assertRaises(ValueError):
            q.finish_pop(t)

    def test_bad_capacity(self):
        for bad in BAD_COUNTS + [0]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                SharedQueue(bad)

    def test_random_interleavings(self):
        rng = random.Random(5)
        for _ in range(150):
            capacity = rng.randint(1, 6)
            q = SharedQueue(capacity)
            pushed = popped = 0
            open_push, open_pop, stored, freed = [], [], set(), set()
            for _ in range(200):
                move = rng.randrange(4)
                if move == 0:
                    # ticket n reuses the place of ticket n - capacity
                    free = pushed < capacity or pushed - capacity in freed
                    self.assertEqual(q.begin_push(), pushed if free else None)
                    if free:
                        open_push.append(pushed)
                        pushed += 1
                elif move == 1 and open_push:
                    t = open_push.pop(rng.randrange(len(open_push)))
                    q.finish_push(t, f"item{t}")
                    stored.add(t)
                elif move == 2:
                    ready = popped in stored
                    self.assertEqual(q.begin_pop(), popped if ready else None)
                    if ready:
                        open_pop.append(popped)
                        popped += 1
                elif move == 3 and open_pop:
                    t = open_pop.pop(rng.randrange(len(open_pop)))
                    self.assertEqual(q.finish_pop(t), f"item{t}")
                    freed.add(t)


class LatestPerKeyQueueTest(unittest.TestCase):
    def test_update_keeps_place_and_works_when_full(self):
        q = LatestPerKeyQueue(2)
        self.assertIs(q.try_push("AAPL", 1), True)
        self.assertIs(q.try_push("MSFT", 2), True)
        self.assertIs(q.try_push("NVDA", 3), False)
        self.assertIs(q.try_push("AAPL", 4), True)
        self.assertEqual(len(q), 2)
        self.assertEqual(q.try_pop(), (True, ("AAPL", 4)))
        self.assertIs(q.try_push("AAPL", 5), True)  # it is new again, so it goes to the back
        self.assertEqual(q.try_pop(), (True, ("MSFT", 2)))
        self.assertEqual(q.try_pop(), (True, ("AAPL", 5)))
        self.assertEqual(q.try_pop(), (False, None))

    def test_bad_capacity(self):
        for bad in BAD_COUNTS + [0]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                LatestPerKeyQueue(bad)

    def test_random_against_list(self):
        rng = random.Random(3)
        for _ in range(100):
            capacity = rng.randint(1, 5)
            q, model = LatestPerKeyQueue(capacity), []
            for step in range(120):
                if rng.random() < 0.6:
                    key = rng.randrange(8)
                    places = [i for i, (k, _) in enumerate(model) if k == key]
                    want = bool(places) or len(model) < capacity
                    if places:
                        model[places[0]] = (key, step)
                    elif want:
                        model.append((key, step))
                    self.assertIs(q.try_push(key, step), want)
                else:
                    self.assertEqual(q.try_pop(), (True, model.pop(0)) if model else (False, None))
                self.assertEqual(len(q), len(model))


if __name__ == "__main__":
    unittest.main()
