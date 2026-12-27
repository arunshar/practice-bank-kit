"""Tests for c041. The brute-force model below keeps plain lists and scans them."""
import random
import unittest
import weakref

from solution import CustomCache, LFUCache, LRUCache, ScoredCache

MISSING = object()


class ModelCache:
    """Brute force: a list of records and a full scan for each operation."""

    def __init__(self, capacity, rank):
        self.capacity = capacity
        self.rank = rank  # record -> sort key, smallest leaves first
        self.records = []
        self.clock = 0

    def _find(self, key):
        for record in self.records:
            if record["key"] == key:
                return record
        return None

    def _use(self, record):
        self.clock += 1
        record["uses"] += 1
        record["last"] = self.clock

    def get(self, key, default=None):
        record = self._find(key)
        if record is None:
            return default
        self._use(record)
        return record["value"]

    def put(self, key, value):
        record = self._find(key)
        if record is not None:
            record["value"] = value
            self._use(record)
            return
        if self.capacity == 0:
            return
        if len(self.records) == self.capacity:
            self.records.remove(min(self.records, key=lambda r: (self.rank(r), r["last"])))
        self.clock += 1
        self.records.append({"key": key, "value": value, "uses": 1, "first": self.clock, "last": self.clock})

    def keys(self):
        return {r["key"] for r in self.records}


def least_recent(entries):
    return min(entries, key=lambda e: e.last_used_at).key


def least_used(entries):
    return min(entries, key=lambda e: (e.use_count, e.last_used_at)).key


def smallest_value(entries):
    return min(entries, key=lambda e: e.value).key


def first_in(entries):
    return min(entries, key=lambda e: e.inserted_at).key


def most_recent(entries):
    return max(entries, key=lambda e: e.last_used_at).key


def every_cache(capacity):
    """One cache of each class, for behavior that no eviction rule changes."""
    return [
        LRUCache(capacity),
        LFUCache(capacity),
        CustomCache(capacity, least_recent),
        ScoredCache(capacity, lambda e: e.value),
    ]


def stored(cache, keys="ABCDEFG"):
    return "".join(k for k in keys if k in cache)


class TestExamples(unittest.TestCase):
    def test_example_1_lru(self):
        cache = LRUCache(2)
        cache.put("A", 1)
        cache.put("B", 2)
        self.assertEqual(cache.get("A"), 1)
        cache.put("C", 3)
        self.assertIsNone(cache.get("B"))
        self.assertEqual(cache.get("A"), 1)
        self.assertEqual(cache.get("C"), 3)

    def test_example_2_lfu(self):
        cache = LFUCache(2)
        cache.put("A", 1)
        cache.put("B", 2)
        self.assertEqual(cache.get("A"), 1)
        cache.put("C", 3)
        self.assertIsNone(cache.get("B"))
        self.assertEqual(cache.get("C"), 3)
        cache.put("D", 4)
        self.assertIsNone(cache.get("A"))
        self.assertEqual(cache.get("C"), 3)
        self.assertEqual(cache.get("D"), 4)

    def test_example_3_same_calls_different_rules(self):
        left = []
        for cache in (LRUCache(2), LFUCache(2)):
            cache.put("A", 1)
            cache.get("A")
            cache.put("B", 2)
            cache.put("C", 3)
            left.append(stored(cache))
        self.assertEqual(left, ["BC", "AC"])

    def test_example_4_custom(self):
        cache = CustomCache(2, smallest_value)
        cache.put("A", 5)
        cache.put("B", 1)
        cache.put("C", 3)
        self.assertEqual(stored(cache), "AC")
        cache.put("D", 4)
        self.assertEqual(stored(cache), "AD")

    def test_example_5_scored(self):
        cache = ScoredCache(2, lambda e: e.value)
        for key, value in [("A", 5), ("B", 1), ("C", 3), ("D", 4)]:
            cache.put(key, value)
        self.assertEqual(stored(cache), "AD")


