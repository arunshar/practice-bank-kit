"""Tests for u015. The brute force filters the full history of puts."""

import random
import sys
import threading
import tracemalloc
import unittest

from solution import ConcurrentCounter, Counter, HighRateCounter

BAD_INTS = (0, -1, True, 1.5, "3", None)
BAD_ELEMENTS = ("", None, 7)


class BruteCounter:
    """Keeps every put forever and scans all of them for each query."""

    def __init__(self, window):
        self.window = window
        self.history = []

    def put(self, timestamp, element):
        self.history.append((timestamp, element))

    def getCount(self, timestamp, element):
        return sum(1 for s, e in self.history if e == element and timestamp - s < self.window)

    def getTotalCount(self, timestamp):
        return sum(1 for s, _ in self.history if timestamp - s < self.window)


class FakeClock:
    def __init__(self, now=0.0):
        self.now = now

    def __call__(self):
        return self.now


def run_operations(cls, names, args):
    """Run a list of calls in the form that the source uses."""
    counter = cls(*args[0])
    return [None] + [getattr(counter, n)(*a) for n, a in zip(names[1:], args[1:])]


def bytes_held(action):
    """Return how many bytes are still allocated after action() returns its object."""
    tracemalloc.start()
    try:
        before = tracemalloc.get_traced_memory()[0]
        kept = action()
        after = tracemalloc.get_traced_memory()[0]
        del kept
        return after - before
    finally:
        tracemalloc.stop()


class TimedContract:
    """Rules that Counter and HighRateCounter share. Subclasses set `cls`."""

    cls = None

    def test_source_example_1(self):
        names = ["Counter", "put", "put", "put", "getCount", "getTotalCount", "getCount", "getTotalCount"]
        args = [[10], [1, "a"], [3, "a"], [5, "b"], [6, "a"], [6], [12, "a"], [12]]
        cls = self.cls
        self.assertEqual(run_operations(cls, names, args), [None, None, None, None, 2, 3, 1, 2])

    def test_source_example_2(self):
        names = ["Counter", "put", "put", "put", "getCount", "getTotalCount", "getCount"]
        args = [[2], [1, "x"], [1, "x"], [2, "y"], [2, "x"], [3], [3, "x"]]
        cls = self.cls
        self.assertEqual(run_operations(cls, names, args), [None, None, None, None, 2, 1, 0])

    def test_window_of_one_second(self):
        cls = self.cls
        c = cls(1)
        c.put(5, "a")
        self.assertEqual(c.getCount(5, "a"), 1)
        self.assertEqual(c.getCount(6, "a"), 0)
        self.assertEqual(c.getTotalCount(6), 0)

    def test_edge_of_a_300_second_window(self):
        cls = self.cls
        c = cls(300)
        c.put(1, "a")
        self.assertEqual(c.getCount(300, "a"), 1)
        self.assertEqual(c.getTotalCount(300), 1)
        self.assertEqual(c.getCount(301, "a"), 0)
        self.assertEqual(c.getCount(301, "zzz"), 0)
        self.assertEqual(c.getTotalCount(301), 0)

    def test_empty_counter(self):
        cls = self.cls
        c = cls(10)
        self.assertEqual(c.getTotalCount(1), 0)
        self.assertEqual(c.getCount(1, "a"), 0)

    def test_put_after_query_in_the_same_second(self):
        cls = self.cls
        c = cls(10)
        c.put(3, "a")
        self.assertEqual(c.getCount(3, "a"), 1)
        c.put(3, "a")
        self.assertEqual(c.getCount(3, "a"), 2)

    def test_element_returns_after_it_expired(self):
        cls = self.cls
        c = cls(10)
        c.put(1, "a")
        self.assertEqual(c.getCount(500, "a"), 0)
        c.put(500, "a")
        self.assertEqual(c.getCount(509, "a"), 1)
        self.assertEqual(c.getCount(510, "a"), 0)

    def test_repeated_query_gives_the_same_answer(self):
        cls = self.cls
        c = cls(5)
        c.put(1, "a")
        c.put(2, "a")
        self.assertEqual([c.getTotalCount(6) for _ in range(3)], [1, 1, 1])

    def test_largest_values(self):
        cls = self.cls
        c = cls(10**9)
        c.put(1, "a")
        self.assertEqual(c.getCount(10**9, "a"), 1)

    def test_bad_window(self):
        cls = self.cls
        for bad in BAD_INTS:
            with self.assertRaises(ValueError):
                cls(bad)

    def test_bad_arguments_change_nothing(self):
        cls = self.cls
        c = cls(10)
        c.put(4, "a")
        for bad in BAD_INTS:
            with self.assertRaises(ValueError):
                c.put(bad, "a")
            with self.assertRaises(ValueError):
                c.getCount(bad, "a")
            with self.assertRaises(ValueError):
                c.getTotalCount(bad)
        for bad in BAD_ELEMENTS:
            with self.assertRaises(ValueError):
                c.put(100, bad)
            with self.assertRaises(ValueError):
                c.getCount(100, bad)
        # Time did not move to 100, so second 4 is still allowed.
        self.assertEqual(c.getCount(4, "a"), 1)
        self.assertEqual(c.getTotalCount(4), 1)

    def test_put_alone_expires_the_exact_edge(self):
        # The put at 11 must drop second 1 and keep second 2.
        cls = self.cls
        c = cls(10)
        for second in (1, 2, 2, 11):
            c.put(second, "a")
        self.assertEqual(c.getCount(11, "a"), 3)
        self.assertEqual(c.getTotalCount(12), 1)

    def test_time_never_goes_back(self):
        cls = self.cls
        for call in ("put", "getCount", "getTotalCount"):
            c = cls(10)
            args = (20,) if call == "getTotalCount" else (20, "a")
            getattr(c, call)(*args)
            with self.assertRaises(ValueError):
                c.put(19, "a")
            with self.assertRaises(ValueError):
                c.getCount(19, "a")
            with self.assertRaises(ValueError):
                c.getTotalCount(19)
            self.assertEqual(c.getTotalCount(20), 1 if call == "put" else 0)

    def test_random_against_brute_force(self):
        rng = random.Random(15)
        cls = self.cls
        for _ in range(300):
            window = rng.randint(1, 12)
            fast, slow = cls(window), BruteCounter(window)
            now = 1
            for _ in range(60):
                now += rng.choice((0, 0, 1, 1, 2, window - 1, window))
                element = rng.choice("abc")
                action = rng.randrange(4)
                if action < 2:
                    fast.put(now, element)
                    slow.put(now, element)
                elif action == 2:
                    self.assertEqual(fast.getCount(now, element), slow.getCount(now, element))
                else:
                    self.assertEqual(fast.getTotalCount(now), slow.getTotalCount(now))

    def test_many_calls_with_a_huge_window(self):
        cls = self.cls
        c = cls(10**9)
        for i in range(1, 50001):
            c.put(i, "a")
            if c.getCount(i, "a") != i:
                self.fail(f"wrong count after {i} puts")
        self.assertEqual(c.getTotalCount(50000), 50000)

    def test_memory_without_queries(self):
        # Every element is new, so an entry left behind for each one would show up here.
        def fill(cls):
            c = cls(10)
            for i in range(1, 20001):
                c.put(i, "item" + str(i))
            return c

        cls = self.cls
        self.assertLess(bytes_held(lambda: fill(cls)), 200_000)

    def test_memory_after_queries_for_unknown_elements(self):
        def ask(cls):
            c = cls(10)
            for i in range(20000):
                c.getCount(1, "item" + str(i))
            return c

        cls = self.cls
        self.assertLess(bytes_held(lambda: ask(cls)), 200_000)


