"""Tests for s001. Every test imports only from the module named solution."""
import random
import sys
import threading
import time
import tracemalloc
import unittest

from solution import (ClusterCache, LFUCache, LockedLRUCache, LRUCache, StripedLRUCache,
                      SweptTTLCache, TTLCache)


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


class SlowKey(int):
    """An integer key that pauses in each lookup, so that other threads get a turn."""

    def __hash__(self):
        time.sleep(0.001)
        return int.__hash__(self)


class FakeClock:
    """A clock that moves only when a test tells it to."""

    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now


# ---------------------------------------------------------------------------- base problem
class LRUCacheTest(unittest.TestCase):
    def test_trace_from_the_question(self):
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

    def test_eviction_continues_after_deleting_both_ends(self):
        cache = LRUCache(3)
        for key in (1, 2, 3):
            cache.put(key, key)
        self.assertTrue(cache.delete(1))
        self.assertTrue(cache.delete(3))
        for key in (4, 5, 6):
            cache.put(key, key)
        self.assertEqual(cache.items(), [(4, 4), (5, 5), (6, 6)])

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
        for cache in (LRUCache(0), LFUCache(0), TTLCache(0, 5), LockedLRUCache(0)):
            cache.put(1, 1)
            self.assertEqual(cache.get(1), -1)
            self.assertEqual(len(cache), 0)

    def test_bad_capacity(self):
        for bad in (-1, -3000, 2.5, "2", None, True):
            for build in (LRUCache, LFUCache, LockedLRUCache,
                          lambda c: TTLCache(c, 5), lambda c: ClusterCache(["a"], c)):
                with self.assertRaises(ValueError):
                    build(bad)

    def test_delete(self):
        cache = LRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        self.assertIs(cache.delete(1), True)
        self.assertIs(cache.delete(1), False)
        self.assertEqual(cache.get(1), -1)
        cache.put(3, 3)  # The free slot is used, so key 2 stays.
        self.assertEqual(cache.items(), [(2, 2), (3, 3)])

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

    def test_many_calls_on_a_large_cache(self):
        cache = LRUCache(3000)
        for key in range(200_000):
            cache.put(key % 10_001, key)
        # The last 3000 calls use 3000 different keys, so exactly those keys remain.
        expected = [(key % 10_001, key) for key in range(197_000, 200_000)]
        self.assertEqual(cache.items(), expected)


# ---------------------------------------------------------------------------------- expiry
class ExpiryTest(unittest.TestCase):
    def test_boundary_is_dead_at_the_exact_expiry_time(self):
        clock = FakeClock(100)
        cache = TTLCache(2, 10, clock)
        cache.put(1, 1)
        clock.now = 109
        self.assertEqual(cache.get(1), 1)
        clock.now = 110
        self.assertEqual(cache.get(1), -1)
        self.assertEqual(len(cache), 0)

    def test_get_does_not_extend_life_but_put_does(self):
        clock = FakeClock()
        cache = TTLCache(2, 10, clock)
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

    def test_full_cache_of_live_entries_evicts_by_recency(self):
        cache = TTLCache(2, 10, FakeClock())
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

    def test_write_to_an_expired_key_in_a_full_cache_evicts_nobody(self):
        clock = FakeClock()
        cache = TTLCache(2, 100, clock)
        cache.put(1, 1, ttl=5)
        cache.put(2, 2)
        clock.now = 5
        cache.put(1, 9)  # Key 1 is dead but still held.
        self.assertEqual(cache.items(), [(2, 2), (1, 9)])
        clock.now = 104
        self.assertEqual(cache.items(), [(1, 9)])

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
                TTLCache(1, 5).put(1, 1, ttl=bad)

    def test_clock_that_steps_back_does_not_revive_or_reorder(self):
        clock = FakeClock(50)
        cache = TTLCache(3, 10, clock)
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
        clock = FakeClock()
        cache = TTLCache(3, 5, clock)
        for key in range(3):
            cache.put(key, key)
        clock.now = 5
        for key in range(10, 13):
            cache.put(key, key)
        self.assertEqual(cache.items(), [(10, 10), (11, 11), (12, 12)])

    def test_same_key_written_twice_at_one_instant(self):
        # Both writes give the same expiry time, so the entry must be dropped only once.
        clock = FakeClock()
        cache = TTLCache(2, 5, clock)
        cache.put(1, 1)
        cache.put(1, 2)
        clock.now = 5
        self.assertEqual(len(cache), 0)
        cache.put(1, 3)
        self.assertEqual(cache.items(), [(1, 3)])


    def test_sweep_removes_the_dead_and_counts_them(self):
        clock = FakeClock()
        cache = TTLCache(5, 10, clock)
        cache.put(1, 1, ttl=3)
        cache.put(2, 2, ttl=4)
        cache.put(3, 3)
        clock.now = 4
        self.assertEqual(cache.stored(), 3)  # Nobody touched the dead entries yet.
        self.assertEqual(cache.sweep(), 2)
        self.assertEqual(cache.stored(), 1)
        self.assertEqual(cache.sweep(), 0)
        self.assertEqual(cache.items(), [(3, 3)])


