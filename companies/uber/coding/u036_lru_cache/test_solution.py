"""Tests for u036. Run with: practicebank test u036 --target solution"""

import random
import time
import tracemalloc
import unittest

from solution import (
    MISSING,
    ExpiringLRUCache,
    LRUCache,
    ShortLRUCache,
    WeightedLRUCache,
)

BASE_CLASSES = (LRUCache, ShortLRUCache)
BAD_COUNTS = (0, -1, 1.5, "2", None, True)
BAD_LABELS = (-1, 1.5, "2", None, True)


class ListModel:
    """Brute force for all versions: rows of [key, value, weight, expires_at]."""

    def __init__(self, budget):
        self.budget = budget
        self.rows = []

    def expire(self, now):
        self.rows = [row for row in self.rows if row[3] > now]

    def get(self, key):
        for i, row in enumerate(self.rows):
            if row[0] == key:
                self.rows.append(self.rows.pop(i))
                return row[1]
        return -1

    def put(self, key, value, weight=1, expires_at=float("inf")):
        self.rows = [row for row in self.rows if row[0] != key]
        if weight > self.budget:
            return False
        while sum(row[2] for row in self.rows) + weight > self.budget:
            self.rows.pop(0)
        self.rows.append([key, value, weight, expires_at])
        return True

    def keys(self):
        return [row[0] for row in self.rows]


