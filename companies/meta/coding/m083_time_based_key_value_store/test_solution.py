import random
import time
import unittest

from solution import TimeMap, VersionedStore

BAD_TIMES = (-1, -100, 1.0, "1", None, True)
BAD_KEYS = ("", None, 3)
BAD_VALUES = (None, 3, b"x")


class BruteStore:
    """Keeps every call in a flat log and scans all of it for each read."""

    def __init__(self):
        self.log = []

    def put(self, key, value, timestamp):
        self.log.append((key, timestamp, value))

    def events(self, key):
        latest = {}
        for k, t, v in self.log:
            if k == key:
                latest[t] = v
        return sorted(latest.items(), key=lambda pair: pair[0])

    def at(self, key, timestamp):
        best_time, best = -1, None
        for k, t, v in self.log:
            if k == key and best_time <= t <= timestamp:
                best_time, best = t, v
        return best


class TimeMapTests(unittest.TestCase):
    def test_example_1(self):
        s = TimeMap()
        self.assertIsNone(s.set("theme", "light", 10))
        self.assertEqual(s.get("theme", 10), "light")
        self.assertEqual(s.get("theme", 15), "light")
        s.set("theme", "dark", 20)
        self.assertEqual(s.get("theme", 19), "light")
        self.assertEqual(s.get("theme", 20), "dark")
        self.assertEqual(s.get("theme", 500), "dark")

    def test_example_2(self):
        s = TimeMap()
        s.set("lang", "en", 5)
        self.assertEqual(s.get("lang", 4), "")
        self.assertEqual(s.get("region", 5), "")

    def test_example_3(self):
        s = TimeMap()
        s.set("a", "first", 7)
        s.set("a", "second", 7)
        s.set("b", "other", 3)
        self.assertEqual(s.get("a", 7), "second")
        self.assertEqual(s.get("b", 7), "other")

    def test_read_before_first_write_with_several_versions(self):
        s = TimeMap()
        for t in (5, 6, 7):
            s.set("k", "v%d" % t, t)
        self.assertEqual(s.get("k", 4), "")
        self.assertEqual(s.get("k", 0), "")

    def test_time_zero_empty_store_and_empty_value(self):
        s = TimeMap()
        self.assertEqual(s.get("k", 0), "")
        s.set("k", "", 0)
        self.assertEqual(s.get("k", 0), "")
        s.set("k", "x", 1)
        self.assertEqual(s.get("k", 0), "")
        self.assertEqual(s.get("k", 1), "x")

    def test_earlier_write_is_rejected_and_changes_nothing(self):
        s = TimeMap()
        s.set("k", "x", 5)
        with self.assertRaises(ValueError):
            s.set("k", "y", 4)
        self.assertEqual(s.get("k", 4), "")
        self.assertEqual(s.get("k", 5), "x")

    def test_order_rule_is_per_key(self):
        s = TimeMap()
        s.set("a", "x", 100)
        s.set("b", "y", 1)
        self.assertEqual(s.get("b", 1), "y")

    def test_bad_arguments(self):
        s = TimeMap()
        for t in BAD_TIMES:
            with self.subTest(time=t):
                self.assertRaises(ValueError, s.set, "k", "v", t)
                self.assertRaises(ValueError, s.get, "k", t)
        for k in BAD_KEYS:
            with self.subTest(key=k):
                self.assertRaises(ValueError, s.set, k, "v", 1)
                self.assertRaises(ValueError, s.get, k, 1)
        for v in BAD_VALUES:
            with self.subTest(value=v):
                self.assertRaises(ValueError, s.set, "k", v, 1)
        self.assertEqual(s.get("k", 1), "")

    def test_unicode_and_case(self):
        s = TimeMap()
        s.set("Key", "\u00e9\U0001f600", 1)
        s.set("key", "low", 1)
        self.assertEqual(s.get("Key", 1), "\u00e9\U0001f600")
        self.assertEqual(s.get("key", 1), "low")

    def test_random_against_scan(self):
        rng = random.Random(83)
        for _ in range(200):
            s, brute = TimeMap(), BruteStore()
            last = {}
            for step in range(40):
                key = rng.choice("abc")
                if rng.random() < 0.5:
                    t = last.get(key, 0) + rng.randint(0, 3)
                    last[key] = t
                    s.set(key, str(step), t)
                    brute.put(key, str(step), t)
                else:
                    t = rng.randint(0, 25)
                    self.assertEqual(s.get(key, t), brute.at(key, t) or "")

    def test_long_history_is_fast(self):
        s = TimeMap()
        n = 100_000
        began = time.perf_counter()
        for i in range(n):
            s.set("hot", str(i), 2 * i)
        for i in range(n):
            self.assertEqual(s.get("hot", 2 * i + 1), str(i))
        self.assertLess(time.perf_counter() - began, 5)


