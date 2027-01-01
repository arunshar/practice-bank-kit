import itertools
import random
import threading
import unittest

from solution import BoundedTTLCache, SharedTTLCache, TTLCache


class ScanModel:
    """Slow reference: a list of entries in order of last use, scanned on every call."""

    def __init__(self, capacity=None):
        self.capacity = capacity
        self.entries = []  # [key, value, expiry], least recently used first

    def _keep_alive(self, now):
        self.entries = [e for e in self.entries if now < e[2]]

    def put(self, now, key, value, ttl):
        self._keep_alive(now)
        self.entries = [e for e in self.entries if e[0] != key]
        if self.capacity is not None and len(self.entries) == self.capacity:
            self.entries.pop(0)
        self.entries.append([key, value, now + ttl])

    def get(self, now, key):
        self._keep_alive(now)
        for entry in self.entries:
            if entry[0] == key:
                self.entries.remove(entry)
                self.entries.append(entry)
                return entry[1]
        return -1

    def size(self, now):
        self._keep_alive(now)
        return len(self.entries)


def replay(cache, calls):
    """Run [method, arguments...] lists and collect the results."""
    return [getattr(cache, name)(*args) for name, *args in calls]


class SourceExamples(unittest.TestCase):
    CASES = [
        ([("put", 1, "a", 100, 5), ("get", 2, "a"), ("get", 7, "a")], [None, 100, -1]),
        ([("put", 1, "a", 10, 3), ("put", 2, "b", 20, 10), ("size", 3), ("put", 5, "a", 30, 5),
          ("get", 6, "a"), ("size", 7)], [None, None, 2, None, 30, 2]),
        ([("put", 1, "a", 100, 2), ("put", 1, "b", 200, 5), ("size", 4), ("get", 4, "a"),
          ("size", 10)], [None, None, 1, -1, 0]),
        ([("put", 1, "k", 7, 4), ("get", 4, "k"), ("put", 4, "k", 9, 3), ("get", 5, "k"),
          ("get", 7, "k")], [None, 7, None, 9, -1]),
    ]

    def test_examples(self):
        for make in (TTLCache, lambda: BoundedTTLCache(10)):
            for calls, expected in self.CASES:
                with self.subTest(calls=calls):
                    self.assertEqual(replay(make(), calls), expected)


class ExpiryTests(unittest.TestCase):
    def test_edge_for_get_and_size(self):
        for now, value, count in ((3, 5, 1), (4, -1, 0), (5, -1, 0)):
            cache = TTLCache()
            cache.put(1, "a", 5, 3)
            self.assertEqual(cache.get(now, "a"), value)
            cache = TTLCache()
            cache.put(1, "a", 5, 3)
            self.assertEqual(cache.size(now), count)

    def test_empty_cache(self):
        cache = TTLCache()
        self.assertEqual(cache.size(0), 0)
        self.assertEqual(cache.get(0, "a"), -1)
        self.assertEqual(cache.size(0), 0)

    def test_value_zero_is_a_value(self):
        cache = TTLCache()
        cache.put(0, "a", 0, 1)
        self.assertEqual((cache.get(0, "a"), cache.size(0)), (0, 1))

    def test_refresh_after_size_makes_the_old_expiry_useless(self):
        cache = TTLCache()
        cache.put(0, "a", 1, 5)
        self.assertEqual(cache.size(0), 1)
        cache.put(1, "a", 2, 100)
        self.assertEqual(cache.size(5), 1)
        self.assertEqual(cache.get(100, "a"), 2)
        self.assertEqual(cache.size(101), 0)

    def test_refresh_can_shorten_a_life(self):
        cache = TTLCache()
        cache.put(0, "a", 1, 100)
        self.assertEqual(cache.size(0), 1)
        cache.put(1, "a", 2, 2)
        self.assertEqual(cache.size(2), 1)
        self.assertEqual(cache.size(3), 0)
        self.assertEqual(cache.get(3, "a"), -1)

    def test_put_again_after_expiry(self):
        cache = TTLCache()
        cache.put(0, "a", 1, 2)
        self.assertEqual(cache.get(2, "a"), -1)
        cache.put(2, "a", 3, 2)
        self.assertEqual((cache.get(3, "a"), cache.size(3), cache.size(4)), (3, 1, 0))

    def test_reading_does_not_extend_a_life(self):
        cache = TTLCache()
        cache.put(0, "a", 1, 3)
        self.assertEqual([cache.get(t, "a") for t in (1, 2, 3)], [1, 1, -1])

    def test_many_calls_at_one_time(self):
        cache = TTLCache()
        for i in range(5):
            cache.put(7, f"k{i}", i, 1 + i % 2)
        self.assertEqual([cache.size(7), cache.size(8), cache.size(8), cache.size(9)], [5, 2, 2, 0])

    def test_source_limits(self):
        cache = TTLCache()
        cache.put(10**9, "z" * 20, 10**9, 10**6)
        self.assertEqual(cache.get(10**9 + 10**6 - 1, "z" * 20), 10**9)
        self.assertEqual(cache.size(10**9 + 10**6), 0)

    def test_hundred_thousand_calls(self):
        # A size() that scans all live entries would need about 540 million steps.
        cache = TTLCache()
        rounds = 33_000
        for t in range(rounds):
            cache.put(t, f"k{t}", t, 10**6)
            self.assertEqual(cache.get(t, "k0"), 0)
            self.assertEqual(cache.size(t), t + 1)
        self.assertEqual(cache.size(10**6), rounds - 1)