class BaseCacheTests(unittest.TestCase):
    def test_missing_constant(self):
        self.assertEqual(MISSING, -1)

    def test_source_example(self):
        steps = [
            ("put", (1, 1), None, [1]),
            ("put", (2, 2), None, [1, 2]),
            ("get", (1,), 1, [2, 1]),
            ("put", (3, 3), None, [1, 3]),
            ("get", (2,), -1, [1, 3]),
            ("put", (4, 4), None, [3, 4]),
            ("get", (1,), -1, [3, 4]),
            ("get", (3,), 3, [4, 3]),
            ("get", (4,), 4, [3, 4]),
        ]
        for cls in BASE_CLASSES:
            cache = cls(2)
            for number, (name, args, result, keys) in enumerate(steps, 1):
                with self.subTest(cls=cls.__name__, step=number):
                    self.assertEqual(getattr(cache, name)(*args), result)
                    self.assertEqual(cache.keys_oldest_first(), keys)

    def test_largest_source_limits(self):
        # Capacity 10**5, keys and values up to 10**5, and 2 * 10**5 calls.
        size = 100_000
        for cls in BASE_CLASSES:
            with self.subTest(cls=cls.__name__):
                cache = cls(size)
                for key in range(size):
                    cache.put(key, size - key)
                for key in range(size - 1, 1, -1):
                    self.assertEqual(cache.get(key), size - key)
                cache.put(size, size)
                self.assertEqual(cache.get(0), -1)
                self.assertEqual(cache.keys_oldest_first()[:2], [1, size - 1])

    def test_example_update_a_stored_key(self):
        steps = [
            ("put", (5, 50), None, [5]),
            ("put", (6, 60), None, [5, 6]),
            ("get", (5,), 50, [6, 5]),
            ("put", (7, 70), None, [5, 7]),
            ("get", (6,), -1, [5, 7]),
            ("put", (5, 55), None, [7, 5]),
            ("put", (8, 80), None, [5, 8]),
            ("get", (7,), -1, [5, 8]),
            ("get", (5,), 55, [8, 5]),
        ]
        for cls in BASE_CLASSES:
            cache = cls(2)
            for number, (name, args, result, keys) in enumerate(steps, 1):
                with self.subTest(cls=cls.__name__, step=number):
                    self.assertEqual(getattr(cache, name)(*args), result)
                    self.assertEqual(cache.keys_oldest_first(), keys)

    def test_example_capacity_one(self):
        for cls in BASE_CLASSES:
            with self.subTest(cls=cls.__name__):
                cache = cls(1)
                cache.put(1, 10)
                cache.put(2, 20)
                self.assertEqual(cache.get(1), -1)
                self.assertEqual(cache.get(2), 20)

    def test_empty_cache(self):
        for cls in BASE_CLASSES:
            with self.subTest(cls=cls.__name__):
                cache = cls(3)
                self.assertEqual(cache.get(0), -1)
                self.assertEqual(cache.keys_oldest_first(), [])

    def test_update_when_full_evicts_nothing(self):
        for cls in BASE_CLASSES:
            with self.subTest(cls=cls.__name__):
                cache = cls(2)
                cache.put(1, 10)
                cache.put(2, 20)
                cache.put(1, 10)  # The same value again still counts as a use.
                self.assertEqual(cache.keys_oldest_first(), [2, 1])

    def test_miss_changes_nothing(self):
        for cls in BASE_CLASSES:
            with self.subTest(cls=cls.__name__):
                cache = cls(2)
                cache.put(1, 10)
                cache.put(2, 20)
                self.assertEqual(cache.get(9), -1)
                self.assertEqual(cache.keys_oldest_first(), [1, 2])

    def test_zero_key_and_value(self):
        for cls in BASE_CLASSES:
            with self.subTest(cls=cls.__name__):
                cache = cls(1)
                cache.put(0, 0)
                self.assertEqual(cache.get(0), 0)

    def test_evicted_key_can_return(self):
        for cls in BASE_CLASSES:
            with self.subTest(cls=cls.__name__):
                cache = cls(1)
                cache.put(1, 10)
                cache.put(2, 20)
                cache.put(1, 11)
                self.assertEqual(cache.get(1), 11)
                self.assertEqual(cache.keys_oldest_first(), [1])

    def test_bad_input(self):
        for cls in BASE_CLASSES:
            for bad in BAD_COUNTS:
                with self.subTest(cls=cls.__name__, capacity=bad):
                    self.assertRaises(ValueError, cls, bad)
            cache = cls(2)
            cache.put(1, 10)
            cache.put(2, 20)
            for bad in BAD_LABELS:
                with self.subTest(cls=cls.__name__, label=bad):
                    self.assertRaises(ValueError, cache.get, bad)
                    self.assertRaises(ValueError, cache.put, bad, 1)
                    self.assertRaises(ValueError, cache.put, 1, bad)
                    self.assertEqual(cache.keys_oldest_first(), [1, 2])

    def test_random_against_brute_force(self):
        rng = random.Random(47)
        for cls in BASE_CLASSES:
            for _ in range(150):
                capacity = rng.randint(1, 6)
                cache, model = cls(capacity), ListModel(capacity)
                for _ in range(80):
                    key = rng.randint(0, 8)
                    if rng.random() < 0.5:
                        self.assertEqual(cache.get(key), model.get(key))
                    else:
                        value = rng.randint(0, 99)
                        self.assertIsNone(cache.put(key, value))
                        model.put(key, value)
                    self.assertEqual(cache.keys_oldest_first(), model.keys())

    def test_many_calls_on_a_large_cache(self):
        # A linear scan on each call would need far longer than this limit.
        size = 50_000
        for cls in BASE_CLASSES:
            with self.subTest(cls=cls.__name__):
                start = time.perf_counter()
                cache = cls(size)
                for key in range(size):
                    cache.put(key, key)
                for key in range(size - 1, -1, -1):
                    self.assertEqual(cache.get(key), key)
                for key in range(size, 2 * size):
                    cache.put(key, key)
                self.assertEqual(cache.get(0), -1)
                self.assertLess(time.perf_counter() - start, 4.0)


