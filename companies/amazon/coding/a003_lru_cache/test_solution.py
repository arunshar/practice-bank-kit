"""Tests for a003. They import only public names from the module solution."""

import random
import statistics
import sys
import threading
import tracemalloc
import unittest
from decimal import Decimal

from solution import (
    MISSING,
    IdleLRUCache,
    LRUCache,
    RecentMedian,
    ThreadSafeLRUCache,
    TTLCache,
    WarmupLRUCache,
)

BAD_COUNTS = (0, -1, 1.5, True, "2", None)
BAD_TTLS = (0, -1, float("nan"), float("inf"), 10**400)


class FakeClock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now


class CountingKey:
    """A key that counts how often two keys are compared."""

    comparisons = 0

    def __init__(self, number):
        self.number = number

    def __hash__(self):
        return hash(self.number)

    def __eq__(self, other):
        CountingKey.comparisons += 1
        return self.number == other.number


class BruteCache:
    """Entries are [key, value, deadline, last_used], most recent first."""

    def __init__(self, capacity, clock=lambda: 0):
        self.capacity = capacity
        self.clock = clock
        self.rows = []

    def drop_expired(self):
        now = self.clock()
        before = len(self.rows)
        self.rows = [r for r in self.rows if r[2] is None or r[2] > now]
        return before - len(self.rows)

    def find(self, key):
        self.drop_expired()
        for row in self.rows:
            if row[0] == key:
                return row
        return None

    def get(self, key):
        row = self.find(key)
        if row is None:
            return -1
        self.rows.remove(row)
        self.rows.insert(0, row)
        row[3] = self.clock()
        return row[1]

    def peek(self, key):
        row = self.find(key)
        return -1 if row is None else row[1]

    def put(self, key, value, ttl=None):
        row = self.find(key)
        if row is not None:
            self.rows.remove(row)
        elif len(self.rows) == self.capacity:
            self.rows.pop()
        now = self.clock()
        self.rows.insert(0, [key, value, None if ttl is None else now + ttl, now])

    def expire(self, key, ttl):
        row = self.find(key)
        if row is None:
            return False
        row[2] = self.clock() + ttl
        return True

    def evict_if_idle(self, ttl):
        now = self.clock()
        gone = [r[0] for r in reversed(self.rows) if now - r[3] >= ttl]
        self.rows = [r for r in self.rows if now - r[3] < ttl]
        return gone

    def keys(self):
        self.drop_expired()
        return [r[0] for r in self.rows]


