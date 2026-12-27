"""Tests for i015. ListModel below is the brute force: a plain list and a full scan."""
import random
import unittest

from solution import (Cache, FIFOCache, LFUCache, LRUCache, Measurement, first_difference,
                      make_cache, measure)

MISSING = object()


class ListModel:
    def __init__(self, policy, capacity):
        self.policy, self.capacity = policy, capacity
        self.rows = []  # [key, value, uses], oldest use first (oldest insert first for fifo)

    def _row(self, key):
        return next((r for r in self.rows if r[0] == key), None)

    def _use(self, row):
        row[2] += 1
        if self.policy != "fifo":
            self.rows.remove(row)
            self.rows.append(row)

    def get(self, key, default=None):
        row = self._row(key)
        if row is None:
            return default
        self._use(row)
        return row[1]

    def put(self, key, value):
        row = self._row(key)
        if row is not None:
            row[1] = value
            self._use(row)
            return
        if self.capacity == 0:
            return
        if len(self.rows) == self.capacity:
            at = 0
            if self.policy == "lfu":
                at = min(range(len(self.rows)), key=lambda i: (self.rows[i][2], i))
            del self.rows[at]
        self.rows.append([key, value, 1])


class DraftLFU:
    """The draft from variant 2 in question.md, with the two missing interface methods added."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.data = {}
        self.uses = {}

    def get(self, key, default=None):
        value = self.data.get(key)
        if not value:
            return default
        self.uses[key] += 1
        return value

    def put(self, key, value):
        if len(self.data) >= self.capacity:
            victim = min(self.uses, key=self.uses.get)
            del self.data[victim]
        self.data[key] = value
        self.uses[key] = self.uses.get(key, 0) + 1

    def __len__(self):
        return len(self.data)

    def __contains__(self, key):
        return key in self.data


def stored(cache, keys="ABCDEF"):
    return "".join(k for k in keys if k in cache)


def every_cache(capacity):
    return [FIFOCache(capacity), LRUCache(capacity), LFUCache(capacity)]


def random_calls(rng, count, key_count):
    calls = []
    for _ in range(count):
        key = rng.randrange(-1, key_count)
        calls.append(("get", key) if rng.random() < 0.5 else ("put", key, rng.randint(-2, 2)))
    return calls


class TestExamples(unittest.TestCase):
    def test_example_1_lru(self):
        cache = LRUCache(2)
        cache.put("A", 1)
        cache.put("B", 2)
        self.assertEqual(cache.get("A"), 1)
        cache.put("C", 3)
        self.assertEqual(stored(cache), "AC")
        self.assertIsNone(cache.get("B"))
        self.assertEqual((cache.get("A"), cache.get("C")), (1, 3))

    def test_example_2_lfu(self):
        cache = LFUCache(2)
        cache.put("A", 1)
        cache.put("B", 2)
        self.assertEqual(cache.get("A"), 1)
        cache.put("C", 3)
        self.assertIsNone(cache.get("B"))
        self.assertEqual(cache.get("C"), 3)
        cache.put("D", 4)
        self.assertEqual(stored(cache), "CD")
        self.assertIsNone(cache.get("A"))
        self.assertEqual((cache.get("C"), cache.get("D")), (3, 4))

    def test_example_3_same_calls_different_rules(self):
        left = []
        for cache in every_cache(2):
            cache.put("A", 1)
            cache.get("A")
            cache.put("B", 2)
            cache.put("C", 3)
            left.append(stored(cache))
        self.assertEqual(left, ["BC", "BC", "AC"])

    def test_example_4_measured_hits(self):
        for keys, hits in (("AABCA", (1, 1, 2)), ("AAABCBC", (4, 4, 2))):
            for policy, expected in zip(("fifo", "lru", "lfu"), hits):
                with self.subTest(keys=keys, policy=policy):
                    result = measure(make_cache(policy, 2), keys)
                    self.assertEqual((result.requests, result.hits), (len(keys), expected))

    def test_example_5_first_difference(self):
        calls = [("put", "A", 1), ("put", "B", 2), ("get", "A"), ("put", "C", 3)]
        self.assertEqual(first_difference(FIFOCache(2), "lru", 2, calls), 3)
        self.assertIsNone(first_difference(LRUCache(2), "lru", 2, calls))


class TestSharedRules(unittest.TestCase):
    def test_every_cache_follows_the_interface(self):
        for name, kind in (("fifo", FIFOCache), ("lru", LRUCache), ("lfu", LFUCache)):
            cache = make_cache(name, 3)
            self.assertIs(type(cache), kind)
            self.assertIsInstance(cache, Cache)
            self.assertEqual((len(cache), cache.capacity), (0, 3))

    def test_unknown_policy(self):
        for bad in ("LRU", "", "mru", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                make_cache(bad, 2)

    def test_bad_capacity(self):
        for bad in (-1, 1.5, "2", None, True):
            for policy in ("fifo", "lru", "lfu"):
                with self.subTest(bad=bad, policy=policy), self.assertRaises(ValueError):
                    make_cache(policy, bad)

    def test_capacity_zero_stores_nothing(self):
        for cache in every_cache(0):
            cache.put("A", 1)
            self.assertEqual((len(cache), "A" in cache, cache.get("A", 7)), (0, False, 7))

    def test_capacity_one(self):
        for cache in every_cache(1):
            cache.put("A", 1)
            cache.get("A")
            cache.get("A")
            cache.put("B", 2)
            self.assertEqual((stored(cache), len(cache)), ("B", 1))
            cache.put("C", 3)
            self.assertEqual((stored(cache), cache.get("C")), ("C", 3))

    def test_exactly_full_and_overwrite_do_not_evict(self):
        for cache in every_cache(3):
            for key in "ABC":
                cache.put(key, 0)
            self.assertEqual(stored(cache), "ABC")
            cache.put("B", 9)
            self.assertEqual((stored(cache), len(cache), cache.get("B")), ("ABC", 3, 9))
            cache.put("D", 1)
            self.assertEqual(len(cache), 3)
            self.assertIn("D", cache)

    def test_falsy_values_are_hits(self):
        for cache in every_cache(4):
            for value in (0, "", None, False):
                cache.put("A", value)
                self.assertIs(cache.get("A", MISSING), value)
            self.assertIs(cache.get("B", MISSING), MISSING)
            self.assertNotIn("B", cache)

    def test_unhashable_key(self):
        for capacity in (0, 2):
            for cache in every_cache(capacity):
                with self.assertRaises(TypeError):
                    cache.put([1], 1)
                self.assertEqual(len(cache), 0)


class TestUseRules(unittest.TestCase):
    def test_overwrite_is_a_use(self):
        for cache in (LRUCache(2), LFUCache(2)):
            cache.put("A", 1)
            cache.put("B", 2)
            cache.put("A", 3)
            cache.put("C", 4)
            self.assertEqual((stored(cache), cache.get("A")), ("AC", 3))

    def test_membership_and_misses_are_not_uses(self):
        for cache in (LRUCache(2), LFUCache(2)):
            cache.put("A", 1)
            cache.put("B", 2)
            self.assertIn("A", cache)
            self.assertIsNone(cache.get("Z"))
            cache.put("C", 3)
            self.assertEqual(stored(cache), "BC")

    def test_lfu_tie_goes_to_oldest_use_not_oldest_insert(self):
        cache = LFUCache(2)
        cache.put("A", 1)
        cache.put("B", 2)
        cache.get("B")
        cache.get("A")
        cache.put("C", 3)
        self.assertEqual(stored(cache), "AC")

    def test_lfu_count_restarts_after_eviction(self):
        cache = LFUCache(2)
        cache.put("A", 1)
        cache.get("A")
        cache.put("B", 2)
        cache.get("B")
        cache.get("B")
        cache.put("C", 3)  # A leaves with 2 uses
        cache.put("A", 1)  # C leaves, and A starts again at 1 use
        cache.put("D", 4)
        self.assertEqual(stored(cache), "BD")

    def test_lfu_gap_between_the_two_lowest_counts(self):
        cache = LFUCache(3)
        for key, uses in (("A", 6), ("B", 4), ("C", 1)):
            for _ in range(uses):
                cache.put(key, uses)
        cache.put("D", 0)  # C leaves with 1 use
        for _ in range(4):
            cache.get("D")  # D passes B and stops at 5 uses
        cache.put("E", 0)
        self.assertEqual(stored(cache), "ADE")
        cache.put("F", 0)
        self.assertEqual(stored(cache), "ADF")

    def test_equal_keys_of_different_types_share_one_entry(self):
        for cache in every_cache(2):
            cache.put(1, "int")
            cache.put(True, "bool")
            cache.put(1.0, "float")
            self.assertEqual((len(cache), cache.get(1)), (1, "float"))

    def test_lfu_new_key_does_not_evict_itself(self):
        cache = LFUCache(2)
        for key in "AB":
            cache.put(key, 0)
            for _ in range(5):
                cache.get(key)
        cache.put("C", 1)
        self.assertEqual(stored(cache), "BC")


class TestMeasure(unittest.TestCase):
    def test_fake_clock_and_rate(self):
        ticks = iter([10.0, 12.5])
        result = measure(LRUCache(1), iter("AAAB"), clock=lambda: next(ticks))
        self.assertEqual(result, Measurement(4, 2, 2.5))
        self.assertEqual(result.hit_rate, 0.5)

    def test_no_requests(self):
        result = measure(LRUCache(1), [])
        self.assertEqual((result.requests, result.hits, result.hit_rate), (0, 0, 0.0))

    def test_none_is_a_normal_key(self):
        self.assertEqual(measure(LFUCache(2), [None, None, 0, 0]).hits, 2)

    def test_scan_favors_lfu_and_shift_favors_lru(self):
        scan, fresh = [], 1000
        for _ in range(20):
            scan += list(range(5)) * 2 + list(range(fresh, fresh + 10))
            fresh += 10
        shift = list(range(10)) * 20 + list(range(100, 110)) * 20
        hits = {(p, name): measure(make_cache(p, 10), keys).hits
                for p in ("lru", "lfu") for name, keys in (("scan", scan), ("shift", shift))}
        self.assertEqual((hits["lru", "scan"], hits["lfu", "scan"]), (100, 195))
        self.assertEqual((hits["lru", "shift"], hits["lfu", "shift"]), (380, 190))


class TestFirstDifference(unittest.TestCase):
    def test_correct_caches_pass(self):
        rng = random.Random(3)
        for policy in ("lru", "lfu"):
            for capacity in range(5):
                calls = random_calls(rng, 200, 7)
                self.assertIsNone(first_difference(make_cache(policy, capacity), policy, capacity, calls))

    def test_wrong_policy_is_found(self):
        calls = [("put", "A", 1), ("get", "A"), ("put", "B", 2), ("put", "C", 3)]
        self.assertEqual(first_difference(LRUCache(2), "lfu", 2, calls), 3)
        self.assertEqual(first_difference(LFUCache(2), "lru", 2, calls), 3)

    def test_wrong_value_and_wrong_size_are_found(self):
        class Stale(LRUCache):
            def put(self, key, value):
                if key not in self:
                    super().put(key, value)

        calls = [("put", "A", 1), ("put", "A", 2), ("get", "A")]
        self.assertEqual(first_difference(Stale(2), "lru", 2, calls), 2)
        # A cache that is one key too large.
        self.assertEqual(first_difference(LRUCache(2), "lru", 1, [("put", 1, 1), ("put", 2, 2)]), 1)

    def test_wrong_reported_size_is_found(self):
        class OffByOne(LRUCache):
            def __len__(self):
                return super().__len__() + ("B" in self)

        calls = [("put", "A", 1), ("put", "B", 2)]
        self.assertEqual(first_difference(OffByOne(3), "lru", 3, calls), 1)

    def test_no_calls(self):
        self.assertIsNone(first_difference(LRUCache(2), "lru", 2, []))

    def test_bad_arguments(self):
        for policy, calls in (("fifo", []), ("LRU", []), ("lru", [("del", 1)]), ("lru", [()]),
                              ("lru", [("get", 1), ("put", 1)]), ("lru", [("get", 1, 2)])):
            with self.subTest(policy=policy, calls=calls), self.assertRaises(ValueError):
                first_difference(LRUCache(2), policy, 2, calls)

    def test_bad_capacity(self):
        for bad in (-1, True, 1.5, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                first_difference(LRUCache(2), "lru", bad, [])

    def test_each_defect_of_the_draft(self):
        put, get = (lambda k, v: ("put", k, v)), (lambda k: ("get", k))
        cases = {
            "a stored 0 looks like a miss": (2, [put("A", 0), get("A")], 1),
            "an overwrite evicts": (2, [put("A", 1), put("B", 2), put("B", 3)], 2),
            "an evicted key keeps its count": (1, [put("A", 1), put("B", 2), put("C", 3)], 2),
            "a tie goes to the oldest insert":
                (2, [put("A", 1), put("B", 2), get("B"), get("A"), put("C", 3)], 4),
            "capacity 0 crashes": (0, [put("A", 1)], 0),
        }
        for name, (capacity, calls, index) in cases.items():
            with self.subTest(name):
                self.assertEqual(first_difference(DraftLFU(capacity), "lfu", capacity, calls), index)
                self.assertIsNone(first_difference(LFUCache(capacity), "lfu", capacity, calls))


class TestAgainstBruteForce(unittest.TestCase):
    def test_random_calls(self):
        rng = random.Random(15)
        for policy in ("fifo", "lru", "lfu"):
            for trial in range(150):
                capacity, key_count = rng.randint(0, 6), rng.randint(1, 9)
                cache, model = make_cache(policy, capacity), ListModel(policy, capacity)
                for step, (name, *args) in enumerate(random_calls(rng, 150, key_count)):
                    where = f"{policy}, trial {trial}, step {step}"
                    extra = [MISSING] if name == "get" else []
                    self.assertEqual(getattr(cache, name)(*args, *extra),
                                     getattr(model, name)(*args, *extra), where)
                    self.assertEqual({k for k in range(-1, key_count) if k in cache},
                                     {row[0] for row in model.rows}, where)
                    self.assertEqual(len(cache), len(model.rows), where)

    def test_large_run_finishes(self):
        # No time limit is asserted. A full scan for each eviction would make this very slow.
        rng = random.Random(7)
        keys = [rng.randrange(30_000) for _ in range(100_000)]
        for policy in ("lru", "lfu"):
            cache = make_cache(policy, 10_000)
            measure(cache, keys)
            self.assertEqual(len(cache), 10_000)


if __name__ == "__main__":
    unittest.main()