class WeightedCacheTests(unittest.TestCase):
    def test_exact_budget_fits(self):
        cache = WeightedLRUCache(10)
        self.assertTrue(cache.put(1, 10, 4))
        self.assertTrue(cache.put(2, 20, 6))
        self.assertEqual(cache.keys_oldest_first(), [1, 2])

    def test_one_put_can_evict_several(self):
        cache = WeightedLRUCache(10)
        cache.put(1, 10, 3)
        cache.put(2, 20, 3)
        cache.put(3, 30, 4)
        self.assertEqual(cache.get(1), 10)
        self.assertTrue(cache.put(4, 40, 7))
        self.assertEqual(cache.keys_oldest_first(), [1, 4])

    def test_entry_as_large_as_budget(self):
        cache = WeightedLRUCache(5)
        cache.put(1, 10, 2)
        self.assertTrue(cache.put(2, 20, 5))
        self.assertEqual(cache.keys_oldest_first(), [2])

    def test_entry_over_budget(self):
        cache = WeightedLRUCache(5)
        cache.put(1, 10, 2)
        cache.put(2, 20, 2)
        self.assertFalse(cache.put(3, 30, 6))
        self.assertEqual(cache.keys_oldest_first(), [1, 2])
        self.assertFalse(cache.put(1, 11, 6))
        self.assertEqual(cache.get(1), -1)
        self.assertEqual(cache.keys_oldest_first(), [2])

    def test_update_releases_old_weight_first(self):
        cache = WeightedLRUCache(10)
        cache.put(1, 10, 4)
        cache.put(2, 20, 6)
        self.assertTrue(cache.put(2, 21, 5))
        self.assertEqual(cache.keys_oldest_first(), [1, 2])
        self.assertTrue(cache.put(3, 30, 1))
        self.assertEqual(cache.keys_oldest_first(), [1, 2, 3])

    def test_bad_input(self):
        for bad in BAD_COUNTS:
            with self.subTest(count=bad):
                self.assertRaises(ValueError, WeightedLRUCache, bad)
                cache = WeightedLRUCache(3)
                cache.put(1, 10, 1)
                self.assertRaises(ValueError, cache.put, 1, 11, bad)
                self.assertEqual(cache.get(1), 10)
        cache = WeightedLRUCache(3)
        for bad in BAD_LABELS:
            with self.subTest(label=bad):
                self.assertRaises(ValueError, cache.get, bad)
                self.assertRaises(ValueError, cache.put, bad, 1, 1)
                self.assertRaises(ValueError, cache.put, 1, bad, 1)

    def test_random_against_brute_force(self):
        rng = random.Random(470)
        for _ in range(200):
            budget = rng.randint(1, 12)
            cache, model = WeightedLRUCache(budget), ListModel(budget)
            for _ in range(80):
                key = rng.randint(0, 7)
                if rng.random() < 0.4:
                    self.assertEqual(cache.get(key), model.get(key))
                else:
                    value, weight = rng.randint(0, 99), rng.randint(1, 7)
                    self.assertIs(
                        cache.put(key, value, weight), model.put(key, value, weight)
                    )
                self.assertEqual(cache.keys_oldest_first(), model.keys())