class BadInputTests(unittest.TestCase):
    def test_rejected_calls_change_nothing(self):
        for make in (TTLCache, lambda: BoundedTTLCache(1)):
            cache = make()
            cache.put(5, "a", 1, 10)
            for name, *args in [
                ("put", 4, "a", 2, 10), ("get", 4, "a"), ("size", 4),
                ("put", -1, "a", 2, 10), ("put", 6.0, "a", 2, 10), ("get", "6", "a"),
                ("size", True), ("size", None), ("put", 90, "", 2, 10), ("put", 90, 7, 2, 10),
                ("get", 90, ""), ("get", 90, None), ("put", 90, "b", -1, 10),
                ("put", 90, "b", 1.5, 10), ("put", 90, "b", True, 10), ("put", 90, "b", 2, 0),
                ("put", 90, "b", 2, -3), ("put", 90, "b", 2, 1.0), ("put", 90, "b", 2, True),
            ]:
                with self.subTest(name=name, args=args):
                    with self.assertRaises(ValueError):
                        getattr(cache, name)(*args)
            self.assertEqual(cache.get(5, "a"), 1)
            self.assertEqual(cache.size(14), 1)

    def test_bad_capacity(self):
        for bad in (0, -1, 1.0, True, None):
            with self.subTest(capacity=bad), self.assertRaises(ValueError):
                BoundedTTLCache(bad)


class RandomTests(unittest.TestCase):
    def run_pair(self, rng, cache, model, calls):
        now = 0
        for _ in range(calls):
            now += rng.choice([0, 0, 1, 2, 7])
            name = rng.choices(["put", "get", "size"], [5, 4, 2])[0]
            args = [now]
            if name != "size":
                args.append(rng.choice("abcdef"))
            if name == "put":
                args += [rng.randint(0, 9), rng.choice([1, 2, 5, 20, 60])]
            self.assertEqual(getattr(cache, name)(*args), getattr(model, name)(*args), (name, args))

    def test_base_against_the_scan(self):
        rng = random.Random(118)
        for _ in range(400):
            self.run_pair(rng, TTLCache(), ScanModel(), rng.randint(1, 120))

    def test_bounded_against_the_scan(self):
        rng = random.Random(811)
        for _ in range(400):
            capacity = rng.randint(1, 5)
            self.run_pair(rng, BoundedTTLCache(capacity), ScanModel(capacity), rng.randint(1, 120))

    def test_few_keys_written_many_times(self):
        rng = random.Random(9)
        for cache, model in ((TTLCache(), ScanModel()), (BoundedTTLCache(2), ScanModel(2))):
            for t in range(4000):
                args = (t, rng.choice("abc"), t, rng.choice([1, 3, 10**6]))
                cache.put(*args)
                model.put(*args)
                self.assertEqual(cache.size(t), model.size(t))


