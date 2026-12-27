"""Tests for f071: LFU cache."""
from __future__ import annotations

import gc
import itertools
import random
import sys
import threading
import time
import tracemalloc
import unittest

from solution import AdjustableLFUCache, LFUCache, ThreadSafeLFUCache


class BruteLFU:
    """One dict of [value, count, last use]. It scans every key to evict."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.data = {}
        self.clock = 0

    def __len__(self):
        return len(self.data)

    def _use(self, key):
        self.clock += 1
        self.data[key][1] += 1
        self.data[key][2] = self.clock

    def _evict(self):
        del self.data[min(self.data, key=lambda k: self.data[k][1:])]

    def get(self, key):
        if key not in self.data:
            return -1
        self._use(key)
        return self.data[key][0]

    def put(self, key, value):
        if self.capacity == 0:
            return
        if key not in self.data:
            if len(self.data) == self.capacity:
                self._evict()
            self.data[key] = [value, 0, 0]
        self.data[key][0] = value
        self._use(key)

    def delete(self, key):
        return self.data.pop(key, None) is not None

    def resize(self, capacity):
        self.capacity = capacity
        while len(self.data) > capacity:
            self._evict()


def replay(test, cache, calls):
    """Run (method, args, expected) triples in order."""
    for step, (method, args, expected) in enumerate(calls):
        with test.subTest(step=step, call=(method, args)):
            test.assertEqual(getattr(cache, method)(*args), expected)


class BaseContract:
    """Checks that every cache class must pass."""

    make = None

    def test_example_1(self):
        replay(self, self.make(3), [
            ("put", (5, 50), None), ("put", (6, 60), None), ("put", (7, 70), None),
            ("get", (5,), 50), ("put", (6, 61), None), ("put", (8, 80), None),
            ("get", (7,), -1), ("get", (5,), 50), ("get", (8,), 80),
            ("put", (9, 90), None), ("get", (6,), -1), ("get", (9,), 90),
        ])

    def test_example_2_newest_key_can_leave(self):
        replay(self, self.make(2), [
            ("put", (1, 10), None), ("get", (1,), 10), ("get", (1,), 10),
            ("put", (2, 20), None), ("put", (3, 30), None),
            ("get", (2,), -1), ("get", (1,), 10), ("get", (3,), 30),
        ])

    def test_example_3_evicted_key_starts_over(self):
        replay(self, self.make(2), [
            ("put", (1, 10), None), ("get", (1,), 10), ("get", (1,), 10),
            ("put", (2, 20), None),
            ("get", (2,), 20), ("get", (2,), 20), ("get", (2,), 20),
            ("put", (3, 30), None), ("put", (1, 11), None), ("put", (4, 40), None),
            ("get", (1,), -1), ("get", (2,), 20), ("get", (4,), 40),
        ])

    def test_tie_at_count_one_evicts_oldest_insert(self):
        cache = self.make(3)
        for key in (1, 2, 3, 4):
            cache.put(key, key * 10)
        self.assertEqual([cache.get(k) for k in (1, 2, 3, 4)], [-1, 20, 30, 40])

    def test_tie_uses_last_use_and_not_insertion(self):
        cache = self.make(2)
        cache.put(1, 10)
        cache.put(2, 20)
        cache.get(2)
        cache.get(1)  # Both counts are 2, and key 2 was used longer ago.
        cache.put(3, 30)
        self.assertEqual([cache.get(k) for k in (1, 2, 3)], [10, -1, 30])

    def test_miss_changes_nothing(self):
        cache = self.make(2)
        cache.put(1, 10)
        cache.put(2, 20)
        for _ in range(5):
            self.assertEqual(cache.get(9), -1)
        self.assertEqual(len(cache), 2)
        cache.put(9, 90)  # The misses gave key 9 no head start.
        cache.put(2, 21)
        cache.put(3, 30)
        self.assertEqual([cache.get(k) for k in (1, 2, 3, 9)], [-1, 21, 30, -1])

    def test_update_when_full_evicts_nothing(self):
        cache = self.make(2)
        cache.put(1, 10)
        cache.put(2, 20)
        cache.put(2, 22)
        self.assertEqual(len(cache), 2)
        self.assertEqual([cache.get(1), cache.get(2)], [10, 22])

    def test_capacity_one(self):
        replay(self, self.make(1), [
            ("get", (1,), -1), ("put", (1, 10), None), ("get", (1,), 10),
            ("put", (2, 20), None), ("get", (1,), -1), ("get", (2,), 20),
            ("put", (2, 21), None), ("get", (2,), 21),
            ("put", (3, 30), None), ("get", (2,), -1), ("get", (3,), 30),
        ])

    def test_capacity_zero_stores_nothing(self):
        cache = self.make(0)
        cache.put(1, 10)
        self.assertEqual(cache.get(1), -1)
        self.assertEqual(len(cache), 0)

    def test_bad_capacity(self):
        with self.assertRaises(ValueError):
            self.make(-1)
        for bad in (2.0, "2", None, True):
            with self.subTest(bad=bad), self.assertRaises(TypeError):
                self.make(bad)

    def test_falsy_and_negative_keys_and_values(self):
        cache = self.make(3)
        cache.put(0, 0)
        cache.put(-1, 0)
        cache.put("", None)
        self.assertEqual(cache.get(0), 0)
        self.assertEqual(cache.get(-1), 0)
        self.assertIsNone(cache.get(""))
        self.assertEqual(len(cache), 3)

    def test_equal_and_colliding_keys(self):
        class Same:
            def __hash__(self):
                return 1

        cache = self.make(2)
        first, second, third = Same(), Same(), Same()
        cache.put(first, 1)
        cache.put(second, 2)
        cache.get(first)
        cache.put(third, 3)
        self.assertEqual([cache.get(k) for k in (first, second, third)], [1, -1, 3])
        cache = self.make(2)
        cache.put(1, "a")
        cache.put(1.0, "b")  # 1 == 1.0, so this is an update.
        self.assertEqual((len(cache), cache.get(1)), (1, "b"))

    def test_minimum_climbs_past_a_gap_in_the_counts(self):
        cache = self.make(2)
        cache.put(1, 10)
        for _ in range(5):
            cache.get(1)
        cache.put(2, 20)
        for _ in range(4):
            cache.get(2)
        cache.get(2)  # Both counts are 6, and key 1 was used longer ago.
        cache.put(3, 30)
        self.assertEqual([cache.get(k) for k in (1, 2, 3)], [-1, 20, 30])

    def test_every_short_call_sequence(self):
        """Run all sequences of 6 calls on 3 keys, so no small case is missed."""
        calls = [(method, key) for method in ("get", "put") for key in range(3)]
        for capacity in (1, 2):
            for sequence in itertools.product(calls, repeat=6):
                cache, brute = self.make(capacity), BruteLFU(capacity)
                for step, (method, key) in enumerate(sequence):
                    args = (key,) if method == "get" else (key, step)
                    got = getattr(cache, method)(*args)
                    if got != getattr(brute, method)(*args):
                        self.fail(f"capacity {capacity}, step {step}: {sequence}")
                left = [cache.get(k) for k in range(3)]
                if left != [brute.get(k) for k in range(3)]:
                    self.fail(f"capacity {capacity}, final state: {sequence}")

    def test_unhashable_key_leaves_a_full_cache_unchanged(self):
        cache = self.make(2)
        cache.put(1, 10)
        cache.put(2, 20)
        with self.assertRaises(TypeError):
            cache.put([3], 30)
        with self.assertRaises(TypeError):
            cache.get([3])
        self.assertEqual(len(cache), 2)
        self.assertEqual([cache.get(1), cache.get(2)], [10, 20])

    def test_random_against_brute_force(self):
        rng = random.Random(14)
        for _ in range(300):
            capacity = rng.randint(0, 6)
            cache, brute = self.make(capacity), BruteLFU(capacity)
            keys = rng.randint(1, 10)
            for step in range(120):
                key = rng.randrange(keys)
                if rng.random() < 0.5:
                    self.assertEqual(cache.get(key), brute.get(key))
                else:
                    cache.put(key, step)
                    brute.put(key, step)
                self.assertEqual(len(cache), len(brute))
            self.assertEqual([cache.get(k) for k in range(keys)],
                             [brute.get(k) for k in range(keys)])


class TestLFUCache(BaseContract, unittest.TestCase):
    make = staticmethod(lambda capacity: LFUCache(capacity))

    def test_large_cache_is_fast(self):
        """A scan of all keys per eviction would run far past the time budget."""
        size, extra = 20_000, 80_000
        cache = LFUCache(size)
        deadline = time.perf_counter() + 5
        for key in range(size + extra):
            cache.put(key, key)
            if key % 500 == 0 and time.perf_counter() > deadline:
                self.fail(f"too slow: only {key} of {size + extra} calls finished")
        self.assertEqual(len(cache), size)
        self.assertEqual(cache.get(extra - 1), -1)
        self.assertEqual(cache.get(extra), extra)

    def test_memory_does_not_grow_with_the_number_of_uses(self):
        cache = LFUCache(2)
        cache.put(1, 10)
        cache.put(2, 20)
        gc.collect()
        tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0]
            for _ in range(20_000):
                cache.get(1)
            gc.collect()
            grown = tracemalloc.get_traced_memory()[0] - before
        finally:
            tracemalloc.stop()
        self.assertLess(grown, 50_000)


class TestAdjustableLFUCache(BaseContract, unittest.TestCase):
    make = staticmethod(lambda capacity: AdjustableLFUCache(capacity))

    def test_example_4(self):
        replay(self, AdjustableLFUCache(3), [
            ("put", (1, 10), None), ("put", (2, 20), None), ("put", (3, 30), None),
            ("get", (2,), 20), ("get", (3,), 30), ("get", (3,), 30),
            ("delete", (1,), True), ("delete", (1,), False),
            ("resize", (2,), None), ("put", (4, 40), None),
            ("get", (2,), -1), ("get", (3,), 30), ("get", (4,), 40),
            ("resize", (1,), None), ("get", (4,), -1), ("get", (3,), 30),
        ])

    def test_deleted_key_starts_over(self):
        cache = AdjustableLFUCache(2)
        cache.put(1, 10)
        cache.get(1)
        cache.get(1)
        self.assertTrue(cache.delete(1))
        self.assertEqual(cache.get(1), -1)
        cache.put(1, 11)
        cache.put(2, 20)
        cache.get(2)
        cache.put(3, 30)
        self.assertEqual([cache.get(k) for k in (1, 2, 3)], [-1, 20, 30])

    def test_shrink_breaks_ties_by_last_use(self):
        cache = AdjustableLFUCache(4)
        for key in (1, 2, 3, 4):
            cache.put(key, key)
        cache.get(2)
        cache.get(1)
        cache.resize(1)
        self.assertEqual(len(cache), 1)
        self.assertEqual([cache.get(k) for k in (1, 2, 3, 4)], [1, -1, -1, -1])

    def test_resize_to_zero_and_back(self):
        cache = AdjustableLFUCache(2)
        cache.put(1, 10)
        cache.resize(0)
        self.assertEqual(len(cache), 0)
        cache.put(1, 10)
        self.assertEqual(cache.get(1), -1)
        cache.resize(1)
        cache.put(2, 20)
        cache.put(3, 30)
        self.assertEqual([cache.get(2), cache.get(3)], [-1, 30])

    def test_bad_resize_changes_nothing(self):
        cache = AdjustableLFUCache(1)
        cache.put(1, 10)
        with self.assertRaises(ValueError):
            cache.resize(-1)
        with self.assertRaises(TypeError):
            cache.resize(1.5)
        self.assertEqual(cache.get(1), 10)
        cache.put(2, 20)
        self.assertEqual(len(cache), 1)

    def test_delete_then_shrink_to_exactly_full(self):
        """No key leaves during the shrink, but the next insertion must evict."""
        for deleted, use_order in itertools.product(
                (1, 2, 3), itertools.permutations((1, 2, 3))):
            cache, brute = AdjustableLFUCache(3), BruteLFU(3)
            for target in (cache, brute):
                for key in (1, 2, 3):
                    target.put(key, key * 10)
                for extra, key in enumerate(use_order):
                    for _ in range(extra * 2):
                        target.get(key)
                target.delete(deleted)
                target.resize(2)
                target.put(4, 40)
            with self.subTest(deleted=deleted, use_order=use_order):
                self.assertEqual([cache.get(k) for k in (1, 2, 3, 4)],
                                 [brute.get(k) for k in (1, 2, 3, 4)])

    def test_random_with_delete_and_resize(self):
        rng = random.Random(460)
        for _ in range(400):
            capacity = rng.randint(0, 6)
            cache, brute = AdjustableLFUCache(capacity), BruteLFU(capacity)
            for step in range(120):
                key, roll = rng.randrange(9), rng.random()
                if roll < 0.45:
                    self.assertEqual(cache.get(key), brute.get(key))
                elif roll < 0.80:
                    cache.put(key, step)
                    brute.put(key, step)
                elif roll < 0.92:
                    self.assertEqual(cache.delete(key), brute.delete(key))
                else:
                    capacity = rng.randint(0, 6)
                    cache.resize(capacity)
                    brute.resize(capacity)
                self.assertEqual(len(cache), len(brute))
            self.assertEqual([cache.get(k) for k in range(9)],
                             [brute.get(k) for k in range(9)])


class TestThreadSafeLFUCache(BaseContract, unittest.TestCase):
    make = staticmethod(lambda capacity: ThreadSafeLFUCache(capacity))

    def run_threads(self, work, threads=6):
        errors = []

        def guarded(index):
            try:
                work(index)
            except Exception as exc:  # Reported by the main thread below.
                errors.append(exc)

        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            pool = [threading.Thread(target=guarded, args=(i,), daemon=True)
                    for i in range(threads)]
            for thread in pool:
                thread.start()
            for thread in pool:
                thread.join(timeout=30)
        finally:
            sys.setswitchinterval(old)
        self.assertFalse(any(t.is_alive() for t in pool), "a thread did not finish")
        self.assertEqual(errors, [])

    def test_no_use_is_lost(self):
        """Six threads use key 1. Afterwards key 1 must beat a count one lower."""
        cache, uses = ThreadSafeLFUCache(2), 3_000
        cache.put(1, 10)
        self.run_threads(lambda _: [cache.get(1) for _ in range(uses)])
        cache.put(2, 20)
        for _ in range(6 * uses - 1):
            cache.get(2)
        cache.put(3, 30)  # Key 1 has 18001 uses and key 2 has 18000.
        self.assertEqual([cache.get(k) for k in (1, 2, 3)], [10, -1, 30])

    def test_mixed_calls_keep_the_cache_whole(self):
        cache = ThreadSafeLFUCache(5)

        def work(index):
            rng = random.Random(index)
            for _ in range(3_000):
                key = rng.randrange(12)
                if rng.random() < 0.5:
                    cache.put(key, key * 7)
                elif cache.get(key) not in (-1, key * 7):
                    raise AssertionError("wrong value")
                if len(cache) > 5:
                    raise AssertionError("over capacity")

        self.run_threads(work)
        self.assertEqual(len(cache), 5)
        self.assertEqual(sum(cache.get(k) == k * 7 for k in range(1, 12))
                         + (cache.get(0) == 0), 5)


if __name__ == "__main__":
    unittest.main()