class SweeperThreadTest(unittest.TestCase):
    def wait_until(self, condition):
        deadline = time.monotonic() + 5
        while not condition() and time.monotonic() < deadline:
            time.sleep(0.002)
        self.assertTrue(condition())

    def test_dead_entries_leave_without_any_call(self):
        clock = FakeClock()
        with SweptTTLCache(4, 10, 0.005, clock) as cache:
            cache.put(1, 1)
            cache.put(2, 2, ttl=20)
            time.sleep(0.03)
            self.assertEqual(cache.stored(), 2)  # A sweep leaves live entries alone.
            clock.now = 10
            self.wait_until(lambda: cache.stored() == 1)
            self.assertEqual(cache.get(1), -1)
            self.assertEqual(cache.get(2), 2)

    def test_close_stops_the_sweeps_and_reads_stay_correct(self):
        clock = FakeClock()
        before = threading.active_count()
        cache = SweptTTLCache(4, 10, 0.005, clock)
        cache.put(1, 1)
        cache.close()
        cache.close()
        self.assertEqual(threading.active_count(), before)
        clock.now = 10
        time.sleep(0.03)
        self.assertEqual(cache.stored(), 1)
        self.assertEqual(cache.get(1), -1)
        self.assertEqual(cache.stored(), 0)

    def test_close_does_not_wait_for_a_long_interval(self):
        start = time.perf_counter()
        SweptTTLCache(4, 10, 3600).close()
        self.assertLess(time.perf_counter() - start, 2)

    def test_bad_interval(self):
        for bad in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                SweptTTLCache(4, 10, bad)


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

    def test_lowest_count_can_be_far_above_one(self):
        cache = LFUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        for _ in range(4):
            cache.get(1)
        for _ in range(3):
            cache.get(2)
        cache.put(3, 3)  # Counts are 5 and 4, so key 2 leaves.
        self.assertEqual([cache.use_count(key) for key in (1, 2, 3)], [5, 0, 1])
        cache.put(4, 4)  # The new key 3 has the lowest count now.
        self.assertEqual([cache.use_count(key) for key in (1, 3, 4)], [5, 0, 1])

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

    def test_put_if_absent_with_one_thread(self):
        cache = LockedLRUCache(2)
        self.assertEqual(cache.put_if_absent(1, 0), 0)
        self.assertEqual(cache.put_if_absent(1, 9), 0)  # A stored 0 is not a miss.
        cache.put(2, 2)
        self.assertEqual(cache.put_if_absent(1, 9), 0)  # This is a use of key 1.
        cache.put(3, 3)
        self.assertEqual(cache.items(), [(1, 0), (3, 3)])
        self.assertEqual(LockedLRUCache(0).put_if_absent(1, 5), 5)

    def test_put_if_absent_has_one_winner(self):
        thread_count, rounds = 5, 12
        cache = LockedLRUCache(rounds)
        gate = threading.Barrier(thread_count)
        seen = [[] for _ in range(thread_count)]

        def work(me):
            for key in range(rounds):
                gate.wait(timeout=5)
                seen[me].append(cache.put_if_absent(SlowKey(key), me))

        threads = [threading.Thread(target=work, args=(i,)) for i in range(thread_count)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        for row in seen:
            self.assertEqual(row, [value for _, value in cache.items()])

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


# -------------------------------------------------------------------------------- cluster
class ClusterTest(unittest.TestCase):
    KEYS = range(-500, 3500)

    def owners(self, cluster):
        return {key: cluster.owner(key) for key in self.KEYS}

    def test_owner_depends_only_on_the_set_of_names(self):
        first = ClusterCache(["a", "b", "c"], 10)
        second = ClusterCache(["c", "a"], 10)
        second.add_server("b")
        self.assertEqual(self.owners(first), self.owners(second))
        self.assertEqual(set(self.owners(first).values()), {"a", "b", "c"})

    def test_join_moves_keys_only_to_the_new_server(self):
        cluster = ClusterCache(["a", "b", "c"], 10)
        before = self.owners(cluster)
        cluster.add_server("d")
        after = self.owners(cluster)
        moved = [key for key in self.KEYS if before[key] != after[key]]
        self.assertEqual({after[key] for key in moved}, {"d"})
        # The expected share is one quarter. A modulo rule would move about three quarters.
        self.assertLess(len(moved) / len(self.KEYS), 0.4)
        self.assertGreater(len(moved) / len(self.KEYS), 0.1)

    def test_leave_moves_only_the_keys_of_that_server(self):
        cluster = ClusterCache(["a", "b", "c", "d"], 10)
        before = self.owners(cluster)
        cluster.remove_server("b")
        after = self.owners(cluster)
        for key in self.KEYS:
            if before[key] != "b":
                self.assertEqual(after[key], before[key])
            self.assertNotEqual(after[key], "b")

    def test_load_is_roughly_even(self):
        owners = list(self.owners(ClusterCache(["a", "b", "c", "d"], 10)).values())
        for name in "abcd":
            self.assertGreater(owners.count(name) / len(owners), 0.10)
            self.assertLess(owners.count(name) / len(owners), 0.45)

    def test_old_value_does_not_come_back(self):
        cluster = ClusterCache(["a"], 1000)
        for key in range(200):
            cluster.put(key, 1)
        cluster.add_server("b")
        moved = [key for key in range(200) if cluster.owner(key) == "b"]
        self.assertTrue(moved)
        for key in range(200):
            self.assertEqual(cluster.get(key), -1 if key in moved else 1)
            cluster.put(key, 2)
        cluster.remove_server("b")
        for key in range(200):
            self.assertEqual(cluster.get(key), -1 if key in moved else 2)

    def test_random_against_one_slow_cache_for_each_server(self):
        rng = random.Random(37)
        for _ in range(15):
            cluster = ClusterCache(["a", "b"], 3)
            model = {"a": SlowLRU(3), "b": SlowLRU(3)}
            for _ in range(200):
                roll, key = rng.random(), rng.randint(0, 20)
                if roll < 0.45:
                    self.assertEqual(cluster.get(key), model[cluster.owner(key)].get(key))
                elif roll < 0.95:
                    value = rng.randint(0, 99)
                    model[cluster.owner(key)].put(key, value)
                    cluster.put(key, value)
                else:
                    name = rng.choice("abcd")
                    if name not in model:
                        cluster.add_server(name)
                        model[name] = SlowLRU(3)
                        for holder, slow in model.items():
                            slow.rows = [r for r in slow.rows if cluster.owner(r[0]) == holder]
                    elif len(model) > 1:
                        cluster.remove_server(name)
                        del model[name]
                self.assertEqual(cluster.sizes(),
                                 {name: len(slow.rows) for name, slow in model.items()})

    def test_bad_arguments(self):
        for servers in ([], [""], ["a", "a"], [None], [3]):
            with self.assertRaises(ValueError):
                ClusterCache(servers, 5)
        cluster = ClusterCache(["a"], 5)
        for call, name in ((cluster.add_server, "a"), (cluster.remove_server, "a"),
                           (cluster.remove_server, "z")):
            with self.assertRaises(ValueError):
                call(name)
        self.assertEqual(cluster.sizes(), {"a": 0})  # The refused calls changed nothing.


if __name__ == "__main__":
    unittest.main()
