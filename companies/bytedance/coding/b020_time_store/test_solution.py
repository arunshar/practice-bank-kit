"""Tests for b020. Every test imports only from the module named solution."""
import random
import unittest

from solution import HistoryTimeMap, OutOfOrderTimeMap, TimeMap, count_at_or_before


# ------------------------------------------------------------------ brute-force model
class SlowStore:
    """An unsorted list of (key, time, value). Each read scans the whole list."""

    def __init__(self):
        self.rows = []

    def write(self, key, value, time):
        self.rows = [r for r in self.rows if (r[0], r[1]) != (key, time)]
        self.rows.append((key, time, value))

    def find(self, key, time):
        best = None
        for row_key, row_time, value in self.rows:
            if row_key == key and row_time <= time and (best is None or row_time > best[0]):
                best = (row_time, value)
        return None if best is None else best[1]

    def history(self, key, start, end):
        return sorted((t, v) for k, t, v in self.rows if k == key and start <= t <= end)


class CountingInt(int):
    """An integer that counts order comparisons, to separate a binary search from a scan."""

    count = 0

    def _tick(self):
        CountingInt.count += 1

    def __lt__(self, other):
        self._tick()
        return int(self) < int(other)

    def __le__(self, other):
        self._tick()
        return int(self) <= int(other)

    def __gt__(self, other):
        self._tick()
        return int(self) > int(other)

    def __ge__(self, other):
        self._tick()
        return int(self) >= int(other)


class ExampleTests(unittest.TestCase):
    """The three examples of question.md."""

    def test_example_1_basic(self):
        store = TimeMap()
        store.set("theme", "light", 10)
        store.set("theme", "dark", 20)
        reads = [store.get("theme", t) for t in (9, 10, 15, 20, 99)]
        self.assertEqual(reads, ["", "light", "light", "dark", "dark"])

    def test_example_2_keys_are_separate(self):
        store = TimeMap()
        store.set("a", "x", 5)
        store.set("b", "y", 3)
        self.assertEqual(store.get("a", 4), "")
        self.assertEqual(store.get("b", 4), "y")
        self.assertEqual(store.get("c", 4), "")

    def test_example_3_rejected_write(self):
        store = TimeMap()
        store.set("a", "x", 5)
        with self.assertRaises(ValueError):
            store.set("a", "y", 5)
        self.assertEqual(store.get("a", 5), "x")


class SearchTests(unittest.TestCase):
    def test_small_lists(self):
        self.assertEqual(count_at_or_before([], 1), 0)
        self.assertEqual([count_at_or_before([4], t) for t in (3, 4, 5)], [0, 1, 1])
        self.assertEqual([count_at_or_before([2, 4, 6], t) for t in range(1, 8)],
                         [0, 1, 1, 2, 2, 3, 3])

    def test_random_lists_against_a_scan(self):
        rng = random.Random(20)
        for _ in range(500):
            times = sorted(rng.randint(-9, 9) for _ in range(rng.randint(0, 12)))
            for t in range(-11, 12):
                self.assertEqual(count_at_or_before(times, t), sum(x <= t for x in times))