class ExpiringCacheTests(unittest.TestCase):
    def test_boundary_of_lifetime(self):
        cache = ExpiringLRUCache(2)
        cache.put(1, 10, 100, 5)
        self.assertEqual(cache.get(1, 100), 10)
        self.assertEqual(cache.get(1, 104), 10)
        self.assertEqual(cache.get(1, 105), -1)
        self.assertEqual(cache.keys_oldest_first(), [])

    def test_expired_entry_gives_up_its_room(self):
        cache = ExpiringLRUCache(2)
        cache.put(1, 10, 0, 100)
        cache.put(2, 20, 0, 5)
        # Key 1 has the oldest use, but key 2 expires at time 5.
        cache.put(3, 30, 5, 100)
        self.assertEqual(cache.keys_oldest_first(), [1, 3])

    def test_live_entries_follow_order_of_use(self):
        cache = ExpiringLRUCache(2)
        cache.put(1, 10, 0, 100)
        cache.put(2, 20, 0, 5)
        cache.put(3, 30, 4, 100)
        self.assertEqual(cache.keys_oldest_first(), [2, 3])

    def test_put_renews_and_get_does_not(self):
        cache = ExpiringLRUCache(2)
        cache.put(1, 10, 0, 5)
        cache.put(2, 20, 0, 5)
        cache.put(1, 11, 3, 5)
        self.assertEqual(cache.get(2, 4), 20)
        self.assertEqual(cache.get(2, 5), -1)
        self.assertEqual(cache.get(1, 7), 11)
        self.assertEqual(cache.get(1, 8), -1)

    def test_put_can_shorten_the_lifetime(self):
        cache = ExpiringLRUCache(1)
        cache.put(1, 10, 0, 100)
        cache.put(1, 11, 1, 2)
        self.assertEqual(cache.get(1, 3), -1)

    def test_evicted_key_returns_with_a_longer_lifetime(self):
        cache = ExpiringLRUCache(1)
        cache.put(1, 10, 0, 5)
        cache.put(2, 20, 0, 5)
        cache.put(1, 11, 1, 50)
        self.assertEqual(cache.get(1, 5), 11)

    def test_many_renewals(self):
        cache = ExpiringLRUCache(2)
        for now in range(500):
            cache.put(1, now, now, 1000)
        self.assertEqual(cache.get(1, 1498), 499)
        self.assertEqual(cache.get(1, 1499), -1)

    def test_renewals_do_not_grow_the_memory(self):
        cache = ExpiringLRUCache(2)
        tracemalloc.start()
        try:
            for now in range(20_000):
                cache.put(now % 3, 1, now, 10**6)
            used = tracemalloc.get_traced_memory()[0]
        finally:
            tracemalloc.stop()
        self.assertLess(used, 100_000)
        self.assertEqual(cache.keys_oldest_first(), [0, 1])

    def test_same_deadline_written_twice(self):
        # Two records share one deadline, and the entry must leave only once.
        cache = ExpiringLRUCache(2)
        cache.put(1, 10, 0, 5)
        cache.put(1, 11, 0, 5)
        cache.put(2, 20, 0, 9)
        self.assertEqual(cache.get(1, 5), -1)
        cache.put(1, 12, 5, 5)
        self.assertEqual(cache.get(1, 9), 12)
        self.assertEqual(cache.keys_oldest_first(), [1])

    def test_bad_input(self):
        for bad in BAD_COUNTS:
            with self.subTest(count=bad):
                self.assertRaises(ValueError, ExpiringLRUCache, bad)
                self.assertRaises(ValueError, ExpiringLRUCache(1).put, 1, 1, 0, bad)
        for bad in BAD_LABELS:
            with self.subTest(label=bad):
                cache = ExpiringLRUCache(1)
                self.assertRaises(ValueError, cache.get, bad, 0)
                self.assertRaises(ValueError, cache.get, 1, bad)
                self.assertRaises(ValueError, cache.put, bad, 1, 0, 1)
                self.assertRaises(ValueError, cache.put, 1, bad, 0, 1)
                self.assertRaises(ValueError, cache.put, 1, 1, bad, 1)

    def test_clock_rules(self):
        cache = ExpiringLRUCache(2)
        cache.put(1, 10, 5, 10)
        self.assertRaises(ValueError, cache.get, 1, 4)
        self.assertRaises(ValueError, cache.put, 2, 20, 4, 10)
        # A rejected call must not move the clock either.
        self.assertRaises(ValueError, cache.put, 2, 20, 9, 0)
        self.assertEqual(cache.get(1, 5), 10)
        self.assertEqual(cache.keys_oldest_first(), [1])

    def test_random_against_brute_force(self):
        rng = random.Random(4700)
        for _ in range(300):
            capacity = rng.randint(1, 5)
            cache, model = ExpiringLRUCache(capacity), ListModel(capacity)
            now = 0
            for _ in range(100):
                now += rng.choice((0, 0, 1, 2))
                model.expire(now)
                key = rng.randint(0, 6)
                if rng.random() < 0.4:
                    self.assertEqual(cache.get(key, now), model.get(key))
                else:
                    value, ttl = rng.randint(0, 99), rng.randint(1, 12)
                    cache.put(key, value, now, ttl)
                    model.put(key, value, 1, now + ttl)
                self.assertEqual(cache.keys_oldest_first(), model.keys())


class AdversarialTests(unittest.TestCase):
    def test_rejected_entry_releases_its_old_weight(self):
        cache = WeightedLRUCache(10)
        cache.put(1, 10, 6)
        cache.put(2, 20, 4)
        self.assertFalse(cache.put(1, 11, 11))
        # Exactly 6 units are free again, so key 2 must survive this call.
        self.assertTrue(cache.put(3, 30, 6))
        self.assertEqual(cache.keys_oldest_first(), [2, 3])
        self.assertTrue(cache.put(4, 40, 1))
        self.assertEqual(cache.keys_oldest_first(), [3, 4])

    def test_put_at_the_moment_of_expiry(self):
        cache = ExpiringLRUCache(2)
        cache.put(1, 10, 0, 5)
        cache.put(2, 20, 0, 9)
        cache.put(1, 11, 5, 5)
        self.assertEqual(cache.keys_oldest_first(), [2, 1])
        self.assertEqual(cache.get(1, 9), 11)
        self.assertEqual(cache.keys_oldest_first(), [1])
        self.assertEqual(cache.get(1, 10), -1)

    def test_one_miss_clears_every_expired_entry(self):
        cache = ExpiringLRUCache(4)
        for key in range(4):
            cache.put(key, key, 0, 3 + key % 2)
        self.assertEqual(cache.get(99, 3), -1)
        self.assertEqual(cache.keys_oldest_first(), [1, 3])
        self.assertEqual(cache.get(99, 4), -1)
        self.assertEqual(cache.keys_oldest_first(), [])


if __name__ == "__main__":
    unittest.main()
