import random
import time
import unittest

from solution import AnyOrderTimeKeyedStore, RetentionTimeKeyedStore, TimeKeyedStore


class ScanStore:
    """Brute force: a log of (key, timestamp, value) that every read scans."""

    def __init__(self):
        self.log = []

    def write(self, key, value, timestamp):
        self.log.append((key, timestamp, value))

    def get(self, key, timestamp, default=""):
        best_time, best = -1, None
        for k, t, v in self.log:
            if k == key and best_time <= t <= timestamp:  # <= lets a later call win a tie
                best_time, best = t, v
        return default if best is None else best

    def history(self, key, start, end):
        latest = {}
        for k, t, v in self.log:
            if k == key and start <= t <= end:
                latest[t] = v
        return sorted(latest.items())


class SharedRules:
    """Rules that the base store and the any-order store both follow."""

    make = None

    def test_example_1(self):
        s = self.make()
        s.set("ACME", "101.5", 10)
        s.set("ACME", "102.0", 20)
        for t, want in [(10, "101.5"), (15, "101.5"), (20, "102.0"), (999, "102.0"), (9, "")]:
            self.assertEqual(s.get("ACME", t), want, t)
        self.assertEqual(s.get("OTHER", 20), "")
        self.assertEqual(s.history("ACME", 10, 19), [(10, "101.5")])

    def test_example_2_same_time(self):
        s = self.make()
        s.set("k", "a", 5)
        s.set("k", "b", 5)
        self.assertEqual(s.get("k", 5), "b")
        self.assertEqual(s.get("k", 4), "")
        self.assertEqual(s.history("k", 0, 9), [(5, "b")])

    def test_example_3_empty_value(self):
        s = self.make()
        s.set("note", "", 3)
        self.assertEqual(s.get("note", 3, "missing"), "")
        self.assertEqual(s.get("note", 2, "missing"), "missing")
        self.assertEqual(s.get("other", 3, "missing"), "missing")

    def test_time_zero_huge_time_and_empty_key(self):
        s = self.make()
        s.set("", "zero", 0)
        s.set("", "huge", 10**30)
        self.assertEqual(s.get("", 0), "zero")
        self.assertEqual(s.get("", 10**30 - 1), "zero")
        self.assertEqual(s.get("", 10**30), "huge")

    def test_keys_are_independent(self):
        s = self.make()
        s.set("a", "a9", 9)
        s.set("b", "b1", 1)
        self.assertEqual(s.get("a", 5), "")
        self.assertEqual(s.get("b", 9), "b1")

    def test_history_ends(self):
        s = self.make()
        for t in (2, 4, 6):
            s.set("k", str(t), t)
        self.assertEqual(s.history("k", 2, 6), [(2, "2"), (4, "4"), (6, "6")])
        self.assertEqual(s.history("k", 3, 5), [(4, "4")])
        self.assertEqual(s.history("k", 4, 4), [(4, "4")])
        self.assertEqual(s.history("k", 5, 5), [])
        self.assertEqual(s.history("k", 0, 1), [])
        self.assertEqual(s.history("k", 7, 9), [])
        self.assertEqual(s.history("none", 0, 9), [])
        with self.assertRaises(ValueError):
            s.history("k", 5, 4)

    def test_bad_input(self):
        s = self.make()
        s.set("k", "v", 5)
        for bad in (-1, 1.0, "3", None, True):
            with self.assertRaises(ValueError):
                s.set("k", "x", bad)
            with self.assertRaises(ValueError):
                s.get("k", bad)
            with self.assertRaises(ValueError):
                s.history("k", bad, 9)
            with self.assertRaises(ValueError):
                s.history("k", 0, bad)
        with self.assertRaises(ValueError):
            s.set(1, "x", 6)
        with self.assertRaises(ValueError):
            s.set("k", None, 6)
        with self.assertRaises(ValueError):
            s.get(None, 6)
        self.assertEqual(s.history("k", 0, 99), [(5, "v")])

    def check_random(self, in_order):
        rng = random.Random(38)
        for _ in range(150):
            s, brute = self.make(), ScanStore()
            last = {}
            for step in range(40):
                key = rng.choice("ab")
                if rng.random() < 0.5:
                    low = last.get(key, 0) if in_order else 0
                    t = low + rng.randint(0, 3 if in_order else 20)
                    last[key] = t
                    s.set(key, str(step), t)
                    brute.write(key, str(step), t)
                t = rng.randint(0, 40)
                self.assertEqual(s.get(key, t, "none"), brute.get(key, t, "none"))
                a, b = sorted((rng.randint(0, 40), rng.randint(0, 40)))
                self.assertEqual(s.history(key, a, b), brute.history(key, a, b))

    def test_random_in_order(self):
        self.check_random(in_order=True)

    def test_many_records_under_one_key(self):
        n = 40_000
        s = self.make()
        begin = time.perf_counter()
        for i in range(n):
            s.set("k", str(i), 2 * i)
        for i in range(n):
            j = (i * 7919) % n
            self.assertEqual(s.get("k", 2 * j + 1), str(j))
        self.assertLess(time.perf_counter() - begin, 5.0)


    def test_every_history_length_and_every_query(self):
        for size in range(18):
            s = self.make()
            for i in range(size):
                s.set("k", str(i), 2 * i + 1)
            for t in range(2 * size + 3):
                want = str(min((t + 1) // 2, size) - 1) if size and t else "none"
                self.assertEqual(s.get("k", t, "none"), want, (size, t))

    def test_result_list_is_a_copy(self):
        s = self.make()
        s.set("k", "a", 1)
        s.history("k", 0, 9).clear()
        self.assertEqual(s.history("k", 0, 9), [(1, "a")])


class TimeKeyedStoreTest(SharedRules, unittest.TestCase):
    make = TimeKeyedStore

    def test_earlier_write_is_rejected_and_changes_nothing(self):
        s = self.make()
        s.set("k", "a", 5)
        with self.assertRaises(ValueError):
            s.set("k", "b", 4)
        self.assertEqual(s.history("k", 0, 9), [(5, "a")])
        s.set("k", "c", 6)
        self.assertEqual(s.get("k", 6), "c")


class AnyOrderTimeKeyedStoreTest(SharedRules, unittest.TestCase):
    make = AnyOrderTimeKeyedStore

    def test_late_write_example(self):
        s = self.make()
        s.set("k", "new", 20)
        s.set("k", "old", 10)
        self.assertEqual(s.get("k", 15), "old")
        self.assertEqual(s.get("k", 25), "new")
        self.assertEqual(s.get("k", 9), "")

    def test_late_write_replaces_a_middle_record(self):
        s = self.make()
        for t in (3, 1, 2):
            s.set("k", str(t), t)
        s.set("k", "two", 2)
        self.assertEqual(s.history("k", 0, 9), [(1, "1"), (2, "two"), (3, "3")])

    def test_random_any_order(self):
        self.check_random(in_order=False)


class RetentionTimeKeyedStoreTest(unittest.TestCase):
    def test_delete_example(self):
        s = RetentionTimeKeyedStore()
        s.set("k", "a", 1)
        s.delete("k", 5)
        s.set("k", "b", 9)
        self.assertEqual([s.get("k", t) for t in (0, 4, 5, 8, 9)], ["", "a", "", "", "b"])
        self.assertEqual(s.get("k", 5, "gone"), "gone")

    def test_set_and_delete_at_the_same_time(self):
        s = RetentionTimeKeyedStore()
        s.set("k", "a", 5)
        s.delete("k", 5)
        self.assertEqual(s.get("k", 5, "gone"), "gone")
        s.set("k", "", 5)
        self.assertEqual(s.get("k", 5, "gone"), "")
        self.assertEqual(s.discard_before(6), 0)  # one record per time, still in force

    def test_delete_of_unknown_key_counts_for_order(self):
        s = RetentionTimeKeyedStore()
        s.delete("k", 5)
        with self.assertRaises(ValueError):
            s.set("k", "a", 4)
        with self.assertRaises(ValueError):
            s.delete("k", 4)
        s.set("k", "a", 5)
        self.assertEqual(s.get("k", 5), "a")

    def test_discard_example(self):
        s = RetentionTimeKeyedStore()
        for t in (1, 5, 9):
            s.set("k", str(t), t)
        self.assertEqual(s.discard_before(7), 1)
        self.assertEqual([s.get("k", t) for t in (7, 8, 9)], ["5", "5", "9"])
        with self.assertRaises(ValueError):
            s.get("k", 6)

    def test_discard_with_a_record_on_the_horizon(self):
        s = RetentionTimeKeyedStore()
        for t in (1, 5, 9):
            s.set("k", str(t), t)
        self.assertEqual(s.discard_before(5), 1)
        self.assertEqual(s.get("k", 5), "5")
        self.assertEqual(s.discard_before(5), 0)
        self.assertEqual(s.discard_before(2), 0)
        with self.assertRaises(ValueError):
            s.get("k", 4)  # the smaller horizon did not reopen the past

    def test_discard_removes_a_deletion_in_force(self):
        s = RetentionTimeKeyedStore()
        s.set("k", "a", 1)
        s.delete("k", 3)
        s.set("later", "x", 8)
        self.assertEqual(s.discard_before(4), 2)
        self.assertEqual(s.get("k", 4), "")
        self.assertEqual(s.get("later", 8), "x")
        s.set("k", "b", 4)
        self.assertEqual(s.get("k", 4), "b")

    def test_discard_with_a_run_of_deletions(self):
        s = RetentionTimeKeyedStore()
        s.delete("k", 1)
        s.delete("k", 2)
        s.set("k", "a", 3)
        s.delete("k", 5)
        self.assertEqual(s.discard_before(2), 2)
        self.assertEqual(s.get("k", 2, "gone"), "gone")
        self.assertEqual(s.discard_before(4), 0)
        self.assertEqual(s.get("k", 4, "gone"), "a")
        self.assertEqual(s.discard_before(5), 2)
        self.assertEqual(s.get("k", 5, "gone"), "gone")

    def test_write_below_the_horizon(self):
        s = RetentionTimeKeyedStore()
        self.assertEqual(s.discard_before(10), 0)
        with self.assertRaises(ValueError):
            s.set("new", "a", 9)
        with self.assertRaises(ValueError):
            s.delete("new", 9)
        self.assertEqual(s.get("new", 10), "")
        s.set("new", "a", 10)
        self.assertEqual(s.get("new", 10), "a")

    def test_bad_input(self):
        s = RetentionTimeKeyedStore()
        for bad in (-1, 1.5, None, False):
            for call in (lambda: s.set("k", "v", bad), lambda: s.delete("k", bad),
                         lambda: s.get("k", bad), lambda: s.discard_before(bad)):
                with self.assertRaises(ValueError):
                    call()
        with self.assertRaises(ValueError):
            s.set("k", None, 1)  # only delete can remove a value
        with self.assertRaises(ValueError):
            s.delete(7, 1)

    def test_random_against_scan(self):
        rng = random.Random(3838)
        for _ in range(200):
            # `brute` keeps every record and answers reads. `kept` follows the discards.
            s, brute, kept = RetentionTimeKeyedStore(), ScanStore(), ScanStore()
            horizon, last = 0, {}
            for step in range(50):
                key = rng.choice("abc")
                action = rng.random()
                t = max(last.get(key, 0), horizon) + rng.randint(0, 3)
                if action < 0.45:
                    s.set(key, str(step), t)
                    brute.write(key, str(step), t)
                    kept.write(key, str(step), t)
                    last[key] = t
                elif action < 0.65:
                    s.delete(key, t)
                    brute.write(key, None, t)
                    kept.write(key, None, t)
                    last[key] = t
                elif action < 0.72:
                    new = rng.randint(0, horizon + 5)
                    want = self.expected_removed(kept, new) if new > horizon else 0
                    self.assertEqual(s.discard_before(new), want)
                    horizon = max(horizon, new)
                for t in range(horizon, horizon + 12):
                    self.assertEqual(s.get(key, t, "none"), brute.get(key, t, "none"))

    @staticmethod
    def expected_removed(kept, horizon):
        """Apply the written rule to the log, and drop the same records from it."""
        records = {}
        for k, t, v in kept.log:
            records[k, t] = v
        removed = 0
        for key in {k for k, _ in records}:
            old = sorted(t for k, t in records if k == key and t <= horizon)
            if old and records[key, old[-1]] is not None:
                old.pop()
            for t in old:
                del records[key, t]
            removed += len(old)
        kept.log = [(k, t, v) for (k, t), v in records.items()]
        return removed


if __name__ == "__main__":
    unittest.main()
