import itertools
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
    def test_source_example(self):
        s = TimeMap()
        calls = [
            (s.set, ("foo", "bar", 1), None),
            (s.get, ("foo", 1), "bar"),
            (s.get, ("foo", 3), "bar"),
            (s.set, ("foo", "bar2", 4), None),
            (s.get, ("foo", 4), "bar2"),
            (s.get, ("foo", 5), "bar2"),
        ]
        for method, arguments, expected in calls:
            self.assertEqual(method(*arguments), expected)

    def test_own_example(self):
        s = TimeMap()
        s.set("city", "Oslo", 10)
        s.set("city", "Rome", 20)
        s.set("zone", "A", 5)
        got = [s.get("city", t) for t in (9, 10, 19, 20, 21)]
        self.assertEqual(got, ["", "Oslo", "Oslo", "Rome", "Rome"])
        self.assertEqual(s.get("zone", 9), "A")
        self.assertEqual(s.get("town", 9), "")

    def test_read_before_first_write_with_several_versions(self):
        s = TimeMap()
        for t in (5, 6, 7):
            s.set("k", "v%d" % t, t)
        self.assertEqual(s.get("k", 4), "")
        self.assertEqual(s.get("k", 0), "")

    def test_every_time_around_histories_of_each_small_length(self):
        for size in range(9):
            s = TimeMap()
            for i in range(1, size + 1):
                s.set("k", str(i), 10 * i)
            for i in range(size + 1):
                expected = str(i) if i else ""
                for t in (10 * i, 10 * i + 1, 10 * i + 9):
                    with self.subTest(size=size, time=t):
                        self.assertEqual(s.get("k", t), expected)

    def test_time_zero_empty_store_and_empty_value(self):
        s = TimeMap()
        self.assertEqual(s.get("k", 0), "")
        s.set("k", "", 0)
        self.assertEqual(s.get("k", 0), "")
        s.set("k", "x", 1)
        self.assertEqual(s.get("k", 0), "")
        self.assertEqual(s.get("k", 1), "x")

    def test_write_that_is_not_later_is_rejected_and_changes_nothing(self):
        for late in (4, 5):
            with self.subTest(late=late):
                s = TimeMap()
                s.set("k", "x", 5)
                with self.assertRaises(ValueError):
                    s.set("k", "y", late)
                self.assertEqual(s.get("k", 4), "")
                self.assertEqual(s.get("k", 5), "x")
                s.set("k", "z", 6)
                self.assertEqual(s.get("k", 6), "z")

    def test_order_rule_is_per_key(self):
        s = TimeMap()
        s.set("a", "x", 100)
        s.set("b", "y", 1)
        s.set("c", "z", 100)
        self.assertEqual(s.get("b", 1), "y")
        self.assertEqual(s.get("c", 100), "z")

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

    def test_case_and_other_scripts(self):
        s = TimeMap()
        s.set("Key", "\u00e9\U0001f600", 1)
        s.set("key", "low", 1)
        self.assertEqual(s.get("Key", 1), "\u00e9\U0001f600")
        self.assertEqual(s.get("key", 1), "low")

    def test_random_against_scan(self):
        rng = random.Random(135)
        for _ in range(200):
            s, brute = TimeMap(), BruteStore()
            last = {}
            for step in range(40):
                key = rng.choice("abc")
                if rng.random() < 0.5:
                    t = last.get(key, 0) + rng.randint(1, 3)
                    last[key] = t
                    s.set(key, str(step), t)
                    brute.put(key, str(step), t)
                else:
                    t = rng.randint(0, 25)
                    self.assertEqual(s.get(key, t), brute.at(key, t) or "")

    def test_long_history_is_fast(self):
        s = TimeMap()
        n = 50_000
        began = time.perf_counter()
        for i in range(n):
            s.set("hot", str(i), 2 * i)
        for i in range(n):
            self.assertEqual(s.get("hot", 2 * i + 1), str(i))
        self.assertLess(time.perf_counter() - began, 4)


class VersionedStoreTests(unittest.TestCase):
    def test_late_write_example(self):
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

    def test_delete_example(self):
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

    def test_returned_history_is_a_copy(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.history("k", 0, 9).clear()
        self.assertEqual(s.get("k", 1), "a")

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

    def test_every_arrival_order_gives_the_same_history(self):
        events = [(2, "a"), (4, None), (7, "b"), (9, "c")]
        for order in itertools.permutations(events):
            s = VersionedStore()
            for time_, value in order:
                if value is None:
                    s.delete("k", time_)
                else:
                    s.set("k", value, time_)
            self.assertEqual(s.history("k", 0, 10), events)
            got = [s.get("k", t) for t in (1, 2, 3, 4, 6, 7, 8, 9)]
            self.assertEqual(got, ["", "a", "a", "", "", "b", "b", "c"])

    def test_delete_at_the_cutoff_goes_at_the_next_cutoff(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.delete("k", 5)
        self.assertEqual(s.drop_before(5), 1)
        self.assertEqual(s.history("k", 5, 9), [(5, None)])
        self.assertEqual(s.drop_before(6), 1)
        self.assertEqual(s.get("k", 6), "")
        self.assertEqual(s.drop_before(7), 0)

    def test_drop_old_delete_and_untouched_future(self):
        s = VersionedStore()
        s.set("gone", "a", 1)
        s.delete("gone", 2)
        s.set("later", "z", 50)
        self.assertEqual(s.drop_before(10), 2)
        self.assertEqual(s.get("gone", 10), "")
        self.assertEqual(s.get("later", 50), "z")

    def test_times_before_cutoff_are_rejected(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.drop_before(5)
        self.assertRaises(ValueError, s.get, "k", 4)
        self.assertRaises(ValueError, s.set, "k", "v", 4)
        self.assertRaises(ValueError, s.delete, "k", 4)
        self.assertRaises(ValueError, s.history, "k", 4, 6)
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
        self.assertEqual(s.drop_before(9), 0)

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
        self.assertEqual(s.history("k", 0, 9), [])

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
                elif action < 0.75:
                    self.assertEqual(s.get(key, t), brute.at(key, t) or "")
                elif action < 0.95:
                    end = rng.randint(t, 30)
                    want = [e for e in brute.events(key) if t <= e[0] <= end]
                    self.assertEqual(s.history(key, t, end), want)
                elif cutoff < 20:
                    cutoff += rng.randint(0, 5)
                    s.drop_before(cutoff)


if __name__ == "__main__":
    unittest.main()