class CounterTest(TimedContract, unittest.TestCase):
    cls = Counter


class HighRateCounterTest(TimedContract, unittest.TestCase):
    cls = HighRateCounter

    def test_memory_does_not_grow_with_equal_puts(self):
        def burst():
            c = HighRateCounter(300)
            for i in range(100000):
                c.put(1 + i // 50000, "abc"[i % 3])
            return c

        self.assertLess(bytes_held(burst), 50_000)

    def test_copies(self):
        c = HighRateCounter(10)
        c.put(1, "a", 1_000_000)
        c.put(1, "a")
        c.put(2, "a", 5)
        c.put(2, "b", 7)
        self.assertEqual(c.getCount(10, "a"), 1_000_006)
        self.assertEqual(c.getTotalCount(10), 1_000_013)
        self.assertEqual(c.getCount(11, "a"), 5)
        self.assertEqual(c.getTotalCount(11), 12)
        self.assertEqual(c.getTotalCount(12), 0)

    def test_bad_copies_change_nothing(self):
        c = HighRateCounter(10)
        for bad in BAD_INTS:
            with self.assertRaises(ValueError):
                c.put(50, "a", bad)
        self.assertEqual(c.getTotalCount(1), 0)


class ConcurrentCounterTest(unittest.TestCase):
    def test_edges_with_a_fake_clock(self):
        for parallelism in (1, 4):
            clock = FakeClock(0.0)
            c = ConcurrentCounter(300, clock, parallelism)
            c.put("a")
            c.put("b")
            clock.now = 0.9
            c.put("a")
            clock.now = 299.9
            self.assertEqual(c.get_count("a"), 2)
            self.assertEqual(c.get_total_count(), 3)
            clock.now = 300.0
            self.assertEqual(c.get_count("a"), 0)
            self.assertEqual(c.get_total_count(), 0)

    def test_clock_that_steps_back(self):
        clock = FakeClock(100.0)
        c = ConcurrentCounter(10, clock, 1)
        c.put("a")
        clock.now = 95.0
        c.put("a")  # stored at second 100
        self.assertEqual(c.get_count("a"), 2)
        clock.now = 109.0
        self.assertEqual(c.get_count("a"), 2)
        clock.now = 110.0
        self.assertEqual(c.get_count("a"), 0)

    def test_query_also_moves_the_latest_second(self):
        clock = FakeClock(100.0)
        c = ConcurrentCounter(10, clock, 1)
        self.assertEqual(c.get_total_count(), 0)
        clock.now = 95.0
        c.put("a")  # stored at second 100
        clock.now = 109.0
        self.assertEqual(c.get_count("a"), 1)
        clock.now = 110.0
        self.assertEqual(c.get_count("a"), 0)

    def test_clock_below_zero_is_rounded_down(self):
        # A clock may start anywhere. Second -1 covers -1.0 up to just below 0.
        clock = FakeClock(-0.5)
        c = ConcurrentCounter(1, clock, 2)
        c.put("a")
        self.assertEqual(c.get_count("a"), 1)
        clock.now = 0.0
        self.assertEqual(c.get_count("a"), 0)

    def test_copies_of_idle_writers_expire_too(self):
        clock = FakeClock(1.0)
        c = ConcurrentCounter(5, clock, 4)
        for second in (1.0, 2.0, 3.0):  # each put comes from a new thread
            clock.now = second
            self.run_threads(lambda _: c.put("a"), 1)
        for now, live in ((5.9, 3), (6.0, 2), (7.0, 1), (8.0, 0)):
            clock.now = now
            self.assertEqual((c.get_count("a"), c.get_total_count()), (live, live))

    def test_random_against_brute_force(self):
        rng = random.Random(16)
        for _ in range(100):
            window = rng.randint(1, 8)
            clock = FakeClock(1.0)
            fast, slow = ConcurrentCounter(window, clock, 3), BruteCounter(window)
            for _ in range(60):
                clock.now += rng.choice((0, 0.25, 0.5, 1, window))
                second = int(clock.now)
                element = rng.choice("ab")
                if rng.random() < 0.5:
                    fast.put(element)
                    slow.put(second, element)
                self.assertEqual(fast.get_count(element), slow.getCount(second, element))
                self.assertEqual(fast.get_total_count(), slow.getTotalCount(second))

    def test_bad_input(self):
        for bad in BAD_INTS:
            with self.assertRaises(ValueError):
                ConcurrentCounter(bad, FakeClock())
            with self.assertRaises(ValueError):
                ConcurrentCounter(10, FakeClock(), bad)
        c = ConcurrentCounter(10, FakeClock())
        for bad in BAD_ELEMENTS:
            with self.assertRaises(ValueError):
                c.put(bad)
            with self.assertRaises(ValueError):
                c.get_count(bad)

    def run_threads(self, work, count):
        errors = []

        def guarded(index):
            try:
                work(index)
            except Exception as error:  # a broken update shows up here
                errors.append(error)

        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            threads = [threading.Thread(target=guarded, args=(i,)) for i in range(count)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        finally:
            sys.setswitchinterval(old)
        self.assertEqual(errors, [])

    def test_no_put_is_lost_between_threads(self):
        # Six writers share at most four parts, so some of them must share.
        for parallelism in (1, 4):
            c = ConcurrentCounter(300, FakeClock(7.0), parallelism)
            self.run_threads(lambda i: [c.put("ab"[i % 2]) for _ in range(2000)], 6)
            self.assertEqual(c.get_count("a"), 6000)
            self.assertEqual(c.get_count("b"), 6000)
            self.assertEqual(c.get_total_count(), 12000)

    def test_expiry_while_threads_write_and_read(self):
        clock = FakeClock(1.0)
        c = ConcurrentCounter(1, clock, 1)

        def work(index):
            for step in range(3000):
                if index == 0:
                    clock.now += 1
                c.put("abc"[step % 3])
                if c.get_total_count() < 0:
                    raise AssertionError("negative count")

        self.run_threads(work, 6)
        clock.now += 1
        self.assertEqual(c.get_total_count(), 0)
        self.assertEqual([c.get_count(e) for e in "abc"], [0, 0, 0])


if __name__ == "__main__":
    unittest.main()