class LRUCacheTest(unittest.TestCase):
    def test_source_example(self):
        cache = LRUCache(2)
        self.assertIsNone(cache.put(1, 1))
        self.assertEqual(cache.keys_by_recency(), [1])
        cache.put(2, 2)
        self.assertEqual(cache.keys_by_recency(), [2, 1])
        self.assertEqual(cache.get(1), 1)
        self.assertEqual(cache.keys_by_recency(), [1, 2])
        cache.put(3, 3)
        self.assertEqual(cache.keys_by_recency(), [3, 1])
        self.assertEqual(cache.get(2), -1)
        self.assertEqual((cache.get(1), cache.get(3)), (1, 3))

    def test_missing_value(self):
        self.assertEqual(MISSING, -1)
        self.assertEqual(LRUCache(1).get("x"), -1)
        self.assertEqual(LRUCache(1).peek("x"), -1)

    def test_capacity_one(self):
        cache = LRUCache(1)
        cache.put(1, 10)
        cache.put(1, 11)
        self.assertEqual(cache.get(1), 11)
        cache.put(2, 20)
        self.assertEqual(cache.get(1), -1)
        self.assertEqual(cache.get(2), 20)
        self.assertEqual(len(cache), 1)

    def test_update_refreshes_recency_and_does_not_evict(self):
        cache = LRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        cache.put(1, 100)
        self.assertEqual(cache.keys_by_recency(), [1, 2])
        cache.put(3, 3)
        self.assertEqual(cache.keys_by_recency(), [3, 1])
        self.assertEqual(cache.get(1), 100)

    def test_repeated_put_keeps_one_entry(self):
        cache = LRUCache(3)
        cache.put("other", 0)
        for value in range(50):
            cache.put("same", value)
        self.assertEqual(cache.keys_by_recency(), ["same", "other"])
        self.assertEqual(cache.get("same"), 49)

    def test_missed_get_changes_nothing(self):
        cache = LRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        cache.get(9)
        self.assertEqual(cache.keys_by_recency(), [2, 1])

    def test_peek_and_contains_are_not_uses(self):
        cache = LRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        self.assertEqual(cache.peek(1), 1)
        self.assertIn(1, cache)
        self.assertNotIn(3, cache)
        cache.put(3, 3)
        self.assertNotIn(1, cache)
        self.assertEqual(cache.keys_by_recency(), [3, 2])

    def test_falsy_and_negative_keys_and_values(self):
        cache = LRUCache(4)
        for key, value in ((0, 0), ("", None), (-1, ""), ((), [])):
            cache.put(key, value)
            self.assertEqual(cache.get(key), value)
        self.assertEqual(len(cache), 4)

    def test_stored_minus_one_is_told_apart_by_contains(self):
        cache = LRUCache(1)
        cache.put(5, -1)
        self.assertEqual(cache.get(5), -1)
        self.assertIn(5, cache)

    def test_unhashable_key_leaves_a_full_cache_alone(self):
        cache = LRUCache(1)
        cache.put(1, 1)
        with self.assertRaises(TypeError):
            cache.put([], 2)
        self.assertEqual(cache.keys_by_recency(), [1])

    def test_bad_capacity(self):
        for kind in (LRUCache, WarmupLRUCache, IdleLRUCache, TTLCache,
                     ThreadSafeLRUCache):
            for bad in BAD_COUNTS:
                with self.subTest(kind=kind.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        kind(bad)

    def test_work_per_call_does_not_grow_with_the_cache(self):
        cache = LRUCache(500)
        rng = random.Random(3)
        CountingKey.comparisons = 0
        for step in range(3000):
            cache.put(CountingKey(rng.randrange(700)), step)
            cache.get(CountingKey(rng.randrange(700)))
        self.assertLess(CountingKey.comparisons, 10 * 6000)

    def test_random_against_brute_force(self):
        rng = random.Random(146)
        for _ in range(200):
            capacity = rng.randint(1, 6)
            cache, warmup = LRUCache(capacity), WarmupLRUCache(capacity)
            brute = BruteCache(capacity)
            for step in range(80):
                key = rng.randrange(8)
                action = rng.choice(("get", "put", "peek"))
                if action == "get":
                    expected = brute.get(key)
                    self.assertEqual(cache.get(key), expected)
                    self.assertEqual(warmup.get(key), expected)
                elif action == "put":
                    for each in (cache, warmup, brute):
                        each.put(key, step)
                else:
                    self.assertEqual(cache.peek(key), brute.peek(key))
                self.assertEqual(cache.keys_by_recency(), brute.keys())
                self.assertEqual(len(cache), len(brute.rows))


class WarmupTest(unittest.TestCase):
    def test_source_example(self):
        cache = WarmupLRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        self.assertEqual(cache.get(1), 1)
        cache.put(3, 3)
        self.assertEqual([cache.get(k) for k in (2, 1, 3)], [-1, 1, 3])


class IdleTest(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_exact_boundary_and_order(self):
        cache = IdleLRUCache(5, self.clock)
        for now, key in ((0, "a"), (1, "b"), (2, "c")):
            self.clock.now = now
            cache.put(key, now)
        self.clock.now = 11
        self.assertEqual(cache.evict_if_idle(10), ["a", "b"])
        self.assertEqual(cache.keys_by_recency(), ["c"])
        self.assertEqual(cache.evict_if_idle(10), [])

    def test_get_and_update_refresh_but_peek_does_not(self):
        cache = IdleLRUCache(5, self.clock)
        for key in "abc":
            cache.put(key, key)
        self.clock.now = 5
        cache.get("a")
        cache.put("b", "new")
        cache.peek("c")
        self.clock.now = 10
        self.assertEqual(cache.evict_if_idle(10), ["c"])
        self.assertEqual(cache.keys_by_recency(), ["b", "a"])

    def test_empty_and_bad_ttl(self):
        cache = IdleLRUCache(1, self.clock)
        self.assertEqual(cache.evict_if_idle(1), [])
        for bad in BAD_TTLS:
            with self.assertRaises(ValueError):
                cache.evict_if_idle(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(9)
        for _ in range(150):
            self.clock.now = 0
            capacity = rng.randint(1, 5)
            cache = IdleLRUCache(capacity, self.clock)
            brute = BruteCache(capacity, self.clock)
            for step in range(60):
                self.clock.now += rng.randint(0, 2)
                key = rng.randrange(7)
                action = rng.randrange(3)
                if action == 0:
                    self.assertEqual(cache.get(key), brute.get(key))
                elif action == 1:
                    cache.put(key, step)
                    brute.put(key, step)
                else:
                    ttl = rng.randint(1, 8)
                    self.assertEqual(
                        cache.evict_if_idle(ttl), brute.evict_if_idle(ttl))
                self.assertEqual(cache.keys_by_recency(), brute.keys())


class TTLTest(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_expiry_boundary(self):
        for read in ("get", "peek"):
            self.clock.now = 0
            cache = TTLCache(2, self.clock)
            cache.put("a", 1, ttl=10)
            self.clock.now = 9
            self.assertEqual(getattr(cache, read)("a"), 1)
            self.clock.now = 10
            self.assertEqual(getattr(cache, read)("a"), -1)

    def test_no_ttl_lives_on(self):
        cache = TTLCache(1, self.clock)
        cache.put("a", 1)
        self.clock.now = 10**9
        self.assertEqual(cache.get("a"), 1)

    def test_get_does_not_extend_life(self):
        cache = TTLCache(1, self.clock)
        cache.put("a", 1, ttl=10)
        self.clock.now = 9
        cache.get("a")
        self.clock.now = 10
        self.assertEqual(len(cache), 0)

    def test_expired_entry_leaves_before_a_live_one(self):
        cache = TTLCache(2, self.clock)
        cache.put("live", 1)
        cache.put("dead", 2, ttl=5)  # Newer, but expired at time 5.
        self.clock.now = 5
        cache.put("new", 3)
        self.assertEqual(cache.keys_by_recency(), ["new", "live"])

    def test_capacity_evicts_a_live_entry_when_nothing_has_expired(self):
        cache = TTLCache(2, self.clock)
        cache.put("a", 1, ttl=100)
        cache.put("b", 2, ttl=5)
        self.clock.now = 4
        cache.put("c", 3)
        self.assertEqual(cache.keys_by_recency(), ["c", "b"])

    def test_replacing_a_value_replaces_its_deadline(self):
        cache = TTLCache(3, self.clock)
        cache.put("longer", 1, ttl=5)
        cache.put("longer", 2, ttl=50)
        cache.put("forever", 1, ttl=5)
        cache.put("forever", 2)
        cache.put("shorter", 1, ttl=50)
        cache.put("shorter", 2, ttl=5)
        self.clock.now = 6
        self.assertEqual(cache.purge_expired(), 1)
        self.assertEqual(cache.keys_by_recency(), ["forever", "longer"])

    def test_old_deadline_does_not_hit_a_key_that_came_back(self):
        cache = TTLCache(1, self.clock)
        cache.put("a", 1, ttl=5)
        cache.put("b", 2)
        cache.put("a", 3, ttl=50)
        self.clock.now = 6
        self.assertEqual(cache.purge_expired(), 0)
        self.assertEqual(cache.get("a"), 3)

    def test_expire(self):
        cache = TTLCache(2, self.clock)
        cache.put("a", 1)
        cache.put("b", 2)
        self.assertTrue(cache.expire("a", 3))
        self.assertFalse(cache.expire("x", 3))
        self.assertEqual(cache.keys_by_recency(), ["b", "a"])
        self.clock.now = 3
        self.assertFalse(cache.expire("a", 3))
        self.assertEqual(cache.keys_by_recency(), ["b"])

    def test_purge_counts_ties_once(self):
        cache = TTLCache(4, self.clock)
        for key in range(4):
            cache.put(key, key, ttl=5 if key < 3 else 6)
        self.clock.now = 5
        self.assertEqual(cache.purge_expired(), 3)
        self.assertEqual(cache.purge_expired(), 0)
        self.assertEqual(cache.keys_by_recency(), [3])

    def test_bad_ttl_changes_nothing(self):
        cache = TTLCache(1, self.clock)
        cache.put("a", 1)
        for bad in BAD_TTLS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    cache.put("b", 2, ttl=bad)
                with self.assertRaises(ValueError):
                    cache.expire("a", bad)
        self.assertEqual(cache.get("a"), 1)

    def test_failed_deadline_sum_changes_nothing(self):
        clock = lambda: 1.5  # A float clock cannot be added to a Decimal.
        cache = TTLCache(1, clock)
        cache.put("a", 1)
        for key in ("a", "b"):
            with self.assertRaises(TypeError):
                cache.put(key, 2, ttl=Decimal(5))
        self.assertEqual(cache.keys_by_recency(), ["a"])
        self.assertEqual(cache.get("a"), 1)

    def test_memory_stays_bounded_when_one_key_is_rewritten(self):
        cache = TTLCache(2, self.clock)
        tracemalloc.start()
        try:
            for value in range(20000):
                cache.put("a", value, ttl=1000)
            used, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(used, 200_000)
        self.assertEqual(cache.get("a"), 19999)

    def test_random_against_brute_force(self):
        rng = random.Random(77)
        for _ in range(250):
            self.clock.now = 0
            capacity = rng.randint(1, 6)
            cache = TTLCache(capacity, self.clock)
            brute = BruteCache(capacity, self.clock)
            for step in range(120):
                self.clock.now += rng.choice((0, 0, 1, 2))
                key = rng.randrange(9)
                action = rng.randrange(6)
                if action == 0:
                    self.assertEqual(cache.get(key), brute.get(key))
                elif action == 1:
                    self.assertEqual(cache.peek(key), brute.peek(key))
                elif action == 2:
                    ttl = rng.randint(1, 9)
                    self.assertEqual(
                        cache.expire(key, ttl), brute.expire(key, ttl))
                else:
                    ttl = rng.choice((None, 1, 3, 9))
                    cache.put(key, step, ttl)
                    brute.put(key, step, ttl)
                # Checking the order purges, so do it only now and then.
                if rng.random() < 0.2:
                    self.assertEqual(cache.keys_by_recency(), brute.keys())
                    self.assertEqual(len(cache), len(brute.rows))


class ThreadSafeTest(unittest.TestCase):
    def test_single_thread_contract(self):
        cache = ThreadSafeLRUCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        self.assertEqual(cache.get(1), 1)
        self.assertEqual(cache.peek(2), 2)
        cache.put(3, 3)
        self.assertEqual(cache.get(2), -1)
        self.assertEqual(cache.keys_by_recency(), [3, 1])

    def test_many_threads(self):
        cache = ThreadSafeLRUCache(4)
        problems = []
        start = threading.Barrier(8)

        def work(seed):
            rng = random.Random(seed)
            try:
                start.wait()
                for _ in range(3000):
                    key = rng.randrange(8)
                    if rng.random() < 0.5:
                        cache.put(key, key * 10)
                    elif cache.get(key) not in (-1, key * 10):
                        problems.append(f"wrong value for {key}")
            except Exception as error:  # Report it in the main thread.
                problems.append(repr(error))

        old_interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            threads = [threading.Thread(target=work, args=(seed,), daemon=True)
                       for seed in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=8)
        finally:
            sys.setswitchinterval(old_interval)
        self.assertFalse(any(thread.is_alive() for thread in threads))
        self.assertEqual(problems, [])
        keys = cache.keys_by_recency()
        self.assertEqual(len(keys), 4)
        self.assertEqual(len(set(keys)), 4)
        self.assertEqual(len(cache), 4)


class RecentMedianTest(unittest.TestCase):
    def test_oldest_comment_leaves(self):
        tracker = RecentMedian(3)
        seen = []
        for score in (5, 1, 9, 2, 2):
            tracker.add(score)
            seen.append(tracker.median())
        self.assertEqual(seen, [5, 3, 5, 2, 2])

    def test_mean_of_two_huge_scores_does_not_overflow(self):
        for score in (1.7e308, -1.7e308):
            tracker = RecentMedian(2)
            tracker.add(score)
            tracker.add(score)
            self.assertEqual(tracker.median(), score)

    def test_n_of_one_and_bad_input(self):
        tracker = RecentMedian(1)
        with self.assertRaises(ValueError):
            tracker.median()
        for score in (4, -7):
            tracker.add(score)
            self.assertEqual(tracker.median(), score)
        for bad in (float("nan"), float("inf"), 10**400):
            with self.assertRaises(ValueError):
                tracker.add(bad)
        self.assertEqual(tracker.median(), -7)
        for bad in BAD_COUNTS:
            with self.assertRaises(ValueError):
                RecentMedian(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for n in range(1, 12):
            tracker, scores = RecentMedian(n), []
            for _ in range(150):
                scores.append(rng.randint(-6, 6))
                tracker.add(scores[-1])
                self.assertEqual(
                    tracker.median(), statistics.median(scores[-n:]))


if __name__ == "__main__":
    unittest.main()