class BaseTests(unittest.TestCase):
    def test_read_before_the_first_write_with_many_versions(self):
        store = TimeMap()
        for t in (10, 20, 30):
            store.set("k", str(t), t)
        self.assertEqual(store.get("k", 9), "")  # index -1 would give "30"

    def test_older_write_is_rejected_and_changes_nothing(self):
        store = TimeMap()
        store.set("k", "a", 10)
        with self.assertRaises(ValueError):
            store.set("k", "b", 9)
        self.assertEqual(store.get("k", 9), "")
        store.set("k", "c", 11)
        self.assertEqual([store.get("k", t) for t in (10, 11)], ["a", "c"])

    def test_order_is_checked_per_key(self):
        store = TimeMap()
        store.set("a", "late", 100)
        store.set("b", "early", 1)
        self.assertEqual(store.get("b", 100), "early")

    def test_zero_and_negative_times(self):
        store = TimeMap()
        for t in (-5, 0, 5):
            store.set("k", str(t), t)
        self.assertEqual([store.get("k", t) for t in (-6, -5, -1, 0, 4, 5)],
                         ["", "-5", "-5", "0", "0", "5"])

    def test_invalid_input_raises_and_stores_nothing(self):
        for cls in (TimeMap, OutOfOrderTimeMap, HistoryTimeMap):
            store = cls()
            for bad in (1.0, "1", None, True, float("nan")):
                with self.assertRaises(ValueError):
                    store.set("k", "v", bad)
                with self.assertRaises(ValueError):
                    store.get("k", bad)
            with self.assertRaises(ValueError):
                store.set("k", None, 1)
            self.assertNotIn("k", store)

    def test_reading_an_unknown_key_does_not_create_it(self):
        store = TimeMap()
        self.assertEqual(store.get("ghost", 1), "")
        self.assertNotIn("ghost", store)
        store.set("real", "v", 1)
        self.assertIn("real", store)

    def test_empty_string_value_and_empty_key(self):
        store = TimeMap()
        store.set("", "", 1)
        self.assertEqual(store.get("", 1), "")
        self.assertEqual(store.find("", 1), "")
        self.assertIsNone(store.find("", 0))
        self.assertIsNone(store.find("other", 1))

    def test_empty_value_hides_an_older_value(self):
        store = TimeMap()
        store.set("k", "old", 1)
        store.set("k", "", 2)
        self.assertEqual(store.find("k", 3), "")

    def test_read_uses_few_comparisons(self):
        store = TimeMap()
        size = 4096
        for t in range(size):
            store.set("k", str(t), CountingInt(t))
        for t in (-1, 0, 2047, 2048, 4095, 9999):
            CountingInt.count = 0
            store.get("k", CountingInt(t))
            self.assertLessEqual(CountingInt.count, 2 * size.bit_length() + 4)

    def test_random_against_scan(self):
        rng = random.Random(981)
        for _ in range(200):
            store, slow = TimeMap(), SlowStore()
            clock = {"a": -10, "b": -10, "c": -10}
            for step in range(40):
                key = rng.choice("abc")
                if rng.random() < 0.5:
                    clock[key] += rng.randint(1, 4)
                    store.set(key, str(step), clock[key])
                    slow.write(key, str(step), clock[key])
                else:
                    t = rng.randint(-12, 40)
                    self.assertEqual(store.find(key, t), slow.find(key, t))
                    self.assertEqual(store.get(key, t), slow.find(key, t) or "")


class OutOfOrderTests(unittest.TestCase):
    def test_late_write_lands_between_two_others(self):
        store = OutOfOrderTimeMap()
        store.set("k", "c", 30)
        store.set("k", "a", 10)
        store.set("k", "b", 20)
        self.assertEqual([store.get("k", t) for t in (9, 10, 19, 20, 29, 30)],
                         ["", "a", "a", "b", "b", "c"])

    def test_equal_time_overwrites(self):
        store = OutOfOrderTimeMap()
        for value, t in (("a", 1), ("b", 2), ("c", 3), ("B", 2), ("A", 1)):
            store.set("k", value, t)
        self.assertEqual([store.get("k", t) for t in (0, 1, 2, 3)], ["", "A", "B", "c"])
        # Reads alone cannot show a leftover copy, so look at the stored times.
        self.assertEqual(store._times["k"], [1, 2, 3])

    def test_random_against_scan(self):
        rng = random.Random(7)
        for _ in range(200):
            store, slow = OutOfOrderTimeMap(), SlowStore()
            for step in range(40):
                key, t = rng.choice("ab"), rng.randint(-8, 8)
                if rng.random() < 0.5:
                    store.set(key, str(step), t)
                    slow.write(key, str(step), t)
                else:
                    self.assertEqual(store.find(key, t), slow.find(key, t))

    def test_writes_in_reverse_order(self):
        store = OutOfOrderTimeMap()
        for t in range(1000, -1001, -1):
            store.set("k", str(t), t)
        self.assertEqual(store.get("k", -1001), "")
        self.assertTrue(all(store.get("k", t) == str(t) for t in range(-1000, 1001)))