class TestSharedBehavior(unittest.TestCase):
    def test_capacity_zero_stores_nothing(self):
        for cache in every_cache(0):
            with self.subTest(type(cache).__name__):
                cache.put("A", 1)
                self.assertEqual(len(cache), 0)
                self.assertNotIn("A", cache)
                self.assertIsNone(cache.get("A"))

    def test_capacity_one(self):
        for cache in every_cache(1):
            with self.subTest(type(cache).__name__):
                cache.put("A", 1)
                cache.get("A")
                cache.get("A")
                cache.put("B", 0)
                self.assertEqual((stored(cache), len(cache)), ("B", 1))
                cache.put("C", 7)
                self.assertEqual((stored(cache), cache.get("C")), ("C", 7))

    def test_full_cache_evicts_only_when_needed(self):
        for cache in every_cache(3):
            with self.subTest(type(cache).__name__):
                for i, key in enumerate("ABC"):
                    cache.put(key, i)
                self.assertEqual((len(cache), stored(cache)), (3, "ABC"))
                cache.put("B", 9)  # an overwrite never evicts
                self.assertEqual((len(cache), stored(cache)), (3, "ABC"))
                self.assertEqual(cache.get("B"), 9)
                cache.put("D", 3)
                self.assertEqual(len(cache), 3)
                self.assertIn("D", cache)

    def test_bad_capacity(self):
        for bad in (-1, 1.5, "2", None, True):
            for make in (LRUCache, LFUCache, lambda c: CustomCache(c, least_recent),
                         lambda c: ScoredCache(c, lambda e: 0)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    make(bad)

    def test_rule_must_be_callable(self):
        for make in (CustomCache, ScoredCache):
            with self.assertRaises(TypeError):
                make(2, "lru")

    def test_default_separates_stored_none_from_missing(self):
        for make in (LRUCache, LFUCache):
            cache = make(2)
            cache.put("A", None)
            self.assertIsNone(cache.get("A", MISSING))
            self.assertIs(cache.get("B", MISSING), MISSING)
            self.assertNotIn("B", cache)

    def test_falsy_keys_and_values(self):
        for cache in every_cache(4):
            with self.subTest(type(cache).__name__):
                for key in (0, "", None, -1):
                    cache.put(key, 0)
                for key in (0, "", None, -1):
                    self.assertEqual(cache.get(key, MISSING), 0)

    def test_unhashable_key(self):
        for capacity in (0, 2):
            for cache in every_cache(capacity):
                with self.assertRaises(TypeError):
                    cache.put([1], 1)


class TestUseRules(unittest.TestCase):
    def test_overwrite_is_a_use_for_lru(self):
        cache = LRUCache(2)
        cache.put("A", 1)
        cache.put("B", 2)
        cache.put("A", 3)
        cache.put("C", 4)
        self.assertEqual(stored(cache), "AC")
        self.assertEqual(cache.get("A"), 3)

    def test_overwrite_is_a_use_for_lfu(self):
        cache = LFUCache(2)
        cache.put("A", 1)
        cache.put("A", 2)
        cache.put("B", 3)
        cache.put("C", 4)
        self.assertEqual(stored(cache), "AC")

    def test_membership_and_misses_are_not_uses(self):
        cache = LRUCache(2)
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

    def test_lfu_new_key_does_not_evict_itself(self):
        cache = LFUCache(2)
        for key in "AB":
            cache.put(key, 0)
            for _ in range(5):
                cache.get(key)
        cache.put("C", 1)
        self.assertEqual(stored(cache), "BC")


class TestCustom(unittest.TestCase):
    def test_entries_that_the_function_sees(self):
        seen = []

        def spy(entries):
            seen.append([tuple(e) for e in entries])
            return entries[0].key

        cache = CustomCache(2, spy)
        cache.put("A", 10)  # clock 1
        cache.put("B", 20)  # clock 2
        cache.get("Z")  # a miss does not move the clock
        cache.get("A")  # clock 3
        cache.put("B", 21)  # clock 4
        self.assertEqual(seen, [])  # no call before a key has to leave
        cache.put("C", 30)
        self.assertEqual(seen, [[("A", 10, 2, 1, 3), ("B", 21, 2, 2, 4)]])
        self.assertEqual(stored(cache), "BC")

    def test_bad_choice_leaves_the_cache_unchanged(self):
        for bad in ("Z", "C", None, ["A"]):
            cache = CustomCache(2, lambda entries, bad=bad: bad)
            cache.put("A", 1)
            cache.put("B", 2)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cache.put("C", 3)
            self.assertEqual((stored(cache), len(cache)), ("AB", 2))
            self.assertEqual((cache.get("A"), cache.get("B")), (1, 2))

    def test_error_in_the_function_leaves_the_cache_unchanged(self):
        def broken(entries):
            raise RuntimeError("rule failed")

        cache = CustomCache(1, broken)
        cache.put("A", 1)
        with self.assertRaises(RuntimeError):
            cache.put("B", 2)
        self.assertEqual((stored(cache), cache.get("A")), ("A", 1))


    def test_failed_put_moves_no_clock_and_no_count(self):
        seen, answers = [], iter(["nobody", "A", "B"])

        def rule(entries):
            seen.append(entries)
            return next(answers)

        cache = CustomCache(2, rule)
        cache.put("A", 1)
        cache.put("B", 2)
        with self.assertRaises(ValueError):
            cache.put("C", 3)
        cache.put("C", 3)
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(stored(cache), "BC")
        cache.put("D", 4)
        times = [(entry.key, entry.inserted_at) for entry in seen[2]]
        self.assertEqual(times, [("B", 2), ("C", 3)])  # the failed put used no clock value

    def test_equal_key_of_another_type_is_the_same_key(self):
        cache = CustomCache(2, lambda entries: 1.0)
        cache.put(1, "one")
        cache.put("\u0661", "a non-ASCII digit")
        cache.put("1", "text")
        self.assertNotIn(1, cache)
        self.assertEqual(cache.get("\u0661"), "a non-ASCII digit")
        self.assertEqual(cache.get("1"), "text")


class TestScored(unittest.TestCase):
    def test_error_during_get_leaves_the_cache_unchanged(self):
        def score(entry):
            if entry.use_count == 3:
                raise RuntimeError("no score")
            return entry.use_count

        cache = ScoredCache(2, score)
        cache.put("A", 1)
        cache.put("B", 2)
        cache.get("A")
        for _ in range(3):  # the count of A stays at 2, so each try fails again
            with self.assertRaises(RuntimeError):
                cache.get("A")
        cache.put("C", 3)
        self.assertEqual(stored(cache), "AC")

    def test_tie_goes_to_oldest_use(self):
        cache = ScoredCache(3, lambda e: 0)
        for key in "ABC":
            cache.put(key, 1)
        cache.get("A")
        cache.put("D", 1)
        self.assertEqual(stored(cache), "ACD")

    def test_bad_score_moves_no_clock(self):
        times = []

        def score(entry):
            times.append(entry.last_used_at)
            return entry.value

        cache = ScoredCache(2, score)
        cache.put("A", 1)
        with self.assertRaises(ValueError):
            cache.put("B", None)
        cache.put("B", 2)
        self.assertEqual(times, [1, 2, 2])

    def test_overwrite_changes_the_score(self):
        cache = ScoredCache(2, lambda e: e.value)
        cache.put("A", 1)
        cache.put("B", 5)
        cache.put("A", 9)
        cache.put("C", 7)
        self.assertEqual(stored(cache), "AC")

    def test_infinite_scores_are_ordered(self):
        cache = ScoredCache(2, lambda e: e.value)
        cache.put("A", float("inf"))
        cache.put("B", 5)
        cache.put("C", float("-inf"))
        self.assertEqual(stored(cache), "AC")
        cache.put("D", 1)
        self.assertEqual(stored(cache), "AD")

    def test_very_large_integer_score(self):
        cache = ScoredCache(2, lambda e: e.value)
        cache.put("A", 10**400)
        cache.put("B", 10**400 - 1)
        cache.put("C", 0)
        self.assertEqual(stored(cache), "AC")

    def test_bad_score_leaves_the_cache_unchanged(self):
        for bad in (float("nan"), "x", None, True):
            cache = ScoredCache(2, lambda e: e.value)
            cache.put("A", 1)
            cache.put("B", 2)
            for key in ("C", "A"):  # an insert that would evict, and an overwrite
                with self.subTest(bad=bad, key=key), self.assertRaises(ValueError):
                    cache.put(key, bad)
            self.assertEqual((stored(cache), len(cache)), ("AB", 2))
            cache.put("C", 3)
            self.assertEqual(stored(cache), "BC")

    def test_replaced_values_are_released(self):
        class Box:
            pass

        for cache in (ScoredCache(2, lambda e: e.use_count), LRUCache(2), LFUCache(2)):
            alive = weakref.WeakSet()
            cache.put("B", Box())
            for _ in range(2000):
                box = Box()
                alive.add(box)
                cache.put("A", box)
            del box
            self.assertLessEqual(len(alive), 10, type(cache).__name__)


class TestAgainstBruteForce(unittest.TestCase):
    RULES = [
        ("lru", lambda c: LRUCache(c), lambda r: 0),
        ("lfu", lambda c: LFUCache(c), lambda r: r["uses"]),
        ("custom lru", lambda c: CustomCache(c, least_recent), lambda r: 0),
        ("custom lfu", lambda c: CustomCache(c, least_used), lambda r: r["uses"]),
        ("custom value", lambda c: CustomCache(c, smallest_value), lambda r: r["value"]),
        ("custom fifo", lambda c: CustomCache(c, first_in), lambda r: r["first"]),
        ("custom mru", lambda c: CustomCache(c, most_recent), lambda r: -r["last"]),
        ("scored lru", lambda c: ScoredCache(c, lambda e: e.last_used_at), lambda r: 0),
        ("scored lfu", lambda c: ScoredCache(c, lambda e: e.use_count), lambda r: r["uses"]),
        ("scored value", lambda c: ScoredCache(c, lambda e: e.value), lambda r: r["value"]),
        ("scored mix", lambda c: ScoredCache(c, lambda e: e.value * e.use_count),
         lambda r: r["value"] * r["uses"]),
    ]

    def test_random_calls(self):
        rng = random.Random(41)
        for name, make, rank in self.RULES:
            for trial in range(60):
                capacity = rng.randint(0, 6)
                keys = range(-1, rng.randint(1, 9))
                cache, model = make(capacity), ModelCache(capacity, rank)
                put_share = rng.choice((0.2, 0.5, 0.8))
                for step in range(150):
                    key = rng.choice(keys)
                    where = f"{name}, trial {trial}, step {step}"
                    if rng.random() < put_share:
                        value = rng.randint(-3, 3)
                        cache.put(key, value)
                        model.put(key, value)
                    else:
                        self.assertEqual(cache.get(key, MISSING), model.get(key, MISSING), where)
                    self.assertEqual({k for k in keys if k in cache}, model.keys(), where)
                    self.assertEqual(len(cache), len(model.records), where)

    def test_large_run_finishes(self):
        # 100,000 calls at capacity 10,000. No time limit is asserted, but a full scan for each
        # eviction makes this test take far longer than about one second.
        rng = random.Random(7)
        for cache in (LRUCache(10_000), LFUCache(10_000), ScoredCache(10_000, lambda e: e.use_count)):
            for i in range(100_000):
                key = rng.randrange(30_000)
                if cache.get(key) is None:
                    cache.put(key, i)
            self.assertEqual(len(cache), 10_000)


if __name__ == "__main__":
    unittest.main()