class BoundedTests(unittest.TestCase):
    def test_expired_entries_leave_first(self):
        cache = BoundedTTLCache(2)
        cache.put(0, "a", 1, 100)
        cache.put(0, "b", 2, 5)
        cache.put(5, "c", 3, 100)  # b has expired, so a stays
        self.assertEqual([cache.get(5, k) for k in "abc"], [1, -1, 3])
        self.assertEqual(cache.get(5, "a"), 1)
        cache.put(6, "d", 4, 100)  # everything is alive, and c is the least recently used
        self.assertEqual([cache.get(6, k) for k in "acd"], [1, -1, 4])

    def test_replacing_a_key_drops_nothing(self):
        cache = BoundedTTLCache(2)
        cache.put(0, "a", 1, 9)
        cache.put(0, "b", 2, 9)
        cache.put(1, "a", 3, 9)
        self.assertEqual([cache.get(1, k) for k in "ab"], [3, 2])
        cache.put(2, "b", 4, 9)
        cache.put(2, "c", 5, 9)  # a is now the least recently used
        self.assertEqual([cache.get(2, k) for k in "abc"], [-1, 4, 5])

    def test_failed_get_is_not_a_use(self):
        cache = BoundedTTLCache(1)
        self.assertEqual(cache.get(0, "a"), -1)
        cache.put(0, "b", 2, 9)
        self.assertEqual((cache.get(0, "a"), cache.get(0, "b"), cache.size(0)), (-1, 2, 1))


class SharedTests(unittest.TestCase):
    def test_fake_clock(self):
        now = [10]
        cache = SharedTTLCache(lambda: now[0])
        cache.put("a", 1, 5)
        cache.put("b", 2, 6)
        now[0] = 15
        self.assertEqual((cache.get("a"), cache.get("b"), cache.size()), (-1, 2, 1))
        with self.assertRaises(ValueError):
            cache.put("a", 1, 0)
        self.assertEqual(cache.size(), 1)  # the lock was released after the error

    def test_default_clock(self):
        cache = SharedTTLCache()
        cache.put("a", 1, 10**6)
        self.assertEqual((cache.get("a"), cache.size()), (1, 1))

    def test_many_threads(self):
        # Every clock reading is different, so an out-of-order time would raise.
        cache = SharedTTLCache(itertools.count().__next__)
        errors = []

        def work(name):
            try:
                for i in range(500):
                    cache.put(f"{name}x{i}", i, 10**9)
                    if cache.get(f"{name}x{i}") != i:
                        errors.append("lost write")
                    cache.size()
            except Exception as exc:  # reported by the main thread
                errors.append(repr(exc))

        threads = [threading.Thread(target=work, args=(n,)) for n in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual(cache.size(), 4000)


class AdversarialTests(unittest.TestCase):
    def test_every_short_call_sequence(self):
        # Each step waits 0 or 1 time units before the call.
        calls = [("put", "a", 1, 1), ("put", "a", 2, 2), ("put", "b", 3, 1),
                 ("get", "a"), ("get", "b"), ("size",)]
        steps = [(wait, call) for wait in (0, 1) for call in calls]
        for make, capacity in ((TTLCache, None), (lambda: BoundedTTLCache(1), 1)):
            for sequence in itertools.product(steps, repeat=4):
                cache, model, now = make(), ScanModel(capacity), 0
                for wait, (name, *args) in sequence:
                    now += wait
                    self.assertEqual(getattr(cache, name)(now, *args),
                                     getattr(model, name)(now, *args), sequence)
                self.assertEqual(cache.size(now), model.size(now), sequence)

    def test_key_that_was_removed_by_get_and_stored_again(self):
        cache = TTLCache()
        cache.put(0, "a", 1, 10)
        self.assertEqual(cache.size(0), 1)
        cache.put(1, "a", 2, 2)
        self.assertEqual(cache.get(3, "a"), -1)
        cache.put(4, "a", 3, 100)
        # The first life would end at 10, and the third one ends at 104.
        self.assertEqual([cache.size(t) for t in (10, 103, 104)], [1, 1, 0])

    def test_evicted_key_that_returns_keeps_its_new_life(self):
        cache = BoundedTTLCache(1)
        cache.put(0, "a", 1, 5)
        self.assertEqual(cache.size(0), 1)
        cache.put(1, "b", 2, 100)
        cache.put(2, "a", 3, 100)
        self.assertEqual((cache.size(5), cache.get(5, "a"), cache.get(5, "b")), (1, 3, -1))


if __name__ == "__main__":
    unittest.main()