class HistoryTests(unittest.TestCase):
    def make(self):
        store = HistoryTimeMap()
        store.set("k", "a", 10)
        store.set("k", "b", 20)
        store.delete("k", 30)
        store.set("k", "d", 40)
        return store

    def test_delete_hides_the_key_until_the_next_write(self):
        store = self.make()
        self.assertEqual([store.get("k", t) for t in (29, 30, 39, 40)], ["b", "", "", "d"])
        self.assertIsNone(store.find("k", 30))

    def test_delete_rules(self):
        store = self.make()
        self.assertFalse(store.delete("ghost", 1))
        self.assertNotIn("ghost", store)
        with self.assertRaises(ValueError):
            store.delete("k", 40)
        self.assertTrue(store.delete("k", 41))
        self.assertEqual(store.get("k", 41), "")

    def test_history_includes_both_ends(self):
        store = self.make()
        self.assertEqual(store.history("k", 10, 30), [(10, "a"), (20, "b"), (30, None)])
        self.assertEqual(store.history("k", 11, 29), [(20, "b")])
        self.assertEqual(store.history("k", 20, 20), [(20, "b")])
        self.assertEqual(store.history("k", 21, 21), [])
        self.assertEqual(store.history("ghost", 0, 9), [])
        with self.assertRaises(ValueError):
            store.history("k", 5, 4)

    def test_prune_keeps_the_version_in_force_at_the_cutoff(self):
        store = self.make()
        self.assertEqual(store.prune("k", 25), 1)
        self.assertEqual(store.get("k", 25), "b")
        self.assertEqual(store.history("k", 25, 99), [(30, None), (40, "d")])
        for read in (lambda: store.get("k", 24), lambda: store.history("k", 24, 99)):
            with self.assertRaises(ValueError):
                read()

    def test_prune_exactly_on_a_write_and_outside_the_history(self):
        store = self.make()
        self.assertEqual(store.prune("k", 5), 0)
        self.assertEqual(store.get("k", 5), "")
        self.assertEqual(store.prune("k", 20), 1)
        self.assertEqual(store.get("k", 20), "b")
        self.assertEqual(store.prune("k", 1000), 2)
        self.assertEqual(store.get("k", 1000), "d")
        self.assertEqual(store.prune("ghost", 5), 0)
        self.assertNotIn("ghost", store)

    def test_an_older_cutoff_does_not_reopen_the_pruned_part(self):
        store = self.make()
        store.prune("k", 35)
        store.prune("k", 5)
        with self.assertRaises(ValueError):
            store.get("k", 34)

    def test_cutoff_zero_still_closes_negative_times(self):
        # A cutoff of 0 is falsy, so a truth test on the floor would let this read through.
        store = HistoryTimeMap()
        store.set("k", "a", -5)
        store.set("k", "b", 3)
        self.assertEqual(store.prune("k", 0), 0)
        self.assertEqual(store.get("k", 0), "a")
        with self.assertRaises(ValueError):
            store.get("k", -1)

    def test_write_before_the_cutoff_after_a_prune(self):
        store = self.make()
        store.prune("k", 1000)
        store.set("k", "e", 50)
        self.assertEqual(store.get("k", 1000), "e")
        with self.assertRaises(ValueError):
            store.get("k", 50)

    def test_prune_keeps_a_delete_marker(self):
        store = self.make()
        self.assertEqual(store.prune("k", 35), 2)
        self.assertEqual(store.get("k", 35), "")
        with self.assertRaises(ValueError):
            store.set("k", "x", 30)

    def test_bad_times(self):
        store = self.make()
        for call in (lambda: store.delete("k", 50.0), lambda: store.prune("k", 5.0),
                     lambda: store.history("k", 1.0, 2), lambda: store.history("k", 1, 2.0)):
            with self.assertRaises(ValueError):
                call()

    def test_random_against_scan(self):
        rng = random.Random(33)
        for _ in range(200):
            store, slow, clock, floor = HistoryTimeMap(), SlowStore(), 0, -99
            store.set("k", "first", 0)
            slow.write("k", "first", 0)
            for step in range(40):
                action = rng.random()
                if action < 0.4:
                    clock += rng.randint(1, 3)
                    store.set("k", str(step), clock)
                    slow.write("k", str(step), clock)
                elif action < 0.5:
                    clock += rng.randint(1, 3)
                    self.assertTrue(store.delete("k", clock))
                    slow.write("k", None, clock)
                elif action < 0.55:
                    cutoff = rng.randint(-2, clock + 2)
                    store.prune("k", cutoff)
                    floor = max(floor, cutoff)
                else:
                    t = rng.randint(-3, clock + 3)
                    end = t + rng.randint(0, 6)
                    if t < floor:
                        with self.assertRaises(ValueError):
                            store.find("k", t)
                    else:
                        self.assertEqual(store.find("k", t), slow.find("k", t))
                        self.assertEqual(store.history("k", t, end), slow.history("k", t, end))


if __name__ == "__main__":
    unittest.main()
