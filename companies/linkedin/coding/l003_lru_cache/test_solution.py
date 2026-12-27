"""Tests for l003: LRU cache with expiry and thread-safety extensions."""

import random
import sys
import threading
import time
import tracemalloc
import unittest

from solution import (
    MISS,
    CacheStats,
    CountingLRUCache,
    LRUCache,
    PartitionedLRUCache,
    ThreadSafeCache,
    TTLCache,
    run_commands,
)


class BruteCache:
    """A plain list, oldest first, of [key, value, deadline]. Every call scans it."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.rows = []

    def purge(self, now):
        self.rows = [row for row in self.rows if row[2] is None or now < row[2]]

    def get(self, key, now=0):
        self.purge(now)
        for index, row in enumerate(self.rows):
            if row[0] == key:
                self.rows.append(self.rows.pop(index))
                return row[1]
        return -1

    def put(self, key, value, now=0, ttl=None):
        self.purge(now)
        same = [row for row in self.rows if row[0] == key]
        if same:
            self.rows.remove(same[0])
        elif len(self.rows) == self.capacity:
            self.rows.pop(0)
        self.rows.append([key, value, None if ttl is None else now + ttl])

    def newest_first(self):
        return [row[0] for row in reversed(self.rows)]


class FakeClock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now


def run_threads(targets):
    """Run the targets at once, and return the errors they raised."""
    errors = []

    def guarded(target):
        try:
            target()
        except BaseException as error:  # Reported to the main thread.
            errors.append(error)

    threads = [
        threading.Thread(target=guarded, args=(t,), daemon=True) for t in targets
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=8)
        if thread.is_alive():
            errors.append(RuntimeError("a thread did not finish"))
    return errors


class BasicTest(unittest.TestCase):
    def test_source_example(self):
        cache = LRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        self.assertEqual(cache.get(1), 1)
        cache.put(3, 3)
        self.assertEqual(cache.get(2), -1)
        cache.put(4, 4)
        self.assertEqual(cache.get(1), -1)
        self.assertEqual(cache.get(3), 3)
        self.assertEqual(cache.get(4), 4)

    def test_update_is_a_use_and_evicts_nothing(self):
        cache = LRUCache(2)
        cache.put(1, 10)
        cache.put(2, 20)
        cache.put(1, 11)
        self.assertEqual(len(cache), 2)
        cache.put(3, 30)
        self.assertEqual([cache.get(k) for k in (1, 2, 3)], [11, -1, 30])

    def test_capacity_one(self):
        cache = LRUCache(1)
        cache.put(1, 1)
        cache.put(1, 2)
        self.assertEqual(cache.get(1), 2)
        cache.put(2, 3)
        self.assertEqual([cache.get(1), cache.get(2)], [-1, 3])
        self.assertEqual(len(cache), 1)

    def test_empty_cache_and_miss_changes_nothing(self):
        cache = LRUCache(2)
        self.assertEqual(MISS, -1)
        self.assertEqual(cache.get(7), -1)
        self.assertEqual(len(cache), 0)
        self.assertEqual(cache.keys_by_recency(), [])
        cache.put(1, 1)
        cache.put(2, 2)
        cache.get(9)
        self.assertEqual(cache.keys_by_recency(), [2, 1])

    def test_contains_does_not_count_as_a_use(self):
        cache = LRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        self.assertTrue(1 in cache)
        self.assertFalse(3 in cache)
        cache.put(3, 3)
        self.assertFalse(1 in cache)

    def test_zero_negative_and_none_values(self):
        cache = LRUCache(4)
        cache.put(0, 0)
        cache.put(-1, -1)
        cache.put("name", None)
        self.assertEqual(cache.get(0), 0)
        self.assertEqual(cache.get(-1), -1)
        self.assertTrue(-1 in cache)
        self.assertIsNone(cache.get("name"))
        self.assertEqual(cache.keys_by_recency(), ["name", -1, 0])

    def test_bad_capacity(self):
        for bad in (0, -1, 1.5, "2", None, True):
            for make in (LRUCache, TTLCache, CountingLRUCache):
                with self.subTest(bad=bad, make=make.__name__):
                    with self.assertRaises(ValueError):
                        make(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(150):
            capacity = rng.randint(1, 6)
            cache, brute = LRUCache(capacity), BruteCache(capacity)
            for step in range(120):
                key = rng.randint(-4, 5)
                if rng.random() < 0.5:
                    self.assertEqual(cache.get(key), brute.get(key))
                else:
                    cache.put(key, step)
                    brute.put(key, step)
                self.assertEqual(cache.keys_by_recency(), brute.newest_first())
                self.assertEqual(len(cache), len(brute.rows))

    def test_large_run_is_fast(self):
        size = 50_000
        cache = LRUCache(size)
        start = time.perf_counter()
        for key in range(size):
            cache.put(key, key)
        for key in range(size):  # The oldest key each time.
            self.assertEqual(cache.get(key), key)
        for key in range(size, 2 * size):
            cache.put(key, key)
        self.assertLess(time.perf_counter() - start, 5)
        self.assertEqual(len(cache), size)
        self.assertEqual(cache.get(size - 1), -1)


class CommandTest(unittest.TestCase):
    def test_source_example_as_text(self):
        text = (
            "2\n9\nPUT 1 1\nPUT 2 2\nGET 1\nPUT 3 3\nGET 2\n"
            "PUT 4 4\nGET 1\nGET 3\nGET 4\n"
        )
        self.assertEqual(run_commands(text), "1\n-1\n-1\n3\n4")

    def test_no_output_and_negative_numbers(self):
        self.assertEqual(run_commands("1\n0\n"), "")
        self.assertEqual(run_commands("1\n1\nPUT 1 1"), "")
        self.assertEqual(run_commands("1\n\n2\nPUT -5 -7\n GET -5 \n"), "-7")

    def test_malformed_input(self):
        bad_texts = [
            "", "2", "0\n0", "-1\n0", "x\n0", "2 2\n0", "2\n-1",
            "2\n1", "2\n0\nGET 1", "2\n1\nGET", "2\n1\nGET 1 2",
            "2\n1\nPUT 1", "2\n1\nPUT 1 2 3", "2\n1\nget 1", "2\n1\nDEL 1",
            "2\n1\nGET 1_0", "2\n1\nGET \u0661", "2\n1\nGET \u00b2",
            "2\n1\nGET -", "2\n1\nGET 1.0",
        ]
        for text in bad_texts:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    run_commands(text)


class TTLTest(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_example_expiry_at_the_exact_deadline(self):
        cache = TTLCache(2, default_ttl=10, clock=self.clock)
        cache.put(1, 100)
        self.clock.now = 9
        self.assertEqual(cache.get(1), 100)
        self.assertTrue(1 in cache)
        self.clock.now = 10
        self.assertFalse(1 in cache)
        self.assertEqual(cache.get(1), -1)
        self.assertEqual(len(cache), 0)

    def test_put_restarts_the_life(self):
        cache = TTLCache(2, default_ttl=10, clock=self.clock)
        cache.put(1, 100)
        self.clock.now = 6
        cache.put(1, 101)
        self.clock.now = 15
        self.assertEqual(cache.get(1), 101)
        self.clock.now = 16
        self.assertEqual(cache.get(1), -1)

    def test_example_expired_entry_leaves_before_a_live_one(self):
        cache = TTLCache(2, clock=self.clock)
        cache.put(1, 1)  # Never expires, and is the oldest.
        cache.put(2, 2, ttl=5)
        self.clock.now = 5
        cache.put(3, 3)
        self.assertEqual([cache.get(k) for k in (1, 2, 3)], [1, -1, 3])

    def test_live_entries_still_follow_lru(self):
        cache = TTLCache(2, default_ttl=100, clock=self.clock)
        cache.put(1, 1)
        cache.put(2, 2)
        cache.get(1)
        cache.put(3, 3)
        self.assertEqual(cache.keys_by_recency(), [3, 1])

    def test_ttl_overrides_the_default_both_ways(self):
        cache = TTLCache(3, default_ttl=10, clock=self.clock)
        cache.put("short", 1, ttl=2)
        cache.put("long", 2, ttl=20)
        cache.put("default", 3)
        self.clock.now = 2
        self.assertEqual(cache.keys_by_recency(), ["default", "long"])
        self.clock.now = 10
        self.assertEqual(cache.keys_by_recency(), ["long"])

    def test_update_can_shorten_or_remove_expiry(self):
        cache = TTLCache(2, clock=self.clock)
        cache.put(1, 1, ttl=50)
        cache.put(1, 2, ttl=3)
        cache.put(2, 1, ttl=3)
        cache.put(2, 2)
        self.clock.now = 3
        self.assertEqual([cache.get(1), cache.get(2)], [-1, 2])
        self.clock.now = 1000
        self.assertEqual(cache.get(2), 2)

    def test_reinserted_key_ignores_its_old_deadline(self):
        cache = TTLCache(1, clock=self.clock)
        cache.put(1, 1, ttl=5)
        cache.put(2, 2, ttl=50)  # Evicts key 1.
        cache.put(1, 3, ttl=50)
        self.clock.now = 5
        self.assertEqual(len(cache), 1)
        self.assertEqual(cache.get(1), 3)

    def test_bad_ttl_leaves_the_cache_unchanged(self):
        cache = TTLCache(1, clock=self.clock)
        cache.put(1, 1)
        for bad in (0, -1, float("inf"), float("nan"), "5", True, 10**400):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    cache.put(2, 2, ttl=bad)
                with self.assertRaises(ValueError):
                    TTLCache(1, default_ttl=bad)
        self.assertEqual(cache.keys_by_recency(), [1])

    def test_keys_that_cannot_be_ordered(self):
        cache = TTLCache(3, default_ttl=5, clock=self.clock)
        cache.put("a", 1)
        cache.put(1, 2)
        cache.put((2, "b"), 3)
        self.clock.now = 5
        self.assertEqual(len(cache), 0)

    def test_many_rewrites_of_one_key(self):
        cache = TTLCache(2, default_ttl=10, clock=self.clock)
        cache.put("other", 0, ttl=100_000)
        for step in range(5000):
            self.clock.now = step
            cache.put("hot", step)
        self.assertEqual(cache.keys_by_recency(), ["hot", "other"])
        self.clock.now = 4999 + 10
        self.assertEqual(cache.keys_by_recency(), ["other"])

    def test_memory_stays_bounded_under_rewrites(self):
        cache = TTLCache(2, default_ttl=10**9, clock=self.clock)
        cache.put("hot", 0)
        tracemalloc.start()
        try:
            for step in range(20_000):
                cache.put("hot", 0)
            used, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(used, 100_000)

    def test_expired_read_then_new_life(self):
        cache = TTLCache(1, clock=self.clock)
        cache.put(1, 1, ttl=5)
        self.clock.now = 5
        self.assertEqual(cache.get(1), -1)
        cache.put(1, 2)  # The old deadline of key 1 has passed and must not matter.
        self.assertEqual(cache.keys_by_recency(), [1])
        self.assertEqual(cache.get(1), 2)

    def test_default_clock(self):
        cache = TTLCache(1, default_ttl=3600)
        cache.put(1, 1)
        self.assertEqual(cache.get(1), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(200):
            capacity = rng.randint(1, 5)
            default = rng.choice([None, 3, 8])
            self.clock.now = 0
            cache = TTLCache(capacity, default_ttl=default, clock=self.clock)
            brute = BruteCache(capacity)
            for step in range(120):
                self.clock.now += rng.choice([0, 0, 1, 2])
                now = self.clock.now
                key = rng.randint(0, 7)
                if rng.random() < 0.45:
                    self.assertEqual(cache.get(key), brute.get(key, now))
                else:
                    ttl = rng.choice([None, 1, 2, 5, 12])
                    cache.put(key, step, ttl=ttl)
                    brute.put(key, step, now, default if ttl is None else ttl)
                if rng.random() < 0.3:  # Reading the size may clean up.
                    brute.purge(now)
                    self.assertEqual(cache.keys_by_recency(), brute.newest_first())
                    self.assertEqual(len(cache), len(brute.rows))


class CountingTest(unittest.TestCase):
    def test_counts(self):
        cache = CountingLRUCache(2)
        self.assertEqual(cache.stats(), CacheStats(0, 0, 0))
        cache.get(1)
        cache.put(1, -1)
        self.assertEqual(cache.get(1), -1)  # A stored -1 is a hit.
        cache.put(2, 2)
        cache.put(2, 3)  # An update evicts nothing.
        self.assertEqual(cache.stats(), CacheStats(hits=1, misses=1, evictions=0))
        cache.put(3, 3)
        self.assertEqual(cache.get(1), -1)
        self.assertTrue(2 in cache)  # A membership test is not a read.
        self.assertEqual(cache.stats(), CacheStats(hits=1, misses=2, evictions=1))


class OverlapProbe:
    """A stand-in cache that notes whether two calls ever ran together."""

    def __init__(self):
        self.active = 0
        self.overlapped = False
        self.calls = 0

    def _enter(self):
        self.active += 1
        if self.active > 1:
            self.overlapped = True
        time.sleep(0.002)  # Hands control to any other waiting thread.
        self.calls += 1
        self.active -= 1

    def get(self, key):
        self._enter()
        return -1

    def put(self, key, value):
        self._enter()

    def __len__(self):
        self._enter()
        return 0

    def __contains__(self, key):
        self._enter()
        return False


class MeetingKey:
    """A key whose comparison runs a hook, so a test can pause inside a call."""

    def __init__(self, number, hook):
        self.number = number
        self.hook = hook

    def __hash__(self):
        return self.number

    def __eq__(self, other):
        if not isinstance(other, MeetingKey):
            return False
        self.hook()  # A dict may call __eq__ on either of the two keys.
        other.hook()
        return self.number == other.number


class ThreadSafeTest(unittest.TestCase):
    def test_no_two_calls_overlap(self):
        calls = {
            "get": lambda cache: cache.get(1),
            "put": lambda cache: cache.put(1, 1),
            "len": len,
            "contains": lambda cache: 1 in cache,
        }
        for name, call in calls.items():
            with self.subTest(call=name):
                probe = OverlapProbe()
                cache = ThreadSafeCache(probe)
                # Two threads run this call, and two run get and put.
                targets = [lambda: [call(cache) for _ in range(5)]] * 2
                targets.append(lambda: [cache.get(1) for _ in range(5)])
                targets.append(lambda: [cache.put(1, 1) for _ in range(5)])
                self.assertEqual(run_threads(targets), [])
                self.assertFalse(probe.overlapped)
                self.assertEqual(probe.calls, 20)

    def test_wraps_the_expiring_cache(self):
        clock = FakeClock()
        cache = ThreadSafeCache(TTLCache(2, default_ttl=10, clock=clock))
        cache.put(1, 1)
        cache.put(2, 2, ttl=20)
        clock.now = 10
        self.assertEqual([cache.get(1), cache.get(2)], [-1, 2])
        self.assertEqual(len(cache), 1)
        self.assertTrue(2 in cache)

    def test_an_error_does_not_block_later_calls(self):
        cache = ThreadSafeCache(TTLCache(1))
        with self.assertRaises(ValueError):
            cache.put(1, 1, ttl=0)
        self.assertEqual(run_threads([lambda: cache.put(1, 5)]), [])
        self.assertEqual(cache.get(1), 5)

    def test_stress(self):
        old_interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-5)
        self.addCleanup(sys.setswitchinterval, old_interval)
        inner = CountingLRUCache(16)
        for cache in (ThreadSafeCache(inner), PartitionedLRUCache(16, 4)):
            def work(seed, cache=cache):
                rng = random.Random(seed)
                for _ in range(3000):
                    key = rng.randint(0, 40)
                    if rng.random() < 0.5:
                        value = cache.get(key)
                        if value not in (-1, key * 7):
                            raise AssertionError("a value under the wrong key")
                    else:
                        cache.put(key, key * 7)

            errors = run_threads([lambda s=seed: work(s) for seed in range(6)])
            self.assertEqual(errors, [])
            self.assertLessEqual(len(cache), 16)
            held = [key for key in range(41) if key in cache]
            self.assertEqual(len(held), len(cache))
        self.assertEqual(len(inner.keys_by_recency()), len(inner))


class PartitionedTest(unittest.TestCase):
    def test_example_eviction_is_local_to_a_part(self):
        cache = PartitionedLRUCache(4, 2)
        for key in (1, 0, 2, 4):  # Key 1 is the oldest, but part 0 overflows.
            cache.put(key, key * 10)
        self.assertEqual([cache.get(k) for k in (1, 0, 2, 4)], [10, -1, 20, 40])
        self.assertEqual(len(cache), 3)

    def test_uneven_capacity(self):
        cache = PartitionedLRUCache(5, 3)  # The sizes are 2, 2 and 1.
        for key in range(30):
            cache.put(key, key)
        held = [key for key in range(30) if key in cache]
        self.assertEqual(held, [24, 25, 27, 28, 29])
        self.assertEqual(len(cache), 5)

    def test_bad_arguments(self):
        for capacity, parts in [(0, 1), (4, 0), (4, -1), (2, 3), (4, 1.0), (4, True)]:
            with self.subTest(capacity=capacity, parts=parts):
                with self.assertRaises(ValueError):
                    PartitionedLRUCache(capacity, parts)

    def test_random_against_one_brute_force_per_part(self):
        rng = random.Random(333)
        for _ in range(80):
            parts = rng.randint(1, 4)
            capacity = rng.randint(parts, 9)
            cache = PartitionedLRUCache(capacity, parts)
            sizes = [len(range(i, capacity, parts)) for i in range(parts)]
            brutes = [BruteCache(size) for size in sizes]
            for step in range(120):
                key = rng.randint(-10, 10)
                brute = brutes[hash(key) % parts]
                if rng.random() < 0.5:
                    self.assertEqual(cache.get(key), brute.get(key))
                else:
                    cache.put(key, step)
                    brute.put(key, step)
                self.assertEqual(len(cache), sum(len(b.rows) for b in brutes))

    def test_different_parts_run_together(self):
        cache = PartitionedLRUCache(4, 2)
        for number in (0, 1):
            cache.put(MeetingKey(number, lambda: None), number)
        # Each get stops inside its part until the other get is inside too.
        meeting = threading.Barrier(2, timeout=3)
        found = {}
        met = []

        def read(number):
            def wait_once():
                if number not in met:
                    meeting.wait()
                    met.append(number)

            found[number] = cache.get(MeetingKey(number, wait_once))

        self.assertEqual(run_threads([lambda: read(0), lambda: read(1)]), [])
        self.assertEqual(found, {0: 0, 1: 1})
        self.assertEqual(sorted(met), [0, 1])

    def test_calls_on_one_part_do_not_overlap(self):
        cache = PartitionedLRUCache(4, 2)
        cache.put(MeetingKey(0, lambda: None), 0)
        probe = OverlapProbe()

        def read():
            for _ in range(5):
                cache.get(MeetingKey(0, lambda: probe.get(0)))

        def write():
            for _ in range(5):
                cache.put(MeetingKey(0, lambda: probe.get(0)), 0)

        self.assertEqual(run_threads([read, read, write, write]), [])
        self.assertGreaterEqual(probe.calls, 20)
        self.assertFalse(probe.overlapped)


if __name__ == "__main__":
    unittest.main()