class VersionedStoreTests(unittest.TestCase):
    def test_late_write(self):
        s = VersionedStore()
        s.set("k", "new", 20)
        s.set("k", "old", 10)
        s.set("k", "mid", 15)
        got = [s.get("k", t) for t in (9, 10, 14, 15, 19, 20, 21)]
        self.assertEqual(got, ["", "old", "old", "mid", "mid", "new", "new"])

    def test_late_tie_replaces(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.set("k", "b", 2)
        s.set("k", "c", 1)
        self.assertEqual(s.history("k", 0, 9), [(1, "c"), (2, "b")])

    def test_delete(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.delete("k", 5)
        s.set("k", "b", 8)
        got = [s.get("k", t) for t in (4, 5, 7, 8)]
        self.assertEqual(got, ["a", "", "", "b"])

    def test_delete_tie_follows_call_order(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.delete("k", 1)
        self.assertEqual(s.get("k", 1), "")
        s.set("k", "b", 1)
        self.assertEqual(s.get("k", 1), "b")

    def test_delete_of_absent_key_meets_late_write(self):
        s = VersionedStore()
        s.delete("k", 5)
        s.set("k", "a", 3)
        self.assertEqual(s.get("k", 4), "a")
        self.assertEqual(s.get("k", 5), "")

    def test_history_bounds(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.delete("k", 3)
        s.set("k", "b", 5)
        self.assertEqual(s.history("k", 1, 5), [(1, "a"), (3, None), (5, "b")])
        self.assertEqual(s.history("k", 3, 3), [(3, None)])
        self.assertEqual(s.history("k", 2, 4), [(3, None)])
        self.assertEqual(s.history("k", 2, 2), [])
        self.assertEqual(s.history("none", 0, 9), [])
        self.assertRaises(ValueError, s.history, "k", 4, 3)

    def test_snapshot(self):
        s = VersionedStore()
        s.set("a", "", 1)
        s.set("b", "x", 2)
        s.delete("b", 4)
        self.assertEqual(s.snapshot(0), {})
        self.assertEqual(s.snapshot(2), {"a": "", "b": "x"})
        self.assertEqual(s.snapshot(4), {"a": ""})

    def test_reads_do_not_create_keys(self):
        s = VersionedStore()
        s.get("k", 1)
        s.history("k", 0, 1)
        self.assertEqual(s.snapshot(1), {})
        self.assertEqual(s.drop_before(9), 0)

    def test_drop_keeps_the_value_live_at_the_cutoff(self):
        s = VersionedStore()
        for t in (1, 3, 5, 9):
            s.set("k", "v%d" % t, t)
        self.assertEqual(s.drop_before(6), 2)
        self.assertEqual(s.get("k", 6), "v5")
        self.assertEqual(s.get("k", 9), "v9")
        self.assertEqual(s.history("k", 6, 9), [(9, "v9")])

    def test_drop_with_event_exactly_at_the_cutoff(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.set("k", "b", 5)
        s.set("d", "a", 1)
        s.delete("d", 5)
        self.assertEqual(s.drop_before(5), 2)
        self.assertEqual(s.history("k", 5, 5), [(5, "b")])
        self.assertEqual(s.history("d", 5, 5), [(5, None)])

    def test_drop_old_delete_and_untouched_future(self):
        s = VersionedStore()
        s.set("gone", "a", 1)
        s.delete("gone", 2)
        s.set("later", "z", 50)
        self.assertEqual(s.drop_before(10), 2)
        self.assertEqual(s.snapshot(10), {})
        self.assertEqual(s.get("later", 50), "z")

    def test_times_before_cutoff_are_rejected(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.drop_before(5)
        self.assertRaises(ValueError, s.get, "k", 4)
        self.assertRaises(ValueError, s.set, "k", "v", 4)
        self.assertRaises(ValueError, s.delete, "k", 4)
        self.assertRaises(ValueError, s.history, "k", 4, 6)
        self.assertRaises(ValueError, s.snapshot, 4)
        self.assertEqual(s.get("k", 5), "a")
        self.assertEqual(s.drop_before(5), 0)
        self.assertEqual(s.drop_before(2), 0)
        self.assertRaises(ValueError, s.get, "k", 4)

    def test_drop_keeps_events_that_are_all_after_the_cutoff(self):
        s = VersionedStore()
        s.delete("k", 7)
        s.set("k", "a", 8)
        self.assertEqual(s.drop_before(6), 0)
        self.assertEqual(s.history("k", 6, 9), [(7, None), (8, "a")])

    def test_late_write_after_an_old_delete_was_dropped(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.delete("k", 4)
        s.set("k", "c", 9)
        self.assertEqual(s.drop_before(6), 2)
        self.assertEqual(s.get("k", 6), "")
        s.set("k", "b", 6)
        got = [s.get("k", t) for t in (6, 8, 9)]
        self.assertEqual(got, ["b", "b", "c"])

    def test_empty_value_is_not_treated_as_a_delete(self):
        s = VersionedStore()
        s.set("k", "", 1)
        self.assertEqual(s.drop_before(5), 0)
        self.assertEqual(s.snapshot(5), {"k": ""})

    def test_returned_history_and_snapshot_are_copies(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.history("k", 0, 9).clear()
        s.snapshot(1).clear()
        self.assertEqual(s.get("k", 1), "a")

    def test_repeated_cutoff_removes_nothing(self):
        s = VersionedStore()
        s.set("k", "a", 3)
        self.assertEqual(s.drop_before(5), 0)
        s.set("k", "b", 5)
        self.assertEqual(s.drop_before(5), 0)
        self.assertEqual(s.get("k", 5), "b")
        self.assertEqual(s.drop_before(6), 1)

    def test_bad_arguments(self):
        s = VersionedStore()
        for t in BAD_TIMES:
            with self.subTest(time=t):
                self.assertRaises(ValueError, s.set, "k", "v", t)
                self.assertRaises(ValueError, s.get, "k", t)
                self.assertRaises(ValueError, s.delete, "k", t)
                self.assertRaises(ValueError, s.history, "k", t, 5)
                self.assertRaises(ValueError, s.history, "k", 0, t)
                self.assertRaises(ValueError, s.snapshot, t)
                self.assertRaises(ValueError, s.drop_before, t)
        for k in BAD_KEYS:
            with self.subTest(key=k):
                self.assertRaises(ValueError, s.set, k, "v", 1)
                self.assertRaises(ValueError, s.get, k, 1)
                self.assertRaises(ValueError, s.delete, k, 1)
                self.assertRaises(ValueError, s.history, k, 0, 1)
        for v in BAD_VALUES:
            with self.subTest(value=v):
                self.assertRaises(ValueError, s.set, "k", v, 1)
        self.assertEqual(s.snapshot(9), {})

    def test_random_against_scan(self):
        rng = random.Random(830)
        for _ in range(200):
            s, brute, cutoff = VersionedStore(), BruteStore(), 0
            for step in range(50):
                key = rng.choice("abc")
                t = rng.randint(cutoff, 30)
                action = rng.random()
                if action < 0.35:
                    s.set(key, str(step), t)
                    brute.put(key, str(step), t)
                elif action < 0.5:
                    s.delete(key, t)
                    brute.put(key, None, t)
                elif action < 0.7:
                    self.assertEqual(s.get(key, t), brute.at(key, t) or "")
                elif action < 0.8:
                    end = rng.randint(t, 30)
                    want = [e for e in brute.events(key) if t <= e[0] <= end]
                    self.assertEqual(s.history(key, t, end), want)
                elif action < 0.95:
                    want = {k: brute.at(k, t) for k in "abc"}
                    want = {k: v for k, v in want.items() if v is not None}
                    self.assertEqual(s.snapshot(t), want)
                elif cutoff < 20:
                    cutoff += rng.randint(0, 5)
                    s.drop_before(cutoff)


if __name__ == "__main__":
    unittest.main()
