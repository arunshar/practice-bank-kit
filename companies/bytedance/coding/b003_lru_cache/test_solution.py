"""Tests for b003. Every test imports only from the module named solution."""
import random
import sys
import threading
import time
import tracemalloc
import unittest
from collections import deque

from solution import (IndexedDeque, LFUCache, LockedLRUCache, LRUCache, StripedLRUCache,
                      TTLCache, UniformTTLCache, hit_ratio, run_commands)


# ------------------------------------------------------------------ brute-force models
class SlowLRU:
    """A plain list of [key, value], oldest first. Each call scans the list."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.rows = []

    def get(self, key):
        for i, row in enumerate(self.rows):
            if row[0] == key:
                self.rows.append(self.rows.pop(i))
                return row[1]
        return -1

    def put(self, key, value):
        self.rows = [row for row in self.rows if row[0] != key]
        self.rows.append([key, value])
        self.rows = self.rows[max(0, len(self.rows) - self.capacity):]

    def items(self):
        return [(key, value) for key, value in self.rows]


class SlowTTL:
    """Rows of (key, value, expires_at), oldest use first. Dead rows leave before each call."""

    def __init__(self, capacity, ttl, clock):
        self.capacity, self.ttl, self.clock = capacity, ttl, clock
        self.rows = []

    def _live(self):
        now = self.clock()
        self.rows = [row for row in self.rows if now < row[2]]
        return now

    def get(self, key):
        self._live()
        for i, row in enumerate(self.rows):
            if row[0] == key:
                self.rows.append(self.rows.pop(i))
                return row[1]
        return -1

    def put(self, key, value, ttl=None):
        now = self._live()
        self.rows = [row for row in self.rows if row[0] != key]
        self.rows.append((key, value, now + (self.ttl if ttl is None else ttl)))
        self.rows = self.rows[max(0, len(self.rows) - self.capacity):]

    def items(self):
        self._live()
        return [(key, value) for key, value, _ in self.rows]


class SlowLFU:
    """key -> [value, count, last use]. The victim comes from a full scan."""

    def __init__(self, capacity):
        self.capacity, self.rows, self.step = capacity, {}, 0

    def _use(self, key):
        self.step += 1
        self.rows[key][1] += 1
        self.rows[key][2] = self.step

    def get(self, key):
        if key not in self.rows:
            return -1
        self._use(key)
        return self.rows[key][0]

    def put(self, key, value):
        if key in self.rows:
            self.rows[key][0] = value
            self._use(key)
        elif self.capacity > 0:
            if len(self.rows) == self.capacity:
                del self.rows[min(self.rows, key=lambda k: self.rows[k][1:])]
            self.step += 1
            self.rows[key] = [value, 1, self.step]


class FakeClock:
    """A clock that moves only when a test tells it to."""

    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now


# ---------------------------------------------------------------------------- base problem
class LRUCacheTest(unittest.TestCase):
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

    def test_update_changes_value_and_recency_without_eviction(self):
        cache = LRUCache(2)
        cache.put(1, 10)
        cache.put(2, 20)
        self.assertIsNone(cache.put(1, 11))
        self.assertEqual(len(cache), 2)
        cache.put(3, 30)
        self.assertEqual(cache.get(2), -1)
        self.assertEqual(cache.get(1), 11)

    def test_missed_get_changes_nothing(self):
        cache = LRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        self.assertEqual(cache.get(9), -1)
        self.assertEqual(cache.items(), [(1, 1), (2, 2)])

    def test_capacity_one(self):
        cache = LRUCache(1)
        cache.put(1, 1)
        self.assertEqual(cache.get(1), 1)
        cache.put(2, 2)
        self.assertEqual(cache.get(1), -1)
        self.assertEqual(cache.get(2), 2)

    def test_capacity_zero_stores_nothing(self):
        for cache in (LRUCache(0), LFUCache(0), TTLCache(0, 5), UniformTTLCache(0, 5)):
            cache.put(1, 1)
            self.assertEqual(cache.get(1), -1)
            self.assertEqual(len(cache), 0)

    def test_bad_capacity(self):
        for bad in (-1, -3000, 2.5, "2", None, True):
            for build in (LRUCache, LFUCache, LockedLRUCache,
                          lambda c: TTLCache(c, 5), lambda c: UniformTTLCache(c, 5)):
                with self.assertRaises(ValueError):
                    build(bad)

    def test_falsy_and_negative_keys_and_values(self):
        cache = LRUCache(3)
        cache.put(0, 0)
        cache.put(-1, -7)
        self.assertEqual(cache.get(0), 0)
        self.assertEqual(cache.get(-1), -7)
        self.assertEqual(cache.get(-2), -1)

    def test_ordered_walk_is_a_copy_and_not_a_use(self):
        cache = LRUCache(3)
        self.assertEqual(cache.items(), [])
        for key in (1, 2, 3):
            cache.put(key, key * 10)
        cache.get(1)
        walk = cache.items()
        self.assertEqual(walk, [(2, 20), (3, 30), (1, 10)])
        walk.clear()
        self.assertEqual(cache.items(), [(2, 20), (3, 30), (1, 10)])
        cache.put(4, 40)  # Key 2 is still the oldest after two walks.
        self.assertEqual(cache.items(), [(3, 30), (1, 10), (4, 40)])

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(150):
            capacity = rng.randint(0, 6)
            fast, slow = LRUCache(capacity), SlowLRU(capacity)
            for _ in range(120):
                key = rng.randint(0, 9)
                if rng.random() < 0.5:
                    self.assertEqual(fast.get(key), slow.get(key))
                else:
                    value = rng.randint(0, 99)
                    fast.put(key, value)
                    slow.put(key, value)
                self.assertEqual(fast.items(), slow.items())
                self.assertEqual(len(fast), len(slow.rows))

    def test_largest_stated_size(self):
        cache = LRUCache(3000)
        for key in range(200_000):
            cache.put(key % 10_001, key)
        # The last 3000 calls use 3000 different keys, so exactly those keys remain.
        expected = [(key % 10_001, key) for key in range(197_000, 200_000)]
        self.assertEqual(cache.items(), expected)


# ---------------------------------------------------------------------------------- expiry
class ExpiryTest(unittest.TestCase):
    def both(self, capacity, ttl, clock):
        return (TTLCache(capacity, ttl, clock), UniformTTLCache(capacity, ttl, clock))

    def test_boundary_is_dead_at_the_exact_expiry_time(self):
        for which in (0, 1):
            clock = FakeClock(100)
            cache = self.both(2, 10, clock)[which]
            cache.put(1, 1)
            clock.now = 109
            self.assertEqual(cache.get(1), 1)
            clock.now = 110
            self.assertEqual(cache.get(1), -1)
            self.assertEqual(len(cache), 0)

    def test_get_does_not_extend_life_but_put_does(self):
        for which in (0, 1):
            clock = FakeClock()
            cache = self.both(2, 10, clock)[which]
            cache.put(1, 1)
            cache.put(2, 2)
            clock.now = 6
            self.assertEqual(cache.get(1), 1)
            cache.put(2, 22)
            clock.now = 10
            self.assertEqual(cache.get(1), -1)
            self.assertEqual(cache.get(2), 22)
            clock.now = 16
            self.assertEqual(cache.get(2), -1)

    def test_expired_entry_leaves_before_a_live_one(self):
        # Key 2 was used last, but it is dead. Key 1 is older in recency and still live.
        clock = FakeClock()
        cache = TTLCache(2, 100, clock)
        cache.put(1, 1)
        cache.put(2, 2, ttl=5)
        clock.now = 5
        cache.put(3, 3)
        self.assertEqual(cache.items(), [(1, 1), (3, 3)])

    def test_expired_entry_leaves_first_with_one_lifetime(self):
        clock = FakeClock()
        cache = UniformTTLCache(2, 10, clock)
        cache.put(1, 1)
        clock.now = 5
        cache.put(2, 2)
        cache.get(1)  # Key 1 is now the most recent, and it dies first.
        clock.now = 10
        cache.put(3, 3)
        self.assertEqual(cache.items(), [(2, 2), (3, 3)])

    def test_full_cache_of_live_entries_evicts_by_recency(self):
        for which in (0, 1):
            cache = self.both(2, 10, FakeClock())[which]
            cache.put(1, 1)
            cache.put(2, 2)
            cache.get(1)
            cache.put(3, 3)
            self.assertEqual(cache.items(), [(1, 1), (3, 3)])

    def test_shorter_then_longer_lifetime_on_one_key(self):
        clock = FakeClock()
        cache = TTLCache(1, 5, clock)
        cache.put(1, 1)
        cache.put(1, 2, ttl=50)  # The first record for key 1 is now stale.
        clock.now = 20
        self.assertEqual(len(cache), 1)
        self.assertEqual(cache.get(1), 2)
        cache.put(1, 3, ttl=1)
        clock.now = 21
        self.assertEqual(cache.items(), [])

    def test_infinite_lifetime(self):
        clock = FakeClock()
        cache = TTLCache(1, float("inf"), clock)
        cache.put(1, 1)
        clock.now = 10 ** 12
        self.assertEqual(cache.get(1), 1)

    def test_bad_lifetime(self):
        for bad in (0, -1, float("nan")):
            with self.assertRaises(ValueError):
                TTLCache(1, bad)
            with self.assertRaises(ValueError):
                UniformTTLCache(1, bad)
            with self.assertRaises(ValueError):
                TTLCache(1, 5).put(1, 1, ttl=bad)

    def test_clock_that_steps_back_does_not_revive_or_reorder(self):
        for which in (0, 1):
            clock = FakeClock(50)
            cache = self.both(3, 10, clock)[which]
            cache.put(1, 1)
            clock.now = 20            # Read as 50.
            cache.put(2, 2)
            clock.now = 59
            self.assertEqual(cache.items(), [(1, 1), (2, 2)])
            clock.now = 60
            self.assertEqual(cache.items(), [])

    def test_random_mixed_lifetimes(self):
        rng = random.Random(31)
        for _ in range(150):
            clock = FakeClock()
            capacity, ttl = rng.randint(0, 5), rng.randint(1, 12)
            fast, slow = TTLCache(capacity, ttl, clock), SlowTTL(capacity, ttl, clock)
            for _ in range(150):
                clock.now += rng.choice((0, 0, 1, 2))
                key = rng.randint(0, 7)
                if rng.random() < 0.4:
                    self.assertEqual(fast.get(key), slow.get(key))
                else:
                    value = rng.randint(0, 99)
                    own = rng.choice((None, 1, 3, 40))
                    fast.put(key, value, own)
                    slow.put(key, value, own)
                if rng.random() < 0.2:  # Not on each step, because a walk purges.
                    self.assertEqual(fast.items(), slow.items())
                    self.assertEqual(len(fast), len(slow.rows))

    def test_random_one_lifetime(self):
        rng = random.Random(32)
        for _ in range(150):
            clock = FakeClock()
            capacity, ttl = rng.randint(0, 5), rng.randint(1, 12)
            fast, slow = UniformTTLCache(capacity, ttl, clock), SlowTTL(capacity, ttl, clock)
            for _ in range(150):
                clock.now += rng.choice((0, 0, 1, 2))
                key = rng.randint(0, 7)
                if rng.random() < 0.4:
                    self.assertEqual(fast.get(key), slow.get(key))
                else:
                    value = rng.randint(0, 99)
                    fast.put(key, value)
                    slow.put(key, value)
                if rng.random() < 0.2:
                    self.assertEqual(fast.items(), slow.items())

    def test_quiet_key_still_expires_after_many_updates_elsewhere(self):
        # Hundreds of updates to key 2 must not lose the expiry time of key 1.
        clock = FakeClock()
        cache = TTLCache(3, 1000, clock)
        cache.put(1, 1, ttl=500)
        for step in range(300):
            cache.put(2, step)
        cache.get(1)  # Key 1 is now the most recent.
        clock.now = 499
        self.assertEqual(cache.items(), [(2, 299), (1, 1)])
        clock.now = 500
        self.assertEqual(cache.items(), [(2, 299)])

    def test_many_updates_of_few_keys(self):
        clock = FakeClock()
        cache = TTLCache(2, 1000, clock)
        for step in range(5000):
            clock.now = step
            cache.put(step % 2, step)
        self.assertEqual(cache.items(), [(0, 4998), (1, 4999)])
        clock.now = 4998 + 1000
        self.assertEqual(cache.items(), [(1, 4999)])


    def test_memory_does_not_grow_with_the_number_of_updates(self):
        cache = TTLCache(2, 10 ** 9, FakeClock())
        tracemalloc.start()
        try:
            for step in range(20_000):
                cache.put(step % 2, step)
            held = tracemalloc.get_traced_memory()[0]
        finally:
            tracemalloc.stop()
        self.assertLess(held, 100_000)  # 20,000 old records would need over a megabyte

    def test_refill_after_every_entry_expired_unread(self):
        for which in (0, 1):
            clock = FakeClock()
            cache = self.both(3, 5, clock)[which]
            for key in range(3):
                cache.put(key, key)
            clock.now = 5
            for key in range(10, 13):
                cache.put(key, key)
            self.assertEqual(cache.items(), [(10, 10), (11, 11), (12, 12)])

    def test_same_key_written_twice_at_one_instant(self):
        # Both writes give the same expiry time, so the entry must be dropped only once.
        for which in (0, 1):
            clock = FakeClock()
            cache = self.both(2, 5, clock)[which]
            cache.put(1, 1)
            cache.put(1, 2)
            clock.now = 5
            self.assertEqual(len(cache), 0)
            cache.put(1, 3)
            self.assertEqual(cache.items(), [(1, 3)])


# ------------------------------------------------------------------------------------- LFU
class LFUCacheTest(unittest.TestCase):
    def test_lowest_count_leaves_and_recency_breaks_the_tie(self):
        cache = LFUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        self.assertEqual(cache.get(1), 1)
        cache.put(3, 3)                      # Key 2 has the lowest count.
        self.assertEqual(cache.get(2), -1)
        self.assertEqual(cache.get(3), 3)    # Keys 1 and 3 now both have count 2.
        cache.put(4, 4)                      # Key 1 was used longer ago.
        self.assertEqual(cache.get(1), -1)
        self.assertEqual(cache.get(3), 3)
        self.assertEqual(cache.get(4), 4)

    def test_update_counts_as_a_use(self):
        cache = LFUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        cache.put(1, 11)
        self.assertEqual((cache.use_count(1), cache.use_count(2), cache.use_count(3)), (2, 1, 0))
        cache.put(3, 3)
        self.assertEqual(cache.get(2), -1)
        self.assertEqual(cache.get(1), 11)

    def test_count_is_forgotten_after_eviction(self):
        cache = LFUCache(1)
        cache.put(1, 1)
        for _ in range(5):
            cache.get(1)
        cache.put(2, 2)
        cache.put(1, 1)
        self.assertEqual(cache.use_count(1), 1)
        self.assertEqual(cache.get(2), -1)

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(200):
            capacity = rng.randint(0, 6)
            fast, slow = LFUCache(capacity), SlowLFU(capacity)
            for _ in range(150):
                key = rng.randint(0, 9)
                if rng.random() < 0.5:
                    self.assertEqual(fast.get(key), slow.get(key))
                else:
                    value = rng.randint(0, 99)
                    fast.put(key, value)
                    slow.put(key, value)
                self.assertEqual(len(fast), len(slow.rows))
                self.assertEqual([fast.use_count(k) for k in range(10)],
                                 [slow.rows[k][1] if k in slow.rows else 0 for k in range(10)])


# --------------------------------------------------------------------- double-ended list
class IndexedDequeTest(unittest.TestCase):
    def test_small_trace(self):
        items = IndexedDeque()
        items.rpush(2)
        items.rpush(3)
        items.lpush(1)
        self.assertEqual([items.at(i) for i in range(3)], [1, 2, 3])
        self.assertEqual(items.lpop(), 1)
        self.assertEqual(items.rpop(), 3)
        self.assertEqual(items.at(0), 2)
        self.assertEqual(len(items), 1)

    def test_bad_index(self):
        items = IndexedDeque()
        with self.assertRaises(ValueError):
            items.at(0)
        items.rpush("a")
        for bad in (-1, 1, 4):
            with self.assertRaises(ValueError):
                items.at(bad)

    def test_pop_on_empty(self):
        items = IndexedDeque()
        items.lpush(1)
        items.rpop()
        with self.assertRaises(ValueError):
            items.lpop()
        with self.assertRaises(ValueError):
            items.rpop()
        items.rpush(5)  # The failed pops did not damage the structure.
        self.assertEqual(items.lpop(), 5)

    def test_many_pushes_stay_cheap(self):
        # Growing by a fixed amount would copy about a billion items here.
        items = IndexedDeque()
        start = time.perf_counter()
        for step in range(60_000):
            items.rpush(step)
        for step in range(60_000):
            self.assertEqual(items.lpop(), step)
        self.assertLess(time.perf_counter() - start, 5)

    def test_random_against_deque(self):
        rng = random.Random(34)
        for _ in range(60):
            fast, model = IndexedDeque(), deque()
            grow = rng.choice((0.35, 0.5, 0.7))
            for step in range(300):
                left = rng.random() < 0.5
                if rng.random() < grow:
                    (fast.lpush if left else fast.rpush)(step)
                    (model.appendleft if left else model.append)(step)
                elif model:
                    self.assertEqual((fast.lpop if left else fast.rpop)(),
                                     (model.popleft if left else model.pop)())
                self.assertEqual(len(fast), len(model))
                self.assertEqual([fast.at(i) for i in range(len(model))], list(model))


# --------------------------------------------------------------------------------- threads
class ThreadTest(unittest.TestCase):
    def hammer(self, cache, keys, calls_per_thread=6000, thread_count=6):
        """Run many threads at once and return every problem that one of them saw."""
        problems = []

        def work(seed):
            rng = random.Random(seed)
            try:
                for _ in range(calls_per_thread):
                    key = rng.randrange(keys)
                    if rng.random() < 0.5:
                        cache.put(key, key * 1000 + seed)
                    else:
                        value = cache.get(key)
                        if value != -1 and value // 1000 != key:
                            problems.append((key, value))
            except BaseException as error:  # A thread would hide it otherwise.
                problems.append(error)

        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)  # Switch threads very often to expose a race.
        try:
            threads = [threading.Thread(target=work, args=(i,)) for i in range(thread_count)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        finally:
            sys.setswitchinterval(old)
        return problems

    def test_one_lock(self):
        cache = LockedLRUCache(8)
        self.assertEqual(self.hammer(cache, keys=20), [])
        self.assertEqual(len(cache), 8)
        self.assertEqual(len({key for key, _ in cache.items()}), 8)

    def test_stripes(self):
        cache = StripedLRUCache(10, 4)
        self.assertEqual(self.hammer(cache, keys=40), [])
        self.assertEqual(len(cache), 10)

    def test_one_thread_matches_the_base_cache(self):
        rng = random.Random(35)
        caches = [LRUCache(4), LockedLRUCache(4), StripedLRUCache(4, 1)]
        for _ in range(500):
            key = rng.randint(0, 8)
            if rng.random() < 0.5:
                self.assertEqual(len({cache.get(key) for cache in caches}), 1)
            else:
                for cache in caches:
                    cache.put(key, key + 100)

    def test_stripes_are_separate_caches(self):
        # Capacity 5 over 3 stripes gives shard sizes 2, 2 and 1.
        rng = random.Random(36)
        cache = StripedLRUCache(5, 3)
        shards = [SlowLRU(2), SlowLRU(2), SlowLRU(1)]
        for _ in range(800):
            key = rng.randint(0, 11)
            if rng.random() < 0.5:
                self.assertEqual(cache.get(key), shards[key % 3].get(key))
            else:
                cache.put(key, key)
                shards[key % 3].put(key, key)
            self.assertEqual(len(cache), sum(len(shard.rows) for shard in shards))

    def test_as_many_stripes_as_slots(self):
        cache = StripedLRUCache(3, 3)
        for key in range(6):
            cache.put(key, key)
        self.assertEqual([cache.get(key) for key in range(6)], [-1, -1, -1, 3, 4, 5])

    def test_bad_stripe_count(self):
        for capacity, stripes in ((4, 0), (4, -1), (4, 5), (0, 1), (-1, 1),
                                  (4, 2.0), (4, "2"), (4, None), (4, True)):
            with self.assertRaises(ValueError):
                StripedLRUCache(capacity, stripes)


# ----------------------------------------------------------------- hit ratio and console
class HitRatioTest(unittest.TestCase):
    def test_empty_log(self):
        self.assertEqual(hit_ratio(LRUCache(2), []), 0.0)

    def test_loop_one_larger_than_the_cache_defeats_lru(self):
        log = [0, 1, 2, 3] * 25
        self.assertEqual(hit_ratio(LRUCache(3), log), 0.0)
        self.assertEqual(hit_ratio(LRUCache(4), log), 0.96)

    def test_scan_hurts_lru_more_than_lfu(self):
        # Two hot keys, with a scan of three one-time keys between the uses.
        log = [0, 1, 0, 1]
        for step in range(50):
            log += [0, 1, 100 + 3 * step, 101 + 3 * step, 102 + 3 * step]
        self.assertEqual(hit_ratio(LRUCache(3), log), 4 / 254)
        self.assertEqual(hit_ratio(LFUCache(3), log), 102 / 254)


class ConsoleTest(unittest.TestCase):
    def test_source_example_as_text(self):
        text = """2 9
        put 1 1
        put 2 2
        get 1
        put 3 3
        get 2
        put 4 4
        get 1
        get 3
        get 4
        """
        self.assertEqual(run_commands(text), "1\n-1\n-1\n3\n4")

    def test_key_and_value_are_not_swapped(self):
        self.assertEqual(run_commands("2 4\nput 1 1\nget 1\nput 2 2\nget 5"), "1\n-1")
        self.assertEqual(run_commands("2 4\nput 3 70\nget 3\nget 70\nput -4 0"), "70\n-1")

    def test_no_get_prints_nothing(self):
        self.assertEqual(run_commands("1 1\nput 5 5\n"), "")
        self.assertEqual(run_commands("1 0"), "")

    def test_bad_input(self):
        for bad in ("", "2", "2 1", "2 0\nget 1", "2 1\nget", "2 1\nput 1", "2 1\npop 1",
                    "-1 0", "2 1\nget \u0663", "2 1\nget 1_0", "2 1\nget 1.0"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                run_commands(bad)


if __name__ == "__main__":
    unittest.main()
